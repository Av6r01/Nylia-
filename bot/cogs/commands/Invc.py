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

import asyncio
from pathlib import Path
from typing import Optional

import aiosqlite
import discord
from discord.ext import commands

from utils.Tools import blacklist_check, ignore_check
from utils.config import BRAND_NAME
from utils.cv2 import CV2
from utils.emoji import CROSS, TICK, WARNING

DB_PATH = Path(__file__).resolve().parents[2] / "db" / "invc.db"


class Invcrole(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db_path = str(DB_PATH)

    async def cog_load(self) -> None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS vcroles (
                    guild_id INTEGER PRIMARY KEY,
                    role_id INTEGER NOT NULL
                )
                """
            )
            await db.commit()

    @commands.group(
        name="vcrole",
        aliases=["invcrole", "invc"],
        help="Global In-VC Role setup commands (auto-adds role on VC join, removes on leave).",
        invoke_without_command=True,
    )
    @blacklist_check()
    @ignore_check()
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def vcrole(self, ctx: commands.Context):
        if ctx.subcommand_passed is None:
            await ctx.send_help(ctx.command)

    @vcrole.command(name="add", aliases=["set"], help="Set the global In-VC role for this server.")
    @blacklist_check()
    @ignore_check()
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def add(self, ctx: commands.Context, role: discord.Role):
        me = ctx.guild.me
        if not me.guild_permissions.manage_roles:
            return await ctx.reply(
                view=CV2(
                    f"{CROSS} Missing Permission",
                    "I need the **Manage Roles** permission to assign the In-VC role.",
                )
            )
        if role >= me.top_role:
            return await ctx.reply(
                view=CV2(
                    f"{WARNING} Role Hierarchy Error",
                    (
                        f"I cannot manage {role.mention} because my highest role ({me.top_role.mention}) "
                        f"is not above it.\n\n**Fix:** Move my role above {role.mention} in **Server Settings → Roles**."
                    ),
                )
            )

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT OR REPLACE INTO vcroles (guild_id, role_id) VALUES (?, ?)",
                (ctx.guild.id, role.id),
            )
            await db.commit()

        # Assign immediately to anyone already inside any voice channel
        assigned = 0
        for vc in ctx.guild.voice_channels:
            for member in vc.members:
                if role not in member.roles:
                    try:
                        await self.add_role_with_retry(
                            member, role, reason=f"Already in VC | {BRAND_NAME} Invcrole"
                        )
                        assigned += 1
                    except Exception:
                        pass

        await ctx.reply(
            view=CV2(
                f"{TICK} Server-Wide In-VC Role Configured",
                (
                    f"**Role:** {role.mention} (`{role.id}`)\n"
                    f"**Scope:** Every VC in **{ctx.guild.name}** *(per-server, independent per guild)*\n"
                    f"**Applies To:** All members & bots\n"
                    f"**Already Synced Now:** `{assigned}` member{'s' if assigned != 1 else ''}"
                ),
                (
                    "**How It Works:**\n"
                    f"• Anyone (members, bots, high-role users, or owner) joining **any** VC in this server automatically gets {role.mention}.\n"
                    f"• Leaving **all** VCs automatically removes {role.mention}.\n"
                    "• Each server keeps its own separate In-VC role."
                ),
            )
        )

    @vcrole.command(name="remove", aliases=["reset"], help="Remove the global In-VC role for this server.")
    @blacklist_check()
    @ignore_check()
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def remove(self, ctx: commands.Context, role: Optional[discord.Role] = None):
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT role_id FROM vcroles WHERE guild_id = ?", (ctx.guild.id,)
            ) as cursor:
                row = await cursor.fetchone()
            if not row:
                return await ctx.reply(
                    view=CV2(
                        f"{CROSS} Not Configured",
                        "No global In-VC role is set in this server.",
                    )
                )
            if role is not None and row[0] != role.id:
                return await ctx.reply(
                    view=CV2(
                        f"{CROSS} Role Mismatch",
                        f"{role.mention} is not the currently configured In-VC role.",
                    )
                )
            await db.execute("DELETE FROM vcroles WHERE guild_id = ?", (ctx.guild.id,))
            await db.commit()

        old_role = ctx.guild.get_role(row[0])
        role_label = old_role.mention if old_role else f"`{row[0]}`"
        await ctx.reply(
            view=CV2(
                f"{TICK} Global In-VC Role Removed",
                f"Removed {role_label} as this server's global In-VC role.",
            )
        )

    @vcrole.command(name="config", aliases=["view", "show"], help="Show the current global In-VC role.")
    @blacklist_check()
    @ignore_check()
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def config(self, ctx: commands.Context):
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT role_id FROM vcroles WHERE guild_id = ?", (ctx.guild.id,)
            ) as cursor:
                row = await cursor.fetchone()
        if not row:
            return await ctx.reply(
                view=CV2(
                    f"{CROSS} Not Configured",
                    f"No global In-VC role is set.\nUse `{ctx.clean_prefix}vcrole add @role` to set one.",
                )
            )
        role = ctx.guild.get_role(row[0])
        if not role:
            return await ctx.reply(
                view=CV2(
                    f"{WARNING} Deleted Role",
                    f"The saved role (`{row[0]}`) no longer exists.\nRun `{ctx.clean_prefix}vcrole remove` or `{ctx.clean_prefix}vcrole add @role`.",
                )
            )
        hierarchy_ok = role < ctx.guild.me.top_role
        status_line = (
            f"{TICK} Bot role hierarchy is valid."
            if hierarchy_ok
            else f"{WARNING} Move my role above {role.mention} so I can assign/remove it!"
        )
        await ctx.reply(
            view=CV2(
                "Global In-VC Role Configuration",
                (
                    f"**Role:** {role.mention} (`{role.id}`)\n"
                    f"**Scope:** Every VC in **{ctx.guild.name}** *(members & bots, separate per server)*\n"
                    f"**Status:** {status_line}"
                ),
            )
        )

    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState,
    ):
        if not member.guild or (before.channel == after.channel):
            return
        try:
            async with aiosqlite.connect(self.db_path) as db:
                async with db.execute(
                    "SELECT role_id FROM vcroles WHERE guild_id = ?", (member.guild.id,)
                ) as cursor:
                    row = await cursor.fetchone()
            if not row:
                return
            role = member.guild.get_role(row[0])
            if not role:
                return
            me = member.guild.me
            if not me.guild_permissions.manage_roles or role >= me.top_role:
                return

            if after.channel and role not in member.roles:
                await self.add_role_with_retry(
                    member, role, reason=f"Member Joined VC | {BRAND_NAME} Invcrole"
                )
            elif not after.channel and role in member.roles:
                await self.remove_role_with_retry(
                    member, role, reason=f"Member Left VC | {BRAND_NAME} Invcrole"
                )
        except discord.Forbidden:
            print(f"[Invcrole] Missing permission to manage role in {member.guild.id}.")
        except Exception as e:
            print(f"[Invcrole] Error in on_voice_state_update: {e}")

    async def add_role_with_retry(self, member: discord.Member, role: discord.Role, reason: str, retries: int = 5) -> None:
        for _ in range(retries):
            try:
                await member.add_roles(role, reason=reason)
                return
            except discord.errors.RateLimited as e:
                await asyncio.sleep(getattr(e, "retry_after", 1))
            except discord.HTTPException as e:
                print(f"[Invcrole] Error adding role: {e}")
                return

    async def remove_role_with_retry(self, member: discord.Member, role: discord.Role, reason: str, retries: int = 5) -> None:
        for _ in range(retries):
            try:
                await member.remove_roles(role, reason=reason)
                return
            except discord.errors.RateLimited as e:
                await asyncio.sleep(getattr(e, "retry_after", 1))
            except discord.HTTPException as e:
                print(f"[Invcrole] Error removing role: {e}")
                return


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Invcrole(bot))
