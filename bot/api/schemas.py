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

from pydantic import BaseModel, Field, HttpUrl
from typing import Any, Dict, List, Optional

# --- Bot Schemas ---

class BotInfo(BaseModel):
    name: str
    id: Optional[str]
    guilds: int
    users: int
    commands: int
    latency: str
    avatar_url: Optional[str] = None
    cog_count: int = 0
    uptime_seconds: Optional[int] = None

class BotStatus(BaseModel):
    user: str
    id: Optional[str]
    latency: float
    guild_count: int
    user_count: int
    shards: Optional[int]
    avatar_url: Optional[str] = None
    uptime_seconds: Optional[int] = None
    cog_count: int = 0

# --- Guild Schemas ---

class GuildSummary(BaseModel):
    id: str
    name: str
    icon_url: Optional[str]
    owner_id: str
    member_count: int

class GuildDetails(BaseModel):
    id: str
    name: str
    icon: Optional[str]
    owner_id: str
    member_count: int
    role_count: int
    channel_count: int

class DiscordChannel(BaseModel):
    id: str
    name: str
    type: str

class DiscordRole(BaseModel):
    id: str
    name: str
    color: int
    position: int # text, voice, category, etc.

# --- Module Configurations ---

class PrefixConfig(BaseModel):
    guild_id: int
    prefix: str

class AutomodConfig(BaseModel):
    guild_id: int
    enabled: bool
    punishments: Dict[str, str]
    ignored_roles: List[int]
    ignored_channels: List[int]
    logging_channel: Optional[int]

class TicketCategory(BaseModel):
    name: str
    emoji: Optional[str]
    staff_roles: List[int] = Field(default_factory=list)
    button_style: Optional[int] = 2 # Blurple
    discord_category_id: Optional[int] = None

class TicketEmbed(BaseModel):
    title: Optional[str]
    description: Optional[str]
    color: Optional[int] = None
    image_url: Optional[str] = None
    thumbnail_url: Optional[str] = None

class TicketConfig(BaseModel):
    guild_id: int
    panel_channel: Optional[int]
    panel_message: Optional[int]
    logging_channel: Optional[int] = None
    closed_category: Optional[int] = None
    panel_type: Optional[str] = "button"
    embed: TicketEmbed
    categories: List[TicketCategory]
    staff_roles: List[int]
    open_ticket_count: int

class LevelingEmbedStyle(BaseModel):
    color: str
    thumbnail: bool = False
    image: Optional[str] = None

class LevelRoleReward(BaseModel):
    level: int
    role_id: int

class LevelingConfig(BaseModel):
    guild_id: int
    enabled: bool
    xp_per_message: int
    cooldown: int
    level_up_channel: Optional[int]
    embed_style: LevelingEmbedStyle
    level_message: Optional[str] = None
    dm_level_up: bool = False
    ignored_channels: List[int] = []
    ignored_roles: List[int] = []
    level_role_rewards: List[LevelRoleReward] = []

class LoggingConfig(BaseModel):
    guild_id: int
    log_enabled: Dict[str, bool]
    log_channels: Dict[str, int]
    ignore_channels: List[int]
    ignore_roles: List[int]
    ignore_users: List[int]
    auto_delete_duration: Optional[int]
    message_content_mode: str = "full"

class WelcomeEmbedData(BaseModel):
    message: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    color: Optional[str] = None
    footer_text: Optional[str] = None
    footer_icon: Optional[str] = None
    author_name: Optional[str] = None
    author_icon: Optional[str] = None
    thumbnail: Optional[str] = None
    image: Optional[str] = None

class WelcomeConfig(BaseModel):
    guild_id: int
    welcome_type: Optional[str] = None
    welcome_message: Optional[str] = None
    channel_id: Optional[str] = None
    embed_data: Optional[WelcomeEmbedData] = None
    auto_delete_duration: Optional[int] = None


# These references are used by AntiNukeConfig below.  Keep the small shared
# reference models above their first use so importing the API never depends on
# Pydantic resolving an undefined forward reference.
class MemberRef(BaseModel):
    id: str
    name: str
    avatar_url: Optional[str] = None


class WhitelistUser(BaseModel):
    user_id: str
    name: Optional[str] = None
    avatar_url: Optional[str] = None
    permissions: Dict[str, bool] = Field(default_factory=dict)


class WhitelistRoleEntry(BaseModel):
    role_id: str
    name: Optional[str] = None
    color: Optional[str] = None
    permissions: Dict[str, bool] = Field(default_factory=dict)

class AntiNukeConfig(BaseModel):
    guild_id: int
    status: bool
    whitelisted_users: List[str] = Field(default_factory=list)
    whitelist: List[WhitelistUser] = Field(default_factory=list)
    whitelisted_roles: List[WhitelistRoleEntry] = Field(default_factory=list)
    extra_owners: List[MemberRef] = Field(default_factory=list)
    guild_owner_id: Optional[str] = None

class VerificationConfig(BaseModel):
    guild_id: int
    verification_channel_id: Optional[str] = None
    verified_role_id: Optional[str] = None
    log_channel_id: Optional[str] = None
    verification_method: Optional[str] = "both"
    enabled: Optional[bool] = True

class TrackingConfig(BaseModel):
    guild_id: int
    channel_id: Optional[int] = None

class TrackingUpdate(BaseModel):
    channel_id: Optional[int] = None

class J2CConfig(BaseModel):
    guild_id: str
    join_channel_id: Optional[str] = None
    control_channel_id: Optional[str] = None
    category_id: Optional[str] = None

class J2CUpdate(BaseModel):
    join_channel_id: Optional[str] = None
    control_channel_id: Optional[str] = None
    category_id: Optional[str] = None

class JoinDMConfig(BaseModel):
    guild_id: str
    message: Optional[str] = None

class JoinDMUpdate(BaseModel):
    message: Optional[str] = None

class CustomRoleConfig(BaseModel):
    guild_id: str
    staff: Optional[str] = None
    girl: Optional[str] = None
    vip: Optional[str] = None
    guest: Optional[str] = None
    frnd: Optional[str] = None
    reqrole: Optional[str] = None

class CustomRoleUpdate(BaseModel):
    staff: Optional[str] = None
    girl: Optional[str] = None
    vip: Optional[str] = None
    guest: Optional[str] = None
    frnd: Optional[str] = None
    reqrole: Optional[str] = None

class AutoReactTrigger(BaseModel):
    trigger: str
    emojis: str

class AutoReactConfig(BaseModel):
    guild_id: str
    triggers: List[AutoReactTrigger] = Field(default_factory=list)

class AutoReactUpdate(BaseModel):
    triggers: List[AutoReactTrigger]

class InvcConfig(BaseModel):
    guild_id: str
    role_id: Optional[str] = None
    enabled: bool = False

class InvcUpdate(BaseModel):
    role_id: Optional[str] = None
    enabled: Optional[bool] = None

class ReactionRoleEntry(BaseModel):
    message_id: str
    emoji: str
    role_id: str

class RRConfig(BaseModel):
    guild_id: str
    dm_enabled: bool
    roles: List[ReactionRoleEntry] = Field(default_factory=list)

class RRUpdate(BaseModel):
    dm_enabled: Optional[bool] = None
    add_role: Optional[ReactionRoleEntry] = None
    remove_role_message_id: Optional[str] = None
    remove_role_emoji: Optional[str] = None

class InviteStat(BaseModel):
    user_id: str
    total: int
    fake: int
    left: int
    rejoin: int

class InvitesLeaderboard(BaseModel):
    guild_id: str
    data: List[InviteStat]

# --- Moderation State ---

class ChannelLockStatus(BaseModel):
    id: str
    name: str
    locked: bool

class ModerationState(BaseModel):
    guild_id: str
    channels: List[ChannelLockStatus]
    locked_count: int
    unlocked_count: int

# --- Lavalink / Music ---

class LavalinkNodeStats(BaseModel):
    players: int
    playing: int
    uptime: int          # milliseconds reported by Lavalink
    memory_used: int     # bytes
    memory_allocated: int
    cpu_cores: int
    cpu_lavalink_load: float

class LavalinkGuildPlayer(BaseModel):
    connected: bool
    channel_id: Optional[str] = None
    channel: Optional[str] = None
    track: Optional[str] = None
    author: Optional[str] = None
    volume: int = 100
    paused: bool = False
    queue_length: int = 0

class LavalinkStatus(BaseModel):
    configured: bool
    connected: bool
    node: Optional[str] = None
    node_name: Optional[str] = None
    secure: bool = False
    port: Optional[int] = None
    error_category: Optional[str] = None
    nodes: List[LavalinkNodeSummary] = Field(default_factory=list)
    ping_ms: Optional[float] = None
    stats: Optional[LavalinkNodeStats] = None
    guild_player: Optional[LavalinkGuildPlayer] = None

# --- Reaction Role Panels ---

class RRPanelOption(BaseModel):
    role_id: str
    emoji: Optional[str] = None
    label: Optional[str] = None
    description: Optional[str] = None
    group: Optional[str] = None

class RRPanelSettings(BaseModel):
    policy: str = "any"
    remove_on_unreact: bool = True
    remove_reaction_on_claim: bool = False
    button_mode: str = "toggle"
    min_select: int = 0
    max_select: Optional[int] = None
    placeholder: str = "Choose your roles"
    required_role_ids: List[str] = Field(default_factory=list)
    excluded_role_ids: List[str] = Field(default_factory=list)
    max_roles: Optional[int] = None
    log_channel_id: Optional[str] = None

class RRPanelIn(BaseModel):
    channel_id: Optional[str] = None
    mode: str = "button"
    enabled: bool = True
    title: str = "Self Roles"
    description: str = ""
    color: Any = 0x5865F2
    image_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    footer_text: Optional[str] = None
    options: List[RRPanelOption] = Field(default_factory=list)
    settings: RRPanelSettings = Field(default_factory=RRPanelSettings)

class RRPanelOut(BaseModel):
    id: int
    guild_id: str
    channel_id: Optional[str] = None
    message_id: Optional[str] = None
    mode: str
    enabled: bool
    title: str
    description: str
    color: int
    image_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    footer_text: Optional[str] = None
    options: List[RRPanelOption] = Field(default_factory=list)
    settings: RRPanelSettings = Field(default_factory=RRPanelSettings)
    created_by: Optional[str] = None
    created_at: int
    updated_at: int

class RRPanelPublishIn(BaseModel):
    channel_id: Optional[str] = None

class RRPanelLogEntry(BaseModel):
    id: int
    guild_id: str
    panel_id: Optional[int] = None
    user_id: str
    role_id: str
    action: str
    mode: Optional[str] = None
    created_at: int

# --- Embed Builder ---

class EmbedFieldIn(BaseModel):
    name: str
    value: str
    inline: bool = False

class EmbedAuthorIn(BaseModel):
    name: Optional[str] = None
    icon_url: Optional[str] = None
    url: Optional[str] = None

class EmbedFooterIn(BaseModel):
    text: Optional[str] = None
    icon_url: Optional[str] = None

class EmbedDataIn(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    color: Any = None
    author: Optional[EmbedAuthorIn] = None
    thumbnail: Optional[str] = None
    image: Optional[str] = None
    footer: Optional[EmbedFooterIn] = None
    timestamp: bool = False
    fields: List[EmbedFieldIn] = Field(default_factory=list)

class EmbedTemplateIn(BaseModel):
    name: str
    embed: EmbedDataIn

class EmbedPublishIn(BaseModel):
    channel_id: str
    embed: Optional[EmbedDataIn] = None
    template_id: Optional[int] = None
    template_name: Optional[str] = None

class EmbedMessageIn(BaseModel):
    channel_id: str
    embed: EmbedDataIn

class EmbedCustomVarIn(BaseModel):
    name: str
    value: str

class EmbedScheduleIn(BaseModel):
    channel_id: str
    run_at: int  # unix seconds (UTC)
    embed: Optional[EmbedDataIn] = None
    template_id: Optional[int] = None
    template_name: Optional[str] = None

class EmbedScheduleOut(BaseModel):
    id: int
    guild_id: str
    channel_id: str
    template_id: Optional[int] = None
    embed: EmbedDataIn
    run_at: int
    status: str
    message_id: Optional[str] = None
    error: Optional[str] = None
    created_by: Optional[str] = None
    created_at: int

# --- Lavalink Diagnostics ---

class LavalinkDiagStage(BaseModel):
    name: str
    ok: bool
    detail: str = ""

class LavalinkNodeSummary(BaseModel):
    node_name: str
    host: Optional[str] = None
    port: Optional[int] = None
    secure: bool = False
    password_present: bool = False
    configured: bool = False
    reachable: bool = False
    authenticated: bool = False
    connected: Optional[bool] = None
    error_category: Optional[str] = None

class LavalinkDiagnostics(BaseModel):
    configured: bool
    node_name: str
    host: Optional[str] = None
    port: Optional[int] = None
    secure: bool
    password_present: bool
    reachable: bool
    authenticated: bool
    version: Optional[str] = None
    error_category: Optional[str] = None
    error_detail: Optional[str] = None
    stages: List[LavalinkDiagStage] = Field(default_factory=list)
    checked_at: int
    nodes: List[LavalinkNodeSummary] = Field(default_factory=list)

# --- Guild / Bot Statistics ---

class GuildStats(BaseModel):
    guild_id: str
    name: str
    owner_id: Optional[str] = None
    member_count: int
    bots: int
    humans: int
    text_channels: int
    voice_channels: int
    categories: int
    role_count: int
    boost_level: int
    boost_count: int
    created_at: Optional[str] = None
    # Bot-wide metrics
    bot_guilds: int
    bot_users: int
    bot_commands: int
    bot_latency_ms: float
    bot_uptime_seconds: int

# --- Security Overview ---

class SecurityStatus(BaseModel):
    guild_id: str
    antinuke_enabled: bool
    antinuke_whitelist_count: int
    antinuke_extraowner_count: int = 0
    automod_enabled: bool
    automod_rules: List[str] = Field(default_factory=list)
    verification_enabled: bool
    logging_events: List[str] = Field(default_factory=list)
    score: int

# --- Antinuke Whitelist / Extra Owners ---

# The 25 per-permission whitelist columns. Keep in sync with
# utils/antinuke_wl.py in the bot (single source of truth there).
WHITELIST_COLUMNS = [
    # Core destructive actions
    "ban", "unban", "kick", "prune", "botadd",
    # Server & members
    "serverup", "memup",
    # Channels
    "chcr", "chdl", "chup",
    # Roles
    "rlcr", "rlup", "rldl",
    # Mentions
    "meneve",
    # Webhooks
    "whcr", "whdl", "whup",
    # Integrations
    "intcr", "intdl",
    # Emojis
    "emocr", "emodl", "emoup",
    # Stickers
    "stickcr", "stickdl", "stickup",
]

PERMISSION_LABELS = {
    "ban": "Ban", "unban": "Unban", "kick": "Kick", "prune": "Prune",
    "botadd": "Bot Add", "serverup": "Server Update", "memup": "Member Update",
    "chcr": "Channel Create", "chdl": "Channel Delete", "chup": "Channel Update",
    "rlcr": "Role Create", "rlup": "Role Update", "rldl": "Role Delete",
    "meneve": "Mention Everyone",
    "whcr": "Webhook Create", "whdl": "Webhook Delete", "whup": "Webhook Update",
    "intcr": "Integration Create", "intdl": "Integration Delete",
    "emocr": "Emoji Create", "emodl": "Emoji Delete", "emoup": "Emoji Update",
    "stickcr": "Sticker Create", "stickdl": "Sticker Delete", "stickup": "Sticker Update",
}

class AuditEntry(BaseModel):
    action: str
    action_label: str
    executor_id: Optional[str] = None
    executor_name: Optional[str] = None
    target: Optional[str] = None
    reason: Optional[str] = None
    created_at: Optional[str] = None

class WhitelistPermissionSet(BaseModel):
    user_id: str
    permissions: Dict[str, bool]


# --- Update Schemas (Input) ---

class VerificationUpdate(BaseModel):
    verification_channel_id: Optional[str] = None
    verified_role_id: Optional[str] = None
    log_channel_id: Optional[str] = None
    verification_method: Optional[str] = None
    enabled: Optional[bool] = None

class VanityRoleSetup(BaseModel):
    vanity: str
    role_id: str
    log_channel_id: str

class AutoRoleConfig(BaseModel):
    guild_id: str
    bots: List[str]
    humans: List[str]

class AutoRoleUpdate(BaseModel):
    bots: Optional[List[str]] = None
    humans: Optional[List[str]] = None

class RoleWhitelistSet(BaseModel):
    role_id: str
    permissions: Dict[str, bool]

class AntiNukeUpdate(BaseModel):
    status: Optional[bool] = None
    add_whitelist: Optional[str] = None
    remove_whitelist: Optional[str] = None
    whitelist_set: Optional[WhitelistPermissionSet] = None
    whitelist_reset: Optional[bool] = None
    extraowner_add: Optional[str] = None
    extraowner_remove: Optional[str] = None
    extraowner_reset: Optional[bool] = None
    # Whitelisted roles
    role_whitelist_add: Optional[str] = None
    role_whitelist_remove: Optional[str] = None
    role_whitelist_set: Optional[RoleWhitelistSet] = None
    role_whitelist_reset: Optional[bool] = None


class WelcomeUpdate(BaseModel):
    welcome_type: Optional[str] = None
    welcome_message: Optional[str] = None
    channel_id: Optional[str] = None
    embed_data: Optional[WelcomeEmbedData] = None
    auto_delete_duration: Optional[int] = None

class PrefixUpdate(BaseModel):
    prefix: str

class TicketUpdate(BaseModel):
    panel_channel: Optional[int] = None
    logging_channel: Optional[int] = None
    closed_category: Optional[int] = None
    panel_type: Optional[str] = None
    embed_title: Optional[str] = None
    embed_description: Optional[str] = None
    embed_color: Optional[int] = None
    embed_image_url: Optional[str] = None
    embed_thumbnail_url: Optional[str] = None
    categories: Optional[List[TicketCategory]] = None
    staff_roles: Optional[List[int]] = None

class AutomodUpdate(BaseModel):
    enabled: Optional[bool] = None
    punishments: Optional[Dict[str, str]] = None
    ignored_roles: Optional[List[int]] = None
    ignored_channels: Optional[List[int]] = None
    logging_channel: Optional[int] = None

class LevelingUpdate(BaseModel):
    enabled: Optional[bool] = None
    xp_per_message: Optional[int] = None
    cooldown: Optional[int] = None
    level_up_channel: Optional[int] = None
    embed_color: Optional[str] = None
    level_message: Optional[str] = None
    thumbnail_enabled: Optional[bool] = None
    dm_level_up: Optional[bool] = None
    ignored_channels: Optional[List[int]] = None
    ignored_roles: Optional[List[int]] = None
    level_role_rewards: Optional[List[LevelRoleReward]] = None

class LoggingUpdate(BaseModel):
    log_enabled: Optional[Dict[str, bool]] = None
    log_channels: Optional[Dict[str, int]] = None
    message_content_mode: Optional[str] = None

class LeaderboardEntry(BaseModel):
    user_id: str
    name: str
    level: int
    xp: int

# --- Admin Schemas ---

class AdminNodeStatus(BaseModel):
    name: str
    status: str
    load: str
    icon: str # Icon identifier

class AdminStats(BaseModel):
    total_users: str
    active_servers: str
    api_latency: str
    db_size: str
    nodes: List[AdminNodeStatus]

class AdminConfig(BaseModel):
    maintenance_mode: bool
    global_notification: Optional[str] = None

class AdminConfigUpdate(BaseModel):
    maintenance_mode: Optional[bool] = None
    global_notification: Optional[str] = None
