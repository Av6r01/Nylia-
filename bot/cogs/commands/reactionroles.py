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

DB_PATH = str(Path(__file__).resolve().parents[2] / "db" / "rr.db")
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

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload):
        if payload.guild_id is None or not payload.member or payload.member.bot:
            return

        role_id = self.get_role_by_emoji(payload.guild_id, payload.message_id, payload.emoji)
        if role_id:
            guild = self.bot.get_guild(payload.guild_id)
            if not guild:
                return
            role = guild.get_role(role_id)
            member = payload.member

            if role and member:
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
