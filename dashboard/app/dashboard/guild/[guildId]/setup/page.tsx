"use client";

/**
 * Module Setup Center for one guild.
 * Status is derived live from each module's actual stored configuration
 * (fetched through the existing guild APIs) — nothing is simulated.
 * "Configure" deep-links to that module's existing management page,
 * which is where its fields are edited and saved to the bot.
 */

import React, { use, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  ShieldCheck, Zap, Ticket, BarChart3, ScrollText, UserCog, Eye, Users,
  Hash, Star, MessageSquareText, Activity, CircleDot, Headphones, Lock,
  LayoutGrid, ArrowRight, AlertTriangle, CheckCircle2, CircleDashed, Loader2, BellRing, Gift,
} from "lucide-react";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

type StatusKey = "active" | "incomplete" | "not-configured" | "disabled" | "error";

interface ModuleDef {
  key: string;
  name: string;
  group: string;
  href: string;
  icon: React.ElementType;
  fetch: (id: string) => Promise<any>;
  evaluate: (cfg: any) => { status: StatusKey; missing: string[]; note: string };
}

const has = (v: any) => v !== undefined && v !== null && v !== "" && !(Array.isArray(v) && v.length === 0);

const MODULES: ModuleDef[] = [
  {
    key: "tickets", name: "Ticket System", group: "Community", href: "/tickets", icon: Ticket,
    fetch: (id) => api.getTickets(id),
    evaluate: (c) => {
      const missing: string[] = [];
      if (!has(c?.panel_channel)) missing.push("Panel channel");
      if (!has(c?.categories?.length)) missing.push("Ticket categories");
      if (!has(c?.staff_roles?.length)) missing.push("Support roles");
      if (!has(c?.embed?.title)) missing.push("Panel embed title");
      return {
        status: missing.length === 0 ? "active" : missing.length === 4 ? "not-configured" : "incomplete",
        missing,
        note: `${c?.open_ticket_count ?? 0} open tickets`,
      };
    },
  },
  {
    key: "antinuke", name: "Anti-Nuke", group: "Security", href: "/antinuke", icon: ShieldCheck,
    fetch: (id) => api.getAntiNuke(id),
    evaluate: (c) => ({
      status: c?.status ? "active" : "disabled",
      missing: c?.status ? [] : ["Protection is switched off"],
      note: c?.status ? "Monitoring server actions" : "Enable in module settings",
    }),
  },
  {
    key: "automod", name: "Auto Moderation", group: "Security", href: "/automod", icon: Zap,
    fetch: (id) => api.getAutomod(id),
    evaluate: (c) => {
      const rules = c?.punishments ? Object.keys(c.punishments).length : 0;
      return {
        status: !c?.enabled ? "disabled" : rules > 0 ? "active" : "incomplete",
        missing: !c?.enabled ? ["Automod is disabled"] : rules === 0 ? ["No punishment rules configured"] : [],
        note: `${rules} punishment rule(s)`,
      };
    },
  },
  {
    key: "lockdown", name: "Lockdown", group: "Security", href: "/moderation", icon: Lock,
    fetch: (id) => api.getModeration(id),
    evaluate: (c) => ({
      status: "active" as StatusKey,
      missing: [],
      note: `${c?.locked_count ?? 0} channel(s) currently locked`,
    }),
  },
  {
    key: "security", name: "Security Overview", group: "Security", href: "/security", icon: ShieldCheck,
    fetch: (id) => api.getSecurity(id),
    evaluate: (c) => ({
      status: (c?.score ?? 0) >= 40 ? "active" : "incomplete",
      missing: (c?.score ?? 0) >= 40 ? [] : ["Score below 40 — enable antinuke/automod/logging"],
      note: `Protection score ${c?.score ?? 0}%`,
    }),
  },
  {
    key: "welcome", name: "Welcome", group: "Automation", href: "/welcome", icon: UserCog,
    fetch: (id) => api.getWelcome(id),
    evaluate: (c) => {
      const missing: string[] = [];
      if (!has(c?.channel_id)) missing.push("Welcome channel");
      if (!has(c?.welcome_message) && !has(c?.embed_data?.message)) missing.push("Welcome message");
      return { status: missing.length === 0 ? "active" : missing.length === 2 ? "not-configured" : "incomplete", missing, note: "Join messages & embeds" };
    },
  },
  {
    key: "verification", name: "Verification", group: "Automation", href: "/verification", icon: Eye,
    fetch: (id) => api.getVerification(id),
    evaluate: (c) => {
      const missing: string[] = [];
      if (!has(c?.verification_channel_id)) missing.push("Verification channel");
      if (!has(c?.verified_role_id)) missing.push("Verified role");
      const off = c?.enabled === false;
      return {
        status: off ? "disabled" : missing.length === 0 ? "active" : "incomplete",
        missing: off ? ["Verification is disabled"] : missing,
        note: `Method: ${c?.verification_method || "both"}`,
      };
    },
  },
  {
    key: "logging", name: "Logging", group: "Automation", href: "/logging", icon: ScrollText,
    fetch: (id) => api.getLogging(id),
    evaluate: (c) => {
      const events = c?.log_enabled ? Object.entries(c.log_enabled).filter(([, v]) => v).length : 0;
      return {
        status: events > 0 ? "active" : "not-configured",
        missing: events > 0 ? [] : ["No log events enabled"],
        note: `${events} event type(s) sending to log channels`,
      };
    },
  },
  {
    key: "autorole", name: "Auto Roles", group: "Automation", href: "/autorole", icon: Users,
    fetch: (id) => api.getAutoRole(id),
    evaluate: (c) => {
      const count = (c?.bots?.length || 0) + (c?.humans?.length || 0);
      return { status: count > 0 ? "active" : "not-configured", missing: count > 0 ? [] : ["All-assigned roles for bots/humans"], note: `${count} role(s) assigned on join` };
    },
  },
  {
    key: "reactionroles", name: "Reaction Roles", group: "Automation", href: "/reactionroles", icon: Hash,
    fetch: (id) => (api as any).getRR(id),
    evaluate: (c) => {
      const entries = Array.isArray(c?.roles) ? c.roles : Array.isArray(c) ? c : [];
      return { status: entries.length > 0 ? "active" : "not-configured", missing: entries.length > 0 ? [] : ["No emoji-to-role mappings"], note: `${entries.length} mapping(s)` };
    },
  },
  {
    key: "vanityroles", name: "Vanity Roles", group: "Automation", href: "/vanityroles", icon: Star,
    fetch: (id) => api.getVanityRoles(id),
    evaluate: (c) => ({
      status: Array.isArray(c) && c.length > 0 ? "active" : "not-configured",
      missing: Array.isArray(c) && c.length > 0 ? [] : ["No vanity/tag role setups"],
      note: `${Array.isArray(c) ? c.length : 0} setup(s)`,
    }),
  },
  {
    key: "autoreact", name: "Auto React", group: "Automation", href: "/autoreact", icon: Zap,
    fetch: (id) => api.getAutoReact(id),
    evaluate: (c) => {
      const triggers = Array.isArray(c?.triggers) ? c.triggers : [];
      return { status: triggers.length > 0 ? "active" : "not-configured", missing: triggers.length > 0 ? [] : ["No auto-react triggers"], note: `${triggers.length} trigger rule(s)` };
    },
  },
  {
    key: "leveling", name: "Leveling", group: "Community", href: "/leveling", icon: BarChart3,
    fetch: (id) => api.getLeveling(id),
    evaluate: (c) => ({
      status: c?.enabled ? "active" : "disabled",
      missing: c?.enabled ? [] : ["Leveling is disabled (defaults exist server-side)"],
      note: c?.enabled ? `${c.xp_per_message ?? "—"} XP/msg · ${c.cooldown ?? "—"}s cooldown` : "Enable to start awarding XP",
    }),
  },
  {
    key: "customroles", name: "Custom Roles", group: "Community", href: "/customroles", icon: Users,
    fetch: (id) => api.getCustomRoles(id),
    evaluate: (c) => {
      const set = ["staff", "girl", "vip", "guest", "frnd", "reqrole"].some((k) => has(c?.[k]));
      return { status: set ? "active" : "not-configured", missing: set ? [] : ["No custom role slots configured"], note: "Self-serve role slots" };
    },
  },
  {
    key: "joindm", name: "Join DM", group: "Community", href: "/joindm", icon: MessageSquareText,
    fetch: (id) => api.getJoinDM(id),
    evaluate: (c) => ({
      status: has(c?.message) ? "active" : "not-configured",
      missing: has(c?.message) ? [] : ["Join DM message is empty"],
      note: "Members with DMs closed are skipped by the bot",
    }),
  },
  {
    key: "invites", name: "Invite Tracking", group: "Community", href: "/invites", icon: Users,
    fetch: (id) => api.getInvites(id),
    evaluate: (c) => ({
      status: "active" as StatusKey,
      missing: [],
      note: cursiveNote(c),
    }),
  },
  {
    key: "j2c", name: "Join to Create (VoiceMaster)", group: "Music & Voice", href: "/j2c", icon: CircleDot,
    fetch: (id) => api.getJ2C(id),
    evaluate: (c) => {
      const missing: string[] = [];
      if (!has(c?.join_channel_id)) missing.push("Trigger voice channel");
      if (!has(c?.category_id)) missing.push("Category for created channels");
      return { status: missing.length === 0 ? "active" : "incomplete", missing, note: "Temp voice channels on join" };
    },
  },
  {
    key: "invcrole", name: "Voice Roles", group: "Music & Voice", href: "/invcrole", icon: Headphones,
    fetch: (id) => api.getInvcRole(id),
    evaluate: (c) => ({
      status: c?.enabled && has(c?.role_id) ? "active" : "not-configured",
      missing: c?.enabled && has(c?.role_id) ? [] : ["Voice role not configured"],
      note: "Role granted while in voice",
    }),
  },
  {
    key: "lavalink", name: "Lavalink (Music node)", group: "Music & Voice", href: "/lavalink", icon: Headphones,
    fetch: (id) => api.getLavalink(id),
    evaluate: (c) => ({
      status: c?.connected ? "active" : "incomplete",
      missing: c?.connected ? [] : ["Music node not connected (check LAVALINK_* in bot env)"],
      note: c?.node ? `Node: ${c.node}` : "Shared node status",
    }),
  },
  {
    key: "automation", name: "Automation & Events (leave/ban/boost/honeypot/role guard/bump)", group: "Automation", href: "/automation", icon: BellRing,
    fetch: (id) => api.getAutomation(id),
    evaluate: (c) => {
      const cfg = c?.config || {};
      const enabledCount = ["leave", "ban", "unban", "member_update", "boost", "honeypot", "role_guard", "pin_on_join", "nickname_protection", "bump"].filter((k) => cfg?.[k]?.enabled).length;
      const missing: string[] = [];
      for (const k of ["leave", "ban", "unban", "boost", "bump"]) {
        if (cfg?.[k]?.enabled && !has(cfg[k].channel_id)) missing.push(`${k} channel`);
      }
      if (cfg?.honeypot?.enabled && !has(cfg.honeypot.channel_id)) missing.push("honeypot channel");
      if (cfg?.role_guard?.enabled && !has(cfg.role_guard.protected_role_ids)) missing.push("protected roles");
      return {
        status: enabledCount === 0 ? "not-configured" : missing.length ? "incomplete" : "active",
        missing,
        note: enabledCount === 0 ? "No automation sections enabled" : `${enabledCount} section(s) enabled`,
      };
    },
  },
  {
    key: "giveaways", name: "Giveaways", group: "Community", href: "/giveaways", icon: Gift,
    fetch: (id) => api.listGiveaways(id),
    evaluate: (c) => {
      const rows = Array.isArray(c) ? c : [];
      return { status: "active", missing: [], note: `${rows.length} active giveaway(s)` };
    },
  },
  {
    key: "starboard", name: "Starboard", group: "Automation", href: "/automation", icon: Star,
    fetch: (id) => api.getStarboard(id),
    evaluate: (c) => ({
      status: c?.enabled ? "active" : "not-configured",
      missing: c?.enabled ? [] : ["Starboard channel & threshold (Automation page)"],
      note: c?.enabled ? `Threshold ${c.threshold}` : "Manage on the Automation page",
    }),
  },
];

function cursiveNote(c: any) {
  const rows = Array.isArray(c?.data) ? c.data : [];
  return `${rows.length} tracked inviter(s)`;
}

const STATUS_META: Record<StatusKey, { label: string; classes: string; Icon: React.ElementType }> = {
  active: { label: "Active", classes: "border-emerald-500/25 bg-emerald-500/10 text-emerald-300", Icon: CheckCircle2 },
  incomplete: { label: "Incomplete", classes: "border-amber-500/25 bg-amber-500/10 text-amber-300", Icon: AlertTriangle },
  "not-configured": { label: "Not configured", classes: "border-white/10 bg-white/[0.04] text-slate-400", Icon: CircleDashed },
  disabled: { label: "Disabled", classes: "border-slate-500/25 bg-slate-500/10 text-slate-400", Icon: CircleDashed },
  error: { label: "Config error", classes: "border-rose-500/25 bg-rose-500/10 text-rose-300", Icon: AlertTriangle },
};

type FilterKey = "all" | StatusKey;

export default function SetupCenterPage({ params }: { params: Promise<{ guildId: string }> }) {
  const { guildId } = use(params);
  const [results, setResults] = useState<Record<string, { status: StatusKey; missing: string[]; note: string }>>({});
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<FilterKey>("all");

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const settled = await Promise.allSettled(MODULES.map((m) => m.fetch(guildId)));
      if (cancelled) return;
      const out: Record<string, { status: StatusKey; missing: string[]; note: string }> = {};
      MODULES.forEach((m, i) => {
        const r = settled[i];
        if (r.status === "fulfilled") {
          try { out[m.key] = m.evaluate(r.value); }
          catch { out[m.key] = { status: "error", missing: ["Could not read this module's configuration"], note: "" }; }
        } else {
          out[m.key] = { status: "error", missing: ["Configuration request failed — see module page"], note: "" };
        }
      });
      setResults(out);
      setLoading(false);
    })();
    return () => { cancelled = true; };
  }, [guildId]);

  const counts = useMemo(() => {
    const c: Record<string, number> = { all: MODULES.length };
    Object.values(results).forEach((r) => { c[r.status] = (c[r.status] || 0) + 1; });
    return c;
  }, [results]);

  const visible = MODULES.filter((m) => {
    if (filter === "all") return true;
    return results[m.key]?.status === filter;
  });

  return (
    <div className="space-y-6 animate-in fade-in duration-500">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-bold text-white flex items-center gap-3">
            <LayoutGrid className="h-7 w-7 text-iris-400" /> Module Setup Center
          </h1>
          <p className="mt-2 text-slate-400 max-w-3xl leading-relaxed">
            Live status for every configurable module in this guild, derived from its stored
            configuration. Open a module to run its setup — each module page validates,
            previews where applicable, saves to the bot and records the change in Audit Logs.
          </p>
        </div>
        <Link href={`/dashboard/guild/${guildId}/audit`} className="inline-flex items-center gap-2 rounded-xl border border-white/12 bg-white/[0.03] px-4 py-2.5 text-xs font-bold uppercase tracking-wider text-slate-200 hover:bg-white/[0.07] transition-colors">
          Setup history (audit)
        </Link>
      </div>

      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Filter modules by status">
        {([
          ["all", "All modules"],
          ["active", "Active"],
          ["incomplete", "Incomplete"],
          ["not-configured", "Not configured"],
          ["disabled", "Disabled"],
          ["error", "Errors"],
        ] as [FilterKey, string][]).map(([key, label]) => (
          <button
            key={key}
            role="tab"
            aria-selected={filter === key}
            onClick={() => setFilter(key)}
            className={cn(
              "rounded-full px-4 py-2 text-[12px] font-bold transition-colors",
              filter === key ? "bg-iris-600 text-white shadow-glow" : "border border-white/10 bg-white/[0.03] text-slate-400 hover:text-white",
            )}
          >
            {label} · {key === "all" ? MODULES.length : counts[key] || 0}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="grid sm:grid-cols-2 xl:grid-cols-3 gap-4" aria-label="Loading module status">
          {Array.from({ length: 9 }).map((_, i) => <div key={i} className="skeleton h-44" />)}
        </div>
      ) : (
        <div className="grid sm:grid-cols-2 xl:grid-cols-3 gap-4">
          {visible.map((m) => {
            const r = results[m.key];
            const meta = r ? STATUS_META[r.status] : STATUS_META["not-configured"];
            const Icon = m.icon;
            const StatusIcon = meta.Icon;
            return (
              <article key={m.key} className="rounded-3xl border border-white/[0.07] bg-ink-850 p-5 flex flex-col hover:border-iris-500/40 transition-colors">
                <div className="flex items-start justify-between gap-3">
                  <span className="h-11 w-11 rounded-2xl border border-iris-500/25 bg-iris-500/10 text-iris-300 flex items-center justify-center shrink-0">
                    <Icon className="h-5 w-5" />
                  </span>
                  <span className={cn("inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider", meta.classes)}>
                    <StatusIcon className="h-3 w-3" /> {loading ? "Checking" : meta.label}
                  </span>
                </div>
                <h2 className="mt-4 font-display text-lg font-bold text-white">{m.name}</h2>
                <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-slate-500 mt-0.5">{m.group}</p>
                {r?.note && <p className="mt-2.5 text-[13px] text-slate-400">{r.note}</p>}
                {r && r.missing.length > 0 && (
                  <div className="mt-3 rounded-xl border border-amber-500/20 bg-amber-500/[0.06] px-3.5 py-2.5">
                    <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-amber-300">Missing</p>
                    <ul className="mt-1.5 space-y-0.5">
                      {r.missing.map((x) => (
                        <li key={x} className="text-[12px] text-amber-100/80">• {x}</li>
                      ))}
                    </ul>
                  </div>
                )}
                <Link
                  href={`/dashboard/guild/${guildId}${m.href}`}
                  className="mt-auto pt-4 inline-flex items-center gap-2 text-[12px] font-bold uppercase tracking-wider text-iris-300 hover:text-iris-200"
                >
                  {r?.status === "active" ? "Manage module" : "Configure module"} <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </article>
            );
          })}
          {visible.length === 0 && (
            <div className="sm:col-span-2 xl:col-span-3 rounded-3xl border border-dashed border-white/[0.1] bg-white/[0.015] p-12 text-center">
              <CheckCircle2 className="h-8 w-8 mx-auto text-slate-600" />
              <h2 className="mt-4 font-display text-lg font-bold text-white">Nothing in this state</h2>
              <p className="mt-2 text-sm text-slate-500">No module currently has this status in this guild.</p>
            </div>
          )}
        </div>
      )}

      <p className="flex items-center gap-2 text-[12px] text-slate-600">
        <Loader2 className="h-3.5 w-3.5 text-iris-400" />
        Statuses are computed from stored configuration on every visit — completing a module&apos;s own page flips its status here automatically.
      </p>
    </div>
  );
}
