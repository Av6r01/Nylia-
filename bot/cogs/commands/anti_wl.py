import asyncio
# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█░░░█░█░█░█░█░▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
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
from utils.emoji import ARROWRED, CROSS, DISABLE, ENABLE, MANAGER, TICK
from utils import antinuke_wl
from discord.ext import commands
import aiosqlite
from utils.Tools import *
from utils.cv2 import CV2, build_container


class Whitelist(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        asyncio.get_running_loop().create_task(self.initialize_db())

    async def initialize_db(self):
        """Create / upgrade both whitelist tables (25 permission columns)."""
        await antinuke_wl.ensure_whitelist_schema()
        self.db = await aiosqlite.connect('db/anti.db')

    # ─────────────────── shared helpers ───────────────────

    async def _author_only_check(self, ctx):
        """Returns None when ok, otherwise an error CV2 view."""
        async with self.db.execute(
            "SELECT owner_id FROM extraowners WHERE guild_id = ? AND owner_id = ?",
            (ctx.guild.id, ctx.author.id)
        ) as cursor:
            extra_owner = await cursor.fetchone()

        async with self.db.execute(
            "SELECT status FROM antinuke WHERE guild_id = ?", (ctx.guild.id,)
        ) as cursor:
            antinuke = await cursor.fetchone()

        if ctx.author.id != ctx.guild.owner_id and not extra_owner:
            return CV2(f"{CROSS} Access Denied", "Only Server Owner or Extra Owner can Run this Command!")
        if not antinuke or not antinuke[0]:
            prefix = ctx.prefix
            return CV2(
                f"{ctx.guild.name} Security Settings {MANAGER}",
                f"Your server's Antinuke isn't enabled.\n\nCurrent Status : {CROSS}\n\nTo enable, use `{prefix}antinuke enable`"
            )
        return None

    def _permission_prompt(self, ctx, target, title):
        """Select menu (all 25 categories) used for both user & role whitelisting."""
        options = [
            discord.SelectOption(label=name, description=desc, value=key)
            for key, (name, desc) in antinuke_wl.WHITELIST_PERMISSIONS.items()
        ]
        select = discord.ui.Select(
            placeholder="Choose Your Options",
            min_values=1, max_values=len(options),
            options=options, custom_id="wl"
        )
        button = discord.ui.Button(
            label="Add This To All Categories",
            style=discord.ButtonStyle.primary, custom_id="catWl"
        )

        action_view = discord.ui.View()
        action_view.add_item(select)
        action_view.add_item(button)

        disabled_list = "\n".join(f"{DISABLE} : **{name}**" for name, _ in antinuke_wl.WHITELIST_PERMISSIONS.values())
        prompt = CV2(
            title,
            disabled_list,
            f"**Executor:** <@!{ctx.author.id}> │ **Target:** <@!{getattr(target, 'id', target)}>"
        )
        return action_view, prompt

    async def _collect_permissions(self, ctx, msg):
        """
        Waits for the select / button interaction limited to *msg*.
        Returns the activated permission columns, or None on timeout.
        """
        def check(interaction):
            return interaction.user.id == ctx.author.id and interaction.message.id == msg.id

        try:
            interaction = await self.bot.wait_for("interaction", check=check, timeout=60.0)
        except TimeoutError:
            await msg.edit(view=None)
            return None

        if interaction.data["custom_id"] == "catWl":
            return list(antinuke_wl.WHITELIST_COLUMNS)

        selected = set(interaction.data["values"])
        # Ignore anything that is not a known permission (invalid select payload)
        return [c for c in antinuke_wl.WHITELIST_COLUMNS if c in selected]

    @staticmethod
    def _result_view(ctx, granted, target_ref):
        enabled = set(granted)
        lines = "\n".join(
            f"{ENABLE if key in enabled else DISABLE} : **{name}**"
            for key, (name, _) in antinuke_wl.WHITELIST_PERMISSIONS.items()
        )
        return CV2(
            f"{TICK} Whitelist Updated",
            lines,
            f"**Executor:** <@!{ctx.author.id}> │ **Target:** {target_ref}"
        )

    @staticmethod
    def _mark_columns(table, id_column, columns):
        """SQL fragments for enabling selected permissions."""
        marks = ", ".join(f"{c} = ?" for c in columns)
        return f"UPDATE {table} SET {marks} WHERE guild_id = ? AND {id_column} = ?", len(columns)

    # ─────────────────── user whitelist ───────────────────

    @commands.hybrid_command(name='whitelist', aliases=['wl'], help="Whitelists a user from antinuke for specific actions.")

    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 5, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    @commands.guild_only()
    @commands.has_permissions(administrator=True)

    async def whitelist(self, ctx, member: discord.Member = None):
        if ctx.guild.member_count < 2:
            view = CV2(f"{CROSS} Error", "Your Server Doesn't Meet My 30 Member Criteria")
            return await ctx.send(view=view)

        error = await self._author_only_check(ctx)
        if error:
            return await ctx.send(view=error)

        if not member:
            view = CV2(
                "__Whitelist Commands__",
                "**Adding a user to the whitelist means that no actions will be taken against them if they trigger the Anti-Nuke Module.**",
                f"**Usage**\n{ARROWRED} `{prefix}whitelist @user/id`\n{ARROWRED} `{prefix}wl @user`"
            )
            return await ctx.send(view=view)

        async with self.db.execute(
            "SELECT * FROM whitelisted_users WHERE guild_id = ? AND user_id = ?",
            (ctx.guild.id, member.id)
        ) as cursor:
            data = await cursor.fetchone()

        if data:
            view = CV2(f"{CROSS} Error", f"<@{member.id}> is already a whitelisted member, **Unwhitelist** the user and try again.")
            return await ctx.send(view=view)

        await self.db.execute(
            "INSERT INTO whitelisted_users (guild_id, user_id) VALUES (?, ?)",
            (ctx.guild.id, member.id)
        )
        await self.db.commit()

        action_view, prompt = self._permission_prompt(ctx, member, f"{ctx.guild.name} — Whitelist {member.display_name}")

        msg = await ctx.send(view=action_view)
        granted = await self._collect_permissions(ctx, msg)

        if not granted:
            return

        marks, _ = self._mark_columns("whitelisted_users", "user_id", granted)
        await self.db.execute(marks, (*[True] * len(granted), ctx.guild.id, member.id))
        await self.db.commit()

        await msg.edit(view=self._result_view(ctx, granted, f"<@!{member.id}>"))

    @commands.hybrid_command(name='whitelisted', aliases=['wlist'], help="Shows the list of whitelisted users.")
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 5, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def whitelisted(self, ctx):
        if ctx.guild.member_count < 2:
            view = CV2(f"{CROSS} Error", "Your Server Doesn't Meet My 30 Member Criteria")
            return await ctx.send(view=view)

        error = await self._author_only_check(ctx)
        if error:
            return await ctx.send(view=error)

        async with self.db.execute(
            "SELECT user_id FROM whitelisted_users WHERE guild_id = ?", (ctx.guild.id,)
        ) as cursor:
            data = await cursor.fetchall()

        async with self.db.execute(
            "SELECT role_id FROM whitelisted_roles WHERE guild_id = ?", (ctx.guild.id,)
        ) as cursor:
            roles = await cursor.fetchall()

        if not data and not roles:
            view = CV2(f"{CROSS} Error", "No whitelisted users or roles found.")
            return await ctx.send(view=view)

        whitelisted_users = [self.bot.get_user(user_id[0]) for user_id in data]
        users_str = ", ".join(f"<@!{user.id}>" for user in whitelisted_users if user) or "None"
        roles_str = " ".join(f"<@&{rid[0]}>" for rid in roles) or "None"

        view = CV2(
            f"__Whitelisted for {ctx.guild.name}__",
            f"**Users:** {users_str}\n**Roles:** {roles_str}"
        )
        await ctx.send(view=view)

    @commands.hybrid_command(name="whitelistreset", aliases=['wlreset'], help="Resets the whitelisted users.")
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def whitelistreset(self, ctx):
        if ctx.guild.member_count < 2:
            view = CV2(f"{CROSS} Error", "Your Server Doesn't Meet My 30 Member Criteria")
            return await ctx.send(view=view)

        error = await self._author_only_check(ctx)
        if error:
            return await ctx.send(view=error)

        async with self.db.execute(
            "SELECT user_id FROM whitelisted_users WHERE guild_id = ?", (ctx.guild.id,)
        ) as cursor:
            data = await cursor.fetchall()

        if not data:
            view = CV2(f"{CROSS} Error", "No whitelisted users found.")
            return await ctx.send(view=view)

        await self.db.execute("DELETE FROM whitelisted_users WHERE guild_id = ?", (ctx.guild.id,))
        await self.db.commit()
        view = CV2(f"{TICK} Success", f"Removed all whitelisted members from {ctx.guild.name}")
        await ctx.send(view=view)

    # ─────────────────── role whitelist ───────────────────

    @commands.group(name="wlrole", invoke_without_command=True, help="Manage whitelisted roles for antinuke.")
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 5, commands.BucketType.user)
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def wlrole(self, ctx):
        if ctx.subcommand_passed is None:
            await ctx.send_help(ctx.command)
            ctx.command.reset_cooldown(ctx)

    @wlrole.command(name="add", help="Whitelist a role so anyone wearing it can bypass antinuke for chosen actions.")
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 5, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def wlrole_add(self, ctx, role: discord.Role = None):
        if ctx.guild.member_count < 2:
            view = CV2(f"{CROSS} Error", "Your Server Doesn't Meet My 30 Member Criteria")
            return await ctx.send(view=view)

        error = await self._author_only_check(ctx)
        if error:
            return await ctx.send(view=error)

        if not role:
            view = CV2(
                "__Whitelist Role Commands__",
                f"**Usage**\n{ARROWRED} `{ctx.prefix}wlrole add @role`",
            )
            return await ctx.send(view=view)

        if role == ctx.guild.default_role:
            view = CV2(f"{CROSS} Error", "The @everyone role cannot be whitelisted.")
            return await ctx.send(view=view)

        if role >= ctx.guild.me.top_role:
            view = CV2(f"{CROSS} Error", "That role is above my highest role, I can't track it.")
            return await ctx.send(view=view)

        async with self.db.execute(
            "SELECT 1 FROM whitelisted_roles WHERE guild_id = ? AND role_id = ?",
            (ctx.guild.id, role.id)
        ) as cursor:
            if await cursor.fetchone():
                view = CV2(f"{CROSS} Error", f"<@&{role.id}> is already a whitelisted role.")
                return await ctx.send(view=view)

        await self.db.execute(
            "INSERT INTO whitelisted_roles (guild_id, role_id) VALUES (?, ?)",
            (ctx.guild.id, role.id)
        )
        await self.db.commit()

        action_view, prompt = self._permission_prompt(ctx, role, f"{ctx.guild.name} — Whitelist Role {role.name}")

        msg = await ctx.reply(view=action_view, mention_author=False)
        granted = await self._collect_permissions(ctx, msg)

        if not granted:
            return

        marks, _ = self._mark_columns("whitelisted_roles", "role_id", granted)
        await self.db.execute(marks, (*[True] * len(granted), ctx.guild.id, role.id))
        await self.db.commit()

        await msg.edit(view=self._result_view(ctx, granted, f"<@&{role.id}>"))

    @wlrole.command(name="remove", help="Remove a whitelisted role.")
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 5, commands.BucketType.user)
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def wlrole_remove(self, ctx, role: discord.Role = None):
        if ctx.guild.member_count < 2:
            view = CV2(f"{CROSS} Error", "Your Server Doesn't Meet My 30 Member Criteria")
            return await ctx.send(view=view)

        error = await self._author_only_check(ctx)
        if error:
            return await ctx.send(view=error)

        if not role:
            view = CV2("__Whitelist Role Commands__", f"**Usage**\n{ARROWRED} `{ctx.prefix}wlrole remove @role`")
            return await ctx.send(view=view)

        async with self.db.execute(
            "SELECT 1 FROM whitelisted_roles WHERE guild_id = ? AND role_id = ?",
            (ctx.guild.id, role.id)
        ) as cursor:
            exists = await cursor.fetchone()

        if not exists:
            view = CV2(f"{CROSS} Error", f"<@&{role.id}> is not a whitelisted role.")
            return await ctx.send(view=view)

        await self.db.execute("DELETE FROM whitelisted_roles WHERE guild_id = ? AND role_id = ?", (ctx.guild.id, role.id))
        await self.db.commit()
        view = CV2(f"{TICK} Success", f"Removed <@&{role.id}> from the whitelisted roles.")
        await ctx.reply(view=view, mention_author=False)

    @wlrole.command(name="list", help="Shows the list of whitelisted roles.")
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 5, commands.BucketType.user)
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def wlrole_list(self, ctx):
        if ctx.guild.member_count < 2:
            view = CV2(f"{CROSS} Error", "Your Server Doesn't Meet My 30 Member Criteria")
            return await ctx.send(view=view)

        error = await self._author_only_check(ctx)
        if error:
            return await ctx.send(view=error)

        async with self.db.execute(
            "SELECT role_id FROM whitelisted_roles WHERE guild_id = ?", (ctx.guild.id,)
        ) as cursor:
            data = await cursor.fetchall()

        if not data:
            view = CV2(f"{CROSS} Error", "No whitelisted roles found.")
            return await ctx.send(view=view)

        roles_str = " ".join(f"<@&{rid[0]}>" for rid in data)
        view = CV2(f"__Whitelisted Roles for {ctx.guild.name}__", roles_str)
        await ctx.send(view=view)

    @wlrole.command(name="reset", help="Removes all whitelisted roles.")
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def wlrole_reset(self, ctx):
        if ctx.guild.member_count < 2:
            view = CV2(f"{CROSS} Error", "Your Server Doesn't Meet My 30 Member Criteria")
            return await ctx.send(view=view)

        error = await self._author_only_check(ctx)
        if error:
            return await ctx.send(view=error)

        async with self.db.execute(
            "SELECT role_id FROM whitelisted_roles WHERE guild_id = ?", (ctx.guild.id,)
        ) as cursor:
            data = await cursor.fetchall()

        if not data:
            view = CV2(f"{CROSS} Error", "No whitelisted roles found.")
            return await ctx.send(view=view)

        await self.db.execute("DELETE FROM whitelisted_roles WHERE guild_id = ?", (ctx.guild.id,))
        await self.db.commit()
        view = CV2(f"{TICK} Success", f"Removed all whitelisted roles from {ctx.guild.name}")
        await ctx.send(view=view)


async def setup(bot):
    await bot.add_cog(Whitelist(bot))
