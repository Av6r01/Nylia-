# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀▀▀░▀▀▀░▀▀░░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/TWtY6JDnVr                      ║
# ║   youtube  ──  https://youtube.com/@NYLIADevs                   ║
# ║   github   ──  https://github.com/RayExo                        ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

import discord
from utils.emoji import CROSS, TICK
from discord.ext import commands
from discord.ext.commands import Context
from discord import app_commands
import re
import sqlite3
from pathlib import Path
from typing import Optional
from utils.config import BRAND_NAME
from utils.cv2 import CV2
from utils import rr_panels as rrstore

DB_PATH = str(Path(__file__).resolve().parents[2] / "db" / "rr.db")


def _open_conn(db_path: str = DB_PATH):
    return sqlite3.connect(db_path)


def _perm_value(role) -> int:
    perms = getattr(role, "permissions", 0)
    return int(getattr(perms, "value", perms) or 0)
_CUSTOM_EMOJI_RE = re.compile(r"^<(a?):([a-zA-Z0-9_]+):(\d+)>$")


def _resolve_emoji(bot, guild: Optional[discord.Guild], raw: str):
    """
    Resolve a unicode emoji, custom tag (<:name:id> / <a:name:id>), :name:, or emoji ID
    into (reaction_obj, storage_key, display_str).
    - For custom emojis, storage_key is the numeric emoji ID string for rock-solid matching.
    - For unicode emojis, storage_key is the stripped unicode string.
    """
    s = raw.strip()
    m = _CUSTOM_EMOJI_RE.match(s)
    if m:
        animated = m.group(1) == "a"
        name, eid = m.group(2), int(m.group(3))
        pe = discord.PartialEmoji(name=name, id=eid, animated=animated)
        return pe, str(eid), str(pe)

    if s.isdigit() and len(s) >= 15:
        eid = int(s)
        found = bot.get_emoji(eid)
        if found:
            return found, str(found.id), str(found)

    clean_name = s.strip(":")
    if clean_name and guild is not None:
        found = discord.utils.find(lambda e: e.name.lower() == clean_name.lower(), guild.emojis)
        if found:
            return found, str(found.id), str(found)
    if clean_name and bot is not None:
        found = discord.utils.find(lambda e: e.name.lower() == clean_name.lower(), bot.emojis)
        if found:
            return found, str(found.id), str(found)

    return s, s, s


class SelfRoleButton(discord.ui.Button):
    def __init__(self, role: discord.Role, emoji=None):
        super().__init__(
            label=role.name[:80],
            style=discord.ButtonStyle.secondary,
            emoji=emoji,
            custom_id=f"selfrole:{role.id}",
        )
        self.role_id = role.id

    async def callback(self, interaction: discord.Interaction):
        if not interaction.guild or not isinstance(interaction.user, discord.Member):
            return await interaction.response.send_message("This only works inside a server.", ephemeral=True)
        role = interaction.guild.get_role(self.role_id)
        if not role:
            return await interaction.response.send_message("This role no longer exists.", ephemeral=True)
        if role.id == interaction.guild.id or getattr(role, "managed", False):
            return await interaction.response.send_message("This role can't be self-assigned.", ephemeral=True)
        if rrstore.is_privileged_permissions(_perm_value(role)):
            return await interaction.response.send_message("This role has privileged permissions and can't be self-assigned.", ephemeral=True)
        if role >= interaction.guild.me.top_role:
            return await interaction.response.send_message("My highest role must be above this role.", ephemeral=True)
        try:
            if role in interaction.user.roles:
                await interaction.user.remove_roles(role, reason="Self-role toggled off")
                await interaction.response.send_message(f"{CROSS} Removed {role.mention} from you.", ephemeral=True)
            else:
                await interaction.user.add_roles(role, reason="Self-role toggled on")
                await interaction.response.send_message(f"{TICK} Added {role.mention} to you.", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message(f"{CROSS} I lack permission to manage {role.mention}.", ephemeral=True)


class SelfRolePanelView(discord.ui.View):
    def __init__(self, entries: list[tuple[discord.Role, Optional[object]]]):
        super().__init__(timeout=None)
        for role, emoji in entries[:25]:
            self.add_item(SelfRoleButton(role, emoji=emoji))


def _panel_emoji(raw):
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    try:
        pe = discord.PartialEmoji.from_str(text)
        return pe if (pe.name or pe.id) else None
    except Exception:
        return text if len(text) <= 8 else None


class PanelButton(discord.ui.Button):
    """Persistent button for a stored RR panel (custom_id rrb:<panel>:<role>)."""

    def __init__(self, panel_id: int, option: dict):
        super().__init__(
            label=(option.get("label") or "Role")[:80],
            style=discord.ButtonStyle.secondary,
            emoji=_panel_emoji(option.get("emoji")),
            custom_id=f"rrb:{panel_id}:{option['role_id']}",
        )
        self.panel_id = panel_id
        self.role_id = str(option["role_id"])

    async def callback(self, interaction: discord.Interaction):
        cog = interaction.client.get_cog("ReactionRoles")
        if cog is None:
            return await interaction.response.send_message("Reaction roles are unavailable right now.", ephemeral=True)
        await cog.handle_panel_button(interaction, self.panel_id, self.role_id)


class PanelSelect(discord.ui.Select):
    """Persistent select menu for a stored RR panel (custom_id rrs:<panel>)."""

    def __init__(self, panel: dict, guild: Optional[discord.Guild]):
        settings = panel.get("settings") or {}
        options = []
        for opt in (panel.get("options") or [])[:25]:
            role = guild.get_role(int(opt["role_id"])) if guild is not None else None
            label = (opt.get("label") or (role.name if role else "Role"))[:100]
            options.append(
                discord.SelectOption(
                    label=label,
                    value=str(opt["role_id"]),
                    description=(opt.get("description") or None),
                    emoji=_panel_emoji(opt.get("emoji")),
                )
            )
        max_sel = settings.get("max_select")
        super().__init__(
            placeholder=(settings.get("placeholder") or "Choose your roles")[:150] or "Choose your roles",
            min_values=int(settings.get("min_select") or 0),
            max_values=int(max_sel) if max_sel is not None else len(options) or 1,
            options=options or [discord.SelectOption(label="No roles configured", value="none")],
            custom_id=f"rrs:{panel['id']}",
        )
        self.panel_id = panel["id"]

    async def callback(self, interaction: discord.Interaction):
        cog = interaction.client.get_cog("ReactionRoles")
        if cog is None:
            return await interaction.response.send_message("Reaction roles are unavailable right now.", ephemeral=True)
        await cog.handle_panel_select(interaction, self.panel_id, list(self.values))


def build_panel_view(panel: dict, guild: Optional[discord.Guild]) -> discord.ui.View:
    """Build the persistent view for a stored panel (empty for reaction mode)."""
    view = discord.ui.View(timeout=None)
    if panel.get("mode") == "button":
        for opt in (panel.get("options") or [])[:25]:
            view.add_item(PanelButton(int(panel["id"]), opt))
    elif panel.get("mode") == "select":
        view.add_item(PanelSelect(panel, guild))
    return view


def build_panel_embed(panel: dict) -> discord.Embed:
    embed = discord.Embed(
        title=(panel.get("title") or "Self Roles")[:256],
        description=(panel.get("description") or "")[:4000] or None,
        color=int(panel.get("color") or 0x5865F2),
    )
    if panel.get("image_url"):
        embed.set_image(url=str(panel["image_url"]))
    if panel.get("thumbnail_url"):
        embed.set_thumbnail(url=str(panel["thumbnail_url"]))
    footer = panel.get("footer_text") or f"{BRAND_NAME} Self Roles"
    embed.set_footer(text=str(footer)[:2048])
    options = panel.get("options") or []
    if options and panel.get("mode") == "reaction":
        lines = []
        for opt in options:
            emoji = opt.get("emoji") or ""
            label = opt.get("label") or f"<@&{opt['role_id']}>"
            desc = f" — {opt['description']}" if opt.get("description") else ""
            lines.append(f"{emoji} {label}{desc}".strip())
        embed.add_field(name="Roles", value="\n".join(lines)[:1024], inline=False)
    elif options:
        lines = []
        for opt in options:
            emoji = opt.get("emoji") or ""
            label = opt.get("label") or f"<@&{opt['role_id']}>"
            lines.append(f"{emoji} {label}".strip())
        embed.add_field(name="Roles", value="\n".join(lines)[:1024], inline=False)
    return embed


class RRPanelModal(discord.ui.Modal, title="Create Self-Role Panel"):
    panel_title = discord.ui.TextInput(label="Panel Title", placeholder="Self Roles", max_length=100, required=True)
    panel_desc = discord.ui.TextInput(
        label="Description",
        style=discord.TextStyle.paragraph,
        placeholder="React below to pick your roles!",
        max_length=1500,
        required=True,
    )
    panel_color = discord.ui.TextInput(label="Hex Color (optional)", placeholder="#5865F2", max_length=7, required=False)
    panel_image = discord.ui.TextInput(label="Image / Banner URL (optional)", placeholder="https://...", max_length=300, required=False)

    def __init__(self, bot, target_channel: discord.TextChannel, prefix: str):
        super().__init__()
        self.bot = bot
        self.target_channel = target_channel
        self.prefix = prefix

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        color_val = 0x5865F2
        raw_c = self.panel_color.value.strip().lstrip("#")
        if raw_c:
            try:
                color_val = int(raw_c, 16)
            except ValueError:
                pass

        embed = discord.Embed(
            title=self.panel_title.value.strip(),
            description=self.panel_desc.value.strip(),
            color=color_val,
        )
        img_url = self.panel_image.value.strip()
        if img_url.startswith("http"):
            embed.set_image(url=img_url)
        embed.set_footer(text=f"{BRAND_NAME} Self Roles • React below to claim your role")

        msg = None
        ch = self.target_channel
        if ch.permissions_for(interaction.guild.me).manage_webhooks:
            try:
                hooks = await ch.webhooks()
                wh = next((h for h in hooks if h.name == BRAND_NAME and h.token), None)
                if not wh:
                    wh = await ch.create_webhook(name=BRAND_NAME, reason="Self-role webhook panel")
                avatar_url = self.bot.user.display_avatar.url if self.bot.user else None
                msg = await wh.send(embed=embed, username=BRAND_NAME, avatar_url=avatar_url, wait=True)
            except (discord.Forbidden, discord.HTTPException):
                msg = None

        if msg is None:
            msg = await ch.send(embed=embed)

        await interaction.followup.send(
            f"{TICK} Self-role panel posted in {ch.mention}!\n"
            f"**Message ID:** `{msg.id}`\n"
            f"Add reaction roles:\n`{self.prefix}createrr {ch.mention} {msg.id} <emoji> <@role>`",
            ephemeral=True,
        )


class RRPanelLauncherView(discord.ui.View):
    def __init__(self, bot, author_id: int, target_channel: discord.TextChannel, prefix: str):
        super().__init__(timeout=120)
        self.bot = bot
        self.author_id = author_id
        self.target_channel = target_channel
        self.prefix = prefix

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message("Only the command requester can use this builder.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Open Panel Builder", style=discord.ButtonStyle.primary, emoji="📝")
    async def open_modal(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(RRPanelModal(self.bot, self.target_channel, self.prefix))


class ReactionRoles(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
        self.db = DB_PATH
        self._create_table()

    async def cog_load(self):
        rrstore.ensure_schema(_open_conn(self.db))
        for panel in rrstore.list_published_panels(self.db):
            if panel.get("mode") in ("button", "select"):
                await self.register_panel_view(panel)

    @commands.Cog.listener()
    async def on_ready(self):
        # Re-register once guilds are cached so select option labels resolve
        # to real role names; add_view is keyed by custom_id/message_id.
        for panel in rrstore.list_published_panels(self.db):
            if panel.get("mode") in ("button", "select"):
                await self.register_panel_view(panel)

    @staticmethod
    def _role_assign_error(guild, role) -> Optional[str]:
        if role is None:
            return "That role no longer exists."
        if role.id == guild.id:
            return "The @everyone role can't be self-assigned."
        if getattr(role, "managed", False):
            return "Managed roles can't be self-assigned."
        if rrstore.is_privileged_permissions(_perm_value(role)):
            return "That role has privileged permissions and can't be self-assigned."
        me = guild.me
        if me is not None and role >= me.top_role:
            return "My highest role must be above that role."
        return None

    async def register_panel_view(self, panel: dict) -> bool:
        # Guild may not be cached yet during cog_load; button labels come from
        # stored options (select labels fall back to option labels), so the
        # persistent view can (and must) register before guilds are ready.
        if panel.get("mode") not in ("button", "select"):
            return False
        guild = self.bot.get_guild(int(panel["guild_id"]))
        view = build_panel_view(panel, guild)
        try:
            if panel.get("message_id"):
                self.bot.add_view(view, message_id=int(panel["message_id"]))
            else:
                self.bot.add_view(view)
            return True
        except Exception:
            return False

    async def _apply_plan(self, guild, member, plan: dict, panel: dict, source: str) -> Optional[str]:
        """Apply add/remove sets with live re-validation. Returns error text or None."""
        for rid in plan.get("add") or set():
            role = guild.get_role(int(rid))
            err = self._role_assign_error(guild, role)
            if err:
                return err
            try:
                await member.add_roles(role, reason=f"Reaction role panel ({source})")
                rrstore.log_assignment(guild.id, member.id, role.id, "add", panel.get("id"), panel.get("mode"), self.db)
            except discord.Forbidden:
                return f"I lack permission to manage {role.name}."
        for rid in plan.get("remove") or set():
            role = guild.get_role(int(rid))
            if role is None or role not in member.roles:
                continue
            try:
                await member.remove_roles(role, reason=f"Reaction role panel ({source})")
                rrstore.log_assignment(guild.id, member.id, role.id, "remove", panel.get("id"), panel.get("mode"), self.db)
            except discord.Forbidden:
                return f"I lack permission to manage {role.name}."
        await self._maybe_log_panel_event(guild, member, plan, panel, source)
        return None

    async def _maybe_log_panel_event(self, guild, member, plan, panel, source):
        settings = panel.get("settings") or {}
        log_channel_id = settings.get("log_channel_id")
        if not log_channel_id:
            return
        channel = guild.get_channel(int(log_channel_id))
        if not isinstance(channel, discord.TextChannel):
            return
        names = []
        for rid in (plan.get("add") or set()):
            r = guild.get_role(int(rid))
            names.append(f"+{r.name if r else rid}")
        for rid in (plan.get("remove") or set()):
            r = guild.get_role(int(rid))
            names.append(f"−{r.name if r else rid}")
        if not names:
            return
        try:
            await channel.send(
                embed=discord.Embed(
                    title="Reaction role update",
                    description=f"{member.mention} via {source} ({panel.get('mode')}): " + ", ".join(names),
                    color=0x5865F2,
                )
            )
        except discord.HTTPException:
            pass

    def _fresh_panel(self, interaction, panel_id: int) -> Optional[dict]:
        if not interaction.guild:
            return None
        return rrstore.get_panel(panel_id, interaction.guild.id, self.db)

    async def handle_panel_button(self, interaction: discord.Interaction, panel_id: int, role_id: str):
        if not interaction.guild or not isinstance(interaction.user, discord.Member):
            return await interaction.response.send_message("This only works inside a server.", ephemeral=True)
        panel = self._fresh_panel(interaction, panel_id)
        if panel is None or not panel.get("enabled") or panel.get("mode") != "button":
            return await interaction.response.send_message("This panel is no longer available.", ephemeral=True)
        option = next((o for o in panel["options"] if str(o["role_id"]) == str(role_id)), None)
        if option is None:
            return await interaction.response.send_message("That option is no longer available.", ephemeral=True)
        member_role_ids = {str(r.id) for r in interaction.user.roles}
        plan = rrstore.plan_button(member_role_ids, option, panel["options"], panel["settings"])
        if plan.get("error"):
            return await interaction.response.send_message(plan["error"], ephemeral=True)
        err = await self._apply_plan(interaction.guild, interaction.user, plan, panel, "button")
        if err:
            return await interaction.response.send_message(err, ephemeral=True)
        added = [interaction.guild.get_role(int(x)) for x in plan["add"]]
        removed = [interaction.guild.get_role(int(x)) for x in plan["remove"]]
        parts = []
        for r in added:
            if r:
                parts.append(f"{TICK} Added {r.mention}.")
        for r in removed:
            if r:
                parts.append(f"{CROSS} Removed {r.mention}.")
        await interaction.response.send_message(" ".join(parts) or "No changes.", ephemeral=True)

    async def handle_panel_select(self, interaction: discord.Interaction, panel_id: int, values: list):
        if not interaction.guild or not isinstance(interaction.user, discord.Member):
            return await interaction.response.send_message("This only works inside a server.", ephemeral=True)
        panel = self._fresh_panel(interaction, panel_id)
        if panel is None or not panel.get("enabled") or panel.get("mode") != "select":
            return await interaction.response.send_message("This panel is no longer available.", ephemeral=True)
        member_role_ids = {str(r.id) for r in interaction.user.roles}
        plan = rrstore.plan_select(member_role_ids, values, panel["options"], panel["settings"])
        if plan.get("error"):
            return await interaction.response.send_message(plan["error"], ephemeral=True)
        err = await self._apply_plan(interaction.guild, interaction.user, plan, panel, "select menu")
        if err:
            return await interaction.response.send_message(err, ephemeral=True)
        parts = []
        for rid in plan["add"]:
            r = interaction.guild.get_role(int(rid))
            if r:
                parts.append(f"{TICK} Added {r.mention}.")
        for rid in plan["remove"]:
            r = interaction.guild.get_role(int(rid))
            if r:
                parts.append(f"{CROSS} Removed {r.mention}.")
        await interaction.response.send_message(" ".join(parts) or "No changes.", ephemeral=True)

    def _create_table(self):
        with sqlite3.connect(self.db) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS reaction_roles (
                    guild_id INTEGER,
                    message_id INTEGER,
                    emoji TEXT,
                    role_id INTEGER
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS rr_settings (
                    guild_id INTEGER PRIMARY KEY,
                    dm_enabled INTEGER DEFAULT 1
                )
            """)

    def add_reaction_role(self, guild_id, message_id, emoji, role_id):
        with sqlite3.connect(self.db) as conn:
            conn.execute(
                "INSERT INTO reaction_roles (guild_id, message_id, emoji, role_id) VALUES (?, ?, ?, ?)",
                (guild_id, message_id, emoji, role_id)
            )

    def get_role_by_emoji(self, guild_id, message_id, emoji_obj):
        keys = [str(emoji_obj)]
        if getattr(emoji_obj, "id", None):
            keys.insert(0, str(emoji_obj.id))
        with sqlite3.connect(self.db) as conn:
            for key in keys:
                cur = conn.execute(
                    "SELECT role_id FROM reaction_roles WHERE guild_id = ? AND message_id = ? AND emoji = ?",
                    (guild_id, message_id, key),
                )
                result = cur.fetchone()
                if result:
                    return result[0]
        return None

    def get_dm_setting(self, guild_id):
        with sqlite3.connect(self.db) as conn:
            cur = conn.execute("SELECT dm_enabled FROM rr_settings WHERE guild_id = ?", (guild_id,))
            row = cur.fetchone()
            return row[0] == 1 if row else True

    def set_dm_setting(self, guild_id, value):
        with sqlite3.connect(self.db) as conn:
            conn.execute("REPLACE INTO rr_settings (guild_id, dm_enabled) VALUES (?, ?)", (guild_id, value))

    @commands.hybrid_command(
        name="createrr",
        help="Create a reaction role (supports unicode, custom server <:emoji:id>, :name:, or emoji ID).",
        usage="createrr <channel> <message_id> <emoji> <role>",
    )
    @commands.has_permissions(manage_roles=True)
    async def createrr(self, ctx: Context, channel: discord.TextChannel, message_id: int, emoji: str, role: discord.Role):
        err = self._role_assign_error(ctx.guild, role)
        if err:
            return await ctx.send(f"{CROSS} {err}", ephemeral=True if ctx.interaction else False)
        react_obj, storage_key, display_str = _resolve_emoji(self.bot, ctx.guild, emoji)
        try:
            message = await channel.fetch_message(message_id)
            await message.add_reaction(react_obj)
            self.add_reaction_role(ctx.guild.id, message.id, storage_key, role.id)
            await ctx.send(
                f"{TICK} Reaction role added: React with {display_str} to get {role.mention}",
                ephemeral=True if ctx.interaction else False,
            )
        except discord.NotFound:
            await ctx.send(f"{CROSS} Message not found.", ephemeral=True if ctx.interaction else False)
        except discord.HTTPException as e:
            await ctx.send(f"{CROSS} Error adding emoji/reaction: {str(e)}", ephemeral=True if ctx.interaction else False)

    @commands.hybrid_command(name="dmrr", help="Enable or disable DM messages for reaction roles.", usage="dmrr <enable|disable>")
    @commands.has_permissions(manage_guild=True)
    async def dmrr(self, ctx: Context, mode: str):
        if mode.lower() not in ["enable", "disable"]:
            await ctx.send(f"{CROSS} Use `enable` or `disable`.", ephemeral=True if ctx.interaction else False)
            return

        value = 1 if mode.lower() == "enable" else 0
        self.set_dm_setting(ctx.guild.id, value)
        await ctx.send(f"{TICK} DM messages for reaction roles {'enabled' if value else 'disabled'}.", ephemeral=True if ctx.interaction else False)

    @commands.command(
        name="removerr",
        aliases=["delrr"],
        help="Remove a reaction role binding (supports unicode or custom server emojis).",
        usage="removerr <message_id> <emoji>",
    )
    @commands.has_permissions(manage_roles=True)
    async def removerr(self, ctx: Context, message_id: int, emoji: str):
        _, storage_key, display_str = _resolve_emoji(self.bot, ctx.guild, emoji)
        with sqlite3.connect(self.db) as conn:
            cur = conn.execute(
                "DELETE FROM reaction_roles WHERE guild_id = ? AND message_id = ? AND (emoji = ? OR emoji = ?)",
                (ctx.guild.id, message_id, storage_key, display_str),
            )
            deleted = cur.rowcount
        if deleted:
            await ctx.reply(view=CV2(f"{TICK} Reaction Role Removed", f"Removed {display_str} from message `{message_id}`."), mention_author=False)
        else:
            await ctx.reply(view=CV2(f"{CROSS} Not Found", f"No reaction role found for {display_str} on message `{message_id}`."), mention_author=False)

    @commands.command(
        name="listrr",
        aliases=["rrlist"],
        help="List all configured reaction roles in this server.",
    )
    @commands.has_permissions(manage_roles=True)
    async def listrr(self, ctx: Context):
        with sqlite3.connect(self.db) as conn:
            rows = conn.execute(
                "SELECT message_id, emoji, role_id FROM reaction_roles WHERE guild_id = ?",
                (ctx.guild.id,),
            ).fetchall()
        if not rows:
            return await ctx.reply(view=CV2("Reaction Roles", "*No reaction roles configured in this server.*"), mention_author=False)
        lines = []
        for mid, em, rid in rows[:25]:
            disp = str(em)
            if disp.isdigit() and len(disp) >= 15:
                found = self.bot.get_emoji(int(disp))
                disp = str(found) if found else f"Emoji `{disp}`"
            lines.append(f"• Msg `{mid}` — {disp} → <@&{rid}>")
        await ctx.reply(view=CV2(f"Reaction Roles ({len(rows)})", "\n".join(lines)), mention_author=False)

    @commands.command(
        name="rrpanel",
        aliases=["whrr", "selfrolepanel"],
        help="Open an interactive modal box to create a webhook-backed Self-Role panel (or pass Title | Description).",
        usage="rrpanel [#channel] [Title | Description]",
    )
    @commands.has_permissions(manage_roles=True)
    async def rrpanel(self, ctx: Context, channel: Optional[discord.TextChannel] = None, *, content: Optional[str] = None):
        target_ch = channel or ctx.channel
        if not content:
            return await ctx.reply(
                embed=discord.Embed(
                    title="📝 Self-Role Panel Builder",
                    description=f"Click **Open Panel Builder** below to customize **Title**, **Description**, **Color**, and **Image URL** for {target_ch.mention}.",
                    color=0x5865F2,
                ),
                view=RRPanelLauncherView(self.bot, ctx.author.id, target_ch, ctx.clean_prefix),
                mention_author=False,
            )
        if "|" in content:
            title, desc = [part.strip() for part in content.split("|", 1)]
        else:
            title, desc = "Self Roles", content.strip()

        embed = discord.Embed(
            title=title or "Self Roles",
            description=desc,
            color=0x5865F2,
        )
        embed.set_footer(text=f"{BRAND_NAME} Self Roles • React below to claim your role")

        msg = None
        if target_ch.permissions_for(ctx.guild.me).manage_webhooks:
            try:
                hooks = await target_ch.webhooks()
                wh = next((h for h in hooks if h.name == BRAND_NAME and h.token), None)
                if not wh:
                    wh = await target_ch.create_webhook(name=BRAND_NAME, reason="Self-role webhook panel")
                avatar_url = self.bot.user.display_avatar.url if self.bot.user else None
                msg = await wh.send(embed=embed, username=BRAND_NAME, avatar_url=avatar_url, wait=True)
            except (discord.Forbidden, discord.HTTPException):
                msg = None

        if msg is None:
            msg = await target_ch.send(embed=embed)

        await ctx.reply(
            view=CV2(
                f"{TICK} Self-Role Panel Created",
                f"**Channel:** {target_ch.mention}\n**Message ID:** `{msg.id}`\n\n"
                f"Add reaction roles with:\n`{ctx.clean_prefix}createrr {target_ch.mention} {msg.id} <emoji> <@role>`",
            ),
            mention_author=False,
        )

    @commands.command(
        name="selfrole",
        aliases=["buttonroles", "srpanel"],
        help="Send an interactive button self-role panel with optional custom server emojis.",
        usage="selfrole [#channel] [<emoji> @role] [@role2 ...]",
    )
    @commands.has_permissions(manage_roles=True)
    async def selfrole(self, ctx: Context, channel: Optional[discord.TextChannel] = None, *, args: str = ""):
        if not args.strip():
            return await ctx.reply(
                view=CV2(
                    f"{CROSS} Missing Roles",
                    f"Usage:\n`{ctx.clean_prefix}selfrole #channel @role1 @role2`\n"
                    f"With custom emojis:\n`{ctx.clean_prefix}selfrole #channel <:emoji:id> @role1 :name: @role2`",
                ),
                mention_author=False,
            )
        target_ch = channel or ctx.channel
        tokens = args.split()
        entries: list[tuple[discord.Role, Optional[object]]] = []
        pending_emoji = None
        for tok in tokens:
            m = re.match(r"^<@&(\d+)>$", tok)
            role = ctx.guild.get_role(int(m.group(1))) if m else None
            if role is not None:
                if self._role_assign_error(ctx.guild, role):
                    pending_emoji = None
                    continue
                entries.append((role, pending_emoji))
                pending_emoji = None
            else:
                e_obj, _, _ = _resolve_emoji(self.bot, ctx.guild, tok)
                pending_emoji = e_obj

        if not entries:
            return await ctx.reply(
                view=CV2(f"{CROSS} No Valid Roles Found", "Please mention at least one valid `@role`."),
                mention_author=False,
            )

        entries = entries[:25]
        desc = "\n".join(
            f"• {f'{em} ' if em else ''}{r.mention}" for r, em in entries
        )
        embed = discord.Embed(
            title="Self Roles",
            description=f"Click a button below to add or remove a role:\n\n{desc}",
            color=0x5865F2,
        )
        embed.set_footer(text=f"{BRAND_NAME} Self Roles")
        await target_ch.send(embed=embed, view=SelfRolePanelView(entries))
        await ctx.reply(
            view=CV2(f"{TICK} Button Self-Role Panel Sent", f"Posted in {target_ch.mention} with **{len(entries)}** role(s)."),
            mention_author=False,
        )

    async def _panel_reaction_option(self, guild_id, message_id, emoji_obj):
        panel = rrstore.get_panel_by_message(guild_id, message_id, self.db)
        if panel is None or panel.get("mode") != "reaction":
            return None, None
        keys = {str(emoji_obj)}
        if getattr(emoji_obj, "id", None):
            keys.add(str(emoji_obj.id))
        for opt in panel.get("options") or []:
            raw = str(opt.get("emoji") or "")
            if raw in keys or (raw.isdigit() and raw in keys):
                return panel, opt
            # :name: / unicode stored forms: compare resolved storage keys.
            _, storage_key, display = _resolve_emoji(self.bot, self.bot.get_guild(guild_id) if self.bot else None, raw)
            if storage_key in keys or display in keys:
                return panel, opt
        return panel, None

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload):
        if payload.guild_id is None or not payload.member or payload.member.bot:
            return

        panel, option = await self._panel_reaction_option(payload.guild_id, payload.message_id, payload.emoji)
        if panel is not None:
            if option is None:
                return
            guild = self.bot.get_guild(payload.guild_id)
            if guild is None:
                return
            member = payload.member
            member_role_ids = {str(r.id) for r in member.roles}
            plan = rrstore.plan_reaction_add(member_role_ids, option, panel["options"], panel["settings"])
            if plan.get("error"):
                return
            await self._apply_plan(guild, member, plan, panel, "reaction")
            if (panel.get("settings") or {}).get("remove_reaction_on_claim"):
                try:
                    channel = guild.get_channel(payload.channel_id)
                    if channel is not None:
                        message = await channel.fetch_message(payload.message_id)
                        await message.remove_reaction(payload.emoji, member)
                except discord.HTTPException:
                    pass
            if plan.get("add") and self.get_dm_setting(payload.guild_id):
                for rid in plan["add"]:
                    role = guild.get_role(int(rid))
                    if role:
                        try:
                            await member.send(f"{TICK} You received the **{role.name}** role from {guild.name}.")
                        except discord.Forbidden:
                            pass
            return

        role_id = self.get_role_by_emoji(payload.guild_id, payload.message_id, payload.emoji)
        if role_id:
            guild = self.bot.get_guild(payload.guild_id)
            if not guild:
                return
            role = guild.get_role(role_id)
            member = payload.member

            if role and member and not self._role_assign_error(guild, role):
                try:
                    await member.add_roles(role, reason="Reaction role added")
                except (discord.Forbidden, discord.HTTPException):
                    return

                # DM if enabled
                if self.get_dm_setting(payload.guild_id):
                    try:
                        await member.send(f"{TICK} You received the **{role.name}** role from {guild.name}.")
                    except discord.Forbidden:
                        pass

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload):
        if payload.guild_id is None:
            return

        panel, option = await self._panel_reaction_option(payload.guild_id, payload.message_id, payload.emoji)
        if panel is not None:
            if option is None:
                return
            guild = self.bot.get_guild(payload.guild_id)
            if guild is None:
                return
            member = guild.get_member(payload.user_id)
            if member is None:
                return
            member_role_ids = {str(r.id) for r in member.roles}
            plan = rrstore.plan_reaction_remove(member_role_ids, option, panel["settings"])
            if plan.get("remove"):
                await self._apply_plan(guild, member, plan, panel, "reaction removed")
            return

        role_id = self.get_role_by_emoji(payload.guild_id, payload.message_id, payload.emoji)
        if role_id:
            guild = self.bot.get_guild(payload.guild_id)
            if not guild:
                return
            member = guild.get_member(payload.user_id)
            role = guild.get_role(role_id)
            if role and member:
                try:
                    await member.remove_roles(role, reason="Reaction role removed")
                except (discord.Forbidden, discord.HTTPException):
                    pass

# Setup
async def setup(bot):
    await bot.add_cog(ReactionRoles(bot))
