/**
 * ╔══════════════════════════════════════════════════════════════════╗
 * ║                                                                  ║
 * ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
 * ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
 * ║   ░▀▀▀░▀▀▀░▀▀░░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
 * ║                                                                  ║
 * ║           © 2026 Nylia Devs — All Rights Reserved               ║
 * ║                                                                  ║
 * ║   discord  ──  https://discord.gg/TWtY6JDnVr                      ║
 * ║   youtube  ──  https://youtube.com/@NYLIADevs                   ║
 * ║   github   ──  https://github.com/RayExo                        ║
 * ║                                                                  ║
 * ╚══════════════════════════════════════════════════════════════════╝
 */

export interface BotInfo {
  name: string;
  id: number | string | null;
  guilds: number;
  users: number;
  commands: number;
  latency: string;
  avatar_url?: string | null;
  cog_count?: number;
  uptime_seconds?: number | null;
}

export interface BotStatus {
  user: string;
  id: number | string | null;
  latency: number;
  guild_count: number;
  user_count: number;
  shards: number | null;
  avatar_url?: string | null;
  uptime_seconds?: number | null;
  cog_count?: number;
}

export interface CommandParameter {
  name: string;
  type: string;
  required: boolean;
}

export interface CommandCooldown {
  rate: number;
  per_seconds: number;
  bucket: string;
}

export interface RegistryCommand {
  id: string;
  name: string;
  qualified_name: string;
  category: string;
  module: string;
  cog: string | null;
  command_type: "hybrid" | "hybrid_group" | "prefix" | "prefix_group" | "slash" | "slash_group";
  prefix_available: boolean;
  slash_available: boolean;
  aliases: string[];
  description: string;
  usage_prefix: string | null;
  usage_slash: string | null;
  parameters: CommandParameter[];
  permissions: string[];
  bot_permissions: string[];
  owner_only: boolean;
  cooldown: CommandCooldown | null;
  parent_command: string | null;
  subcommands: string[];
  is_subcommand: boolean;
  is_slash: boolean;
  hidden: boolean;
  enabled: boolean;
  examples: string[];
  related: string[];
}

export interface RegistryCounts {
  total_unique: number;
  prefix: number;
  slash_available: number;
  slash_top_level: number;
  hybrid: number;
  prefix_only: number;
  slash_only: number;
  subcommands: number;
  aliases: number;
  hidden: number;
  owner_only: number;
  cogs: number;
  duplicates_skipped: number;
}

export interface RegistryCog {
  name: string;
  command_count: number;
  commands: string[];
}

export interface CommandRegistry {
  total: number;
  slash_count: number;
  counts: RegistryCounts;
  categories: Record<string, number>;
  cogs: RegistryCog[];
  commands: RegistryCommand[];
}

export interface OwnerGuildRow {
  id: string;
  name: string;
  icon_url: string | null;
  owner_id: string | null;
  members: number;
  channels: number;
  roles: number;
  boosts: number;
  locale: string | null;
  bot_permissions: string | null;
}

export interface OwnerOverview {
  bot: {
    name: string | null;
    id: string | null;
    avatar_url: string | null;
    latency_ms: number | null;
    uptime_seconds: number | null;
    guild_count: number;
    user_count: number;
    cog_count: number;
    prefix_command_count: number;
    slash_top_level_count: number;
  };
  guilds: OwnerGuildRow[];
  cogs: string[];
}

export interface AuditEntryRow {
  actor_id: string | null;
  action: string;
  detail: string | null;
  created_at: string | null;
}

export interface GuildSummary {
  id: number;
  name: string;
  icon_url: string | null;
  owner_id: number;
  member_count: number;
}

export interface GuildDetails {
  id: number;
  name: string;
  icon: string | null;
  owner_id: number;
  member_count: number;
  role_count: number;
  channel_count: number;
}

export interface PrefixConfig {
  guild_id: number;
  prefix: string;
}

export interface AutomodConfig {
  guild_id: number;
  enabled: boolean;
  punishments: Record<string, string>;
  ignored_roles: number[];
  ignored_channels: number[];
  logging_channel: number | null;
}

export interface TicketCategory {
  name: string;
  emoji: string | null;
  staff_roles: number[];
  button_style?: number;
  discord_category_id?: string | null;
}

export interface TicketEmbed {
  title: string | null;
  description: string | null;
  color?: number | null;
  image_url?: string | null;
  thumbnail_url?: string | null;
}

export interface TicketConfig {
  guild_id: string;
  panel_channel: string | null;
  panel_message: string | null;
  logging_channel?: string | null;
  closed_category?: string | null;
  panel_type?: string;
  embed: TicketEmbed;
  categories: TicketCategory[];
  staff_roles: number[];
  open_ticket_count: number;
}

export interface LevelingEmbedStyle {
  color: string;
  thumbnail: boolean;
  image: string | null;
}

export interface LevelRoleReward {
  level: number;
  role_id: number;
}

export interface LevelingConfig {
  guild_id: number;
  enabled: boolean;
  xp_per_message: number;
  cooldown: number;
  level_up_channel: number | null;
  embed_style: LevelingEmbedStyle;
  level_message?: string | null;
  dm_level_up?: boolean;
  ignored_channels?: number[];
  ignored_roles?: number[];
  level_role_rewards?: LevelRoleReward[];
}

export interface LoggingConfig {
  guild_id: number;
  log_enabled: Record<string, boolean>;
  log_channels: Record<string, number>;
  ignore_channels: number[];
  ignore_roles: number[];
  ignore_users: number[];
  auto_delete_duration: number | null;
  message_content_mode?: string;
}

// Update Request Types
export interface PrefixUpdate {
  prefix: string;
}

export interface AutomodUpdate {
  enabled?: boolean;
  punishments?: Record<string, string>;
  ignored_roles?: number[];
  ignored_channels?: number[];
  logging_channel?: number;
}

export interface LevelingUpdate {
  enabled?: boolean;
  xp_per_message?: number;
  cooldown?: number;
  level_up_channel?: number;
  embed_color?: string;
}

export interface LoggingUpdate {
  log_enabled?: Record<string, boolean>;
  log_channels?: Record<string, number>;
}

export interface LeaderboardEntry {
  user_id: number;
  name: string;
  level: number;
  xp: number;
}

export interface DiscordChannel {
  id: string;
  name: string;
  type: string;
}

export interface DiscordRole {
  id: string;
  name: string;
  color: number;
  position: number;
}

export interface TicketUpdate {
  panel_channel?: string | null;
  logging_channel?: string | null;
  closed_category?: string | null;
  panel_type?: string;
  embed_title?: string | null;
  embed_description?: string | null;
  embed_color?: number | null;
  embed_image_url?: string | null;
  embed_thumbnail_url?: string | null;
  categories?: TicketCategory[];
}

export interface WelcomeEmbedData {
  message?: string | null;
  title?: string | null;
  description?: string | null;
  color?: string | null;
  footer_text?: string | null;
  footer_icon?: string | null;
  author_name?: string | null;
  author_icon?: string | null;
  thumbnail?: string | null;
  image?: string | null;
}

export interface WelcomeConfig {
  guild_id: number;
  welcome_type?: string | null;
  welcome_message?: string | null;
  channel_id?: string | null;
  embed_data?: WelcomeEmbedData | null;
  auto_delete_duration?: number | null;
}

export interface WelcomeUpdate {
  welcome_type?: string | null;
  welcome_message?: string | null;
  channel_id?: number | null;
  embed_data?: WelcomeEmbedData | null;
  auto_delete_duration?: number | null;
}

export type WhitelistPermissions = {
  ban: boolean;
  unban: boolean;
  kick: boolean;
  prune: boolean;
  botadd: boolean;
  serverup: boolean;
  memup: boolean;
  chcr: boolean;
  chdl: boolean;
  chup: boolean;
  rlcr: boolean;
  rlup: boolean;
  rldl: boolean;
  meneve: boolean;
  whcr: boolean;
  whdl: boolean;
  whup: boolean;
  intcr: boolean;
  intdl: boolean;
  emocr: boolean;
  emodl: boolean;
  emoup: boolean;
  stickcr: boolean;
  stickdl: boolean;
  stickup: boolean;
};

export interface MemberRef {
  id: string;
  name: string;
  avatar_url?: string | null;
}

export interface WhitelistUser {
  user_id: string;
  name?: string | null;
  avatar_url?: string | null;
  permissions: Partial<WhitelistPermissions> & Record<string, boolean>;
}

export interface WhitelistRoleEntry {
  role_id: string;
  name?: string | null;
  color?: string | null;
  permissions: Partial<WhitelistPermissions> & Record<string, boolean>;
}

export interface AuditEntry {
  action: string;
  action_label: string;
  executor_id?: string | null;
  executor_name?: string | null;
  target?: string | null;
  reason?: string | null;
  created_at?: string | null;
}

export interface AntiNukeConfig {
  guild_id: number;
  status: boolean;
  whitelisted_users?: string[];
  whitelist?: WhitelistUser[];
  whitelisted_roles?: WhitelistRoleEntry[];
  extra_owners?: MemberRef[];
  guild_owner_id?: string | null;
}

export interface AntiNukeUpdate {
  status?: boolean;
  add_whitelist?: string;
  remove_whitelist?: string;
  whitelist_set?: { user_id: string; permissions: Record<string, boolean> };
  whitelist_reset?: boolean;
  extraowner_add?: string;
  extraowner_remove?: string;
  extraowner_reset?: boolean;
  role_whitelist_add?: string;
  role_whitelist_remove?: string;
  role_whitelist_set?: { role_id: string; permissions: Record<string, boolean> };
  role_whitelist_reset?: boolean;
}

export interface VerificationConfig {
  guild_id: number;
  verification_channel_id: string | null;
  verified_role_id: string | null;
  log_channel_id: string | null;
  verification_method: string;
  enabled: boolean;
}

export interface VerificationUpdate {
  verification_channel_id?: string | null;
  verified_role_id?: string | null;
  log_channel_id?: string | null;
  verification_method?: string | null;
  enabled?: boolean | null;
}

export interface VanityRoleSetup {
  vanity: string;
  role_id: string;
  log_channel_id: string;
}

export interface AutoRoleConfig {
  guild_id: string;
  bots: string[];
  humans: string[];
}

export interface AutoRoleUpdate {
  bots?: string[];
  humans?: string[];
}

export interface AdminNodeStatus {
  name: string;
  status: string;
  load: string;
  icon: string;
}

export interface AdminStats {
  total_users: string;
  active_servers: string;
  api_latency: string;
  db_size: string;
  nodes: AdminNodeStatus[];
}

export interface AdminConfig {
  maintenance_mode: boolean;
  global_notification: string | null;
}

export interface AdminConfigUpdate {
  maintenance_mode?: boolean;
  global_notification?: string | null;
}

export interface ChannelLockStatus {
  id: string;
  name: string;
  locked: boolean;
}

export interface ModerationState {
  guild_id: string;
  channels: ChannelLockStatus[];
  locked_count: number;
  unlocked_count: number;
}

export interface LavalinkNodeStats {
  players: number;
  playing: number;
  uptime: number;
  memory_used: number;
  memory_allocated: number;
  cpu_cores: number;
  cpu_lavalink_load: number;
}

export interface LavalinkGuildPlayer {
  connected: boolean;
  channel_id?: string | null;
  channel?: string | null;
  track?: string | null;
  author?: string | null;
  volume: number;
  paused: boolean;
  queue_length: number;
}

export interface LavalinkNodeSummary {
  node_name: string;
  host?: string | null;
  port?: number | null;
  secure?: boolean;
  password_present?: boolean;
  configured?: boolean;
  reachable?: boolean;
  authenticated?: boolean;
  connected?: boolean | null;
  error_category?: string | null;
}

export interface LavalinkStatus {
  configured: boolean;
  connected: boolean;
  node?: string | null;
  node_name?: string | null;
  secure?: boolean;
  port?: number | null;
  error_category?: string | null;
  nodes?: LavalinkNodeSummary[];
  ping_ms?: number | null;
  stats?: LavalinkNodeStats | null;
  guild_player?: LavalinkGuildPlayer | null;
}

export interface LavalinkDiagStage {
  name: string;
  ok: boolean;
  detail: string;
}

export interface LavalinkDiagnostics {
  configured: boolean;
  node_name: string;
  host?: string | null;
  port?: number | null;
  secure: boolean;
  password_present: boolean;
  reachable: boolean;
  authenticated: boolean;
  version?: string | null;
  error_category?: string | null;
  error_detail?: string | null;
  stages: LavalinkDiagStage[];
  checked_at: number;
  nodes?: LavalinkNodeSummary[];
}

export interface RRPanelOption {
  role_id: string;
  emoji?: string | null;
  label?: string | null;
  description?: string | null;
  group?: string | null;
}

export interface RRPanelSettings {
  policy: string;
  remove_on_unreact: boolean;
  remove_reaction_on_claim: boolean;
  button_mode: string;
  min_select: number;
  max_select?: number | null;
  placeholder: string;
  required_role_ids: string[];
  excluded_role_ids: string[];
  max_roles?: number | null;
  log_channel_id?: string | null;
}

export interface RRPanel {
  id: number;
  guild_id: string;
  channel_id?: string | null;
  message_id?: string | null;
  mode: string;
  enabled: boolean;
  title: string;
  description: string;
  color: number;
  image_url?: string | null;
  thumbnail_url?: string | null;
  footer_text?: string | null;
  options: RRPanelOption[];
  settings: RRPanelSettings;
  created_by?: string | null;
  created_at: number;
  updated_at: number;
}

export interface EmbedFieldData {
  name: string;
  value: string;
  inline?: boolean;
}

export interface EmbedData {
  title?: string | null;
  description?: string | null;
  color?: number | string | null;
  author?: { name?: string | null; icon_url?: string | null; url?: string | null } | null;
  thumbnail?: string | null;
  image?: string | null;
  footer?: { text?: string | null; icon_url?: string | null } | null;
  timestamp?: boolean;
  fields?: EmbedFieldData[];
}

export interface EmbedTemplate {
  id: number | null;
  guild_id?: string;
  name: string;
  builtin?: boolean;
  embed: EmbedData;
  created_by?: string | null;
  created_at?: number;
  updated_at?: number;
}

export interface EmbedVariableItem {
  name: string;
  description: string;
  category: string;
}

export interface EmbedSchedule {
  id: number;
  guild_id: string;
  channel_id: string;
  template_id?: number | null;
  embed: EmbedData;
  run_at: number;
  status: string;
  message_id?: string | null;
  error?: string | null;
  created_by?: string | null;
  created_at: number;
}

export interface EmbedPublication {
  id: number;
  guild_id: string;
  channel_id: string;
  message_id?: string | null;
  template_id?: number | null;
  embed: EmbedData;
  created_by?: string | null;
  created_at: number;
}

export interface GuildStats {
  guild_id: string;
  name: string;
  owner_id?: string | null;
  member_count: number;
  bots: number;
  humans: number;
  text_channels: number;
  voice_channels: number;
  categories: number;
  role_count: number;
  boost_level: number;
  boost_count: number;
  created_at?: string | null;
  bot_guilds: number;
  bot_users: number;
  bot_commands: number;
  bot_latency_ms: number;
  bot_uptime_seconds: number;
}

export interface SecurityStatus {
  guild_id: string;
  antinuke_enabled: boolean;
  antinuke_whitelist_count: number;
  antinuke_extraowner_count: number;
  automod_enabled: boolean;
  automod_rules: string[];
  verification_enabled: boolean;
  logging_events: string[];
  score: number;
}
