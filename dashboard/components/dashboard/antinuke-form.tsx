/**
 * ╔══════════════════════════════════════════════════════════════════╗
 * ║                                                                  ║
 * ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
 * ║   ░█░░░█░█░█░█░█░▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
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

"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ShieldAlert,
  Server,
  User,
  Settings,
  RefreshCcw,
  MessageSquare,
  Plus,
  Trash2,
  ShieldCheck,
  Crown,
  Search,
  ChevronDown,
  ChevronRight,
  X,
  Hash,
  Users,
  Eye,
  RotateCcw,
  KeyRound,
  Lock,
  Shield,
  ListChecks
} from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import { AntiNukeConfig, DiscordRole, MemberRef, WhitelistRoleEntry, WhitelistUser } from "@/types/api";

/** Keep this registry aligned with bot/utils/antinuke_wl.py. */
const PERMISSION_GROUPS: { title: string; items: { id: string; label: string; desc: string }[] }[] = [
  {
    title: "Member Actions",
    items: [
      { id: "ban", label: "Ban", desc: "Safe from ban punishment" },
      { id: "unban", label: "Unban", desc: "Safe from unban punishment" },
      { id: "kick", label: "Kick", desc: "Safe from kick punishment" },
      { id: "prune", label: "Prune", desc: "Safe from prune punishment" },
      { id: "botadd", label: "Bot Add", desc: "Can add bots without action" },
    ],
  },
  {
    title: "Server",
    items: [
      { id: "serverup", label: "Server Update", desc: "Can edit icon / name / vanity" },
      { id: "memup", label: "Member Update", desc: "Can edit members (nick, roles)" },
    ],
  },
  {
    title: "Channels",
    items: [
      { id: "chcr", label: "Channel Create", desc: "Can create channels without action" },
      { id: "chdl", label: "Channel Delete", desc: "Can delete channels without action" },
      { id: "chup", label: "Channel Update", desc: "Can edit channels without action" },
    ],
  },
  {
    title: "Roles",
    items: [
      { id: "rlcr", label: "Role Create", desc: "Can create roles without action" },
      { id: "rlup", label: "Role Update", desc: "Can edit roles without action" },
      { id: "rldl", label: "Role Delete", desc: "Can delete roles without action" },
    ],
  },
  {
    title: "Webhooks & Integrations",
    items: [
      { id: "meneve", label: "Mention Everyone", desc: "Can @everyone without action" },
      { id: "whcr", label: "Webhook Create", desc: "Can create webhooks without action" },
      { id: "whdl", label: "Webhook Delete", desc: "Can delete webhooks without action" },
      { id: "whup", label: "Webhook Update", desc: "Can update webhooks without action" },
      { id: "intcr", label: "Integration Create", desc: "Can create integrations without action" },
      { id: "intdl", label: "Integration Delete", desc: "Can delete integrations without action" },
    ],
  },
  {
    title: "Emojis & Stickers",
    items: [
      { id: "emocr", label: "Emoji Create", desc: "Can create emojis without action" },
      { id: "emodl", label: "Emoji Delete", desc: "Can delete emojis without action" },
      { id: "emoup", label: "Emoji Update", desc: "Can update emojis without action" },
      { id: "stickcr", label: "Sticker Create", desc: "Can create stickers without action" },
      { id: "stickdl", label: "Sticker Delete", desc: "Can delete stickers without action" },
      { id: "stickup", label: "Sticker Update", desc: "Can update stickers without action" },
    ],
  },
];

const ALL_PERMISSIONS = PERMISSION_GROUPS.flatMap((g) => g.items.map((i) => i.id));

interface AntiNukeFormProps {
  initialConfig: AntiNukeConfig;
  guildId: string;
}

/** Member search picker with debounce over /members */
function MemberPicker({ guildId, pickLabel, onPick }: { guildId: string; pickLabel: string; onPick: (m: MemberRef) => void }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<MemberRef[]>([]);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const boxRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open || query.trim().length === 0) {
      setResults([]);
      return;
    }
    const t = setTimeout(async () => {
      setLoading(true);
      try {
        const found = await api.getMembers(guildId, query.trim(), 10);
        setResults(found || []);
      } catch {
        setResults([]);
      } finally {
        setLoading(false);
      }
    }, 250);
    return () => clearTimeout(t);
  }, [query, open, guildId]);

  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  const pickId = (id: string) => {
    if (!/^\d{17,20}$/.test(id)) {
      toast.error('Enter a valid Discord User ID (a 17-20 digit number)');
      return;
    }
    onPick({ id, name: id });
    setQuery("");
    setResults([]);
  };

  return (
    <div ref={boxRef} className="relative">
      <div className="flex gap-2">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
          <Input
            placeholder="Search members or paste a User ID..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onFocus={() => setOpen(true)}
            className="bg-slate-900/50 pl-9"
          />
        </div>
        <Button variant="secondary" onClick={() => pickId(query.trim())} disabled={loading} title={`Add by raw ID`}>
          <Hash className="h-5 w-5" />
        </Button>
      </div>

      {open && (query.trim().length > 0) && (
        <div className="absolute z-30 mt-2 w-full rounded-2xl border border-slate-800 bg-[#10182B] shadow-2xl overflow-hidden">
          {loading ? (
            <p className="text-xs text-slate-500 text-center py-4">Searching members...</p>
          ) : results.length === 0 ? (
            <p className="text-xs text-slate-500 text-center py-4">No members found — use the ID button to add a raw User ID.</p>
          ) : (
            results.map((m) => (
              <button
                key={m.id}
                onClick={() => { onPick(m); setQuery(""); setOpen(false); }}
                className="w-full flex items-center gap-3 px-4 py-2.5 hover:bg-slate-800/40 transition-colors text-left"
              >
                {m.avatar_url ? (
                  <img src={m.avatar_url} alt="" className="h-8 w-8 rounded-full" />
                ) : (
                  <div className="h-8 w-8 rounded-full bg-slate-800 flex items-center justify-center"><User className="h-4 w-4 text-slate-400" /></div>
                )}
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-semibold text-white truncate">{m.name}</p>
                  <p className="text-[10px] text-slate-500 font-mono">{m.id}</p>
                </div>
                <span className="text-xs font-bold text-primary">{pickLabel}</span>
              </button>
            ))
          )}
        </div>
      )}
    </div>
  );
}

function RolePicker({ guildId, onPick }: { guildId: string; onPick: (role: DiscordRole) => void }) {
  const [roles, setRoles] = useState<DiscordRole[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    api.getRoles(guildId).then((items) => {
      if (!cancelled) setRoles((items || []).filter((role) => role.name !== "@everyone"));
    }).catch(() => toast.error("Could not load server roles")).finally(() => {
      if (!cancelled) setLoading(false);
    });
    return () => { cancelled = true; };
  }, [guildId]);

  return (
    <select
      defaultValue=""
      disabled={loading}
      onChange={(event) => {
        const role = roles.find((item) => item.id === event.target.value);
        if (role) onPick(role);
        event.currentTarget.value = "";
      }}
      className="h-10 w-full rounded-xl border border-slate-800 bg-slate-900/70 px-3 text-sm text-slate-200 outline-none focus:border-primary"
    >
      <option value="">{loading ? "Loading roles..." : "Select a server role"}</option>
      {roles.map((role) => (
        <option key={role.id} value={role.id}>
          {role.name} ({role.id})
        </option>
      ))}
    </select>
  );
}

function Avatar({ user, size = "h-9 w-9" }: { user: { name?: string | null; avatar_url?: string | null }; size?: string }) {
  if (user.avatar_url) return <img src={user.avatar_url} alt="" className={cn(size, "rounded-full")} />;
  return (
    <div className={cn(size, "rounded-full bg-slate-800 flex items-center justify-center")}>
      <User className="h-4 w-4 text-slate-400" />
    </div>
  );
}

export function AntiNukeForm({ initialConfig, guildId }: AntiNukeFormProps) {
  const [config, setConfig] = useState<AntiNukeConfig>(initialConfig);
  const [whitelist, setWhitelist] = useState<WhitelistUser[]>(initialConfig.whitelist || []);
  const [roleWhitelist, setRoleWhitelist] = useState<WhitelistRoleEntry[]>(initialConfig.whitelisted_roles || []);
  const [extraOwners, setExtraOwners] = useState<MemberRef[]>(initialConfig.extra_owners || []);
  const [busyIds, setBusyIds] = useState<string[]>([]);
  const [expanded, setExpanded] = useState<string | null>(null);
  const [confirmingResetWl, setConfirmingResetWl] = useState(false);
  const [confirmingResetEo, setConfirmingResetEo] = useState(false);
  const [pickerMode, setPickerMode] = useState<null | "wl" | "eo">(null);
  const [rolePickerOpen, setRolePickerOpen] = useState(false);
  const [expandedRole, setExpandedRole] = useState<string | null>(null);

  const busy = (id: string) => busyIds.includes(id);
  const mark = (id: string, on: boolean) => setBusyIds((prev) => on ? [...prev, id] : prev.filter(x => x !== id));

  /* ---------- master switch ---------- */
  const handleToggleStatus = async (val: boolean) => {
    setConfig((c) => ({ ...c, status: val }));
    mark("master", true);
    try {
      await api.updateAntiNuke(guildId, { status: val });
      toast.success(val ? "Anti-Nuke enabled" : "Anti-Nuke disabled");
    } catch (err) {
      setConfig((c) => ({ ...c, status: !val }));
      toast.error("Failed to update Anti-Nuke status");
      console.error(err);
    } finally {
      mark("master", false);
    }
  };

  /* ---------- extra owners ---------- */
  const addExtraOwner = async (m: MemberRef) => {
    if (m.id === config.guild_owner_id) {
      toast.error("The Server Owner already has supreme control — pick a different member");
      return;
    }
    if (extraOwners.some((o) => o.id === m.id)) {
      toast.info("Already an extra owner");
      return;
    }
    mark(`eo-${m.id}`, true);
    try {
      await api.updateAntiNuke(guildId, { extraowner_add: m.id });
      // server stores a single slot: replace the local list
      setExtraOwners([{ id: m.id, name: m.name, avatar_url: m.avatar_url }]);
      setPickerMode(null);
      toast.success(`${m.name === m.id ? "User" : m.name} set as Extra Owner`);
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || "Failed to set Extra Owner");
      console.error(err);
    } finally {
      mark(`eo-${m.id}`, false);
    }
  };

  const removeExtraOwner = async (id: string) => {
    mark(`eo-${id}`, true);
    try {
      await api.updateAntiNuke(guildId, { extraowner_remove: id });
      setExtraOwners(extraOwners.filter((o) => o.id !== id));
      toast.success("Extra Owner removed");
    } catch {
      toast.error("Failed to remove Extra Owner");
    } finally {
      mark(`eo-${id}`, false);
    }
  };

  const resetExtraOwners = async () => {
    mark("eo-reset", true);
    try {
      await api.updateAntiNuke(guildId, { extraowner_reset: true });
      setExtraOwners([]);
      setConfirmingResetEo(false);
      toast.success("Extra Owners reset");
    } catch {
      toast.error("Failed to reset Extra Owners");
    } finally {
      mark("eo-reset", false);
    }
  };

  /* ---------- whitelist ---------- */
  const addWhitelist = async (m: MemberRef) => {
    if (whitelist.some((w) => w.user_id === m.id)) {
      toast.info("User is already whitelisted");
      return;
    }
    mark(`wl-${m.id}`, true);
    try {
      // create the row with one enabled permission so the entry exists; user can expand to adjust
      await api.updateAntiNuke(guildId, { whitelist_set: { user_id: m.id, permissions: { ban: true } } });
      setWhitelist([
        ...whitelist,
        {
          user_id: m.id,
          name: m.name,
          avatar_url: m.avatar_url,
          permissions: Object.fromEntries(ALL_PERMISSIONS.map((p) => [p, p === "ban"])),
        },
      ]);
      setExpanded(m.id);
      setPickerMode(null);
      toast.success(`${m.name === m.id ? "User" : m.name} whitelisted — now pick their permissions`, { description: "A permission must be enabled for the user to be exempt from that punishment." });
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || "Failed to whitelist user");
      console.error(err);
    } finally {
      mark(`wl-${m.id}`, false);
    }
  };

  const applyEntryPermissions = async (
    userId: string,
    perms: Record<string, boolean>,
    localList = whitelist,
    optLabel?: string
  ) => {
    mark(`wl-${userId}`, true);
    try {
      await api.updateAntiNuke(guildId, { whitelist_set: { user_id: userId, permissions: perms } });
      setWhitelist(localList.map((w) => (w.user_id === userId ? { ...w, permissions: { ...perms } } : w)));
      if (optLabel) toast.success(optLabel);
      return true;
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || "Failed to update whitelist permissions");
      console.error(err);
      return false;
    } finally {
      mark(`wl-${userId}`, false);
    }
  };

  const togglePermission = async (userId: string, perm: string, val: boolean) => {
    const entry = whitelist.find((w) => w.user_id === userId);
    if (!entry) return;
    const next = { ...entry.permissions, [perm]: val };
    await applyEntryPermissions(userId, next, whitelist, `${val ? "Allowed" : "Revoked"}: ${PERMISSION_GROUPS.flatMap((g) => g.items).find((i) => i.id === perm)?.label ?? perm}`);
  };

  const grantRevokeAll = async (userId: string, grant: boolean) => {
    const entry = whitelist.find((w) => w.user_id === userId);
    if (!entry) return;
    const next = Object.fromEntries(ALL_PERMISSIONS.map((p) => [p, grant]));
    await applyEntryPermissions(
      userId,
      next,
      whitelist,
      grant ? "All permissions granted" : "All permissions revoked"
    );
  };

  const removeWhitelist = async (userId: string) => {
    mark(`wl-${userId}`, true);
    try {
      await api.updateAntiNuke(guildId, { remove_whitelist: userId });
      setWhitelist(whitelist.filter((w) => w.user_id !== userId));
      toast.success("User removed from whitelist");
    } catch {
      toast.error("Failed to remove user from whitelist");
    } finally {
      mark(`wl-${userId}`, false);
    }
  };

  const resetWhitelist = async () => {
    mark("wl-reset", true);
    try {
      await api.updateAntiNuke(guildId, { whitelist_reset: true });
      setWhitelist([]);
      setExpanded(null);
      setConfirmingResetWl(false);
      toast.success("Whitelist reset");
    } catch {
      toast.error("Failed to reset whitelist");
    } finally {
      mark("wl-reset", false);
    }
  };

  /* ---------- role whitelist ---------- */
  const addRoleWhitelist = async (role: DiscordRole) => {
    if (roleWhitelist.some((entry) => entry.role_id === role.id)) {
      toast.info("Role is already whitelisted");
      return;
    }
    mark(`role-${role.id}`, true);
    try {
      await api.updateAntiNuke(guildId, { role_whitelist_add: role.id });
      setRoleWhitelist((current) => [...current, {
        role_id: role.id,
        name: role.name,
        color: `#${role.color.toString(16).padStart(6, "0")}`,
        permissions: Object.fromEntries(ALL_PERMISSIONS.map((permission) => [permission, true])),
      }]);
      setExpandedRole(role.id);
      setRolePickerOpen(false);
      toast.success(`@${role.name} added to the role whitelist`);
    } catch (err: any) {
      toast.error(err?.message || "Failed to whitelist role");
    } finally {
      mark(`role-${role.id}`, false);
    }
  };

  const applyRolePermissions = async (roleId: string, permissions: Record<string, boolean>, message?: string) => {
    mark(`role-${roleId}`, true);
    try {
      await api.updateAntiNuke(guildId, { role_whitelist_set: { role_id: roleId, permissions } });
      setRoleWhitelist((current) => current.map((entry) => entry.role_id === roleId ? { ...entry, permissions } : entry));
      if (message) toast.success(message);
    } catch (err: any) {
      toast.error(err?.message || "Failed to update role permissions");
    } finally {
      mark(`role-${roleId}`, false);
    }
  };

  const removeRoleWhitelist = async (roleId: string) => {
    mark(`role-${roleId}`, true);
    try {
      await api.updateAntiNuke(guildId, { role_whitelist_remove: roleId });
      setRoleWhitelist((current) => current.filter((entry) => entry.role_id !== roleId));
      setExpandedRole(null);
      toast.success("Role removed from whitelist");
    } catch (err: any) {
      toast.error(err?.message || "Failed to remove role");
    } finally {
      mark(`role-${roleId}`, false);
    }
  };

  const resetRoleWhitelist = async () => {
    mark("role-reset", true);
    try {
      await api.updateAntiNuke(guildId, { role_whitelist_reset: true });
      setRoleWhitelist([]);
      setExpandedRole(null);
      toast.success("Role whitelist reset");
    } catch (err: any) {
      toast.error(err?.message || "Failed to reset role whitelist");
    } finally {
      mark("role-reset", false);
    }
  };

  const totalGrants = useMemo(
    () => whitelist.reduce((acc, w) => acc + Object.values(w.permissions || {}).filter(Boolean).length, 0),
    [whitelist]
  );
  const totalRoleGrants = useMemo(
    () => roleWhitelist.reduce((acc, role) => acc + Object.values(role.permissions || {}).filter(Boolean).length, 0),
    [roleWhitelist]
  );

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
      <div className="lg:col-span-3 space-y-6">
        {/* Master control */}
        <div className="bg-[#141B2D] border border-slate-800 rounded-3xl overflow-hidden shadow-xl">
          <div className="p-8 space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <h3 className="text-sm font-black uppercase text-slate-500 tracking-widest flex items-center gap-2">
                  <Lock className="h-4 w-4" /> Master Control
                </h3>
                <p className="text-xs text-slate-500 mt-1 max-w-md">
                  Automatically detects and takes action against nukes, mass-destructions, and rogue admins.
                </p>
              </div>
              <div className="flex items-center gap-3">
                {busy("master") && <RefreshCcw className="h-4 w-4 animate-spin text-slate-400" />}
                <span className={cn("text-xs font-black uppercase tracking-wider", config.status ? "text-emerald-500" : "text-slate-500")}>
                  {config.status ? "Active" : "Inactive"}
                </span>
                <Switch checked={config.status} onCheckedChange={handleToggleStatus} />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {[
                { icon: User, t: "Rogue Admins", d: "Bans admins whose actions exceed their trust" },
                { icon: Server, d: "Icon, name & vanity edits reverted", t: "Server Tampering" },
                { icon: MessageSquare, t: "Channel Nukes", d: "Mass channel wipes intercepted" },
                { icon: Settings, t: "Role Tampering", d: "Role create / delete / edits watched" },
              ].map((f) => (
                <div key={f.t} className={cn("flex items-start gap-3 p-4 rounded-2xl border bg-slate-900/30", config.status ? "border-slate-800" : "border-slate-900 opacity-50")}>
                  <div className={cn("h-9 w-9 rounded-xl flex items-center justify-center shrink-0", config.status ? "bg-primary/15 text-primary" : "bg-slate-800 text-slate-600")}>
                    <f.icon className="h-4 w-4" />
                  </div>
                  <div>
                    <p className="text-sm font-bold text-white">{f.t}</p>
                    <p className="text-[11px] text-slate-500">{f.d}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Role whitelist */}
          <div className="bg-[#141B2D] border border-slate-800 rounded-3xl overflow-hidden shadow-xl">
            <div className="p-8">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
                <div>
                  <h3 className="text-sm font-black uppercase text-slate-500 tracking-widest flex items-center gap-2">
                    <ListChecks className="h-4 w-4 text-sky-400" /> Role whitelist
                  </h3>
                  <p className="text-xs text-slate-500 mt-1 max-w-lg">
                    Trust every member with a role while keeping the same per-action control as user whitelists.
                  </p>
                </div>
                {roleWhitelist.length > 0 && (
                  <Button size="sm" variant="ghost" className="text-slate-400 hover:text-red-400" onClick={resetRoleWhitelist} disabled={busy("role-reset")}>
                    <RotateCcw className="h-4 w-4" /> Reset roles
                  </Button>
                )}
              </div>

              {rolePickerOpen ? (
                <div className="space-y-3">
                  <RolePicker guildId={guildId} onPick={addRoleWhitelist} />
                  <Button variant="ghost" size="sm" onClick={() => setRolePickerOpen(false)} className="text-slate-500">
                    <X className="h-4 w-4" /> Done adding
                  </Button>
                </div>
              ) : (
                <Button variant="secondary" size="sm" onClick={() => setRolePickerOpen(true)} className="mb-2">
                  <Plus className="h-4 w-4" /> Whitelist a role
                </Button>
              )}

              <div className="space-y-3 mt-4">
                {roleWhitelist.length === 0 ? (
                  !rolePickerOpen && <p className="text-xs text-slate-500 italic text-center py-4">No whitelisted roles</p>
                ) : roleWhitelist.map((entry) => {
                  const isOpen = expandedRole === entry.role_id;
                  const grants = Object.values(entry.permissions || {}).filter(Boolean).length;
                  return (
                    <div key={entry.role_id} className="rounded-2xl border border-slate-800/60 bg-slate-900/30 overflow-hidden">
                      <button onClick={() => setExpandedRole(isOpen ? null : entry.role_id)} className="w-full flex items-center justify-between p-3.5 hover:bg-slate-800/20 transition-colors text-left">
                        <div className="flex items-center gap-3 min-w-0">
                          <div className="h-9 w-9 rounded-full flex items-center justify-center" style={{ backgroundColor: `${entry.color || "#64748b"}33`, color: entry.color || "#94a3b8" }}>
                            <Shield className="h-4 w-4" />
                          </div>
                          <div className="min-w-0">
                            <p className="text-sm font-semibold text-white truncate">@{entry.name || "Unknown role"}</p>
                            <p className="text-[10px] text-slate-500 font-mono">{entry.role_id}</p>
                          </div>
                          <span className={cn("ml-2 text-[10px] font-black uppercase px-2 py-0.5 rounded-md shrink-0", grants > 0 ? "bg-sky-400/10 text-sky-400" : "bg-slate-800 text-slate-500")}>
                            {grants}/{ALL_PERMISSIONS.length} allowed
                          </span>
                        </div>
                        {isOpen ? <ChevronDown className="h-4 w-4 text-slate-500 shrink-0" /> : <ChevronRight className="h-4 w-4 text-slate-500 shrink-0" />}
                      </button>

                      {isOpen && (
                        <div className="px-5 pb-5 pt-2 border-t border-slate-800/60 space-y-5">
                          <div className="flex flex-wrap items-center justify-between gap-3 pt-3">
                            <div className="flex items-center gap-2">
                              {busy(`role-${entry.role_id}`) && <RefreshCcw className="h-3.5 w-3.5 animate-spin text-slate-500" />}
                              <span className="text-[10px] font-black uppercase text-slate-500 tracking-widest">Role permissions</span>
                            </div>
                            <div className="flex gap-2">
                              <Button size="sm" variant="secondary" disabled={busy(`role-${entry.role_id}`)} onClick={() => applyRolePermissions(entry.role_id, Object.fromEntries(ALL_PERMISSIONS.map((permission) => [permission, true])), "All role permissions granted")}>
                                <ShieldCheck className="h-3.5 w-3.5" /> Grant all
                              </Button>
                              <Button size="sm" variant="ghost" disabled={busy(`role-${entry.role_id}`)} onClick={() => applyRolePermissions(entry.role_id, Object.fromEntries(ALL_PERMISSIONS.map((permission) => [permission, false])), "All role permissions revoked")}>
                                <X className="h-3.5 w-3.5" /> Revoke all
                              </Button>
                              <Button size="sm" variant="ghost" disabled={busy(`role-${entry.role_id}`)} onClick={() => removeRoleWhitelist(entry.role_id)} className="text-red-400 hover:text-red-300 hover:bg-red-400/10">
                                <Trash2 className="h-3.5 w-3.5" /> Remove
                              </Button>
                            </div>
                          </div>
                          {PERMISSION_GROUPS.map((group) => (
                            <div key={group.title}>
                              <p className="text-[10px] font-black uppercase text-slate-600 tracking-widest mb-2">{group.title}</p>
                              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                                {group.items.map((item) => {
                                  const on = !!(entry.permissions || {})[item.id];
                                  return (
                                    <div key={item.id} className="flex items-center justify-between gap-3 px-3.5 py-2.5 rounded-xl bg-slate-900/50 border border-slate-800/50">
                                      <div className="min-w-0"><p className="text-xs font-bold text-slate-200">{item.label}</p><p className="text-[10px] text-slate-500 truncate">{item.desc}</p></div>
                                      <Switch checked={on} onCheckedChange={(value) => applyRolePermissions(entry.role_id, { ...entry.permissions, [item.id]: value })} disabled={busy(`role-${entry.role_id}`)} />
                                    </div>
                                  );
                                })}
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
      </div>

        {/* Extra Owners */}
        <div className="bg-[#141B2D] border border-slate-800 rounded-3xl overflow-hidden shadow-xl">
          <div className="p-8">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
              <div>
                <h3 className="text-sm font-black uppercase text-slate-500 tracking-widest flex items-center gap-2">
                  <Crown className="h-4 w-4 text-amber-400" /> Extra Owners
                </h3>
                <p className="text-xs text-slate-500 mt-1 max-w-lg">
                  Trusted administrators your server owner can delegate supreme control to. Intended to keep your highest permission tier safe.
                </p>
              </div>
              {extraOwners.length > 0 && (
                confirmingResetEo ? (
                  <div className="flex items-center gap-2">
                    <Button size="sm" variant="destructive" onClick={resetExtraOwners} disabled={busy("eo-reset")}>
                      <RotateCcw className="h-4 w-4" /> Confirm reset
                    </Button>
                    <Button size="sm" variant="ghost" onClick={() => setConfirmingResetEo(false)}>Cancel</Button>
                  </div>
                ) : (
                  <Button size="sm" variant="ghost" className="text-slate-400 hover:text-red-400" onClick={() => setConfirmingResetEo(true)}>
                    <RotateCcw className="h-4 w-4" /> Reset
                  </Button>
                )
              )}
            </div>

            {pickerMode === "eo" ? (
              <div className="space-y-3">
                <MemberPicker guildId={guildId} pickLabel="Set Owner" onPick={addExtraOwner} />
                <Button variant="ghost" size="sm" onClick={() => setPickerMode(null)} className="text-slate-500">
                  <X className="h-4 w-4" /> Done adding
                </Button>
              </div>
            ) : (
              <Button variant="secondary" size="sm" onClick={() => setPickerMode("eo")} className="mb-2">
                <Plus className="h-4 w-4" /> Add Extra Owner
              </Button>
            )}

            <div className="space-y-2 mt-4">
              {config.guild_owner_id && (
                <div className="flex items-center justify-between p-3 rounded-xl bg-amber-400/5 border border-amber-400/20">
                  <div className="flex items-center gap-3">
                    <div className="h-9 w-9 rounded-full bg-amber-400/10 flex items-center justify-center">
                      <Crown className="h-4 w-4 text-amber-400" />
                    </div>
                    <div>
                      <p className="text-sm font-semibold text-white flex items-center gap-2">
                        Server Owner
                        <span className="text-[9px] font-black uppercase bg-amber-400/15 text-amber-400 px-1.5 py-0.5 rounded-md">Supreme</span>
                      </p>
                      <p className="text-[10px] text-slate-500 font-mono">{config.guild_owner_id}</p>
                    </div>
                  </div>
                  <span className="text-[10px] font-black uppercase text-amber-400/80">Permanent</span>
                </div>
              )}

              {extraOwners.length === 0 ? (
                pickerMode !== "eo" && (
                  <p className="text-xs text-slate-500 italic text-center py-4">
                    No Extra Owners set. Add one for your most trusted admin — they are immune from punishment like the owner.
                  </p>
                )
              ) : (
                extraOwners.map((o) => (
                  <div key={o.id} className="flex items-center justify-between p-3 rounded-xl bg-slate-900/30 border border-slate-800/50">
                    <div className="flex items-center gap-3 min-w-0">
                      <Avatar user={o} />
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-white truncate">{o.name === o.id ? "Unknown user" : o.name}</p>
                        <p className="text-[10px] text-slate-500 font-mono">{o.id}</p>
                      </div>
                    </div>
                    <Button
                      variant="ghost" size="sm" disabled={busy(`eo-${o.id}`)}
                      onClick={() => removeExtraOwner(o.id)}
                      className="text-red-400 hover:text-red-300 hover:bg-red-400/10 h-8 w-8 p-0 shrink-0"
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Whitelist */}
        <div className="bg-[#141B2D] border border-slate-800 rounded-3xl overflow-hidden shadow-xl">
          <div className="p-8">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
              <div>
                <h3 className="text-sm font-black uppercase text-slate-500 tracking-widest flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-emerald-500" /> Whitelist
                </h3>
                <p className="text-xs text-slate-500 mt-1 max-w-lg">
                  Grant specific users exemptions per punishment category — down to individual permissions like Ban, Channel Delete, or Mention Everyone.
                </p>
              </div>
              {whitelist.length > 0 && (
                confirmingResetWl ? (
                  <div className="flex items-center gap-2">
                    <Button size="sm" variant="destructive" onClick={resetWhitelist} disabled={busy("wl-reset")}>
                      <RotateCcw className="h-4 w-4" /> Confirm reset ({whitelist.length})
                    </Button>
                    <Button size="sm" variant="ghost" onClick={() => setConfirmingResetWl(false)}>Cancel</Button>
                  </div>
                ) : (
                  <Button size="sm" variant="ghost" className="text-slate-400 hover:text-red-400" onClick={() => setConfirmingResetWl(true)}>
                    <RotateCcw className="h-4 w-4" /> Reset whitelist
                  </Button>
                )
              )}
            </div>

            {pickerMode === "wl" ? (
              <div className="space-y-3">
                <MemberPicker guildId={guildId} pickLabel="Whitelist" onPick={addWhitelist} />
                <Button variant="ghost" size="sm" onClick={() => setPickerMode(null)} className="text-slate-500">
                  <X className="h-4 w-4" /> Done adding
                </Button>
              </div>
            ) : (
              <Button variant="secondary" size="sm" onClick={() => setPickerMode("wl")} className="mb-2">
                <Plus className="h-4 w-4" /> Whitelist a user
              </Button>
            )}

            <div className="space-y-3 mt-4">
              {whitelist.length === 0 ? (
                pickerMode !== "wl" && (
                  <div className="text-center py-8 border border-dashed border-slate-800 rounded-2xl">
                    <Users className="h-10 w-10 text-slate-700 mx-auto mb-3" />
                    <p className="text-sm text-slate-400 font-semibold">No whitelisted users</p>
                    <p className="text-xs text-slate-500 mt-1 max-w-xs mx-auto">
                      Whitelist members you trust to perform specific actions without triggering Anti-Nuke.
                    </p>
                  </div>
                )
              ) : (
                whitelist.map((entry) => {
                  const isOpen = expanded === entry.user_id;
                  const grants = Object.values(entry.permissions || {}).filter(Boolean).length;
                  return (
                    <div key={entry.user_id} className="rounded-2xl border border-slate-800/60 bg-slate-900/30 overflow-hidden">
                      <button
                        onClick={() => setExpanded(isOpen ? null : entry.user_id)}
                        className="w-full flex items-center justify-between p-3.5 hover:bg-slate-800/20 transition-colors text-left"
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          <Avatar user={entry} />
                          <div className="min-w-0">
                            <p className="text-sm font-semibold text-white truncate">
                              {entry.name === entry.user_id || !entry.name ? "Unknown user" : entry.name}
                            </p>
                            <p className="text-[10px] text-slate-500 font-mono">{entry.user_id}</p>
                          </div>
                          <span className={cn(
                            "ml-2 text-[10px] font-black uppercase px-2 py-0.5 rounded-md shrink-0",
                            grants > 0 ? "bg-emerald-400/10 text-emerald-400" : "bg-slate-800 text-slate-500"
                          )}>
                            {grants}/{ALL_PERMISSIONS.length} allowed
                          </span>
                        </div>
                        {isOpen ? <ChevronDown className="h-4 w-4 text-slate-500 shrink-0" /> : <ChevronRight className="h-4 w-4 text-slate-500 shrink-0" />}
                      </button>

                      {isOpen && (
                        <div className="px-5 pb-5 pt-2 border-t border-slate-800/60 space-y-5">
                          <div className="flex flex-wrap items-center justify-between gap-3 pt-3">
                            <div className="flex items-center gap-2">
                              {busy(`wl-${entry.user_id}`) && <RefreshCcw className="h-3.5 w-3.5 animate-spin text-slate-500" />}
                              <span className="text-[10px] font-black uppercase text-slate-500 tracking-widest">Permissions</span>
                            </div>
                            <div className="flex gap-2">
                              <Button size="sm" variant="secondary" onClick={() => grantRevokeAll(entry.user_id, true)} disabled={busy(`wl-${entry.user_id}`)}>
                                <ShieldCheck className="h-3.5 w-3.5" /> Grant all
                              </Button>
                              <Button size="sm" variant="ghost" onClick={() => grantRevokeAll(entry.user_id, false)} disabled={busy(`wl-${entry.user_id}`)} className="text-slate-400">
                                <X className="h-3.5 w-3.5" /> Revoke all
                              </Button>
                              <Button size="sm" variant="ghost" onClick={() => removeWhitelist(entry.user_id)} disabled={busy(`wl-${entry.user_id}`)} className="text-red-400 hover:text-red-300 hover:bg-red-400/10">
                                <Trash2 className="h-3.5 w-3.5" /> Remove
                              </Button>
                            </div>
                          </div>

                          {PERMISSION_GROUPS.map((group) => (
                            <div key={group.title}>
                              <p className="text-[10px] font-black uppercase text-slate-600 tracking-widest mb-2">{group.title}</p>
                              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                                {group.items.map((item) => {
                                  const on = !!(entry.permissions || {})[item.id];
                                  return (
                                    <div key={item.id} className="flex items-center justify-between gap-3 px-3.5 py-2.5 rounded-xl bg-slate-900/50 border border-slate-800/50">
                                      <div className="min-w-0">
                                        <p className="text-xs font-bold text-slate-200">{item.label}</p>
                                        <p className="text-[10px] text-slate-500 truncate">{item.desc}</p>
                                      </div>
                                      <Switch
                                        checked={on}
                                        onCheckedChange={(v) => togglePermission(entry.user_id, item.id, v)}
                                        disabled={busy(`wl-${entry.user_id}`)}
                                      />
                                    </div>
                                  );
                                })}
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Sidebar */}
      <div className="space-y-6">
        <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-6">
          <h3 className="text-sm font-black uppercase text-slate-500 tracking-widest mb-4 flex items-center gap-2">
            <Eye className="h-4 w-4" /> Trust Summary
          </h3>
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs text-slate-400">Extra Owners</span>
              <span className="text-sm font-bold text-white">{extraOwners.length}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-xs text-slate-400">Whitelisted users</span>
              <span className="text-sm font-bold text-white">{whitelist.length}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-xs text-slate-400">Whitelisted roles</span>
              <span className="text-sm font-bold text-white">{roleWhitelist.length}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-xs text-slate-400">Permission grants</span>
              <span className="text-sm font-bold text-white">{totalGrants + totalRoleGrants}</span>
            </div>
            <div className="pt-3 border-t border-slate-800">
              <p className={cn("text-xs leading-relaxed", totalGrants + totalRoleGrants > 5 ? "text-amber-400" : "text-slate-500")}>
                {totalGrants + totalRoleGrants > 5
                  ? "Many grants are active. Each whitelisted permission is a bypass for that punishment — only grant what you truly need."
                  : "Keep whitelist minimal: every grant is a bypass of a punishment."}
              </p>
            </div>
          </div>
        </div>

        <div className="bg-gradient-to-br from-red-500/10 to-transparent border border-red-500/20 rounded-3xl p-6 relative overflow-hidden group">
          <div className="absolute -right-4 -top-4 opacity-[0.03] group-hover:scale-110 transition-transform">
            <ShieldAlert className="h-32 w-32 text-red-500" />
          </div>
          <h3 className="text-sm font-bold text-red-400 mb-2">Maximum Protection</h3>
          <p className="text-xs text-slate-400 leading-relaxed mb-4">
            Automatically detects and takes action if an extra-owner or whitelisted user betrays your trust. Punishments are fixed to instant Ban — make sure the bot&apos;s role is at the TOP of your role hierarchy.
          </p>
          <div className="flex items-center gap-2">
            <div className="h-2 w-2 rounded-full bg-red-500 animate-pulse" />
            <span className="text-[10px] font-black uppercase text-red-500">Fixed Punishments</span>
          </div>
        </div>

        <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-6">
          <h3 className="text-sm font-bold text-white mb-3 flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-primary" /> How whitelist works
          </h3>
          <ol className="text-xs text-slate-500 space-y-2.5 leading-relaxed list-decimal list-inside">
            <li>Add a member by name search or raw User ID</li>
            <li>Expand their card and enable only the permissions they need</li>
            <li>They are now exempt only from those specific punishments</li>
            <li>Owner and Extra Owners never need whitelist entries</li>
          </ol>
        </div>
      </div>
    </div>
  );
}
