import asyncio
# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀▀▀░▀▀▀░▀▀░░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/TWtY6JDnVr                          ║
# ║   youtube  ──  https://youtube.com/@NYLIADevs                   ║
# ║   github   ──  https://github.com/RayExo                        ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

import discord
from discord.ext import commands
from discord import ui
import psutil
import sys
import os
import time
import platform
import datetime
import aiosqlite
import sqlite3
from typing import Optional
from utils.Tools import blacklist_check, ignore_check
from utils.config import BRAND_NAME, OWNER_IDS, BOT_OWNER_IDS

from pathlib import Path
TEAM_DB_PATH = str(Path(__file__).resolve().parents[2] / "db" / "team.db")

def analyze_codebase(path="."):
    py_files = 0
    total_lines = 0
    total_words = 0
    for root, _, files in os.walk(path):
        if any(ignored in root for ignored in ["node_modules", ".next", ".git", "__pycache__"]):
            continue
        for file in files:
            if file.endswith(".py"):
                py_files += 1
                try:
                    with open(os.path.join(root, file), "r", encoding="utf-8", errors="ignore") as f:
                        lines = f.readlines()
                        total_lines += len(lines)
                        total_words += sum(len(line.split()) for line in lines)
                except Exception:
                    continue
    return py_files, total_lines, total_words

def get_real_team_data():
    """Dynamically load team members from database (no demo placeholders)."""
    owners = list(dict.fromkeys(OWNER_IDS + BOT_OWNER_IDS))
    managers = []
    core_team = []
    bug_hunters = []

    if os.path.exists(TEAM_DB_PATH):
        try:
            with sqlite3.connect(TEAM_DB_PATH) as conn:
                cur = conn.cursor()
                cur.execute("CREATE TABLE IF NOT EXISTS team_members (user_id INTEGER PRIMARY KEY, role TEXT NOT NULL, added_by INTEGER, added_at TEXT)")
                rows = cur.execute("SELECT user_id, role FROM team_members").fetchall()
                for uid, role in rows:
                    r = role.lower().strip()
                    if r in ("owner", "bot_owner"):
                        if uid not in owners:
                            owners.append(uid)
                    elif r in ("manager", "mgr", "developer", "dev"):
                        managers.append((uid, role.replace("_", " ").title()))
                    elif r in ("core", "core_team", "coreteam"):
                        core_team.append((uid, role.replace("_", " ").title()))
                    elif r in ("bug_hunter", "bughunter", "hunter"):
                        bug_hunters.append((uid, role.replace("_", " ").title()))
        except Exception:
            pass

    return owners, managers, core_team, bug_hunters

class StatsView(ui.View):
    def __init__(self, bot, author: discord.Member, start_time: float, code_stats: tuple, songs_played: int, cmds_used: int):
        super().__init__(timeout=180)
        self.bot = bot
        self.author = author
        self.start_time = start_time
        self.code_stats = code_stats
        self.songs_played = songs_played
        self.cmds_used = cmds_used
        self.current_tab = "system"
        self.message: Optional[discord.Message] = None
        self._update_buttons()

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author.id:
            await interaction.response.send_message("Only the command requester can switch tabs.", ephemeral=True)
            return False
        return True

    async def on_timeout(self) -> None:
        for item in self.children:
            item.disabled = True
        if self.message is not None:
            try:
                await self.message.edit(view=self)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                pass

    def _update_buttons(self):
        self.clear_items()
        tabs = [
            ("system", "System"),
            ("general", "General"),
            ("team", "Team Info"),
            ("servers", "Partner Servers")
        ]
        for key, label in tabs:
            btn = ui.Button(
                label=label,
                style=discord.ButtonStyle.primary if self.current_tab == key else discord.ButtonStyle.secondary,
                custom_id=f"stats:{key}"
            )
            btn.callback = self._make_callback(key)
            self.add_item(btn)

    def _make_callback(self, tab_key: str):
        async def callback(interaction: discord.Interaction):
            if interaction.user.id != self.author.id:
                return await interaction.response.send_message("Only the command requester can switch tabs.", ephemeral=True)
            self.current_tab = tab_key
            self._update_buttons()
            embed = self.get_embed()
            await interaction.response.edit_message(embed=embed, view=self)
        return callback

    def get_embed(self) -> discord.Embed:
        bot_user = self.bot.user
        bot_avatar = bot_user.display_avatar.url if bot_user else None
        user_nick = getattr(self.author, 'nick', None) or self.author.display_name
        user_avatar = self.author.display_avatar.url
        now_time = datetime.datetime.now().strftime("%I:%M %p")
        color = 0x2B2D31

        if self.current_tab == "system":
            embed = discord.Embed(color=color)
            embed.set_author(name=f"{BRAND_NAME} Statistics", icon_url=bot_avatar)
            
            # Hardware (real live metrics — no fake fallbacks)
            phys_cores = psutil.cpu_count(logical=False) or psutil.cpu_count(logical=True) or 1
            log_cores = psutil.cpu_count(logical=True) or phys_cores
            cpu_pct = psutil.cpu_percent(interval=None)
            try:
                freq_info = psutil.cpu_freq()
                freq_str = f"{freq_info.current:.2f} MHz" if freq_info and freq_info.current else "N/A"
            except Exception:
                freq_str = "N/A"
            proc = platform.processor() or platform.machine() or "Unknown"
            if len(proc) > 16:
                proc = proc[:15] + "…"
            arch = platform.machine() or "Unknown"

            hw_val = (
                f"**CPU Cores** `{phys_cores}P / {log_cores}L`\n"
                f"**Frequency** `{freq_str}`\n"
                f"**CPU Usage** `{cpu_pct}%`\n"
                f"**Architecture** `{arch}`\n"
                f"**Processor** `{proc}`"
            )
            embed.add_field(name="Hardware", value=hw_val, inline=True)

            # Memory
            vm = psutil.virtual_memory()
            total_ram = vm.total / (1024 ** 3)
            avail_ram = vm.available / (1024 ** 3)
            ram_pct = vm.percent
            try:
                disk_pct = psutil.disk_usage("/").percent
            except Exception:
                disk_pct = psutil.disk_usage("C:\\").percent if os.name == "nt" else 15
            pid = os.getpid()

            mem_val = (
                f"**Total RAM** `{total_ram:.2f} GB`\n"
                f"**Available** `{avail_ram:.2f} GB`\n"
                f"**RAM Usage** `{ram_pct}%`\n"
                f"**Disk Usage** `{disk_pct}%`\n"
                f"**PID** `{pid}`"
            )
            embed.add_field(name="Memory", value=mem_val, inline=True)

            # Platform
            os_name = f"{platform.system()} {platform.release()}"
            if len(os_name) > 18:
                os_name = os_name[:17] + "…"
            py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
            lib_count = len(sys.modules)

            plat_val = (
                f"**OS** `{os_name}`\n"
                f"**Python** `{py_ver}`\n"
                f"**Discord.py** `{discord.__version__}`\n"
                f"**Libraries** `{lib_count}`"
            )
            embed.add_field(name="Platform", value=plat_val, inline=True)

            # Network
            shards = self.bot.shard_count or 1
            ping = round(self.bot.latency * 1000)
            voice_clients = len(self.bot.voice_clients)

            net_val = (
                f"**Shards** `{shards}`\n"
                f"**Ping** `{ping}ms`\n"
                f"**Voice Clients** `{voice_clients}`"
            )
            embed.add_field(name="Network", value=net_val, inline=True)

            # Uptime
            diff = int(time.time() - self.start_time)
            days = diff // 86400
            hours = (diff % 86400) // 3600
            mins = (diff % 3600) // 60
            secs = diff % 60
            uptime_str = f"`{days}d {hours}h {mins}m {secs}s`"
            since_str = f"`{hours} hours ago`" if days == 0 else f"`{days} days ago`"

            upt_val = (
                f"**Duration** {uptime_str}\n"
                f"**Since** {since_str}"
            )
            embed.add_field(name="Uptime", value=upt_val, inline=True)

            # Commands
            prefix_cmds = len(set(self.bot.walk_commands()))
            slash_cmds = len(self.bot.tree.get_commands())
            cogs_count = len(self.bot.cogs)
            ext_count = len(self.bot.extensions)

            cmd_val = (
                f"**Prefix** `{prefix_cmds}`\n"
                f"**Slash** `{slash_cmds}`\n"
                f"**Cogs** `{cogs_count}`\n"
                f"**Extensions** `{ext_count}`\n"
                f"**Songs Played** `{self.songs_played}`\n"
                f"**Commands Used** `{self.cmds_used}`"
            )
            embed.add_field(name="Commands", value=cmd_val, inline=True)

            embed.set_footer(text=f"{BRAND_NAME} Performance • Today at {now_time}", icon_url=bot_avatar)
            return embed

        elif self.current_tab == "general":
            embed = discord.Embed(color=color)
            embed.set_author(name=f"{BRAND_NAME} Information", icon_url=bot_avatar)

            created_at_str = bot_user.created_at.strftime("%B %d, %Y") if bot_user else "August 6, 2025"
            core_val = (
                f"**Name** `{bot_user.name if bot_user else BRAND_NAME}`\n"
                f"**ID**\n`{bot_user.id if bot_user else 0}`\n"
                f"**Created** `{created_at_str}`\n"
                f"**Verified** `Yes`"
            )
            embed.add_field(name="Bot Core", value=core_val, inline=True)

            py_files, total_lines, total_words = self.code_stats
            code_val = (
                f"**Python Files** `{py_files}`\n"
                f"**Lines** `{total_lines:,}`\n"
                f"**Words** `{total_words:,}`\n"
                f"**Framework**\n`discord.py`"
            )
            embed.add_field(name="Codebase", value=code_val, inline=True)

            total_users = sum(g.member_count or 0 for g in self.bot.guilds)
            ping = round(self.bot.latency * 1000)
            net_val = (
                f"**Ping** `{ping}ms`\n"
                f"**Servers** `{len(self.bot.guilds):,}`\n"
                f"**Users** `{total_users:,}`"
            )
            embed.add_field(name="Network", value=net_val, inline=True)

            embed.set_footer(text=f"{BRAND_NAME} Information Center • Today at {now_time}", icon_url=bot_avatar)
            return embed

        elif self.current_tab == "team":
            embed = discord.Embed(title="Team Information", color=color)
            if bot_avatar:
                embed.set_thumbnail(url=bot_avatar)

            # DYNAMIC REAL TEAM MEMBERS (no hardcoded demo placeholders)
            owners, managers, core_team, bug_hunters = get_real_team_data()

            # 1. Bot Owners
            if owners:
                owner_lines = []
                for i, uid in enumerate(owners, 1):
                    user_obj = self.bot.get_user(uid)
                    tag = f"{user_obj.name} — " if user_obj else ""
                    owner_lines.append(f"**{i}.** {tag}<@{uid}>")
                owner_val = "\n".join(owner_lines)
            else:
                owner_val = "*No owners registered.*"
            embed.add_field(name="Owners", value=owner_val, inline=False)

            # 2. Managers / Developers
            if managers:
                mgr_lines = []
                for i, (uid, role) in enumerate(managers, 1):
                    user_obj = self.bot.get_user(uid)
                    tag = f"{user_obj.name} — " if user_obj else ""
                    mgr_lines.append(f"**{i}.** {tag}<@{uid}> (`{role}`)")
                mgr_val = "\n".join(mgr_lines)
            else:
                mgr_val = "`None assigned`"
            embed.add_field(name="Developers / Managers", value=mgr_val, inline=False)

            # 3. Core Team
            if core_team:
                core_lines = []
                for i, (uid, role) in enumerate(core_team, 1):
                    user_obj = self.bot.get_user(uid)
                    tag = f"{user_obj.name} — " if user_obj else ""
                    core_lines.append(f"**{i}.** {tag}<@{uid}> (`{role}`)")
                core_val = "\n".join(core_lines)
            else:
                core_val = "`None assigned`"
            embed.add_field(name="Core Team", value=core_val, inline=False)

            # 4. Bug Hunters
            if bug_hunters:
                bh_lines = [f"**{i}.** <@{uid}>" for i, (uid, _) in enumerate(bug_hunters, 1)]
                bh_val = "\n".join(bh_lines)
            else:
                bh_val = "`None found`"
            embed.add_field(name="Bug Hunters", value=bh_val, inline=False)

            embed.set_footer(text=f"Requested by {user_nick} • Today at {now_time}", icon_url=user_avatar)
            return embed

        elif self.current_tab == "servers":
            embed = discord.Embed(title="Trusted By", color=color)
            if bot_avatar:
                embed.set_thumbnail(url=bot_avatar)

            # REAL SERVERS THE BOT IS IN (no hardcoded demo names)
            active_guilds = [g for g in self.bot.guilds if g.member_count and g.member_count > 1]
            active_guilds.sort(key=lambda g: g.member_count or 0, reverse=True)

            if active_guilds:
                lines = []
                for i, g in enumerate(active_guilds[:5], start=1):
                    lines.append(f"**{i}.** **{g.name}**\n• **Members:** `{g.member_count:,}`\n")
                servers_val = "\n".join(lines)
            else:
                servers_val = "*No partner servers joined yet.*"

            embed.add_field(name="Top Servers", value=servers_val, inline=False)
            embed.set_footer(text=f"Requested by {user_nick} • Today at {now_time}", icon_url=user_avatar)
            return embed

        return discord.Embed(title="Statistics", color=color)

class Stats(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.start_time = time.time()
        self.songs_played = 0
        self.cmds_used = 0
        self._cached_code_stats: Optional[tuple] = None
        # Prime psutil CPU counter so the very first >stats call returns real usage instead of 0.0%
        try:
            psutil.cpu_percent(interval=None)
        except Exception:
            pass
        asyncio.get_running_loop().create_task(self.init_stats_db())

    async def init_stats_db(self):
        try:
            stats_db = str(Path(__file__).resolve().parents[2] / "db" / "stats.db")
            Path(stats_db).parent.mkdir(parents=True, exist_ok=True)
            async with aiosqlite.connect(stats_db) as db:
                await db.execute("CREATE TABLE IF NOT EXISTS stats (key TEXT PRIMARY KEY, value INTEGER)")
                await db.commit()
                async with db.execute("SELECT value FROM stats WHERE key = 'total_songs_played'") as cur:
                    row = await cur.fetchone()
                    if row: self.songs_played = row[0]
                async with db.execute("SELECT value FROM stats WHERE key = 'command_usage_count'") as cur:
                    row = await cur.fetchone()
                    if row: self.cmds_used = row[0]
        except Exception:
            pass

    @commands.hybrid_command(
        name="stats",
        aliases=["botstats", "statistics", "botinfo"],
        help="View rich statistics, system metrics, dynamic team members, and partner servers."
    )
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def stats(self, ctx):
        if not self._cached_code_stats:
            self._cached_code_stats = analyze_codebase(str(Path(__file__).resolve().parents[2]))

        view = StatsView(
            bot=self.bot,
            author=ctx.author,
            start_time=self.start_time,
            code_stats=self._cached_code_stats,
            songs_played=self.songs_played,
            cmds_used=self.cmds_used
        )
        embed = view.get_embed()
        view.message = await ctx.reply(embed=embed, view=view, mention_author=False)

async def setup(bot):
    await bot.add_cog(Stats(bot))
