import asyncio
import os
import discord
from discord import app_commands
from discord.ext import commands

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

BOT_NAME = "Neutral"
TOKEN = os.getenv("BOT_TOKEN")
REVIEW_CHANNEL_ID = 1585703242258714745
RESULT_CHANNEL_ID = 1533272942346113145
RECRUITER_ROLE_ID = 1533257890570309744
PORTFOLIO_CHANNEL_ID = 1585703420130627674
FAMILY_ROLE_ID = None

PLUS_CHANNEL_ID = 1543635951258042469
COLLER_ROLE_NAME = "Coller"

CAPT_ROLE_ID = 1533257534616633417
CAPT_ROLE_NAME = "Capt"

TIER_ROLES = {
    "Нет тира": None,
    "Tier 3 (Academy / Новичок)": 1533288851865473177,
    "Tier 2 (Основа)": 1533288845804568640,
    "Tier 1 (Main / Капт-состав)": 1533288836824695015,
}

ACTIVE_EVENTS: dict[int, "EventRegistrationView"] = {}

BANNER_FILE, LOGO_FILE, PERSONAL_BANNER_FILE = "banner.png", "logo.png", "personal_banner.png"

WELCOME_TEXT = (
    "### Путь в семью начинается здесь!\n"
    "После заполнения анкеты Вам придет оповещение в ЛС от бота\nс результатом.\n"
    "( ответ не придёт , если закрыт доступ к сообщениям в Discord ) .\n\n"
    "**FAQ:**\n"
    "• Минимальный возраст подачи заявки **14 лет**.\n"
    "• Отката нет, но хорошо стреляюсь — **моментальный отказ**.\n"
    "• Заявки рассматриваются **24 часа**.\n"
    "• Откат с арены принимается **до недели** (тяжка/сайга).\n"
    "• Откат с капта/мцл принимается **до месяца**.\n\n"
    "*В ЛС писать всем подряд не нужно, это никак не ускорит рассмотрение.*\n"
    f"-# {BOT_NAME} • Majestic RP"
)


class ApplicationModal(discord.ui.Modal, title=f"Заявка в семью {BOT_NAME}"):
    nick_static = discord.ui.TextInput(label="Ваш никнейм и Static ID", placeholder="Maxim Neutral #12345", max_length=60)
    name_age = discord.ui.TextInput(label="Ваше реальное имя и возраст (14+)", placeholder="Максим, 16 лет", max_length=40)
    online = discord.ui.TextInput(label="Ваш средний онлайн и прайм-тайм (МСК)", placeholder="5-6 часов, 17:00-00:00", max_length=80)
    experience = discord.ui.TextInput(
        label="Сколько часов в игре? Прошлые семьи",
        placeholder="Укажите часы в игре и прошлые семьи на проекте",
        style=discord.TextStyle.paragraph,
        max_length=400,
    )
    clips = discord.ui.TextInput(
        label="GG от 8 человек 5 мин | спеш/тяжка",
        placeholder="Вставьте ссылку на откат (YouTube / Google Drive)",
        style=discord.TextStyle.paragraph,
        max_length=400,
    )

    async def on_submit(self, interaction: discord.Interaction):
        ch = interaction.guild.get_channel(REVIEW_CHANNEL_ID)
        if not ch:
            return await interaction.response.send_message("Ошибка: канал проверки не найден.", ephemeral=True)

        emb = discord.Embed(title=f"Новая заявка в семью {BOT_NAME}", color=discord.Color.gold(), timestamp=discord.utils.utcnow())
        emb.set_author(name=f"{interaction.user} (ID: {interaction.user.id})", icon_url=interaction.user.display_avatar.url)
        emb.add_field(name="Ник и Static ID", value=self.nick_static.value, inline=True)
        emb.add_field(name="Имя и возраст", value=self.name_age.value, inline=True)
        emb.add_field(name="Онлайн / Прайм-тайм", value=self.online.value, inline=False)
        emb.add_field(name="Опыт в семьях / фракциях", value=self.experience.value, inline=False)
        emb.add_field(name="Откат", value=self.clips.value, inline=False)
        emb.set_footer(text=f"USER_ID:{interaction.user.id}")

        thread_mention = "Не создана"
        try:
            thread = await interaction.channel.create_thread(
                name=f"Заявка | {self.nick_static.value[:45]}",
                type=discord.ChannelType.private_thread,
                invitable=False,
            )
            await thread.add_user(interaction.user)
            rec_ping = f"<@&{RECRUITER_ROLE_ID}>" if RECRUITER_ROLE_ID else "Рекрутеры"
            await thread.send(
                content=f"{interaction.user.mention}, ваша приватная ветка по заявке создана! Ожидайте ответа от {rec_ping}.",
                embed=emb,
            )
            thread_mention = f"{thread.mention} (ID: {thread.id})"
        except discord.Forbidden:
            thread_mention = "Ошибка прав (разрешите боту создавать приватные ветки)"

        emb.add_field(name="Ветка с кандидатом", value=thread_mention, inline=False)
        await ch.send(embed=emb, view=ReviewView())
        await interaction.response.send_message(
            f"Ваша заявка в **{BOT_NAME}** отправлена! Создана приватная ветка для связи с рекрутерами.",
            ephemeral=True,
        )


class RejectReasonModal(discord.ui.Modal, title="Причина отказа"):
    reason = discord.ui.TextInput(
        label="Укажите причину отказа",
        style=discord.TextStyle.paragraph,
        placeholder="Например: Нет отката / Слабая стрельба",
        max_length=300,
    )

    def __init__(self, view: "ReviewView", msg: discord.Message):
        super().__init__()
        self.view, self.msg = view, msg

    async def on_submit(self, interaction: discord.Interaction):
        uid, nick, tid = self.view._get_info(self.msg)
        member = interaction.guild.get_member(uid) if uid else None
        dm_stat, r_text = "Оповещение отправлено в ЛС.", self.reason.value.strip()
        if member:
            try:
                await member.send(
                    f"Здравствуйте! Ваша заявка в семью **{BOT_NAME}** (Majestic RP) была **отклонена**.\n**Причина:** {r_text}"
                )
            except discord.Forbidden:
                dm_stat = "ЛС игрока закрыто."
        else:
            dm_stat = "Игрок не найден на сервере."
        await self.view._close_thread(interaction.guild, tid, f"Заявка отклонена ({interaction.user.mention}). Причина: {r_text}")
        await self.view._post_result(interaction, member, uid, nick, False, r_text)
        emb = next(iter(self.msg.embeds))
        emb.color = discord.Color.red()
        emb.add_field(name="Решение", value=f"Отклонил: {interaction.user.mention}\n**Причина:** {r_text}\n{dm_stat}", inline=False)
        await self.msg.edit(embed=emb, view=None)
        await interaction.response.send_message("Заявка отклонена, ветка закрыта.", ephemeral=True)


class ApplyButton(discord.ui.Button):
    def __init__(self):
        super().__init__(label="Подать заявку", style=discord.ButtonStyle.success, emoji="📝", custom_id="neutral_apply_btn")

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.send_modal(ApplicationModal())


class ApplyLayoutView(discord.ui.LayoutView):
    def __init__(self, with_banner: bool = True):
        super().__init__(timeout=None)
        items = []
        if with_banner:
            g = discord.ui.MediaGallery()
            g.add_item(media="attachment://banner.png")
            items.append(g)
        items.extend((
            discord.ui.TextDisplay(WELCOME_TEXT),
            discord.ui.Separator(spacing=discord.SeparatorSpacing.small),
            discord.ui.ActionRow(ApplyButton()),
        ))
        self.add_item(discord.ui.Container(*items, accent_color=discord.Color.from_rgb(255, 255, 255)))


class ReviewView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    def _get_info(self, msg: discord.Message):
        uid, nick, tid = None, "Не указан", None
        if msg.embeds:
            emb = next(iter(msg.embeds))
            ft = emb.footer.text or ""
            if ft.startswith("USER_ID:"):
                uid = int(ft.replace("USER_ID:", ""))
            for f in emb.fields:
                if f.name == "Ник и Static ID":
                    nick = f.value
                elif f.name == "Ветка с кандидатом" and "(ID:" in f.value:
                    tid = int(f.value.split("(ID:")[-1].rstrip(")"))
        return uid, nick, tid

    async def _close_thread(self, guild: discord.Guild, tid: int, note: str):
        if not tid:
            return
        thread = guild.get_thread(tid)
        if thread:
            try:
                await thread.send(f"🔒 {note}")
                await thread.edit(archived=True, locked=True)
            except discord.Forbidden:
                pass

    async def _post_result(self, interaction: discord.Interaction, member, uid: int, nick: str, ok: bool, reason: str = None):
        ch = interaction.guild.get_channel(RESULT_CHANNEL_ID)
        if not ch:
            return
        mention = member.mention if member else f"<@{uid}>"
        if ok:
            desc = (
                f"Ваша заявка на вступление в нашу семью **{BOT_NAME}** была\n"
                f"**одобрена** ✅\n\n"
                f"**Вынес вердикт:** {interaction.user.mention}"
            )
        else:
            r_text = reason if reason else "Не указана"
            desc = (
                f"Ваша заявка на вступление в нашу семью **{BOT_NAME}** была\n"
                f"**отклонена** ❌\n\n"
                f"**Причина:**\n{r_text}\n\n"
                f"**Вынес вердикт:** {interaction.user.mention}"
            )

        emb = discord.Embed(
            title=f"Заявка от пользователя {mention}",
            description=desc,
            color=discord.Color.green() if ok else discord.Color.red(),
            timestamp=discord.utils.utcnow(),
        )
        logo_path = os.path.join(BASE_DIR, LOGO_FILE)
        if os.path.exists(logo_path):
            emb.set_thumbnail(url="attachment://logo.png")
            await ch.send(content=mention, embed=emb, file=discord.File(logo_path, filename="logo.png"))
        else:
            if interaction.guild.icon:
                emb.set_thumbnail(url=interaction.guild.icon.url)
            await ch.send(content=mention, embed=emb)

    @discord.ui.button(label="Вызов на обзвон", style=discord.ButtonStyle.secondary, emoji="📞", custom_id="neutral_call_btn")
    async def call_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        VOICE_CHANNELS = (("Ожидание обзвона 1", 1533266925474287678), ("Ожидание обзвона 2", 1585708555787575348))

        class VoiceSelectView(discord.ui.View):
            def __init__(self, review_view: "ReviewView"):
                super().__init__(timeout=60)
                self.review_view = review_view
                for label, ch_id in VOICE_CHANNELS:
                    btn = discord.ui.Button(label=label, style=discord.ButtonStyle.primary, emoji="🔊")
                    btn.callback = self.make_callback(ch_id)
                    self.add_item(btn)

            def make_callback(self, vc_id: int):
                async def callback(btn_inter: discord.Interaction):
                    vc_obj = btn_inter.guild.get_channel(vc_id)
                    vc_mention = vc_obj.mention if vc_obj else f"<#{vc_id}>"
                    uid, _, tid = self.review_view._get_info(interaction.message)
                    member = btn_inter.guild.get_member(uid) if uid else None
                    mention = member.mention if member else f"<@{uid}>"

                    if tid and (thread := btn_inter.guild.get_thread(tid)):
                        try:
                            await thread.add_user(btn_inter.user)
                            await thread.send(
                                f"📞 {mention}, рекрутер {btn_inter.user.mention} вызывает вас на обзвон!\n"
                                f"Заходите в голосовой канал: {vc_mention}"
                            )
                        except discord.Forbidden:
                            pass

                    dm_stat = f"Приглашение в {vc_mention} отправлено в ЛС."
                    if member:
                        try:
                            await member.send(
                                f"📞 Здравствуйте! Рекрутер {btn_inter.user.display_name} из семьи **{BOT_NAME}** (Majestic RP) вызывает вас на обзвон.\n"
                                f"Заходите в голосовой канал: {vc_mention}"
                            )
                        except discord.Forbidden:
                            dm_stat = f"ЛС закрыто (уведомлен в ветке, канал: {vc_mention})."

                    emb = next(iter(interaction.message.embeds))
                    emb.color = discord.Color.orange()
                    emb.add_field(
                        name="Обзвон",
                        value=f"Вызвал: {btn_inter.user.mention}\nКанал: {vc_mention}\n{dm_stat}",
                        inline=False,
                    )
                    button.disabled = True
                    button.label = "Вызван на обзвон"
                    await interaction.message.edit(embed=emb, view=self.review_view)
                    await btn_inter.response.edit_message(content=f"✅ Кандидат вызван в канал {vc_mention}!", view=None)

                return callback

        await interaction.response.send_message(
            "🔊 Выберите голосовой канал для обзвона:",
            view=VoiceSelectView(self),
            ephemeral=True,
        )

    @discord.ui.button(label="Взять заявку", style=discord.ButtonStyle.primary, custom_id="neutral_claim_btn")
    async def claim_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        _, _, tid = self._get_info(interaction.message)
        if tid and (thread := interaction.guild.get_thread(tid)):
            try:
                await thread.add_user(interaction.user)
                await thread.send(f"👋 Рекрутер {interaction.user.mention} взял вашу заявку на рассмотрение!")
            except discord.Forbidden:
                pass

        emb = next(iter(interaction.message.embeds))
        emb.color = discord.Color.blurple()
        emb.add_field(name="В работе", value=f"Заявку взял: {interaction.user.mention}", inline=False)
        button.disabled = True
        button.label = "Заявка взята"
        await interaction.message.edit(embed=emb, view=self)
        await interaction.response.send_message("Вы взяли заявку в работу и добавлены в ветку!", ephemeral=True)

    @discord.ui.button(label="Принять", style=discord.ButtonStyle.success, custom_id="neutral_accept_btn")
    async def accept_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        uid, nick, tid = self._get_info(interaction.message)
        member = interaction.guild.get_member(uid) if uid else None
        dm_stat = "Оповещение отправлено в ЛС."

        if member:
            if FAMILY_ROLE_ID and (role := interaction.guild.get_role(FAMILY_ROLE_ID)):
                try:
                    await member.add_roles(role, reason=f"Принят в {BOT_NAME}")
                except discord.Forbidden:
                    dm_stat += " (Нет прав на выдачу роли)."
            try:
                await member.send(f"Поздравляем! Ваша заявка в семью **{BOT_NAME}** (Majestic RP) была **одобрена**!")
            except discord.Forbidden:
                dm_stat = "ЛС игрока закрыто."
        else:
            dm_stat = "Игрок не найден на сервере."

        await self._close_thread(interaction.guild, tid, f"Заявка одобрена ({interaction.user.mention}). Добро пожаловать в {BOT_NAME}!")
        await self._post_result(interaction, member, uid, nick, True)

        emb = next(iter(interaction.message.embeds))
        emb.color = discord.Color.green()
        emb.add_field(name="Решение", value=f"Принял: {interaction.user.mention}\n{dm_stat}", inline=False)
        await interaction.message.edit(embed=emb, view=None)
        await interaction.response.send_message("Заявка одобрена, ветка закрыта.", ephemeral=True)

    @discord.ui.button(label="Отклонить", style=discord.ButtonStyle.danger, custom_id="neutral_reject_btn")
    async def reject_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(RejectReasonModal(self, interaction.message))


class TierSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="Нет тира", emoji="⚪"),
            discord.SelectOption(label="Tier 3 (Academy / Новичок)", emoji="🥉"),
            discord.SelectOption(label="Tier 2 (Основа)", emoji="🥈"),
            discord.SelectOption(label="Tier 1 (Main / Капт-состав)", emoji="🥇"),
        ]
        super().__init__(placeholder="Выдача тира (только для рекрутеров)", options=options, custom_id="neutral_tier_select")

    async def callback(self, interaction: discord.Interaction):
        is_rec = any(r.id == RECRUITER_ROLE_ID for r in interaction.user.roles) or interaction.user.guild_permissions.administrator
        if not is_rec:
            return await interaction.response.send_message("❌ Выдавать тир могут только рекрутеры и администраторы.", ephemeral=True)

        await interaction.response.defer(ephemeral=True)
        chosen = self.values[0]
        guild = interaction.guild
        owner = None

        if getattr(interaction.channel, "topic", None) and "owner:" in interaction.channel.topic:
            owner_id = int(interaction.channel.topic.split("owner:")[-1].split()[0])
            owner = guild.get_member(owner_id)

        role_note = ""
        if owner:
            all_tier_ids = {r_id for r_id in TIER_ROLES.values() if r_id}
            roles_to_remove = [r for r in owner.roles if r.id in all_tier_ids]
            target_role_id = TIER_ROLES.get(chosen)
            target_role = guild.get_role(target_role_id) if target_role_id else None

            try:
                if roles_to_remove:
                    await owner.remove_roles(*roles_to_remove, reason=f"Смена тира ({interaction.user})")
                if target_role:
                    await owner.add_roles(target_role, reason=f"Выдан {chosen} ({interaction.user})")
                    role_note = f" и выдана роль {target_role.mention}"
                else:
                    role_note = " (роли тиров сняты)"
            except discord.Forbidden:
                role_note = " (⚠️ не удалось выдать роль: проверьте, что роль бота выше ролей Tier!)"
        else:
            role_note = " (владелец канала не найден на сервере)"

        emb = next(iter(interaction.message.embeds))
        new_lines = []
        for line in emb.description.split("\n"):
            if line.startswith("• Текущий TIER:"):
                new_lines.append(f"• Текущий TIER: **{chosen}**")
            else:
                new_lines.append(line)
        emb.description = "\n".join(new_lines)

        p_banner_path = os.path.join(BASE_DIR, PERSONAL_BANNER_FILE)
        if os.path.exists(p_banner_path):
            emb.set_image(url="attachment://personal_banner.png")
            await interaction.message.edit(
                embed=emb,
                attachments=[discord.File(p_banner_path, filename="personal_banner.png")],
            )
        else:
            await interaction.message.edit(embed=emb, attachments=interaction.message.attachments)

        await interaction.followup.send(f"✅ Тир обновлён на **{chosen}**{role_note}", ephemeral=True)


class ChannelActionSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="Переименовать портфель", value="rename", emoji="✏️"),
            discord.SelectOption(label="Пригласить рекрутеров", value="ping_rec", emoji="📣"),
            discord.SelectOption(label="Закрыть портфель", value="close", emoji="🔒"),
        ]
        super().__init__(placeholder="Взаимодействие с каналом", options=options, custom_id="neutral_portfolio_action")

    async def callback(self, interaction: discord.Interaction):
        action = self.values[0]
        if action == "ping_rec":
            await interaction.response.send_message(f"📣 {interaction.user.mention} просит проверить новые откаты: <@&{RECRUITER_ROLE_ID}>")
        elif action == "close":
            is_admin = any(r.id == RECRUITER_ROLE_ID for r in interaction.user.roles) or interaction.user.guild_permissions.administrator
            if not is_admin:
                return await interaction.response.send_message("❌ Закрыть портфель может только рекрутер.", ephemeral=True)
            await interaction.response.send_message("🔒 Портфель будет удалён через 3 секунды...")
            await asyncio.sleep(3)
            await interaction.channel.delete(reason=f"Портфель закрыт ({interaction.user})")
        elif action == "rename":
            modal = discord.ui.Modal(title="Новое название портфеля")
            name_inp = discord.ui.TextInput(label="Введите ник или название", placeholder="archive-maxim", max_length=40)
            modal.add_item(name_inp)

            async def on_rename(m_inter: discord.Interaction):
                await m_inter.channel.edit(name=name_inp.value.strip())
                await m_inter.response.send_message(f"✅ Название изменено на **{name_inp.value.strip()}**", ephemeral=True)

            modal.on_submit = on_rename
            await interaction.response.send_modal(modal)


class PortfolioControlView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(ChannelActionSelect())
        self.add_item(TierSelect())


class PortfolioCreateView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Создать портфель",
        style=discord.ButtonStyle.success,
        emoji="📁",
        custom_id="neutral_create_portfolio",
    )
    async def create_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        base_ch = guild.get_channel(PORTFOLIO_CHANNEL_ID) or interaction.channel
        category = base_ch.category
        ch_name = f"archive-{interaction.user.name.lower()}"[:45]

        for ch in guild.text_channels:
            if ch.topic and f"owner:{interaction.user.id}" in ch.topic:
                return await interaction.followup.send(
                    f"У вас уже есть личный канал: {ch.mention}", ephemeral=True
                )

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                send_messages_in_threads=True,
                read_message_history=True,
                attach_files=True,
            ),
            guild.me: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                manage_channels=True,
                manage_threads=True,
                create_public_threads=True,
            ),
        }
        if rec_role := guild.get_role(RECRUITER_ROLE_ID):
            overwrites[rec_role] = discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                send_messages_in_threads=True,
                read_message_history=True,
                manage_threads=True,
            )

        try:
            personal_ch = await guild.create_text_channel(
                name=ch_name,
                category=category,
                topic=f"owner:{interaction.user.id}",
                overwrites=overwrites,
                reason=f"Личный канал для {interaction.user}",
            )
        except discord.Forbidden:
            return await interaction.followup.send(
                "❌ У бота нет прав «Управлять каналами» для создания личного канала.",
                ephemeral=True,
            )

        desc = (
            f"Принадлежит игроку — {interaction.user.mention} | {interaction.user.display_name} | {interaction.user.id}\n\n"
            "• Присылайте в текстовый канал видео откатов с МП (желательно геймплей от 10 минут с сильными лобби)\n"
            "• Изучайте залазы, это важно для участия в мейн-составе на CAPT.\n"
            "• Пожалуйста, прикрепляйте откаты с лучшей стрельбой и демонстрацией понимания игры.\n\n"
            "• Текущий TIER: **Нет тира**\n"
            f"-# {BOT_NAME} • Majestic RP"
        )
        emb = discord.Embed(
            title="— • Личный канал",
            description=desc,
            color=discord.Color.from_rgb(255, 255, 255),
        )
        p_banner_path = os.path.join(BASE_DIR, PERSONAL_BANNER_FILE)

        if os.path.exists(p_banner_path):
            emb.set_image(url="attachment://personal_banner.png")
            await personal_ch.send(
                embed=emb,
                file=discord.File(p_banner_path, filename="personal_banner.png"),
                view=PortfolioControlView(),
            )
        else:
            await personal_ch.send(embed=emb, view=PortfolioControlView())

        for t_name in ("Действия модератора", "РП мероприятия", "Арена", "Capt", "Mcl"):
            th = await personal_ch.create_thread(
                name=t_name,
                type=discord.ChannelType.public_thread,
                auto_archive_duration=10080,
            )
            await th.add_user(interaction.user)
            await th.send(f"📂 Раздел **{t_name}** для {interaction.user.mention}.")

        await interaction.followup.send(
            f"✅ Ваш личный канал создан: {personal_ch.mention}", ephemeral=True
        )


# ==================== РЕГИСТРАЦИЯ НА МЕРОПРИЯТИЕ (!plus / /plus) ====================
def has_coller_or_higher(member: discord.Member) -> bool:
    if member.guild_permissions.administrator:
        return True
    coller_role = discord.utils.get(member.guild.roles, name=COLLER_ROLE_NAME)
    if coller_role is not None:
        return member.top_role >= coller_role
    return any(r.id == RECRUITER_ROLE_ID for r in member.roles)


def get_capt_role(guild: discord.Guild) -> discord.Role | None:
    if CAPT_ROLE_ID:
        role = guild.get_role(CAPT_ROLE_ID)
        if role:
            return role
    for r in guild.roles:
        if r.name.lower() == CAPT_ROLE_NAME.lower():
            return r
    return None


def get_tracked_roles(guild: discord.Guild) -> dict[str, discord.Role | None]:
    return {
        "Tier 1": guild.get_role(TIER_ROLES["Tier 1 (Main / Капт-состав)"]),
        "Tier 2": guild.get_role(TIER_ROLES["Tier 2 (Основа)"]),
        "Tier 3": guild.get_role(TIER_ROLES["Tier 3 (Academy / Новичок)"]),
        "Capt": get_capt_role(guild),
    }


def split_text_chunks(text: str, limit: int = 1900) -> list[str]:
    chunks = []
    current = ""
    for line in text.split("\n"):
        addition = f"{line}\n"
        if len(current) + len(addition) > limit:
            if current.strip():
                chunks.append(current.strip())
            if len(addition) > limit:
                words = line.split(" ")
                part = ""
                for w in words:
                    if len(part) + len(w) + 1 > limit:
                        chunks.append(part.strip())
                        part = f"{w} "
                    else:
                        part += f"{w} "
                current = f"{part.strip()}\n" if part.strip() else ""
            else:
                current = addition
        else:
            current += addition
    if current.strip():
        chunks.append(current.strip())
    return chunks


class EventEditModal(discord.ui.Modal, title="Изменить информацию о плюсах"):
    ev_title = discord.ui.TextInput(label="Название", max_length=60)
    ev_limit = discord.ui.TextInput(label="Лимит участников", max_length=3)
    ev_time = discord.ui.TextInput(label="Дата и время", max_length=60)
    ev_group = discord.ui.TextInput(label="Группа", required=False, max_length=60)
    ev_tag = discord.ui.TextInput(label="Тег @everyone", required=False, max_length=50)

    def __init__(self, view: "EventRegistrationView"):
        super().__init__()
        self.view = view
        self.ev_title.default = view.title
        self.ev_limit.default = str(view.limit)
        self.ev_time.default = view.event_time
        self.ev_group.default = "" if view.group == "—" else view.group
        self.ev_tag.default = view.tag_text

    async def on_submit(self, interaction: discord.Interaction):
        try:
            new_limit = max(1, min(100, int(self.ev_limit.value.strip())))
        except ValueError:
            return await interaction.response.send_message(
                "❌ Лимит участников должен быть числом (например: 20).",
                ephemeral=True,
            )

        self.view.title = self.ev_title.value.strip()
        self.view.limit = new_limit
        self.view.event_time = self.ev_time.value.strip()
        self.view.group = (self.ev_group.value or "").strip() or "—"
        self.view.tag_text = (self.ev_tag.value or "").strip()

        if len(self.view.main_list) > new_limit:
            overflow = self.view.main_list[new_limit:]
            self.view.main_list = self.view.main_list[:new_limit]
            self.view.reserve_list = overflow + self.view.reserve_list
        else:
            self.view.promote_from_reserve()

        if self.view.thread:
            try:
                await self.view.thread.edit(name=f"Сбор: {self.view.title[:45]}")
            except discord.Forbidden:
                pass

        await self.view.update_message(interaction)
        await interaction.response.send_message("✅ Информация о мероприятии обновлена!", ephemeral=True)


class EventMoveModal(discord.ui.Modal, title="Перенос в основной состав"):
    numbers = discord.ui.TextInput(
        label="Номера из запасного состава (через пробел)",
        placeholder="Например: 1 3 5",
        max_length=100,
    )

    def __init__(self, view: "EventRegistrationView"):
        super().__init__()
        self.view = view

    async def on_submit(self, interaction: discord.Interaction):
        raw = self.numbers.value.replace(",", " ").split()
        indices = sorted({int(x) for x in raw if x.isdigit()}, reverse=True)
        moved = []
        for idx in indices:
            if 1 <= idx <= len(self.view.reserve_list):
                if len(self.view.main_list) >= self.view.limit:
                    break
                uid = self.view.reserve_list.pop(idx - 1)
                self.view.main_list.append(uid)
                moved.append(f"<@{uid}>")

        if not moved:
            return await interaction.response.send_message(
                "❌ Не удалось перенести (проверьте номера или лимит основного состава).",
                ephemeral=True,
            )

        await self.view.update_message(interaction)
        await interaction.response.send_message(f"✅ Перенесены в основу: {', '.join(moved)}", ephemeral=True)


class EventRemoveUserModal(discord.ui.Modal, title="Убрать участника из списков"):
    target = discord.ui.TextInput(
        label="ID участника",
        placeholder="Например: 1328081148865155213",
        max_length=40,
    )

    def __init__(self, view: "EventRegistrationView"):
        super().__init__()
        self.view = view

    async def on_submit(self, interaction: discord.Interaction):
        val = self.target.value.strip().lstrip("<@!").rstrip(">")
        if not val.isdigit():
            return await interaction.response.send_message("❌ Укажите корректный Discord ID.", ephemeral=True)
        uid = int(val)
        removed = False
        if uid in self.view.main_list:
            self.view.main_list.remove(uid)
            removed = True
        if uid in self.view.reserve_list:
            self.view.reserve_list.remove(uid)
            removed = True

        if not removed:
            return await interaction.response.send_message("❌ Участник не найден в списках.", ephemeral=True)

        self.view.promote_from_reserve()
        await self.view.update_message(interaction)
        await self.view.refresh_missing_messages(interaction.guild)
        await interaction.response.send_message(f"✅ Участник <@{uid}> убран из списков.", ephemeral=True)


class EventListActionSelect(discord.ui.Select):
    def __init__(self, view: "EventRegistrationView"):
        self.ev_view = view
        options = [
            discord.SelectOption(label="Тегнуть не записавшихся", value="ping_missing", emoji="📢"),
            discord.SelectOption(label="Изменить информацию", value="edit_info", emoji="✏️"),
            discord.SelectOption(label="Перенести из запаса в основу", value="move_to_main", emoji="⬆️"),
            discord.SelectOption(label="Отправить напоминание в ЛС", value="remind_dm", emoji="⏰"),
            discord.SelectOption(label="Убрать игрока по ID", value="remove_by_id", emoji="🗑️"),
            discord.SelectOption(label="Очистить все списки", value="clear_all", emoji="🧹"),
        ]
        super().__init__(placeholder="Взаимодействие со списками", options=options)

    async def callback(self, interaction: discord.Interaction):
        if not has_coller_or_higher(interaction.user):
            return await interaction.response.send_message(
                f"❌ Это меню доступно только пользователям с ролью **{COLLER_ROLE_NAME}** и выше.",
                ephemeral=True,
            )

        choice = self.values[0]
        if choice == "ping_missing":
            guild = interaction.guild
            tracked = get_tracked_roles(guild)
            target_roles = [r for r in tracked.values() if r is not None]
            if not target_roles:
                return await interaction.response.send_message(
                    "❌ На сервере не найдены роли Tier 1, Tier 2, Tier 3 или Capt.",
                    ephemeral=True,
                )

            full_text, missing_count = self.ev_view.build_missing_ping_text(guild)
            if not missing_count or not full_text:
                return await interaction.response.send_message(
                    "✅ Все игроки с ролями Tier 1 / Tier 2 / Tier 3 / Capt уже записаны!",
                    ephemeral=True,
                )

            await interaction.response.defer(ephemeral=True)
            await self.ev_view.clear_missing_messages()

            chunks = split_text_chunks(full_text, limit=1900)
            sent_messages = []
            for chunk in chunks:
                msg = await interaction.channel.send(
                    chunk,
                    allowed_mentions=discord.AllowedMentions(users=True),
                )
                sent_messages.append(msg)

            self.ev_view.missing_messages = sent_messages
            await interaction.followup.send(
                f"✅ Отправлен тег **{missing_count}** не записавшихся участников (без повторов).",
                ephemeral=True,
            )

        elif choice == "edit_info":
            await interaction.response.send_modal(EventEditModal(self.ev_view))
        elif choice == "move_to_main":
            await interaction.response.send_modal(EventMoveModal(self.ev_view))
        elif choice == "remove_by_id":
            await interaction.response.send_modal(EventRemoveUserModal(self.ev_view))
        elif choice == "clear_all":
            self.ev_view.main_list.clear()
            self.ev_view.reserve_list.clear()
            await self.ev_view.update_message(interaction)
            await self.ev_view.refresh_missing_messages(interaction.guild)
            await interaction.response.send_message("✅ Списки очищены.", ephemeral=True)
        elif choice == "remind_dm":
            await interaction.response.defer(ephemeral=True)
            all_uids = list(dict.fromkeys(self.ev_view.main_list + self.ev_view.reserve_list))
            sent = 0
            for uid in all_uids:
                m = interaction.guild.get_member(uid)
                if m:
                    try:
                        await m.send(
                            f"⏰ Напоминание о мероприятии **{self.ev_view.title}**!\n"
                            f"🕒 Время проведения: `{self.ev_view.event_time}`\n"
                            f"👥 Группа: {self.ev_view.group}"
                        )
                        sent += 1
                    except discord.Forbidden:
                        pass
            await interaction.followup.send(f"✅ Напоминание отправлено в ЛС **{sent}** из **{len(all_uids)}** чел.", ephemeral=True)


class EventRegistrationView(discord.ui.LayoutView):
    def __init__(
        self,
        title: str,
        limit: int,
        event_time: str,
        group: str,
        creator_id: int,
        tag_text: str = "",
    ):
        super().__init__(timeout=None)
        self.title = title
        self.limit = limit
        self.event_time = event_time
        self.group = group or "—"
        self.creator_id = creator_id
        self.tag_text = tag_text
        self.event_id = 0
        self.guild_id = 0
        self.channel_id = 0
        self.is_closed = False
        self.thread: discord.Thread | None = None
        self.main_list: list[int] = []
        self.reserve_list: list[int] = []
        self.missing_messages: list[discord.Message] = []
        self.rebuild()

    def build_missing_ping_text(self, guild: discord.Guild) -> tuple[str | None, int]:
        tracked = get_tracked_roles(guild)
        signed_ids = set(self.main_list + self.reserve_list)
        role_labels = {
            "Tier 1": "Tier1",
            "Tier 2": "Tier 2",
            "Tier 3": "Tier3",
            "Capt": "Capt",
        }

        sections = []
        already_tagged_ids = set()

        for key in ("Tier 1", "Tier 2", "Tier 3", "Capt"):
            role = tracked.get(key)
            if not role:
                sections.append(f"Игроки с ролью {role_labels[key]}: Нет")
                continue
            missing_in_role = [
                m for m in guild.members
                if not m.bot
                and m.id not in signed_ids
                and m.id not in already_tagged_ids
                and role in m.roles
            ]
            if missing_in_role:
                already_tagged_ids.update(m.id for m in missing_in_role)
                mentions_str = " ".join(m.mention for m in missing_in_role)
                sections.append(f"Игроки с ролью {role_labels[key]}: {mentions_str}")
            else:
                sections.append(f"Игроки с ролью {role_labels[key]}: Нет")

        if not already_tagged_ids:
            return None, 0

        full_text = "Игроки которые не записались:\n\n" + "\n\n".join(sections)
        return full_text, len(already_tagged_ids)

    async def clear_missing_messages(self):
        for msg in self.missing_messages:
            try:
                await msg.delete()
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                pass
        self.missing_messages.clear()

    async def refresh_missing_messages(self, guild: discord.Guild):
        if not self.missing_messages:
            return

        full_text, missing_count = self.build_missing_ping_text(guild)
        if not missing_count or not full_text:
            await self.clear_missing_messages()
            return

        chunks = split_text_chunks(full_text, limit=1900)

        for i, chunk in enumerate(chunks):
            if i < len(self.missing_messages):
                try:
                    await self.missing_messages[i].edit(
                        content=chunk,
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    pass
            else:
                try:
                    channel = self.missing_messages[0].channel
                    new_msg = await channel.send(
                        chunk,
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                    self.missing_messages.append(new_msg)
                except (discord.Forbidden, discord.HTTPException):
                    pass

        if len(self.missing_messages) > len(chunks):
            for extra_msg in self.missing_messages[len(chunks):]:
                try:
                    await extra_msg.delete()
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    pass
            self.missing_messages = self.missing_messages[:len(chunks)]

    async def log(self, text: str):
        if self.thread:
            try:
                await self.thread.send(text)
            except discord.Forbidden:
                pass

    def promote_from_reserve(self):
        while len(self.main_list) < self.limit and self.reserve_list:
            next_uid = self.reserve_list.pop(0)
            self.main_list.append(next_uid)

    def rebuild(self):
        self.clear_items()
        accent = discord.Color.red() if self.is_closed else discord.Color.from_rgb(43, 45, 49)

        tag_line = f"{self.tag_text}\n\n" if self.tag_text else ""
        header_text = f"{tag_line}## {self.title}"

        reg_status = "закрыта 🔒" if self.is_closed else "доступна ✅"
        status_text = (
            f"**Регистрация:** {reg_status}\n"
            f"**Время проведения:** `{self.event_time}`\n"
            f"**Группа:** {self.group} • **Создатель:** <@{self.creator_id}>"
        )

        hint_text = (
            "*Нажмите кнопку **«Записаться»** ниже, чтобы попасть в основной состав (до заполнения лимита).*\n"
            "*Кнопка **«Выписаться»** — исключает из списка.*"
        )

        if self.main_list:
            main_body = "\n".join(f"`{i}.` <@{uid}>" for i, uid in enumerate(self.main_list, 1))
        else:
            main_body = "*<Список пуст>*"
        main_section = f"### Основной состав ({len(self.main_list)}/{self.limit})\n{main_body}"

        if self.reserve_list:
            res_body = "\n".join(f"`{i}.` <@{uid}>" for i, uid in enumerate(self.reserve_list, 1))
            reserve_section = f"### Запасной состав ({len(self.reserve_list)})\n{res_body}"
        else:
            reserve_section = "### Запасной состав (0)\n*<Список пуст>*"

        btn_join = discord.ui.Button(
            label="Записаться",
            style=discord.ButtonStyle.success,
            emoji="✅",
            disabled=self.is_closed,
        )
        btn_join.callback = self.on_join

        btn_leave = discord.ui.Button(
            label="Выписаться",
            style=discord.ButtonStyle.danger,
            emoji="✖️",
            disabled=self.is_closed,
        )
        btn_leave.callback = self.on_leave

        btn_toggle_close = discord.ui.Button(
            label="Открыть список" if self.is_closed else "Закрыть список",
            style=discord.ButtonStyle.secondary,
            emoji="🔓" if self.is_closed else "🔒",
        )
        btn_toggle_close.callback = self.on_toggle_close

        container = discord.ui.Container(
            discord.ui.TextDisplay(header_text),
            discord.ui.Separator(spacing=discord.SeparatorSpacing.small),
            discord.ui.TextDisplay(status_text),
            discord.ui.Separator(spacing=discord.SeparatorSpacing.small),
            discord.ui.TextDisplay(hint_text),
            discord.ui.Separator(spacing=discord.SeparatorSpacing.small),
            discord.ui.TextDisplay(main_section),
            discord.ui.Separator(spacing=discord.SeparatorSpacing.small),
            discord.ui.TextDisplay(reserve_section),
            discord.ui.Separator(spacing=discord.SeparatorSpacing.small),
            discord.ui.ActionRow(btn_join, btn_leave, btn_toggle_close),
            discord.ui.ActionRow(EventListActionSelect(self)),
            accent_color=accent,
        )
        self.add_item(container)

    async def update_message(self, interaction: discord.Interaction):
        self.rebuild()
        await interaction.message.edit(view=self)

    async def on_toggle_close(self, interaction: discord.Interaction):
        if not has_coller_or_higher(interaction.user):
            return await interaction.response.send_message(
                f"❌ Закрывать и открывать список могут только пользователи с ролью **{COLLER_ROLE_NAME}** и выше.",
                ephemeral=True,
            )

        self.is_closed = not self.is_closed
        state_word = "закрыл(а)" if self.is_closed else "открыл(а)"
        await self.log(f"{'🔒' if self.is_closed else '🔓'} {interaction.user.mention} {state_word} запись на мероприятие")
        if self.is_closed:
            await self.clear_missing_messages()
        await self.update_message(interaction)
        await interaction.response.send_message(
            f"{'🔒 Список закрыт.' if self.is_closed else '🔓 Список снова открыт.'}",
            ephemeral=True,
        )

    async def on_join(self, interaction: discord.Interaction):
        if self.is_closed:
            return await interaction.response.send_message("🔒 Регистрация на это мероприятие закрыта.", ephemeral=True)

        uid = interaction.user.id
        if uid in self.main_list or uid in self.reserve_list:
            return await interaction.response.send_message("Вы уже записаны на это мероприятие!", ephemeral=True)

        if len(self.main_list) < self.limit:
            self.main_list.append(uid)
            await self.log(f"✅ {interaction.user.mention} записался в основной состав ({len(self.main_list)}/{self.limit})")
            await self.update_message(interaction)
            await self.refresh_missing_messages(interaction.guild)
            await interaction.response.send_message(
                f"✅ Вы записаны в **Основной состав** (#{len(self.main_list)}/{self.limit})!",
                ephemeral=True,
            )
        else:
            self.reserve_list.append(uid)
            await self.log(f"⏳ {interaction.user.mention} записался в запасной состав (#{len(self.reserve_list)})")
            await self.update_message(interaction)
            await self.refresh_missing_messages(interaction.guild)
            await interaction.response.send_message(
                f"⏳ Основной состав заполнен ({self.limit}/{self.limit}). Вы добавлены в **Запасной состав** (#{len(self.reserve_list)})!",
                ephemeral=True,
            )

    async def on_leave(self, interaction: discord.Interaction):
        if self.is_closed:
            return await interaction.response.send_message("🔒 Регистрация на это мероприятие закрыта.", ephemeral=True)

        uid = interaction.user.id
        if uid in self.main_list:
            self.main_list.remove(uid)
            self.promote_from_reserve()
        elif uid in self.reserve_list:
            self.reserve_list.remove(uid)
        else:
            return await interaction.response.send_message("Вас нет в списках этого мероприятия.", ephemeral=True)

        await self.log(f"✖️ {interaction.user.mention} выписался")
        await self.update_message(interaction)
        await self.refresh_missing_messages(interaction.guild)
        await interaction.response.send_message("Вы выписались из мероприятия.", ephemeral=True)


class EventCreateModal(discord.ui.Modal, title="Создание плюсов"):
    ev_title = discord.ui.TextInput(
        label="Название",
        placeholder="Например: взм фрака / CAPT / MCL",
        max_length=60,
    )
    ev_limit = discord.ui.TextInput(
        label="Лимит участников",
        placeholder="Например: 20",
        max_length=3,
    )
    ev_time = discord.ui.TextInput(
        label="Дата и время",
        placeholder="Например: 18:00",
        max_length=60,
    )
    ev_group = discord.ui.TextInput(
        label="Группа",
        placeholder="Например: Основной состав / Все",
        required=False,
        max_length=60,
    )
    ev_tag = discord.ui.TextInput(
        label="Тег @everyone",
        default="@everyone",
        placeholder="Оставьте @everyone или сотрите, если тег не нужен",
        required=False,
        max_length=50,
    )

    def __init__(self, target_channel: discord.TextChannel):
        super().__init__()
        self.target_channel = target_channel

    async def on_submit(self, interaction: discord.Interaction):
        try:
            limit = max(1, min(100, int(self.ev_limit.value.strip())))
        except ValueError:
            return await interaction.response.send_message(
                "❌ Лимит участников должен быть числом (например: 20).",
                ephemeral=True,
            )

        tag_text = (self.ev_tag.value or "").strip()

        view = EventRegistrationView(
            title=self.ev_title.value.strip(),
            limit=limit,
            event_time=self.ev_time.value.strip(),
            group=(self.ev_group.value or "").strip() or "—",
            creator_id=interaction.user.id,
            tag_text=tag_text,
        )

        msg = await self.target_channel.send(
            view=view,
            allowed_mentions=discord.AllowedMentions(everyone=True, roles=True, users=True),
        )
        view.event_id = msg.id
        view.guild_id = interaction.guild.id
        view.channel_id = self.target_channel.id
        ACTIVE_EVENTS[msg.id] = view
        view.rebuild()
        await msg.edit(view=view)

        try:
            th = await msg.create_thread(name=f"Сбор: {view.title[:45]}")
            view.thread = th
            await th.send(f"📋 Ветка сбора на **{view.title}** открыта организатором {interaction.user.mention}.")
        except discord.Forbidden:
            pass

        await interaction.response.send_message(
            f"✅ Плюсы созданы в канале {self.target_channel.mention}!",
            ephemeral=True,
        )


class PlusLauncherView(discord.ui.View):
    def __init__(self, author_id: int, target_channel: discord.TextChannel):
        super().__init__(timeout=180)
        self.author_id = author_id
        self.target_channel = target_channel

    @discord.ui.button(label="Создать плюсы", style=discord.ButtonStyle.primary, emoji="➕")
    async def launch_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.author_id:
            return await interaction.response.send_message("❌ Эту кнопку вызвал другой пользователь.", ephemeral=True)
        await interaction.response.send_modal(EventCreateModal(self.target_channel))


class NeutralBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        super().__init__(
            command_prefix="!",
            intents=intents,
            activity=discord.Activity(
                type=discord.ActivityType.watching, name=f"заявки в {BOT_NAME}"
            ),
        )

    async def setup_hook(self):
        self.add_view(ApplyLayoutView(with_banner=True))
        self.add_view(ReviewView())
        self.add_view(PortfolioCreateView())
        self.add_view(PortfolioControlView())

    async def on_ready(self):
        for g in self.guilds:
            self.tree.copy_global_to(guild=g)
            await self.tree.sync(guild=g)
        print(f"Бот {BOT_NAME} ({self.user}) успешно запущен!")


bot = NeutralBot()


def build_capt_stats_embed(guild: discord.Guild, event_id: str | None = None) -> discord.Embed | str:
    guild_events = [ev for ev in ACTIVE_EVENTS.values() if ev.guild_id == guild.id]
    if not guild_events:
        return "❌ На сервере сейчас нет активных мероприятий, созданных через `/plus`."

    if event_id:
        clean_id = event_id.strip()
        if not clean_id.isdigit() or int(clean_id) not in ACTIVE_EVENTS:
            return "❌ Мероприятие с таким ID сообщения не найдено."
        target_events = [ACTIVE_EVENTS[int(clean_id)]]
    else:
        target_events = guild_events

    tracked = get_tracked_roles(guild)
    emb = discord.Embed(
        title="📊 Статистика записи на капт / мероприятие",
        color=discord.Color.from_rgb(255, 255, 255),
        timestamp=discord.utils.utcnow(),
    )

    for ev in target_events:
        main_members = [guild.get_member(uid) for uid in ev.main_list if guild.get_member(uid)]
        res_members = [guild.get_member(uid) for uid in ev.reserve_list if guild.get_member(uid)]
        all_members = main_members + res_members

        lines = [
            f"**Всего записано:** {len(all_members)} чел. (Основа: `{len(ev.main_list)}/{ev.limit}` | Запас: `{len(ev.reserve_list)}`)",
            f"**Время:** `{ev.event_time}` • **Статус:** {'Закрыто 🔒' if ev.is_closed else 'Открыто ✅'}",
            "",
        ]

        for label, role in tracked.items():
            if role is None:
                lines.append(f"• **{label}:** роль не найдена")
                continue
            c_main = sum(1 for m in main_members if role in m.roles)
            c_res = sum(1 for m in res_members if role in m.roles)
            c_total = c_main + c_res
            lines.append(f"• **{label}:** **{c_total}** чел. (основа: `{c_main}`, запас: `{c_res}`)")

        lines.append(f"-# ID сообщения: `{ev.event_id}`")
        emb.add_field(name=f"📌 {ev.title}", value="\n".join(lines), inline=False)

    return emb


@bot.tree.command(name="capt_stats", description="Статистика записавшихся по ролям Tier1, Tier2, Tier3, Capt")
@app_commands.describe(message_id="Необязательно: ID сообщения конкретного мероприятия")
async def capt_stats_slash(interaction: discord.Interaction, message_id: str | None = None):
    if not has_coller_or_higher(interaction.user):
        return await interaction.response.send_message(
            f"❌ Команда доступна только с ролью **{COLLER_ROLE_NAME}** и выше.",
            ephemeral=True,
        )

    res = build_capt_stats_embed(interaction.guild, message_id)
    if isinstance(res, str):
        return await interaction.response.send_message(res, ephemeral=True)
    await interaction.response.send_message(embed=res, ephemeral=True)


@bot.command(name="capt_stats")
async def capt_stats_prefix(ctx: commands.Context, message_id: str | None = None):
    if not has_coller_or_higher(ctx.author):
        return
    res = build_capt_stats_embed(ctx.guild, message_id)
    if isinstance(res, str):
        return await ctx.send(res, delete_after=15)
    await ctx.send(embed=res)


@bot.tree.command(name="plus", description="Создать плюсы на мероприятие")
async def plus_slash(interaction: discord.Interaction):
    if interaction.channel_id != PLUS_CHANNEL_ID:
        return await interaction.response.send_message(
            f"❌ Эту команду можно использовать только в канале <#{PLUS_CHANNEL_ID}>.",
            ephemeral=True,
        )
    if not has_coller_or_higher(interaction.user):
        return await interaction.response.send_message(
            f"❌ Команда доступна только с ролью **{COLLER_ROLE_NAME}** и выше.",
            ephemeral=True,
        )

    await interaction.response.send_message(
        "Нажмите кнопку ниже, чтобы создать плюсы:",
        view=PlusLauncherView(interaction.user.id, interaction.channel),
        ephemeral=True,
    )


@bot.command(name="plus")
async def plus_prefix(ctx: commands.Context):
    if ctx.channel.id != PLUS_CHANNEL_ID:
        return
    try:
        await ctx.message.delete()
    except discord.Forbidden:
        pass

    if not has_coller_or_higher(ctx.author):
        return

    try:
        await ctx.author.send(
            f"Нажмите кнопку ниже, чтобы создать плюсы в канале {ctx.channel.mention}:",
            view=PlusLauncherView(ctx.author.id, ctx.channel),
        )
    except discord.Forbidden:
        await ctx.send(
            f"{ctx.author.mention}, нажмите кнопку ниже, чтобы создать плюсы (или используйте `/plus` для скрытого меню):",
            view=PlusLauncherView(ctx.author.id, ctx.channel),
            delete_after=15,
        )


def create_panel():
    path = os.path.join(BASE_DIR, BANNER_FILE)
    return (
        (ApplyLayoutView(True), discord.File(path, filename="banner.png"))
        if os.path.exists(path)
        else (ApplyLayoutView(False), None)
    )


@bot.tree.command(name="setup", description=f"Панель заявки в {BOT_NAME}")
@app_commands.checks.has_permissions(administrator=True)
async def setup_slash(interaction: discord.Interaction):
    v, f = create_panel()
    if f:
        await interaction.channel.send(view=v, file=f)
    else:
        await interaction.channel.send(view=v)
    await interaction.response.send_message("Панель создана!", ephemeral=True)


@bot.command(name="setup")
@commands.has_permissions(administrator=True)
async def setup_prefix(ctx: commands.Context):
    v, f = create_panel()
    if f:
        await ctx.send(view=v, file=f)
    else:
        await ctx.send(view=v)
    try:
        await ctx.message.delete()
    except discord.Forbidden:
        pass


@bot.command(name="setup_portfolio")
@commands.has_permissions(administrator=True)
async def setup_portfolio_cmd(ctx: commands.Context):
    emb = discord.Embed(
        title=f"📁 Личный портфель участника | {BOT_NAME}",
        description=(
            "Нажмите кнопку ниже, чтобы создать свой личный закрытый канал-портфель.\n\n"
            "• Внутри канала вы сможете загружать свои откаты с CAPT / MCL / Арены.\n"
            "• Доступ к вашему портфелю есть только у вас и у рекрутеров / хай-состава.\n"
            "• По вашим откатам рекрутеры будут выдавать и повышать ваш TIER."
        ),
        color=discord.Color.from_rgb(255, 255, 255),
    )
    emb.set_footer(text=f"{BOT_NAME} • Majestic RP")
    await ctx.send(embed=emb, view=PortfolioCreateView())
    try:
        await ctx.message.delete()
    except discord.Forbidden:
        pass


bot.run(TOKEN)
