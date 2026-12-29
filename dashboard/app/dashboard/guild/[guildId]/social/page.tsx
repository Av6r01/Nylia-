"use client";

/**
 * Social Interactions management.
 * Every switch/cooldown/restriction here is saved through the per-guild
 * command-controls API (bot/db/command_controls.db) and enforced by the bot
 * itself (core/nylia.py cog_check) for prefix and slash invocations.
 * Bot owners and guild administrators bypass restrictions.
 */

import React, { use, useEffect, useState } from "react";
import { HeartHandshake, Save, RotateCcw, ShieldCheck } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

interface SocialCmd {
  name: string;
  group: string;
  example: string;
  target: "required" | "optional" | "self";
}

const COMMANDS: SocialCmd[] = [
  { name: "kiss", group: "Affection", example: "kiss @user", target: "required" },
  { name: "hug", group: "Affection", example: "hug @user", target: "required" },
  { name: "cuddle", group: "Affection", example: "cuddle @user", target: "required" },
  { name: "snuggle", group: "Affection", example: "snuggle @user", target: "optional" },
  { name: "handhold", group: "Affection", example: "handhold @user", target: "optional" },
  { name: "hold", group: "Affection", example: "hold @user", target: "required" },
  { name: "highfive", group: "Affection", example: "highfive @user", target: "optional" },
  { name: "pat", group: "Affection", example: "pat @user", target: "required" },
  { name: "wave", group: "Affection", example: "wave @user", target: "optional" },
  { name: "boop", group: "Playful", example: "boop @user", target: "optional" },
  { name: "poke", group: "Playful", example: "poke @user", target: "required" },
  { name: "slap", group: "Playful", example: "slap @user", target: "required" },
  { name: "punch", group: "Playful", example: "punch @user", target: "required" },
  { name: "tickle", group: "Playful", example: "tickle @user", target: "required" },
  { name: "bite", group: "Playful", example: "bite @user", target: "required" },
  { name: "nom", group: "Playful", example: "nom @user", target: "optional" },
  { name: "lick", group: "Playful", example: "lick @user", target: "required" },
  { name: "cry", group: "Emotes", example: "cry", target: "self" },
  { name: "dance", group: "Emotes", example: "dance", target: "self" },
  { name: "laugh", group: "Emotes", example: "laugh", target: "self" },
  { name: "blush", group: "Emotes", example: "blush", target: "self" },
  { name: "pout", group: "Emotes", example: "pout", target: "self" },
  { name: "shrug", group: "Emotes", example: "shrug", target: "self" },
  { name: "smug", group: "Emotes", example: "smug", target: "self" },
  { name: "wag", group: "Emotes", example: "wag", target: "self" },
  { name: "stare", group: "Emotes", example: "stare @user", target: "optional" },
  { name: "kill", group: "Fictional playful", example: "kill @user", target: "required" },
  { name: "stab", group: "Fictional playful", example: "stab @user", target: "required" },
  { name: "bully", group: "Fictional playful", example: "bully @user", target: "required" },
];

interface ControlRow {
  qualified_name: string;
  enabled: boolean;
  allowed_roles: string[];
  allowed_channels: string[];
  cooldown_seconds: number | null;
  updated_by?: string | null;
}

const GROUPS = ["Affection", "Playful", "Emotes", "Fictional playful"];

export default function SocialInteractionsPage({ params }: { params: Promise<{ guildId: string }> }) {
  const { guildId } = use(params);
  const [controls, setControls] = useState<Record<string, ControlRow>>({});
  const [prefix, setPrefix] = useState(">");
  const [roles, setRoles] = useState<{ id: string; name: string }[]>([]);
  const [channels, setChannels] = useState<{ id: string; name: string }[]>([]);
  const [loading, setLoading] = useState(true);
  const [drafts, setDrafts] = useState<Record<string, { enabled: boolean; cooldown: string; roles: string[]; channels: string[] }>>({});

  const load = async () => {
    try {
      const [ctrlRes, prefixRes] = await Promise.all([
        api.getCommandControls(guildId),
        api.getPrefix(guildId).catch(() => ({ prefix: ">" } as any)),
        api.getRoles(guildId).then((r: any[]) => setRoles((r || []).filter((x) => String(x.id) !== guildId).map((x) => ({ id: String(x.id), name: x.name })))).catch(() => {}),
        api.getChannels(guildId).then((c: any[]) => setChannels((c || []).map((x) => ({ id: String(x.id), name: x.name })))).catch(() => {}),
      ]);
      setPrefix((prefixRes as any)?.prefix || ">");
      const map: Record<string, ControlRow> = {};
      for (const c of ctrlRes.controls) map[c.qualified_name.toLowerCase()] = c;
      setControls(map);
      const d: typeof drafts = {};
      for (const cmd of COMMANDS) {
        const c = map[cmd.name.toLowerCase()];
        d[cmd.name] = {
          enabled: c?.enabled ?? true,
          cooldown: c?.cooldown_seconds?.toString() ?? "",
          roles: c?.allowed_roles ?? [],
          channels: c?.allowed_channels ?? [],
        };
      }
      setDrafts(d);
    } catch {
      toast.error("Failed to load social interaction controls.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [guildId]);

  const save = async (name: string) => {
    const d = drafts[name];
    if (!d) return;
    try {
      await api.setCommandControl(guildId, name, {
        enabled: d.enabled,
        allowed_roles: d.roles,
        allowed_channels: d.channels,
        cooldown_seconds: d.cooldown.trim() === "" ? null : Number(d.cooldown),
      });
      toast.success(`${prefix}${name} settings saved — enforced by the bot immediately.`);
      load();
    } catch {
      toast.error(`Failed to save ${name}.`);
    }
  };

  const setGroupEnabled = async (group: string, enabled: boolean) => {
    try {
      for (const cmd of COMMANDS.filter((c) => c.group === group)) {
        const d = drafts[cmd.name];
        await api.setCommandControl(guildId, cmd.name, {
          enabled,
          allowed_roles: d?.roles ?? [],
          allowed_channels: d?.channels ?? [],
          cooldown_seconds: d?.cooldown ? Number(d.cooldown) : null,
        });
      }
      toast.success(`${group} interactions ${enabled ? "enabled" : "disabled"}.`);
      load();
    } catch {
      toast.error("Failed to update group.");
    }
  };

  const resetOne = async (name: string) => {
    try {
      await api.deleteCommandControl(guildId, name);
      toast.success(`${prefix}${name} reset to defaults.`);
      load();
    } catch {
      toast.error("Failed to reset.");
    }
  };

  if (loading) {
    return (
      <div className="space-y-3" aria-label="Loading social interactions">
        {Array.from({ length: 6 }).map((_, i) => <div key={i} className="skeleton h-20" />)}
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-in fade-in duration-500">
      <div>
        <h1 className="font-display text-3xl font-bold text-white flex items-center gap-3">
          <HeartHandshake className="h-7 w-7 text-pink-400" /> Social Interactions
        </h1>
        <p className="mt-2 text-slate-400 max-w-3xl leading-relaxed">
          Enable, restrict, or set cooldowns for hug/kiss-style interaction commands. Settings are stored
          per-guild and enforced by the bot for prefix and slash use (owners/admins bypass). Prefix examples
          below use this server&apos;s configured prefix.
        </p>
      </div>

      <p className="text-[12px] font-semibold text-slate-500 flex items-center gap-2">
        <ShieldCheck className="h-4 w-4 text-emerald-400" />
        {COMMANDS.length} interaction commands · {Object.keys(controls).length} with saved restrictions · server prefix <code className="text-slate-300">{prefix}</code>
      </p>

      {GROUPS.map((group) => (
        <section key={group} className="space-y-3">
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-display text-lg font-bold text-white">{group}</h2>
            <div className="flex gap-2">
              <button onClick={() => setGroupEnabled(group, true)} className="rounded-lg bg-emerald-500/15 border border-emerald-500/30 px-3 py-1.5 text-xs font-bold text-emerald-300 hover:bg-emerald-500/25">Enable all</button>
              <button onClick={() => setGroupEnabled(group, false)} className="rounded-lg bg-rose-500/15 border border-rose-500/30 px-3 py-1.5 text-xs font-bold text-rose-300 hover:bg-rose-500/25">Disable all</button>
            </div>
          </div>

          {COMMANDS.filter((c) => c.group === group).map((cmd) => {
            const d = drafts[cmd.name] ?? { enabled: true, cooldown: "", roles: [], channels: [] };
            const set = (patch: Partial<typeof d>) => setDrafts((prev) => ({ ...prev, [cmd.name]: { ...(prev[cmd.name] ?? d), ...patch } }));
            return (
              <div key={cmd.name} className="rounded-2xl border border-white/[0.08] bg-ink-850 p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <span className="font-mono font-bold text-white">{prefix}{cmd.name}</span>
                    <span className="ml-3 text-xs text-slate-500">e.g. <code>{prefix}{cmd.example}</code> · target: {cmd.target}</span>
                  </div>
                  <label className="inline-flex items-center gap-2 text-sm font-semibold text-slate-300 cursor-pointer">
                    <input type="checkbox" checked={d.enabled} onChange={(e) => set({ enabled: e.target.checked })} className="h-4 w-4 accent-pink-500" />
                    Enabled
                  </label>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  <label className="space-y-1">
                    <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">Cooldown (seconds, optional)</span>
                    <input value={d.cooldown} onChange={(e) => set({ cooldown: e.target.value })} placeholder="none" inputMode="numeric"
                      className="w-full h-10 rounded-xl bg-slate-900/60 border border-white/[0.08] px-3 text-sm text-white focus:outline-none focus:border-pink-500/60" />
                  </label>
                  <label className="space-y-1">
                    <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">Allowed roles (empty = everyone)</span>
                    <select multiple value={d.roles} onChange={(e) => set({ roles: Array.from(e.target.selectedOptions).map((o) => o.value) })}
                      className="w-full h-24 rounded-xl bg-slate-900/60 border border-white/[0.08] px-2 py-1 text-sm text-white focus:outline-none focus:border-pink-500/60">
                      {roles.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
                    </select>
                  </label>
                  <label className="space-y-1">
                    <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">Allowed channels (empty = everywhere)</span>
                    <select multiple value={d.channels} onChange={(e) => set({ channels: Array.from(e.target.selectedOptions).map((o) => o.value) })}
                      className="w-full h-24 rounded-xl bg-slate-900/60 border border-white/[0.08] px-2 py-1 text-sm text-white focus:outline-none focus:border-pink-500/60">
                      {channels.map((c) => <option key={c.id} value={c.id}>#{c.name}</option>)}
                    </select>
                  </label>
                </div>
                <div className="flex gap-2">
                  <button onClick={() => save(cmd.name)} className={cn("inline-flex items-center gap-2 rounded-lg bg-pink-600 hover:bg-pink-500 px-3 py-1.5 text-xs font-bold text-white")}>
                    <Save className="h-3.5 w-3.5" /> Save
                  </button>
                  <button onClick={() => resetOne(cmd.name)} className="inline-flex items-center gap-2 rounded-lg border border-white/[0.08] px-3 py-1.5 text-xs font-bold text-slate-300 hover:bg-white/5">
                    <RotateCcw className="h-3.5 w-3.5" /> Reset
                  </button>
                  {controls[cmd.name.toLowerCase()] && <span className="text-xs text-slate-500 self-center">Restricted · updated by {controls[cmd.name.toLowerCase()].updated_by ?? "dashboard"}</span>}
                </div>
              </div>
            );
          })}
        </section>
      ))}
    </div>
  );
}
