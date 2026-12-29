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

import os
import re
import discord
from discord.ext import commands
from discord import ui
import asyncio
from typing import Optional, List
from utils.Tools import blacklist_check, ignore_check, getConfig
from utils.config import BRAND_NAME, SUPPORT_SERVER, get_invite_url

# ============================================================
# MODULE DATA — (label, emoji_str, short_desc, [cog_names])
# emoji_str can be custom <:name:id> or unicode — both safe
# ============================================================
MAIN_MODULES = [
    ("Security",       "<:zSafe:1586636797193224223>",       "Antinuke, Whitelist & Emergency",     ["Antinuke", "_antinuke", "Whitelist", "Unwhitelist", "Extraowner", "Emergency", "Nightmode", "SecurityPlus"]),
    ("Automoderation", "<:guard:1586635661035704355>",        "AutoMod, AntiSpam, AntiLink & Caps",  ["Automod", "_automod", "Blacklist", "Block", "Ignore", "_ignore"]),
    ("Moderation",     "<:mod:1586635759958368326>",      "Ban, Kick, Mute, Warn, Jail & Role",  ["Moderation", "_moderation", "Ban", "Unban", "Kick", "Mute", "Unmute", "Warn", "Lock", "Unlock", "Hide", "Unhide", "Jail", "Message", "TopCheck", "Snipe", "Nickname", "_nickname"]),
    ("Music",          "<:zmusic:1586636716989485150>",      "Music playback, Filters & Playlists", ["Music", "_music", "FilterCog", "Playlist"]),
    ("Webhooks",       "<:link:1586635714559352903>",                                 "Create, list & delete webhooks",      ["Webhooks"]),
    ("Utility",        "<:zwrench:1586636867942486098>",     "General, Embed, QR, Dump & Tools",    ["Utility", "help", "General", "_general", "Embed", "QR", "Steal", "Timer", "TranslateCog", "calculator", "afk", "Toolbox", "Todo", "DumpAndTools", "Apply"]),
    ("Server",         "<:server:1586635844750409799>",       "Server info, Stats, Extra & Media", ["ServerOverview", "_server", "Stats", "Extra", "_extra", "Media", "Status", "Messages", "Role", "Branding"]),
    ("Roles",          "<:tag:1586635893324648540>",       "Autorole, CustomRole, Tag & React",   ["AutoRole", "Customrole", "Invcrole", "ReactionRoles", "TagRole"]),
    ("Voice",          "<:zunmute:1586636842097442937>",     "Voice mod, VC roles, VC ban & J2C",   ["Voice", "_voice", "VCAdmin", "JoinToCreate", "_J2C"]),
    ("Welcomer",       "<:handshake:1586635670099726356>",       "Welcome, FastGreet & JoinDM",         ["Welcomer", "_welcome", "FastGreet", "joindm", "_joindm"]),
    ("Giveaway",       "<:reward:1586635824693383353>",       "Host, reroll & end giveaways",        ["Giveaway", "_giveaway"]),
    ("Ticket",         "<:zticket:1586636823516545174>",     "Interactive ticket support system",   ["Ticket System", "_ticket"]),
    ("Logging",        "<:index:1586636292131790900>",       "Advanced server event logging",       ["Logging", "_logging"]),
    ("Autoreact",      "<:zrocket:1586636788288594002>",     "AutoReact & AutoResponder rules",     ["AutoReaction", "AutoResponder"]),
    ("Leveling",       "<:zlevelup:1586636680474132507>",    "XP, ranks, rewards & leaderboard",    ["Leveling", "_leveling"]),
    ("Verification",   "<:check:1586635559592263791>","Member verification system",          ["Verification", "_verify"]),
    ("AI",             "<:zai:1586636590288080896>",         "AI chat & image generation",          ["AI", "_ai", "ImageCommands"]),
    ("Fun",            "<a:emote:1586636120475832485>",     "Fun, memes, jokes, ship & nitro",     ["Fun", "_fun", "ExtraFun", "Nitro"]),
    ("Games",          "<:games:1586636147549933658>",       "Mini-games, Trivia, WYR & Slots",     ["Games", "_games", "ExtraGames", "Blackjack", "Slots"]),
]

EXTRA_MODULES = [
    ("Premium",        "<:crown:1586635606858145812>",                                 "User & Server Premium + Keys",        ["Premium"]),
    ("Economy",        "<:nylia_coin:1587098917466546277>",                                 "Coins, Daily, Shop, Zoo & Betting",   ["Economy"]),
    ("NoPrefix",       "<:king:1586635696330899550>",        "No-Prefix, Team & Owner tools",       ["NoPrefix", "Owner", "Global", "Badges", "StaffDMCog", "EmojiSyncCmd"]),
    ("Social",         "<:zpeople:1586636752657842387>",                                 "Ship, Marry, Profile & Actions",      ["Ship", "Marry", "Profile", "Confession", "SocialRP"]),
    ("Starboard",      "<:star:1586635867017969844>",                                 "Highlight top starred messages",      ["Starboard"]),
    ("InviteTracker",  "<:invite:1586635678811291690>",     "Invite tracking & leaderboard",       ["Tracking", "inviteTracker"]),
    ("Vanityroles",    "<:new:1586636401481482292>",       "Vanity status role rewards",          ["VanityRoles", "_vanity"]),
    ("Counting",       "<:zcounting:1586636663356924034>",   "Counting channel mini-game",          ["Counting", "_Counting"]),
    ("Booster",        "<:boost:1586636048270885100>",       "Booster perks & custom roles",        ["Booster", "__boost"]),
    ("Sticky",         "<:zpin:1586636761268748373>",        "Sticky pinned channel messages",      ["StickyMessage", "_sticky"]),
    ("Encryption",     "<:lock:1586635723422048369>",        "Encrypt & decrypt messages",          ["encryption", "_encrypt"]),
    ("Birthday",       "<a:tadaa:1586636554531639497>",     "Birthday tracking & wishes",          ["Birthdays", "_birth"]),
    ("Notify",         "<:zmsg:1586636707921534986>",        "YouTube & social notifications",      ["NotifCommands", "Youtube"]),
]

MODULE_DATA = MAIN_MODULES + EXTRA_MODULES


THUMBNAIL_URL = "https://cdn.discordapp.com/embed/avatars/0.png"

# ── Per-command one-liner descriptions ──
CMD_DESCRIPTIONS = {
    # Security / Antinuke
    "antinuke":         "Configure antinuke protection for your server.",
    "whitelist":        "Whitelist a trusted member from antinuke actions.",
    "unwhitelist":      "Remove a member from the trusted whitelist.",
    # Moderation
    "ban":              "Permanently ban a member from the server.",
    "unban":            "Unban a previously banned user by ID.",
    "kick":             "Kick a member out of the server.",
    "mute":             "Temporarily timeout/mute a disruptive member.",
    "unmute":           "Remove timeout and unmute a member.",
    "lock":             "Lock a channel to prevent member messages.",
    "unlock":           "Unlock a channel so members can message again.",
    "hide":             "Hide a channel from default member view.",
    "unhide":           "Make a hidden channel visible to members.",
    "warn":             "Issue an official warning to a member.",
    "warnings":         "View warning history for a server member.",
    "clearwarnings":    "Clear all warnings for a member.",
    "role":             "Add or remove roles from a member.",
    "snipe":            "Recover the most recently deleted message.",
    "clear":            "Bulk purge a specific number of messages.",
    "purge":            "Bulk purge messages with filters.",
    "nick":             "Change a member's nickname.",
    "timeout":          "Timeout a member for a specified duration.",
    # AutoMod
    "automod":          "Manage automod rules, antilink, antispam.",
    "antilink":         "Toggle antilink protection in this server.",
    "antispam":         "Toggle antispam detection and punishment.",
    "anticaps":         "Detect and delete excessive caps messages.",
    "antiinvite":       "Block Discord invite links in chat.",
    "antimassmention":  "Block mass mention spam automatically.",
    # Music
    "play":             "Stream high-quality music in your voice channel.",
    "stop":             "Stop playback and clear the music queue.",
    "skip":             "Skip the current track to the next song.",
    "pause":            "Pause the currently playing audio.",
    "resume":           "Resume paused audio playback.",
    "queue":            "View the list of upcoming songs in queue.",
    "volume":           "Adjust music volume level (1–100).",
    "nowplaying":       "Show the currently playing song.",
    "loop":             "Toggle looping for current song or queue.",
    "shuffle":          "Shuffle the songs in the current queue.",
    # Fun / Social
    "hug":              "Give someone a warm anime hug.",
    "kiss":             "Kiss a member with a cute anime GIF.",
    "pat":              "Gently pat someone on the head.",
    "slap":             "Slap a user with an action GIF.",
    "cuddle":           "Snuggle and cuddle close with someone.",
    "tickle":           "Tickle another member until they laugh.",
    "spank":            "Playfully spank a fellow member.",
    "gay":              "Check the gay percentage for yourself or a user.",
    "howgay":           "Measure the gay meter for a user.",
    "lesbian":          "Check the lesbian meter percentage.",
    "ship":             "Calculate love compatibility between two users.",
    "cute":             "Rate someone's cuteness out of 100.",
    "intelligence":     "Calculate intelligence percentage for a user.",
    "horny":            "Check horny percentage meter.",
    "tharki":           "Check tharki percentage meter.",
    "chutiya":          "Check chutiya meter percentage.",
    "8ball":            "Ask the magic 8-ball a question.",
    "truth":            "Get a random truth question.",
    "dare":             "Get a random dare challenge.",
    "imagine":          "Generate an AI image from a prompt.",
    "gif":              "Search for a GIF on Tenor.",
    "nitro":            "Send a fake nitro gift prank.",
    "mydog":            "Generate a random dog picture.",
    "translate":        "Translate text to another language.",
    "chat":             "Chat with the bot's AI assistant.",
    "iplookup":         "Look up information about an IP address.",
    "weather":          "Check weather for a city.",
    # General / Utility
    "help":             "Show the interactive bot help dashboard.",
    "avatar":           "View a user's profile picture in full size.",
    "banner":           "View a user's profile or server banner.",
    "serverinfo":       "Display full server statistics and details.",
    "userinfo":         "Display detailed user account and role info.",
    "stats":            "View bot hardware, uptime and team stats.",
    "ping":             "Check the bot's current response latency.",
    "uptime":           "Show how long the bot has been running.",
    "afk":              "Set an AFK status with an optional reason.",
    "calc":             "Calculate a math expression.",
    "qr":               "Generate a QR code from any text or URL.",
    "encrypt":          "Encrypt a message with a secret key.",
    "decrypt":          "Decrypt an encrypted message.",
    "embed":            "Create a custom embed message.",
    # Ticket
    "ticket":           "Interactive ticket support system commands.",
    # Giveaway
    "giveaway":         "Host and manage giveaway events.",
    # Welcomer
    "welcome":          "Configure join & leave welcome messages.",
    "fastgreet":        "Set up instant fast greeting for new members.",
    # J2C / VoiceMaster
    "j2c":              "Join to Create dynamic temporary voice channels.",
    "j2csetup":         "Set up the J2C system in this server.",
    # Leveling
    "rank":             "Check your current XP rank and level.",
    "leaderboard":      "View the server XP leaderboard.",
    "setlevel":         "Set a member's level (Admin only).",
    # Logging
    "logging":          "Configure server event logging channels.",
    # Vanity
    "vanityroles":      "Set up vanity status role rewards.",
    # Booster
    "booster":          "Configure boost reward roles and perks.",
    # Verification
    "verify":           "Send the server verification panel.",
    "verification":     "Configure the verification system.",
    # AI
    "ai":               "Chat with the built-in AI assistant.",
    # Invite Tracker
    "invites":          "Check your invite count for this server.",
    # Branding
    "branding":         "Customize bot server profile (Owners & Team only).",
    # Misc
    "sticky":           "Pin a sticky message to a channel.",
    "joindm":           "Configure DMs sent to new members on join.",
    "birthday":         "Set your birthday to get a special role.",
    "customrole":       "Configure custom role system.",
    "reaction":         "Set up autoreact triggers for messages.",
    "autoresponder":    "Set up automatic text responses.",
    "autorole":         "Configure roles given to new members.",
    "counting":         "Set up a counting channel for your server.",
    "snipe":            "Recover the last deleted message in channel.",
    "say":              "Repeat your exact message via the bot and delete your command.",
    "whsay":            "Send a message via webhook (deletes your command).",
    "announce":         "Send a clean announcement embed via webhook.",
    "senddm":           "Send a direct message to a user via the bot (Staff/Admin).",
    "servers":          "View all servers, IDs, members, and bot counts (Owner/Team).",
    "rrpanel":          "Create a webhook Self-Role panel via interactive modal builder.",
    "createrr":         "Bind a unicode or custom server emoji to a reaction role.",
    "removerr":         "Remove a reaction role binding from a message.",
    "listrr":           "List all configured reaction roles in this server.",
    "selfrole":         "Send an interactive button self-role panel with custom emojis.",
}


def clean_command_desc(cmd) -> str:
    """Return a simple, clean one-line description of what a command does."""
    name = cmd.name.lower()
    if name in CMD_DESCRIPTIONS:
        return CMD_DESCRIPTIONS[name]
    doc = cmd.short_doc or cmd.help or ""
    if doc and not doc.startswith("No Help"):
        first_line = doc.strip().split("\n")[0].strip()
        if len(first_line) > 65:
            return first_line[:62] + "…"
        return first_line
    return f"Execute the {cmd.name} command."


def _parse_emoji(emoji_str: str) -> Optional[discord.PartialEmoji]:
    """Safely parse a custom emoji string into a PartialEmoji for SelectOption."""
    m = re.match(r"<(a?):([a-zA-Z0-9_]+):(\d+)>", emoji_str.strip())
    if m:
        animated = m.group(1) == "a"
        return discord.PartialEmoji(name=m.group(2), id=int(m.group(3)), animated=animated)
    # unicode emoji — return as-is
    if emoji_str.strip():
        return emoji_str.strip()
    return None


class HelpSelect(ui.Select):
    def __init__(self, help_view, modules_list, placeholder: str, row: int, include_home: bool = False):
        self.help_view = help_view
        options = []
        if include_home:
            options.append(
                discord.SelectOption(
                    label="Home",
                    emoji="🏠",
                    description="Return to the main help dashboard",
                    value="home",
                )
            )
        for name, emoji_str, desc, _ in modules_list:
            options.append(
                discord.SelectOption(
                    label=name,
                    emoji=_parse_emoji(emoji_str),
                    description=desc[:50],
                    value=name,
                )
            )
        super().__init__(
            placeholder=placeholder,
            min_values=1,
            max_values=1,
            options=options[:25],
            row=row,
        )

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.help_view.author.id:
            return await interaction.response.send_message(
                "You must run this command to interact with it.", ephemeral=True
            )
        selected = self.values[0]
        self.help_view.mode = "home" if selected == "home" else "module"
        self.help_view.current_module = None if selected == "home" else selected
        self.help_view.current_page = 0
        await interaction.response.edit_message(embed=self.help_view.render_current(), view=self.help_view)


class HelpView(ui.View):
    CMDS_PER_PAGE = 10

    def __init__(self, bot, author: discord.Member, prefix: str):
        super().__init__(timeout=120)
        self.bot = bot
        self.author = author
        self.prefix = prefix
        self.message: Optional[discord.Message] = None
        self.bot_id = bot.user.id if bot.user else 1552382272563576912
        self.invite_url = get_invite_url(self.bot_id)
        self.support_url = SUPPORT_SERVER
        self.website_url = os.getenv("WEBSITE_URL", "")
        self.total_cmds = len(set(bot.walk_commands()))
        self.total_top_cmds = len(set(bot.commands))
        self.total_slash = len(bot.tree.get_commands())
        self.mode: str = "home"  # "home" | "module" | "slash"
        self.current_module: Optional[str] = None
        self.current_page: int = 0
        self.total_pages: int = 1
        self.add_item(HelpSelect(self, MAIN_MODULES, "❯ Main Categories (Security, Mod, Music, Utility...)", row=0, include_home=True))
        self.add_item(HelpSelect(self, EXTRA_MODULES, "❯ Extra, Premium, Social & Tools", row=1, include_home=False))
        self.add_item(ui.Button(label="🌐 Support Server", style=discord.ButtonStyle.link, url=self.support_url, row=3))
        self.add_item(ui.Button(label="➕ Invite Me", style=discord.ButtonStyle.link, url=self.invite_url, row=3))
        self._update_nav_buttons()

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author.id:
            await interaction.response.send_message(
                "You must run your own `help` command to interact with this menu.", ephemeral=True
            )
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

    def _get_module_commands(self, module_name: str):
        mod_entries = [m for m in MODULE_DATA if m[0] == module_name]
        if not mod_entries:
            return None, []
        all_cog_names = []
        for entry in mod_entries:
            all_cog_names.extend(entry[3])
        commands_list = []
        seen_cmds = set()
        for cog_name in all_cog_names:
            cog = self.bot.get_cog(cog_name)
            if not cog:
                # Case-insensitive fallback
                cog = next((c for n, c in self.bot.cogs.items() if n.lower() == cog_name.lower()), None)
            if cog:
                for cmd in cog.walk_commands():
                    qname = cmd.qualified_name.lower()
                    if not cmd.hidden and qname not in seen_cmds:
                        seen_cmds.add(qname)
                        commands_list.append(cmd)
        commands_list.sort(key=lambda c: c.qualified_name)
        return mod_entries[0], commands_list

    def _get_slash_commands(self):
        cmds = list(self.bot.tree.get_commands())
        cmds.sort(key=lambda c: c.name)
        return cmds

    def _update_nav_buttons(self):
        if self.mode == "home":
            self.total_pages = 1
            self.current_page = 0
        elif self.mode == "slash":
            cmds = self._get_slash_commands()
            self.total_pages = max(1, (len(cmds) + self.CMDS_PER_PAGE - 1) // self.CMDS_PER_PAGE)
            self.current_page = max(0, min(self.current_page, self.total_pages - 1))
        else:
            _, cmds = self._get_module_commands(self.current_module or "")
            self.total_pages = max(1, (len(cmds) + self.CMDS_PER_PAGE - 1) // self.CMDS_PER_PAGE)
            self.current_page = max(0, min(self.current_page, self.total_pages - 1))
        for item in self.children:
            if isinstance(item, ui.Button):
                if item.custom_id == "help_prev":
                    item.disabled = self.mode == "home" or self.current_page <= 0
                elif item.custom_id == "help_next":
                    item.disabled = self.mode == "home" or self.current_page >= self.total_pages - 1
                elif item.custom_id == "help_home":
                    item.disabled = self.mode == "home"

    def render_current(self) -> discord.Embed:
        self._update_nav_buttons()
        if self.mode == "slash":
            return self.get_slash_embed(self.current_page)
        if self.mode == "module" and self.current_module:
            return self.get_module_embed(self.current_module, self.current_page)
        return self.get_home_embed()

    @ui.button(label="◀ Prev", style=discord.ButtonStyle.secondary, custom_id="help_prev", row=2)
    async def prev_page(self, interaction: discord.Interaction, button: ui.Button):
        if interaction.user.id != self.author.id:
            return await interaction.response.send_message("Run your own `/help` to navigate.", ephemeral=True)
        self.current_page = max(0, self.current_page - 1)
        await interaction.response.edit_message(embed=self.render_current(), view=self)

    @ui.button(label="🏠 Home", style=discord.ButtonStyle.primary, custom_id="help_home", row=2)
    async def go_home(self, interaction: discord.Interaction, button: ui.Button):
        if interaction.user.id != self.author.id:
            return await interaction.response.send_message("Run your own `/help` to navigate.", ephemeral=True)
        self.mode = "home"
        self.current_module = None
        self.current_page = 0
        await interaction.response.edit_message(embed=self.render_current(), view=self)

    @ui.button(label="Next ▶", style=discord.ButtonStyle.secondary, custom_id="help_next", row=2)
    async def next_page(self, interaction: discord.Interaction, button: ui.Button):
        if interaction.user.id != self.author.id:
            return await interaction.response.send_message("Run your own `/help` to navigate.", ephemeral=True)
        self.current_page = min(self.total_pages - 1, self.current_page + 1)
        await interaction.response.edit_message(embed=self.render_current(), view=self)

    @ui.button(label="⚡ Slash Commands", style=discord.ButtonStyle.success, custom_id="help_slash", row=2)
    async def show_slash(self, interaction: discord.Interaction, button: ui.Button):
        if interaction.user.id != self.author.id:
            return await interaction.response.send_message("Run your own `/help` to navigate.", ephemeral=True)
        self.mode = "slash"
        self.current_module = None
        self.current_page = 0
        await interaction.response.edit_message(embed=self.render_current(), view=self)

    def get_home_embed(self) -> discord.Embed:
        main_lines = [f"> {emoji_str} `»` **{name}**" for name, emoji_str, _, _ in MAIN_MODULES]
        extra_lines = [f"> {emoji_str} `»` **{name}**" for name, emoji_str, _, _ in EXTRA_MODULES]

        links = f"[**Invite Me**]({self.invite_url}) | [**Support Server**]({self.support_url})"
        if self.website_url:
            links += f" | [**Website**]({self.website_url})"

        desc = (
            f"All-in-One multipurpose bot with **Antinuke, Music, Automod, Premium & Dashboard**\n\n"
            f"> **Quick Start:** `{self.prefix}antinuke enable` or `/help`\n"
            f"> **Prefix:** `{self.prefix}` • **Slash:** `/` • **No-Prefix:** Team & Premium\n"
            f"> **Total Commands:** `{self.total_cmds}` (incl. subcommands) • `{self.total_top_cmds}` top-level • `{self.total_slash}` slash\n\n"
            f"**〔🌟〕Main Categories**\n"
            f"{chr(10).join(main_lines)}\n\n"
            f"**〔⚡〕Extra, Premium & Tools**\n"
            f"{chr(10).join(extra_lines)}\n\n"
            f"↗ **Links**\n{links}"
        )
        embed = discord.Embed(
            title=f"Hey, I'm {BRAND_NAME}™",
            description=desc,
            color=0x5865F2,
        )
        bot_user = self.bot.user
        thumb = bot_user.display_avatar.url if bot_user else THUMBNAIL_URL
        embed.set_thumbnail(url=thumb)
        embed.set_footer(text=f"Powered By {BRAND_NAME} Development™ • Use the dropdowns below to browse every command")
        return embed

    def get_module_embed(self, module_name: str, page: int = 0) -> discord.Embed:
        entry, commands_list = self._get_module_commands(module_name)
        if not entry:
            return self.get_home_embed()

        name, emoji_str, desc, _ = entry
        total_pages = max(1, (len(commands_list) + self.CMDS_PER_PAGE - 1) // self.CMDS_PER_PAGE)
        page = max(0, min(page, total_pages - 1))
        start = page * self.CMDS_PER_PAGE
        page_cmds = commands_list[start:start + self.CMDS_PER_PAGE]

        # NOTE: Discord does NOT render custom <:name:id> emojis inside embed.title.
        # Put the custom icon inside embed.description so it always renders!
        embed = discord.Embed(
            description=f"## {emoji_str} {name} Module\n*{desc}*\n\n",
            color=0x5865F2,
        )
        bot_user = self.bot.user
        thumb = bot_user.display_avatar.url if bot_user else THUMBNAIL_URL
        embed.set_thumbnail(url=thumb)

        if page_cmds:
            lines = []
            for cmd in page_cmds:
                one_liner = clean_command_desc(cmd)
                is_hybrid = isinstance(cmd, (commands.HybridCommand, commands.HybridGroup))
                is_sub = cmd.parent is not None
                prefix_badge = "`/` " if is_hybrid else ""
                indent = "↳ " if is_sub else ""
                lines.append(f"> {indent}{prefix_badge}`{self.prefix}{cmd.qualified_name}` — {one_liner}")
            embed.add_field(
                name=f"Commands & Subcommands ({start + 1}–{start + len(page_cmds)} of {len(commands_list)})",
                value="\n".join(lines)[:1024],
                inline=False,
            )
        else:
            embed.description += f"> No commands loaded for **{name}**."

        embed.set_footer(
            text=f"{BRAND_NAME} Help • Page {page + 1}/{total_pages} • Use {self.prefix}help <command> for details"
        )
        return embed

    def get_slash_embed(self, page: int = 0) -> discord.Embed:
        cmds = self._get_slash_commands()
        total_pages = max(1, (len(cmds) + self.CMDS_PER_PAGE - 1) // self.CMDS_PER_PAGE)
        page = max(0, min(page, total_pages - 1))
        start = page * self.CMDS_PER_PAGE
        page_cmds = cmds[start:start + self.CMDS_PER_PAGE]

        lines = []
        for c in page_cmds:
            d = (c.description or "Run this slash command.").strip()
            if len(d) > 65:
                d = d[:62] + "…"
            lines.append(f"> `/{c.name}` — {d}")

        embed = discord.Embed(
            description=(
                f"## ⚡ Active Slash Commands ({len(cmds)}/100)\n"
                "*Discord limits global top-level slash commands to **100** per bot. "
                "All other commands & subcommands work with prefix (`>`) and No-Prefix!*"
            ),
            color=0x2ECC71,
        )
        embed.add_field(
            name=f"Slash Commands ({start + 1}–{start + len(page_cmds)} of {len(cmds)})",
            value="\n".join(lines)[:1024] if lines else "None synced.",
            inline=False,
        )
        embed.set_footer(text=f"{BRAND_NAME} Help • Slash Page {page + 1}/{total_pages}")
        return embed


class HelpCommand(commands.HelpCommand):
    async def send_bot_help(self, mapping):
        ctx = self.context
        check_ignore = await ignore_check().predicate(ctx)
        check_blacklist = await blacklist_check().predicate(ctx)
        if not check_blacklist or not check_ignore:
            return

        data = await getConfig(ctx.guild.id) if ctx.guild else {"prefix": ">"}
        prefix = data.get("prefix", ">")

        view = HelpView(self.context.bot, ctx.author, prefix)
        embed = view.get_home_embed()
        view.message = await ctx.reply(embed=embed, view=view, mention_author=False)

    async def send_command_help(self, command):
        ctx = self.context
        prefix = ctx.prefix
        one_liner = clean_command_desc(command)
        embed = discord.Embed(
            title=f"Command: {command.qualified_name.title()}",
            description=f"**Description:** {one_liner}\n{command.help or ''}",
            color=0x2B2D31
        )
        if command.aliases:
            embed.add_field(name="Aliases", value=f"`{', '.join(command.aliases)}`", inline=False)
        embed.add_field(
            name="Usage",
            value=f"`{prefix}{command.qualified_name} {command.signature}`",
            inline=False
        )
        embed.set_footer(text="[ ] = optional | < > = required")
        await ctx.reply(embed=embed, mention_author=False)

    async def send_group_help(self, group):
        ctx = self.context
        prefix = ctx.prefix
        embed = discord.Embed(
            title=f"Group: {group.qualified_name.title()}",
            description=group.help or f"Subcommands for {group.qualified_name}:",
            color=0x2B2D31
        )
        lines = []
        for cmd in group.commands:
            lines.append(f"> `{prefix}{cmd.qualified_name}` — {clean_command_desc(cmd)}")
        embed.add_field(
            name=f"Subcommands ({len(group.commands)})",
            value="\n".join(lines) if lines else "None",
            inline=False
        )
        await ctx.reply(embed=embed, mention_author=False)

    async def send_cog_help(self, cog):
        ctx = self.context
        prefix = ctx.prefix
        embed = discord.Embed(
            title=f"Category: {cog.qualified_name.title()}",
            description=f"All commands in {cog.qualified_name}:",
            color=0x2B2D31
        )
        lines = []
        for cmd in cog.get_commands():
            lines.append(f"> `{prefix}{cmd.qualified_name}` — {clean_command_desc(cmd)}")
        embed.add_field(name="Commands", value="\n".join(lines) if lines else "None", inline=False)
        await ctx.reply(embed=embed, mention_author=False)


class Help(commands.Cog, name="help"):
    def __init__(self, client):
        self.client = client
        self._original_help_command = client.help_command
        attributes = {
            'name': "help",
            'aliases': ['h'],
            'cooldown': commands.CooldownMapping.from_cooldown(1, 3, commands.BucketType.user),
            'help': 'Shows the interactive help dashboard'
        }
        client.help_command = HelpCommand(command_attrs=attributes)
        client.help_command.cog = self

    @discord.app_commands.command(name="help", description="Open the interactive Nylia help dashboard with categories and pages.")
    @discord.app_commands.describe(command="Optional command name to inspect")
    async def help_slash(self, interaction: discord.Interaction, command: Optional[str] = None):
        data = await getConfig(interaction.guild.id) if interaction.guild else {"prefix": ">"}
        prefix = data.get("prefix", ">")
        if command:
            cmd = self.client.get_command(command)
            if not cmd:
                return await interaction.response.send_message(f"Command `{command}` not found.", ephemeral=True)
            one_liner = clean_command_desc(cmd)
            embed = discord.Embed(
                title=f"Command: {cmd.qualified_name.title()}",
                description=f"**Description:** {one_liner}\n{cmd.help or ''}",
                color=0x5865F2,
            )
            embed.add_field(name="Usage", value=f"`{prefix}{cmd.qualified_name} {cmd.signature}`", inline=False)
            embed.set_footer(text="[ ] = optional | < > = required")
            return await interaction.response.send_message(embed=embed)

        view = HelpView(self.client, interaction.user, prefix)
        await interaction.response.send_message(embed=view.get_home_embed(), view=view)
        try:
            view.message = await interaction.original_response()
        except (discord.NotFound, discord.HTTPException):
            pass

    async def cog_unload(self):
        self.client.help_command = self._original_help_command


async def setup(bot):
    await bot.add_cog(Help(bot))
