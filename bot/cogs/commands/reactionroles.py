# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀▀▀░▀▀▀░▀▀░░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/nylia                      ║
# ║   youtube  ──  https://youtube.com/@NYLIADevs                   ║
# ║   github   ──  https://github.com/RayExo                        ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

import discord
from utils.emoji import CROSS, TICK
from discord.ext import commands
from discord.ext.commands import Context
from discord import app_commands
import sqlite3
from pathlib import Path
from typing import Optional
from utils.config import BRAND_NAME
from utils.cv2 import CV2

DB_PATH = str(Path(__file__).resolve().parents[2] / "db" / "rr.db")


class SelfRoleButton(discord.ui.Button):
    def __init__(self, role: discord.Role):
        super().__init__(
            label=role.name[:80],
            style=discord.ButtonStyle.secondary,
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
    def __init__(self, roles: list[discord.Role]):
        super().__init__(timeout=None)
        for role in roles[:25]:
            self.add_item(SelfRoleButton(role))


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

    def get_role_by_emoji(self, guild_id, message_id, emoji):
        with sqlite3.connect(self.db) as conn:
            cur = conn.execute(
                "SELECT role_id FROM reaction_roles WHERE guild_id = ? AND message_id = ? AND emoji = ?",
                (guild_id, message_id, emoji)
            )
            result = cur.fetchone()
            return result[0] if result else None

    def get_dm_setting(self, guild_id):
        with sqlite3.connect(self.db) as conn:
            cur = conn.execute("SELECT dm_enabled FROM rr_settings WHERE guild_id = ?", (guild_id,))
            row = cur.fetchone()
            return row[0] == 1 if row else True

    def set_dm_setting(self, guild_id, value):
        with sqlite3.connect(self.db) as conn:
            conn.execute("REPLACE INTO rr_settings (guild_id, dm_enabled) VALUES (?, ?)", (guild_id, value))

    @commands.hybrid_command(name="createrr", help="Create a reaction role.", usage="createrr <channel> <message_id> <emoji> <role>")
    @commands.has_permissions(manage_roles=True)
    async def createrr(self, ctx: Context, channel: discord.TextChannel, message_id: int, emoji: str, role: discord.Role):
        try:
            message = await channel.fetch_message(message_id)
            await message.add_reaction(emoji)
            self.add_reaction_role(ctx.guild.id, message.id, emoji, role.id)
            await ctx.send(f"{TICK} Reaction role added: React with {emoji} to get {role.name}", ephemeral=True if ctx.interaction else False)
        except discord.NotFound:
            await ctx.send(f"{CROSS} Message not found.", ephemeral=True if ctx.interaction else False)
        except discord.HTTPException as e:
            await ctx.send(f"{CROSS}  Error: {str(e)}", ephemeral=True if ctx.interaction else False)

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
        help="Remove a reaction role binding.",
        usage="removerr <message_id> <emoji>",
    )
    @commands.has_permissions(manage_roles=True)
    async def removerr(self, ctx: Context, message_id: int, emoji: str):
        with sqlite3.connect(self.db) as conn:
            cur = conn.execute(
                "DELETE FROM reaction_roles WHERE guild_id = ? AND message_id = ? AND emoji = ?",
                (ctx.guild.id, message_id, emoji),
            )
            deleted = cur.rowcount
        if deleted:
            await ctx.reply(view=CV2(f"{TICK} Reaction Role Removed", f"Removed {emoji} from message `{message_id}`."), mention_author=False)
        else:
            await ctx.reply(view=CV2(f"{CROSS} Not Found", f"No reaction role found for {emoji} on message `{message_id}`."), mention_author=False)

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
        lines = [f"• Msg `{mid}` — {em} → <@&{rid}>" for mid, em, rid in rows[:25]]
        await ctx.reply(view=CV2(f"Reaction Roles ({len(rows)})", "\n".join(lines)), mention_author=False)

    @commands.command(
        name="rrpanel",
        aliases=["whrr", "selfrolepanel"],
        help="Send a clean webhook-backed Reaction Role / Self-Role panel.",
        usage="rrpanel [#channel] <Title | Description>",
    )
    @commands.has_permissions(manage_roles=True)
    async def rrpanel(self, ctx: Context, channel: Optional[discord.TextChannel] = None, *, content: str):
        target_ch = channel or ctx.channel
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
        help="Send an interactive button self-role panel (members click buttons to toggle roles).",
        usage="selfrole [#channel] <@role1> [@role2 ...]",
    )
    @commands.has_permissions(manage_roles=True)
    async def selfrole(self, ctx: Context, channel: Optional[discord.TextChannel] = None, *roles: discord.Role):
        if not roles:
            return await ctx.reply(
                view=CV2(f"{CROSS} Missing Roles", f"Usage: `{ctx.clean_prefix}selfrole #channel @role1 @role2`"),
                mention_author=False,
            )
        target_ch = channel or ctx.channel
        role_list = list(roles)[:25]
        desc = "\n".join(f"• {r.mention}" for r in role_list)
        embed = discord.Embed(
            title="Self Roles",
            description=f"Click a button below to add or remove a role:\n\n{desc}",
            color=0x5865F2,
        )
        embed.set_footer(text=f"{BRAND_NAME} Self Roles")
        await target_ch.send(embed=embed, view=SelfRolePanelView(role_list))
        await ctx.reply(
            view=CV2(f"{TICK} Button Self-Role Panel Sent", f"Posted in {target_ch.mention} with **{len(role_list)}** role(s)."),
            mention_author=False,
        )

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload):
        if payload.guild_id is None or not payload.member or payload.member.bot:
            return

        role_id = self.get_role_by_emoji(payload.guild_id, payload.message_id, str(payload.emoji))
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

        role_id = self.get_role_by_emoji(payload.guild_id, payload.message_id, str(payload.emoji))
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
