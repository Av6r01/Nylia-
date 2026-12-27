"use client";

/**
 * Per-guild command management.
 * Restrictions saved here are stored in bot/db/command_controls.db and
 * enforced by the bot itself (core/nylia.py cog_check) for every command
 * invocation — prefix and slash alike. Bot owners and guild admins bypass.
 */

import React, { use, useEffect, useMemo, useState } from "react";
import { Terminal, Search, ShieldCheck, RotateCcw, Save, ChevronDown, Crown } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { CommandRegistry, RegistryCommand } from "@/types/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface ControlRow {
  qualified_name: string;
  enabled: boolean;
  allowed_roles: string[];
  allowed_channels: string[];
  allowed_users?: string[];
  denied_users?: string[];
  cooldown_seconds: number | null;
}

function CommandRow({
  cmd,
  control,
  roles,
  channels,
  guildId,
  onChanged,
}: {
  cmd: RegistryCommand;
  control?: ControlRow;
  roles: { id: string; name: string }[];
  channels: { id: string; name: string }[];
  guildId: string;
  onChanged: () => void;
}) {
  const [open, setOpen] = useState(false);
  const [enabled, setEnabled] = useState(control?.enabled ?? true);
  const [selRoles, setSelRoles] = useState<string[]>(control?.allowed_roles ?? []);
  const [selChannels, setSelChannels] = useState<string[]>(control?.allowed_channels ?? []);
  const [cooldown, setCooldown] = useState<string>(control?.cooldown_seconds?.toString() ?? "");
  const [allowedUsers, setAllowedUsers] = useState<string>((control?.allowed_users ?? []).join(", "));
  const [deniedUsers, setDeniedUsers] = useState<string>((control?.denied_users ?? []).join(", "));
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setEnabled(control?.enabled ?? true);
    setSelRoles(control?.allowed_roles ?? []);
    setSelChannels(control?.allowed_channels ?? []);
    setCooldown(control?.cooldown_seconds?.toString() ?? "");
    setAllowedUsers((control?.allowed_users ?? []).join(", "));
    setDeniedUsers((control?.denied_users ?? []).join(", "));
  }, [control]);

  const toggleInList = (list: string[], setList: (v: string[]) => void, id: string) =>
    setList(list.includes(id) ? list.filter((x) => x !== id) : [...list, id]);

  const save = async () => {
    setSaving(true);
    try {
      const parseIds = (s: string) => s.split(/[,\s]+/).map((x) => x.trim()).filter(Boolean);
      await api.setCommandControl(guildId, cmd.qualified_name, {
        enabled,
        allowed_roles: selRoles,
        allowed_channels: selChannels,
        allowed_users: parseIds(allowedUsers),
        denied_users: parseIds(deniedUsers),
        cooldown_seconds: cooldown === "" ? null : Math.max(0, parseInt(cooldown, 10) || 0),
      } as any);
      toast.success(`${cmd.qualified_name} restrictions saved — the bot enforces them now.`);
      onChanged();
    } catch {
      toast.error("Failed to save command restrictions.");
    } finally {
      setSaving(false);
    }
  };

  const reset = async () => {
    setSaving(true);
    try {
      await api.deleteCommandControl(guildId, cmd.qualified_name);
      toast.success(`${cmd.qualified_name} restrictions removed.`);
      onChanged();
    } catch {
      toast.error("Failed to reset command restrictions.");
    } finally {
      setSaving(false);
    }
  };

  const restricted = !!control && (!control.enabled || control.allowed_roles.length > 0 || control.allowed_channels.length > 0 || (control.allowed_users?.length ?? 0) > 0 || (control.denied_users?.length ?? 0) > 0 || control.cooldown_seconds);

  return (
    <div className="rounded-2xl border border-white/[0.06] bg-ink-850 overflow-hidden">
      <div className="flex flex-wrap items-center gap-3 px-4 py-3">
        <code className="font-bold text-white text-sm break-all">
          {cmd.prefix_available ? ">" : ""}{cmd.qualified_name}
        </code>
        <span className="rounded-full border border-white/[0.08] bg-white/[0.03] px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-slate-300">
          {cmd.command_type.replace("_", " ")}
        </span>
        {cmd.owner_only && (
          <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider text-amber-300">
            <Crown className="h-3 w-3" /> Owner
          </span>
        )}
        {restricted && (
          <span className="rounded-full border border-iris-500/30 bg-iris-500/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-iris-200">
            Restricted
          </span>
        )}
        <span className="ml-auto flex items-center gap-3">
          <label className="inline-flex items-center gap-2 text-[12px] font-semibold text-slate-400">
            <input
              type="checkbox"
              checked={enabled}
              onChange={(e) => setEnabled(e.target.checked)}
              aria-label={`Enabled for ${cmd.qualified_name}`}
              className="h-4 w-4 accent-iris-500"
            />
            Enabled
          </label>
          <button
            onClick={() => setOpen(!open)}
            aria-expanded={open}
            className="inline-flex items-center gap-1 rounded-lg border border-white/10 bg-white/[0.03] px-3 py-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-200 hover:bg-white/[0.07] transition-colors"
          >
            Restrict <ChevronDown className={cn("h-3.5 w-3.5 transition-transform", open && "rotate-180")} />
          </button>
        </span>
      </div>

      {open && (
        <div className="border-t border-white/[0.05] px-4 py-4 space-y-4 bg-black/20">
          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-slate-500">Allowed roles (empty = any)</p>
              <div className="mt-2 max-h-44 overflow-y-auto rounded-xl border border-white/[0.06] bg-ink-900 p-2 space-y-1">
                {roles.length === 0 && <p className="px-2 py-1 text-xs text-slate-600">No roles returned by the API.</p>}
                {roles.map((r) => (
                  <label key={r.id} className="flex items-center gap-2.5 rounded-lg px-2 py-1.5 text-[13px] text-slate-300 hover:bg-white/[0.03] cursor-pointer">
                    <input type="checkbox" checked={selRoles.includes(r.id)} onChange={() => toggleInList(selRoles, setSelRoles, r.id)} className="h-3.5 w-3.5 accent-iris-500" />
                    {r.name}
                  </label>
                ))}
              </div>
            </div>
            <div>
              <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-slate-500">Allowed channels (empty = any)</p>
              <div className="mt-2 max-h-44 overflow-y-auto rounded-xl border border-white/[0.06] bg-ink-900 p-2 space-y-1">
                {channels.length === 0 && <p className="px-2 py-1 text-xs text-slate-600">No channels returned by the API.</p>}
                {channels.map((c) => (
                  <label key={c.id} className="flex items-center gap-2.5 rounded-lg px-2 py-1.5 text-[13px] text-slate-300 hover:bg-white/[0.03] cursor-pointer">
                    <input type="checkbox" checked={selChannels.includes(c.id)} onChange={() => toggleInList(selChannels, setSelChannels, c.id)} className="h-3.5 w-3.5 accent-iris-500" />
                    #{c.name}
                  </label>
                ))}
              </div>
            </div>
          </div>
          <div className="grid md:grid-cols-2 gap-4">
            <label className="text-[12px] font-semibold text-slate-400">
              Allowed user IDs (comma separated; empty = any)
              <input value={allowedUsers} onChange={(e) => setAllowedUsers(e.target.value)} placeholder="e.g. 123…, 456…" className="mt-1.5 block h-10 w-full rounded-xl border border-white/[0.08] bg-ink-900 px-3 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-iris-500/60" />
            </label>
            <label className="text-[12px] font-semibold text-slate-400">
              Denied user IDs (comma separated; always blocked)
              <input value={deniedUsers} onChange={(e) => setDeniedUsers(e.target.value)} placeholder="e.g. 789…" className="mt-1.5 block h-10 w-full rounded-xl border border-white/[0.08] bg-ink-900 px-3 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-iris-500/60" />
            </label>
          </div>
          <div className="flex flex-wrap items-end gap-3">
            <label className="text-[12px] font-semibold text-slate-400">
              Cooldown seconds (blank = none)
              <input
                type="number" min={0} max={86400} value={cooldown}
                onChange={(e) => setCooldown(e.target.value)}
                className="mt-1.5 block h-10 w-40 rounded-xl border border-white/[0.08] bg-ink-900 px-3 text-sm text-white focus:outline-none focus:border-iris-500/60"
              />
            </label>
            <button onClick={save} disabled={saving} className="inline-flex items-center gap-2 h-10 px-5 rounded-xl bg-iris-600 hover:bg-iris-500 text-white text-xs font-bold uppercase tracking-wider shadow-glow disabled:opacity-50 transition-all">
              <Save className="h-4 w-4" /> {saving ? "Saving…" : "Save restrictions"}
            </button>
            {control && (
              <button onClick={reset} disabled={saving} className="inline-flex items-center gap-2 h-10 px-5 rounded-xl border border-white/12 bg-white/[0.03] text-slate-200 text-xs font-bold uppercase tracking-wider hover:bg-white/[0.07] disabled:opacity-50 transition-colors">
                <RotateCcw className="h-4 w-4" /> Reset
              </button>
            )}
          </div>
          <p className="text-[11px] leading-relaxed text-slate-600">
            Usage: {cmd.usage_prefix || "—"}{cmd.usage_slash ? `  ·  ${cmd.usage_slash}` : ""}
            {cmd.permissions.length ? `  ·  Requires: ${cmd.permissions.join(", ")}` : ""}
          </p>
        </div>
      )}
    </div>
  );
}

export default function GuildCommandsPage({ params }: { params: Promise<{ guildId: string }> }) {
  const { guildId } = use(params);
  const [registry, setRegistry] = useState<CommandRegistry | null>(null);
  const [controls, setControls] = useState<Record<string, ControlRow>>({});
  const [roles, setRoles] = useState<{ id: string; name: string }[]>([]);
  const [channels, setChannels] = useState<{ id: string; name: string }[]>([]);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [onlyRestricted, setOnlyRestricted] = useState(false);

  const load = async () => {
    try {
      const [regRes, ctrlRes, roleRes, chanRes] = await Promise.all([
        fetch(`${API_BASE}/bot/commands`),
        api.getCommandControls(guildId),
        api.getRoles(guildId).catch(() => []),
        api.getChannels(guildId).catch(() => []),
      ]);
      if (regRes.ok) setRegistry(await regRes.json());
      const map: Record<string, ControlRow> = {};
      for (const c of ctrlRes.controls) map[c.qualified_name.toLowerCase()] = c;
      setControls(map);
      setRoles((roleRes as any[]).filter((r) => String(r.id) !== guildId).map((r) => ({ id: String(r.id), name: r.name })));
      setChannels((chanRes as any[]).map((c) => ({ id: String(c.id), name: c.name })));
    } catch {
      toast.error("Failed to load command controls from the bot API.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [guildId]);

  const topLevel = useMemo(() => {
    if (!registry) return [];
    const q = query.trim().toLowerCase();
    return registry.commands.filter((c) => {
      if (c.is_subcommand) return false;
      if (onlyRestricted && !controls[c.qualified_name.toLowerCase()]) return false;
      if (!q) return true;
      return c.qualified_name.toLowerCase().includes(q) || c.description.toLowerCase().includes(q) || c.aliases.some((a) => a.toLowerCase().includes(q));
    });
  }, [registry, query, controls, onlyRestricted]);

  return (
    <div className="space-y-6 animate-in fade-in duration-500">
      <div>
        <h1 className="font-display text-3xl font-bold text-white flex items-center gap-3">
          <Terminal className="h-7 w-7 text-iris-400" /> Command Management
        </h1>
        <p className="mt-2 text-slate-400 max-w-3xl leading-relaxed">
          Enable, disable or restrict commands for this server. Restrictions are enforced by
          the bot itself for prefix and slash invocations; bot owners and guild
          administrators bypass them. Subcommands inherit their parent command&apos;s
          restrictions unless they have their own row.
        </p>
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-slate-500 absolute left-4 top-1/2 -translate-y-1/2" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search top-level commands…"
            aria-label="Search commands"
            className="w-full h-11 pl-11 pr-4 rounded-xl bg-ink-850 border border-white/[0.08] text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-iris-500/60 focus:ring-2 focus:ring-iris-500/25"
          />
        </div>
        <label className="inline-flex items-center gap-2 rounded-xl border border-white/[0.08] bg-ink-850 px-4 text-[13px] font-semibold text-slate-300 cursor-pointer">
          <input type="checkbox" checked={onlyRestricted} onChange={(e) => setOnlyRestricted(e.target.checked)} className="h-4 w-4 accent-iris-500" />
          Restricted only
        </label>
      </div>

      <p className="text-[12px] font-semibold text-slate-500 flex items-center gap-2">
        <ShieldCheck className="h-4 w-4 text-emerald-400" />
        {loading ? "Loading live registry and restrictions…" : `${topLevel.length} top-level commands · ${Object.keys(controls).length} with restrictions`}
      </p>

      {loading ? (
        <div className="space-y-3" aria-label="Loading commands">
          {Array.from({ length: 6 }).map((_, i) => <div key={i} className="skeleton h-16" />)}
        </div>
      ) : topLevel.length === 0 ? (
        <div className="rounded-3xl border border-dashed border-white/[0.1] bg-white/[0.015] p-12 text-center">
          <Terminal className="h-8 w-8 mx-auto text-slate-600" />
          <h2 className="mt-4 font-display text-lg font-bold text-white">No commands match</h2>
          <p className="mt-2 text-sm text-slate-500">Try a different search or clear the restricted filter.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {topLevel.map((cmd) => (
            <CommandRow
              key={cmd.id}
              cmd={cmd}
              control={controls[cmd.qualified_name.toLowerCase()]}
              roles={roles}
              channels={channels}
              guildId={guildId}
              onChanged={load}
            />
          ))}
        </div>
      )}
    </div>
  );
}
