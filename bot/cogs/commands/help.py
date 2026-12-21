# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀▀▀░▀▀▀░▀▀░░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 AVROX Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/avrox                          ║
# ║   youtube  ──  https://youtube.com/@AVROXDevs                   ║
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
from utils.config import BRAND_NAME

# ============================================================
# MODULE DATA — (label, emoji_str, short_desc, [cog_names])
# emoji_str can be custom <:name:id> or unicode — both safe
# ============================================================
MODULE_DATA = [
    # ── Main Features ──
    ("Security",        "<:zSafe:1584646158989402192>",       "Antinuke & protection system",         ["Antinuke", "Whitelist", "Unwhitelist", "antinuke", "anti_wl", "anti_unwl"]),
    ("Automoderation",  "<:zbot:1584646059588845710>",        "AutoMod, antilink, anticaps & spam",   ["Automod", "AntiSpam", "AntiCaps", "AntiLink", "AntiInvite", "AntiMassMention", "AntiEmojiSpam", "automod"]),
    ("Utility",         "<:zwrench:1584646215109320764>",     "Helpful server utility commands",      ["General", "Timer", "QR", "encryption", "Minecraft", "general", "calc", "snipe", "qr", "timer", "mc", "minecraft", "Toolbox", "Todo"]),
    ("Music",           "<:zmusic:1584646113514889338>",      "High-quality voice music playback",    ["Music", "music", "Playlist"]),
    ("Autoreact",       "<:zwifi:1584646210415763679>",       "Autoreact & autoresponder rules",      ["AutoResponder", "AutoReaction", "autoresponder", "autoreact", "react"]),
    ("Moderation",      "<:zsowrd:1584646175674339491>",      "Moderator tools & punishments",        ["Moderation", "Ban", "Unban", "Mute", "Unmute", "Lock", "Unlock", "Hide", "Unhide", "Kick", "Warn", "Role", "moderation", "ban", "unban", "kick", "lock", "unlock", "hide", "unhide", "warn", "role", "timeout", "nickname"]),
    ("Autorole",        "<:zpeople:1584646134041673900>",     "Autorole & InVC auto role assignment", ["Autorole", "autorole", "Invc"]),
    ("Fun",             "<:zrocket:1584646153943785565>",     "Fun, roleplay & social commands",      ["Fun", "fun", "image", "imagine", "ExtraFun"]),
    ("Games",           "<:games:1584645740892922058>",       "Games & interactive activities",       ["Games", "blackjack", "slots"]),
    ("Ignore",          "<:zban:1584646054899621980>",        "Ignore channels & user management",   ["ignore", "Ignore"]),
    ("Server",          "<:zwifi:1584646210415763679>",       "Server stats, info & tools",           ["server", "Server", "general", "stats"]),
    ("Voice",           "<:zunmute:1584646197228863599>",     "Voice channel moderation",             ["Voice", "voice"]),
    ("Welcomer",        "<:zseed:1584646164332941372>",       "Custom welcome & farewell greetings",  ["welcome", "Welcomer", "FastGreet", "fastgreet", "greet2"]),
    ("Giveaway",        "<:ztada:1584646182930747544>",       "Giveaway host & management",           ["Giveaway", "giveaway"]),
    ("Ticket",          "<:zticket:1584646187863113860>",     "Interactive ticket support system",    ["Ticket", "ticket"]),
    ("InviteTracker",   "<:zpeople:1584646134041673900>",     "Invite tracking & leaderboard",        ["inviteTracker", "tracking"]),
    # ── Extra Features ──
    ("Logging",         "<:zcast:1584646064206778492>",       "Advanced server event logging",        ["Logging", "logging"]),
    ("Vanityroles",     "<:starr:1584646011563933816>",       "Vanity status & custom role rewards",  ["VanityRoles", "vanityroles", "vanity"]),
    ("Counting",        "<:zcounting:1584646079842877513>",   "Counting channel mini-game",           ["counting", "Counting"]),
    ("VoiceMaster",     "<:zyrox_system:1584646277285814312>","Join-to-Create dynamic voice",         ["JoinToCreate", "j2c"]),
    ("AI",              "<:zai:1584646040693244047>",         "AI chat & smart responses",            ["AI", "ai"]),
    ("Booster",         "<:boost:1584645657669410897>",       "Boost rewards & perks system",         ["booster", "Booster"]),
    ("Leveling",        "<:zlevelup:1584646094955221134>",    "XP leveling & rank system",            ["Leveling", "leveling"]),
    ("Sticky",          "<:zpin:1584646139028967638>",        "Sticky messages & pinned content",     ["sticky", "stickymessage"]),
    ("Verification",    "<:zyroxthunder:1584646241130913894>","Member verification system",           ["verification", "verify", "Verification"]),
    ("Encryption",      "<:lock:1584642207174885447>",        "Message & data encryption tools",     ["encryption", "Encryption"]),
    ("Minecraft",       "<:zmc:1584646099518357554>",         "Minecraft server integration",        ["mc", "minecraft", "Minecraft"]),
    ("JoinDM",          "<:zmsg:1584646108922257499>",        "Send DMs to new members on join",     ["joindm", "dms"]),
    ("Birthday",        "<:zcircle:1584646070879780955>",     "Birthday tracking & announcements",   ["Birthday", "birth"]),
    ("CustomRole",      "<:zcircle:1584646070879780955>",     "Custom server role management",       ["customrole", "Customrole"]),
    ("Permit",          "<:king:1584642187168186428>",        "Staff permission & extra owner",      ["Extraowner", "extraown", "owner", "owner2"]),
    ("ReactionRoles",   "<:starr:1584646011563933816>",       "Self-assignable reaction roles",      ["ReactionRoles", "reactionroles"]),
    ("AutoMod",         "<:mod:1584642226385064058>",         "Manual automod config commands",      ["automod", "filters"]),
    ("General",         "<:zwrench:1584646215109320764>",     "General bot & server commands",       ["general", "General", "afk", "status", "emergency"]),
    ("Premium",         "💎",                                "User & Server Premium + License Keys",  ["Premium", "premium", "NoPrefix"]),
    ("Social",          "💞",                                "Ship, Marry, Profile, Confession",      ["Ship", "Marry", "Profile", "Confession", "Starboard", "ship", "marry"]),
    ("EmojiSync",       "✨",                                "Sync local icons to Application Emojis",["EmojiSyncCmd", "emojisync"]),
]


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
    "minecraft":        "Check a Minecraft server's online status.",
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
    def __init__(self, help_view):
        self.help_view = help_view
        options = [
            discord.SelectOption(
                label="Home",
                emoji="🏠",
                description="Return to the main help dashboard",
                value="home"
            )
        ]
        # Build ONE option per unique module name (avoid duplicates)
        seen = set()
        for name, emoji_str, desc, _ in MODULE_DATA:
            if name in seen:
                continue
            seen.add(name)
            options.append(
                discord.SelectOption(
                    label=name,
                    emoji=_parse_emoji(emoji_str),
                    description=desc[:50],
                    value=name
                )
            )
        # Discord allows max 25 options in a select
        options = options[:25]
        super().__init__(
            placeholder="❯ Select Module From Here",
            min_values=1,
            max_values=1,
            options=options
        )

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.help_view.author.id:
            return await interaction.response.send_message(
                "You must run this command to interact with it.", ephemeral=True
            )
        selected = self.values[0]
        self.help_view.current_module = None if selected == "home" else selected
        self.help_view.current_page = 0
        embed = self.help_view.render_current()
        await interaction.response.edit_message(embed=embed, view=self.help_view)


class HelpView(ui.View):
    CMDS_PER_PAGE = 10

    def __init__(self, bot, author: discord.Member, prefix: str):
        super().__init__(timeout=180)
        self.bot = bot
        self.author = author
        self.prefix = prefix
        self.bot_id = bot.user.id if bot.user else 1557036635873615882
        self.invite_url = (
            f"https://discord.com/oauth2/authorize?client_id={self.bot_id}"
            "&permissions=8&scope=bot%20applications.commands"
        )
        self.support_url = os.getenv("SUPPORT_SERVER", "https://discord.gg/avrox")
        self.website_url = os.getenv("WEBSITE_URL", "")
        self.total_cmds = len(set(bot.walk_commands()))
        self.total_slash = len(bot.tree.get_commands())
        self.current_module: Optional[str] = None
        self.current_page: int = 0
        self.total_pages: int = 1
        self.add_item(HelpSelect(self))
        self._update_nav_buttons()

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
            if cog:
                for cmd in cog.get_commands():
                    if not cmd.hidden and cmd.name not in seen_cmds:
                        seen_cmds.add(cmd.name)
                        commands_list.append(cmd)
        commands_list.sort(key=lambda c: c.name)
        return mod_entries[0], commands_list

    def _update_nav_buttons(self):
        if self.current_module is None:
            self.total_pages = 1
            self.current_page = 0
        else:
            _, cmds = self._get_module_commands(self.current_module)
            self.total_pages = max(1, (len(cmds) + self.CMDS_PER_PAGE - 1) // self.CMDS_PER_PAGE)
            self.current_page = max(0, min(self.current_page, self.total_pages - 1))
        for item in self.children:
            if isinstance(item, ui.Button):
                if item.custom_id == "help_prev":
                    item.disabled = self.current_module is None or self.current_page <= 0
                elif item.custom_id == "help_next":
                    item.disabled = self.current_module is None or self.current_page >= self.total_pages - 1
                elif item.custom_id == "help_home":
                    item.disabled = self.current_module is None

    def render_current(self) -> discord.Embed:
        self._update_nav_buttons()
        if self.current_module is None:
            return self.get_home_embed()
        return self.get_module_embed(self.current_module, self.current_page)

    @ui.button(label="◀ Prev", style=discord.ButtonStyle.secondary, custom_id="help_prev", row=1)
    async def prev_page(self, interaction: discord.Interaction, button: ui.Button):
        if interaction.user.id != self.author.id:
            return await interaction.response.send_message("Run your own `/help` to navigate.", ephemeral=True)
        self.current_page = max(0, self.current_page - 1)
        await interaction.response.edit_message(embed=self.render_current(), view=self)

    @ui.button(label="🏠 Home", style=discord.ButtonStyle.primary, custom_id="help_home", row=1)
    async def go_home(self, interaction: discord.Interaction, button: ui.Button):
        if interaction.user.id != self.author.id:
            return await interaction.response.send_message("Run your own `/help` to navigate.", ephemeral=True)
        self.current_module = None
        self.current_page = 0
        await interaction.response.edit_message(embed=self.render_current(), view=self)

    @ui.button(label="Next ▶", style=discord.ButtonStyle.secondary, custom_id="help_next", row=1)
    async def next_page(self, interaction: discord.Interaction, button: ui.Button):
        if interaction.user.id != self.author.id:
            return await interaction.response.send_message("Run your own `/help` to navigate.", ephemeral=True)
        self.current_page = min(self.total_pages - 1, self.current_page + 1)
        await interaction.response.edit_message(embed=self.render_current(), view=self)

    def get_home_embed(self) -> discord.Embed:
        main_lines = []
        extra_lines = []
        main_modules = [
            "Security", "Automoderation", "Utility", "Music", "Autoreact",
            "Moderation", "Autorole", "Fun", "Games", "Ignore", "Server",
            "Voice", "Welcomer", "Giveaway", "Ticket", "InviteTracker"
        ]
        extra_modules = [
            "Logging", "Vanityroles", "Counting", "VoiceMaster", "AI",
            "Booster", "Leveling", "Sticky", "Verification", "Encryption",
            "Minecraft", "JoinDM", "Birthday", "CustomRole", "Premium", "Social"
        ]
        seen = set()
        for name, emoji_str, _, _ in MODULE_DATA:
            if name in seen:
                continue
            seen.add(name)
            if name in main_modules:
                main_lines.append(f"> {emoji_str} `»` **{name}**")
            elif name in extra_modules:
                extra_lines.append(f"> {emoji_str} `»` **{name}** ✨")

        links = f"[**Invite Me**]({self.invite_url}) | [**Support Server**]({self.support_url})"
        if self.website_url:
            links += f" | [**Website**]({self.website_url})"

        desc = (
            f"All-in-One multipurpose bot with **Antinuke, Music, Automod, Premium & Dashboard**\n\n"
            f"> **Quick Start:** `{self.prefix}antinuke enable` or `/help`\n"
            f"> **Server Prefix:** `{self.prefix}` • **Slash:** `/` • **No-Prefix:** Enabled for Team & Premium\n"
            f"> **Total Commands:** `{self.total_cmds}` prefix • `{self.total_slash}` slash\n\n"
            f"**〔🌟〕Main Features**\n"
            f"{chr(10).join(main_lines)}\n\n"
            f"**〔⚡〕Extra & Premium Features**\n"
            f"{chr(10).join(extra_lines)}\n\n"
            f"↗ **Links**\n{links}"
        )
        embed = discord.Embed(
            title=f"Hey, I'm {BRAND_NAME}™",
            description=desc,
            color=0x5865F2
        )
        bot_user = self.bot.user
        thumb = bot_user.display_avatar.url if bot_user else THUMBNAIL_URL
        embed.set_thumbnail(url=thumb)
        embed.set_footer(text=f"Powered By {BRAND_NAME} Development™ • Select a category below to browse pages")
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

        embed = discord.Embed(
            title=f"{emoji_str}  {name} Module",
            description=f"*{desc}*\n\n",
            color=0x5865F2
        )
        bot_user = self.bot.user
        thumb = bot_user.display_avatar.url if bot_user else THUMBNAIL_URL
        embed.set_thumbnail(url=thumb)

        if page_cmds:
            lines = []
            for cmd in page_cmds:
                one_liner = clean_command_desc(cmd)
                is_hybrid = isinstance(cmd, commands.HybridCommand) or isinstance(cmd, commands.HybridGroup)
                tag = f"`/{cmd.qualified_name}` • `{self.prefix}{cmd.qualified_name}`" if is_hybrid else f"`{self.prefix}{cmd.qualified_name}`"
                lines.append(f"> {tag} — {one_liner}")
            embed.add_field(
                name=f"Commands ({start + 1}–{start + len(page_cmds)} of {len(commands_list)})",
                value="\n".join(lines),
                inline=False,
            )
        else:
            embed.description += (
                f"> Type `{self.prefix}{name.lower()}` or `/{name.lower()}` to view subcommands and options."
            )

        embed.set_footer(
            text=f"{BRAND_NAME} Help • Page {page + 1}/{total_pages} • Use {self.prefix}help <command> for details"
        )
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
        await ctx.reply(embed=embed, view=view, mention_author=False)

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

    async def cog_unload(self):
        self.client.help_command = self._original_help_command


async def setup(bot):
    await bot.add_cog(Help(bot))
