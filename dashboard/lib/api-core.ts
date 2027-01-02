/**
 * Nylia-CV2 AIO With Dashboard
 * Copyright 2026 Nylia Devs. All Rights Reserved
 */


import { 
  BotInfo, 
  BotStatus, 
  GuildSummary, 
  GuildDetails,
  PrefixConfig, 
  AutomodConfig, 
  TicketConfig, 
  LevelingConfig, 
  LoggingConfig,
  PrefixUpdate,
  AutomodUpdate,
  LevelingUpdate,
  LoggingUpdate,
  LeaderboardEntry,
  DiscordChannel,
  DiscordRole,
  AutoRoleConfig,
  AutoRoleUpdate,
  ModerationState,
  LavalinkStatus,
  LavalinkDiagnostics,
  RRPanel,
  EmbedTemplate,
  EmbedPublication,
  EmbedSchedule,
  EmbedVariableItem,
  GuildStats,
  SecurityStatus,
  AdminStats,
  AdminConfig,
  AdminConfigUpdate,
  OwnerGuildRow,
  OwnerOverview,
  AuditEntryRow
} from "@/types/api";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

export function createApi(getAccessToken: () => Promise<string | null>) {
  // Coalesce identical in-flight GETs only. This is deliberately not a data
  // cache: responses are discarded as soon as the request settles.
  const inFlightGets = new Map<string, Promise<unknown>>();

  async function request<T>(
    endpoint: string,
    options: RequestInit & { next?: { revalidate?: number | false; tags?: string[] } } = {}
  ): Promise<T> {
    const url = `${BASE_URL}${endpoint}`;
    
    const headers = new Headers(options.headers);

    const accessToken = await getAccessToken();
    if (!accessToken) {
      throw new ApiError(401, "Your Discord session has expired. Please sign in again.");
    }
    headers.set("Authorization", `Bearer ${accessToken}`);
    headers.set("Content-Type", "application/json");

    const method = (options.method || "GET").toUpperCase();
    const canShareRequest = method === "GET" && !options.signal;
    const requestKey = JSON.stringify([accessToken, url]);
    if (canShareRequest) {
      const existingRequest = inFlightGets.get(requestKey);
      if (existingRequest) return existingRequest as Promise<T>;
    }

    const performRequest = async (): Promise<T> => {
      try {
        const response = await fetch(url, {
          ...options,
          headers,
          // Never cache mutation responses or persist GET data. This keeps
          // dashboard values fresh while allowing only active GETs to coalesce.
          next: options.next || { revalidate: 0 },
        });

        if (!response.ok) {
          let errorData;
          try {
            errorData = await response.json();
          } catch {
            errorData = { detail: "An unknown error occurred" };
          }
          console.error(`[API HTTP Error] Status ${response.status} for ${url}:`, errorData);
          throw new ApiError(response.status, errorData.detail || response.statusText);
        }

        return response.json();
      } catch (error) {
        console.error(`[API Network/Fetch Error] Failed to fetch ${url}:`, error);
        throw error;
      }
    };

    if (!canShareRequest) return performRequest();

    const requestPromise = performRequest();
    inFlightGets.set(requestKey, requestPromise);
    try {
      return await requestPromise;
    } finally {
      if (inFlightGets.get(requestKey) === requestPromise) {
        inFlightGets.delete(requestKey);
      }
    }
  }

  return {
      // Bot 
    getBotStatus: () => request<BotStatus>("/bot/status"),
    getBotInfo: () => request<BotInfo>("/bot/info"),

    // Guilds
    listGuilds: () => request<GuildSummary[]>("/guilds/"),
    getGuildDetails: (guildId: string) => request<GuildDetails>(`/guilds/${guildId}`),
    getChannels: (guildId: string) => request<DiscordChannel[]>(`/guilds/${guildId}/channels`),
    getRoles: (guildId: string) => request<DiscordRole[]>(`/guilds/${guildId}/roles`),
    
    // Module Configs
    getPrefix: (guildId: string) => request<PrefixConfig>(`/guilds/${guildId}/prefix`),
    updatePrefix: (guildId: string, prefix: string) => 
      request<{ status: string; new_prefix: string }>(`/guilds/${guildId}/prefix`, {
        method: "POST",
        body: JSON.stringify({ prefix }),
      }),

    getAutomod: (guildId: string) => request<AutomodConfig>(`/guilds/${guildId}/automod`),
    updateAutomod: (guildId: string, data: Partial<AutomodConfig>) => 
      request<{ status: string }>(`/guilds/${guildId}/automod`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),

    getTickets: (guildId: string) => request<TicketConfig>(`/guilds/${guildId}/tickets`),
    updateTickets: (guildId: string, data: any) => 
      request<{ status: string }>(`/guilds/${guildId}/tickets`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),
    
    getLeveling: (guildId: string) => request<LevelingConfig>(`/guilds/${guildId}/leveling`),
    updateLeveling: (guildId: string, data: any) => 
      request<{ status: string }>(`/guilds/${guildId}/leveling`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),

    getLogging: (guildId: string) => request<LoggingConfig>(`/guilds/${guildId}/logging`),
    updateLogging: (guildId: string, data: any) => 
      request<{ status: string }>(`/guilds/${guildId}/logging`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),
    getLoggingStatus: (guildId: string) => request<any>(`/guilds/${guildId}/logging/status`),
    testLogging: (guildId: string, category?: string) =>
      request<any>(`/guilds/${guildId}/logging/test`, {
        method: "POST",
        body: JSON.stringify(category ? { category } : {}),
      }),
    createLoggingChannels: (guildId: string) =>
      request<any>(`/guilds/${guildId}/logging/create-channels`, { method: "POST" }),
    getLoggingHistory: (guildId: string, limit = 15) =>
      request<any>(`/guilds/${guildId}/logging/history?limit=${limit}`),
    retryLogging: (guildId: string) =>
      request<any>(`/guilds/${guildId}/logging/retry-failed`, {
        method: "POST",
        body: JSON.stringify({ limit: 20 }),
      }),

    getLeaderboard: (guildId: string) => request<LeaderboardEntry[]>(`/guilds/${guildId}/leveling/leaderboard`),

    getWelcome: (guildId: string) => request<any>(`/guilds/${guildId}/welcome`),
    updateWelcome: (guildId: string, data: any) => 
      request<{ status: string }>(`/guilds/${guildId}/welcome`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),

    getAntiNuke: (guildId: string) => request<any>(`/guilds/${guildId}/antinuke`),
    updateAntiNuke: (guildId: string, data: any) => 
      request<{ status: string }>(`/guilds/${guildId}/antinuke`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),
    getMembers: (guildId: string, q?: string, limit = 25) =>
      request<any[]>(
        `/guilds/${guildId}/members?limit=${limit}${q ? `&q=${encodeURIComponent(q)}` : ""}`
      ),
    getAudit: (guildId: string, limit = 30) =>
      request<any[]>(`/guilds/${guildId}/security/audit?limit=${limit}`),

    getVerification: (guildId: string) => request<any>(`/guilds/${guildId}/verification`),
    updateVerification: (guildId: string, data: any) => 
      request<{ status: string }>(`/guilds/${guildId}/verification`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),

    getVanityRoles: (guildId: string) => request<any[]>(`/guilds/${guildId}/vanityroles`),
    addVanityRole: (guildId: string, data: any) =>
      request<{ status: string }>(`/guilds/${guildId}/vanityroles`, {
        method: "POST",
        body: JSON.stringify(data),
      }),
    deleteVanityRole: (guildId: string, vanity: string) =>
      request<{ status: string }>(`/guilds/${guildId}/vanityroles/${vanity}`, {
        method: "DELETE",
      }),

    getAutoRole: (guildId: string) => request<AutoRoleConfig>(`/guilds/${guildId}/autorole`),
    updateAutoRole: (guildId: string, data: AutoRoleUpdate) =>
      request<{ status: string }>(`/guilds/${guildId}/autorole`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),

    getTracking: (guildId: string) => request<any>(`/guilds/${guildId}/tracking`),
    updateTracking: (guildId: string, data: any) =>
      request<{ status: string }>(`/guilds/${guildId}/tracking`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),

    getJ2C: (guildId: string) => request<any>(`/guilds/${guildId}/j2c`),
    updateJ2C: (guildId: string, data: any) =>
      request<{ status: string }>(`/guilds/${guildId}/j2c`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),

    getJoinDM: (guildId: string) => request<any>(`/guilds/${guildId}/joindm`),
    updateJoinDM: (guildId: string, data: any) =>
      request<{ status: string }>(`/guilds/${guildId}/joindm`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),

    getCustomRoles: (guildId: string) => request<any>(`/guilds/${guildId}/customroles`),
    updateCustomRoles: (guildId: string, data: any) =>
      request<{ status: string }>(`/guilds/${guildId}/customroles`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),

    getAutoReact: (guildId: string) => request<any>(`/guilds/${guildId}/autoreact`),
    updateAutoReact: (guildId: string, data: any) =>
      request<{ status: string }>(`/guilds/${guildId}/autoreact`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),

    getInvcRole: (guildId: string) => request<any>(`/guilds/${guildId}/invcrole`),
    updateInvcRole: (guildId: string, data: any) =>
      request<{ status: string }>(`/guilds/${guildId}/invcrole`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),

    getRR: (guildId: string) => request<any>(`/guilds/${guildId}/reactionroles`),
    updateRR: (guildId: string, data: any) =>
      request<{ status: string }>(`/guilds/${guildId}/reactionroles`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),
    getInvites: (guildId: string) => request<any>(`/guilds/${guildId}/invites`),
    updateInvites: (guildId: string, data: any) =>
      request<{ status: string }>(`/guilds/${guildId}/invites`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),

    // Moderation (channel lockdown)
    getModeration: (guildId: string) => request<ModerationState>(`/guilds/${guildId}/moderation`),
    lockChannel: (guildId: string, channelId: string) =>
      request<{ status: string; locked: boolean }>(`/guilds/${guildId}/moderation/channel/${channelId}/lock`, {
        method: "POST",
      }),
    unlockChannel: (guildId: string, channelId: string) =>
      request<{ status: string; locked: boolean }>(`/guilds/${guildId}/moderation/channel/${channelId}/unlock`, {
        method: "POST",
      }),

    // Lavalink (node monitoring)
    getLavalink: (guildId: string) => request<LavalinkStatus>(`/guilds/${guildId}/lavalink`),

    // Guild + bot statistics
    getGuildStats: (guildId: string) => request<GuildStats>(`/guilds/${guildId}/stats`),

    // Security overview (aggregate read)
    getSecurity: (guildId: string) => request<SecurityStatus>(`/guilds/${guildId}/security`),

    // Admin
    getAdminStats: () => request<AdminStats>("/admin/stats"),
    getAdminConfig: () => request<AdminConfig>("/admin/config"),
    updateAdminConfig: (data: AdminConfigUpdate) => 
      request<{ status: string }>("/admin/config", {
        method: "PATCH",
        body: JSON.stringify(data),
      }),

    // Per-guild command controls (enforced by the bot) + config audit history
    getCommandControls: (guildId: string) =>
      request<{ guild_id: string; controls: Array<{ qualified_name: string; enabled: boolean; allowed_roles: string[]; allowed_channels: string[]; cooldown_seconds: number | null; updated_by: string | null; updated_at: string | null }> }>(`/guilds/${guildId}/command-controls`),
    setCommandControl: (guildId: string, qualifiedName: string, data: { enabled?: boolean; allowed_roles?: string[]; allowed_channels?: string[]; cooldown_seconds?: number | null }) =>
      request<{ status: string }>(`/guilds/${guildId}/command-controls/${encodeURIComponent(qualifiedName)}`, {
        method: "PUT",
        body: JSON.stringify(data),
      }),
    deleteCommandControl: (guildId: string, qualifiedName: string) =>
      request<{ status: string }>(`/guilds/${guildId}/command-controls/${encodeURIComponent(qualifiedName)}`, {
        method: "DELETE",
      }),
    // Role management (hierarchy + bot Manage Roles enforced server-side)
    createRole: (guildId: string, data: { name: string; color?: number; permissions?: number; hoist?: boolean; mentionable?: boolean }) =>
      request<{ id: string; name: string; color: number; position: number }>(`/guilds/${guildId}/roles`, {
        method: "POST",
        body: JSON.stringify(data),
      }),
    updateRole: (guildId: string, roleId: string, data: { name?: string; color?: number; permissions?: number; hoist?: boolean; mentionable?: boolean }) =>
      request<{ id: string; name: string; color: number; position: number }>(`/guilds/${guildId}/roles/${roleId}`, {
        method: "PATCH",
        body: JSON.stringify(data),
      }),
    deleteRole: (guildId: string, roleId: string) =>
      request<{ status: string }>(`/guilds/${guildId}/roles/${roleId}`, { method: "DELETE" }),
    createRoleBackup: (guildId: string) =>
      request<{ id: number; guild_id: string; role_count: number }>(`/guilds/${guildId}/roles/backup`, { method: "POST" }),
    listRoleBackups: (guildId: string) =>
      request<{ guild_id: string; backups: Array<{ id: number; created_by: string | null; created_at: string | null; role_count: number }> }>(`/guilds/${guildId}/roles/backups`),
    restoreRoleBackup: (guildId: string, backupId: number, roleNames?: string[]) =>
      request<{ created: Array<{ name: string; id: string }>; skipped_existing: string[]; failed: Array<{ name: string; error: string }> }>(
        `/guilds/${guildId}/roles/backups/${backupId}/restore`,
        { method: "POST", body: JSON.stringify({ role_names: roleNames ?? null }) },
      ),
    // Extended automation (events, honeypot, role guard/links, bump, pin-on-join, nickname)
    getAutomation: (guildId: string) =>
      request<{ guild_id: string; config: any; bump_last_ts: number | null }>(`/guilds/${guildId}/automation`),
    updateAutomation: (guildId: string, config: any) =>
      request<{ status: string }>(`/guilds/${guildId}/automation`, { method: "PATCH", body: JSON.stringify({ config }) }),
    testAutomation: (guildId: string, kind: string, channelId?: string) =>
      request<{ status: string; message_id: string; channel_id: string }>(`/guilds/${guildId}/automation/test`, {
        method: "POST", body: JSON.stringify({ kind, channel_id: channelId ?? null }),
      }),
    getAutomationIncidents: (guildId: string, limit = 100) =>
      request<Array<{ id: number; kind: string; actor_id: string | null; target_id: string | null; detail: string | null; created_at: string | null }>>(
        `/guilds/${guildId}/automation/incidents?limit=${limit}`,
      ),
    listPartnerships: (guildId: string) => request<any[]>(`/guilds/${guildId}/partnerships`),
    createPartnership: (guildId: string, data: { name: string; invite_url: string; notes?: string; verified?: boolean }) =>
      request<{ id: number; status: string }>(`/guilds/${guildId}/partnerships`, { method: "POST", body: JSON.stringify(data) }),
    deletePartnership: (guildId: string, id: number) =>
      request<{ status: string }>(`/guilds/${guildId}/partnerships/${id}`, { method: "DELETE" }),
    getStarboard: (guildId: string) => request<any>(`/guilds/${guildId}/starboard`),
    updateStarboard: (guildId: string, data: { channel_id?: string | null; threshold?: number; enabled?: boolean }) =>
      request<{ status: string }>(`/guilds/${guildId}/starboard`, { method: "PATCH", body: JSON.stringify(data) }),
    listGiveaways: (guildId: string) => request<any[]>(`/guilds/${guildId}/giveaways`),
    createGiveaway: (guildId: string, data: any) =>
      request<any>(`/guilds/${guildId}/giveaways`, { method: "POST", body: JSON.stringify(data) }),
    endGiveaway: (guildId: string, messageId: string) =>
      request<any>(`/guilds/${guildId}/giveaways/${messageId}/end`, { method: "POST" }),
    rerollGiveaway: (guildId: string, messageId: string) =>
      request<any>(`/guilds/${guildId}/giveaways/${messageId}/reroll`, { method: "POST" }),
    cancelGiveaway: (guildId: string, messageId: string) =>
      request<any>(`/guilds/${guildId}/giveaways/${messageId}`, { method: "DELETE" }),
    exportLeveling: (guildId: string) => request<any>(`/guilds/${guildId}/leveling/export`),
    resetLeveling: (guildId: string, data: { user_id?: string; confirm: boolean }) =>
      request<any>(`/guilds/${guildId}/leveling/reset`, { method: "POST", body: JSON.stringify(data) }),
    moveRolePosition: (guildId: string, roleId: string, position: number) =>
      request<any>(`/guilds/${guildId}/roles/${roleId}/position`, { method: "POST", body: JSON.stringify({ position }) }),
    publishTicketPanel: (guildId: string) =>
      request<any>(`/guilds/${guildId}/tickets/publish`, { method: "POST" }),
    publishReactionRolePanel: (guildId: string, data: any) =>
      request<any>(`/guilds/${guildId}/reactionroles/publish`, { method: "POST", body: JSON.stringify(data) }),
    // Reaction-role panels (persisted; reaction/button/select modes)
    getRRPanels: (guildId: string) =>
      request<{ guild_id: string; dm_enabled: boolean; legacy_roles: any[]; panels: RRPanel[] }>(`/guilds/${guildId}/rr/panels`),
    createRRPanel: (guildId: string, data: any) =>
      request<RRPanel>(`/guilds/${guildId}/rr/panels`, { method: "POST", body: JSON.stringify(data) }),
    updateRRPanel: (guildId: string, panelId: number, data: any) =>
      request<RRPanel>(`/guilds/${guildId}/rr/panels/${panelId}`, { method: "PATCH", body: JSON.stringify(data) }),
    deleteRRPanel: (guildId: string, panelId: number, deleteMessage = false) =>
      request<{ status: string }>(`/guilds/${guildId}/rr/panels/${panelId}?delete_message=${deleteMessage}`, { method: "DELETE" }),
    duplicateRRPanel: (guildId: string, panelId: number) =>
      request<RRPanel>(`/guilds/${guildId}/rr/panels/${panelId}/duplicate`, { method: "POST" }),
    publishRRPanel: (guildId: string, panelId: number, channelId?: string | null) =>
      request<{ status: string; panel_id: number; message_id: string; channel_id: string }>(
        `/guilds/${guildId}/rr/panels/${panelId}/publish`,
        { method: "POST", body: JSON.stringify({ channel_id: channelId ?? null }) },
      ),
    unpublishRRPanel: (guildId: string, panelId: number, deleteMessage = true) =>
      request<{ status: string }>(`/guilds/${guildId}/rr/panels/${panelId}/unpublish?delete_message=${deleteMessage}`, { method: "POST" }),
    getRRPanelLogs: (guildId: string, panelId: number) =>
      request<{ guild_id: string; panel_id: number; logs: any[] }>(`/guilds/${guildId}/rr/panels/${panelId}/logs`),
    // Embed builder
    getEmbedTemplates: (guildId: string) =>
      request<{ guild_id: string; builtin: EmbedTemplate[]; custom: EmbedTemplate[] }>(`/guilds/${guildId}/embeds/templates`),
    createEmbedTemplate: (guildId: string, data: { name: string; embed: any }) =>
      request<EmbedTemplate>(`/guilds/${guildId}/embeds/templates`, { method: "POST", body: JSON.stringify(data) }),
    updateEmbedTemplate: (guildId: string, templateId: number, data: { name: string; embed: any }) =>
      request<EmbedTemplate>(`/guilds/${guildId}/embeds/templates/${templateId}`, { method: "PATCH", body: JSON.stringify(data) }),
    deleteEmbedTemplate: (guildId: string, templateId: number) =>
      request<{ status: string }>(`/guilds/${guildId}/embeds/templates/${templateId}`, { method: "DELETE" }),
    duplicateEmbedTemplate: (guildId: string, templateId: number) =>
      request<EmbedTemplate>(`/guilds/${guildId}/embeds/templates/${templateId}/duplicate`, { method: "POST" }),
    publishEmbed: (guildId: string, data: { channel_id: string; embed?: any; template_id?: number | null; template_name?: string | null }) =>
      request<{ status: string; message_id: string; channel_id: string; publication_id: number }>(
        `/guilds/${guildId}/embeds/publish`, { method: "POST", body: JSON.stringify(data) }),
    getEmbedPublications: (guildId: string) =>
      request<{ guild_id: string; publications: EmbedPublication[] }>(`/guilds/${guildId}/embeds/publications`),
    getEmbedVariables: (guildId: string) =>
      request<{ guild_id: string; catalog: EmbedVariableItem[]; custom: Array<{ name: string; value: string }>; filters: string[]; conditionals: string }>(`/guilds/${guildId}/embeds/variables`),
    upsertCustomVariable: (guildId: string, data: { name: string; value: string }) =>
      request<{ status: string; name: string; value: string }>(`/guilds/${guildId}/embeds/variables/custom`, { method: "POST", body: JSON.stringify(data) }),
    deleteCustomVariable: (guildId: string, name: string) =>
      request<{ status: string }>(`/guilds/${guildId}/embeds/variables/custom/${encodeURIComponent(name)}`, { method: "DELETE" }),
    createEmbedSchedule: (guildId: string, data: { channel_id: string; run_at: number; embed?: any; template_id?: number | null; template_name?: string | null }) =>
      request<EmbedSchedule>(`/guilds/${guildId}/embeds/schedules`, { method: "POST", body: JSON.stringify(data) }),
    listEmbedSchedules: (guildId: string) =>
      request<{ guild_id: string; schedules: EmbedSchedule[] }>(`/guilds/${guildId}/embeds/schedules`),
    cancelEmbedSchedule: (guildId: string, scheduleId: number) =>
      request<{ status: string }>(`/guilds/${guildId}/embeds/schedules/${scheduleId}`, { method: "DELETE" }),
    editEmbedMessage: (guildId: string, messageId: string, data: { channel_id: string; embed: any }) =>
      request<{ status: string; message_id: string; channel_id: string }>(
        `/guilds/${guildId}/embeds/messages/${messageId}`, { method: "PATCH", body: JSON.stringify(data) }),
    deleteEmbedMessage: (guildId: string, messageId: string, channelId: string) =>
      request<{ status: string }>(`/guilds/${guildId}/embeds/messages/${messageId}`, {
        method: "DELETE", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ channel_id: channelId }),
      }),
    getLavalinkDiagnostics: (guildId: string) =>
      request<LavalinkDiagnostics>(`/guilds/${guildId}/lavalink/diagnostics`),
    getGuildAuditLogs: (guildId: string, limit = 100, module?: string) =>
      request<{ guild_id: string; total: number; entries: AuditEntryRow[] }>(
        `/guilds/${guildId}/audit-logs?limit=${limit}${module ? `&module=${encodeURIComponent(module)}` : ""}`,
      ),

    // Owner Control Center (bot-owner allowlist enforced server-side)
    getOwnerGuilds: () => request<{ total: number; owner_ids_configured: number; guilds: OwnerGuildRow[] }>("/admin/owner/guilds"),
    getOwnerOverview: () => request<OwnerOverview>("/admin/owner/overview"),
    getOwnerAudit: () => request<{ total: number; entries: AuditEntryRow[] }>("/admin/owner/audit"),
  };
}

