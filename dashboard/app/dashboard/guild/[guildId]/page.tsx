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

import React from "react";
import Link from "next/link";
import {
  Shield, Zap, ShieldAlert, XCircle, CheckCircle2, Users, Hash, Layers,
  Webhook, Cog, Settings, ShieldCheck, UserCog, MessagesSquare, Gift,
  Smile, Code2, Gavel, Server as ServerIcon, Type, Crown
} from "lucide-react";
import { api } from "@/lib/server-api";
import { GuildDetails, SecurityStatus } from "@/types/api";
import { CopyField, SyncButton, ProtectionRing } from "@/components/dashboard/overview-widgets";
import { cn } from "@/lib/utils";

interface OverviewProps {
  params: Promise<{ guildId: string }>;
}

function modulePct(enabled: boolean, checks: boolean[]): number {
  // Fully-specified, deterministic scoring derived from live config state.
  if (!enabled) return 0;
  const passed = checks.filter(Boolean).length;
  return Math.min(100, Math.round((0.5 + (0.5 * passed) / Math.max(checks.length, 1)) * 100));
}

function pctColor(pct: number): string {
  if (pct < 40) return "text-red-400";
  if (pct < 71) return "text-amber-400";
  if (pct < 91) return "text-emerald-400";
  return "text-teal-400";
}

function StatusRow({ label, ok }: { label: string; ok: boolean }) {
  return (
    <div className="flex items-center justify-between py-2.5 px-2">
      <span className="text-xs font-bold text-slate-400">{label}</span>
      {ok ? (
        <CheckCircle2 className="h-4 w-4 text-emerald-500" />
      ) : (
        <XCircle className="h-4 w-4 text-red-500" />
      )}
    </div>
  );
}

interface ModuleTile {
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  desc: string;
  href: string;
  bar: string;
  button: string;
  premium?: boolean;
}

const securityTiles: ModuleTile[] = [
  {
    icon: Shield, title: "Antinuke",
    desc: "Stop bot raids and rogue admins in their tracks with instant protection against mass bans, kicks, and edits.",
    href: "antinuke", bar: "bg-sky-500", button: "bg-sky-500 hover:bg-sky-400 text-black",
  },
  {
    icon: Zap, title: "Limit System",
    desc: "Stay in absolute control with custom safety limits that instantly block rapid mass-deletions or kicks.",
    href: "antinuke", bar: "bg-amber-500", button: "bg-amber-500 hover:bg-amber-400 text-black", premium: true,
  },
  {
    icon: ShieldAlert, title: "AntiBetray",
    desc: "The ultimate fail-safe: automatically detects and takes action if an extra-owner or whitelisted user betrays your trust.",
    href: "antinuke", bar: "bg-red-500", button: "bg-red-500 hover:bg-red-400 text-white",
  },
];

const managementTiles: ModuleTile[] = [
  {
    icon: Crown, title: "Admin Setup",
    desc: "Easily configure trusted administrators, whitelist roles, and secure your highest permission tier.",
    href: "antinuke", bar: "bg-purple-500", button: "bg-purple-500 hover:bg-purple-400 text-white",
  },
  {
    icon: Gavel, title: "Moderation Setup",
    desc: "Create granular staff hierarchies, safety guardrails, and strict boundaries for daily operations.",
    href: "moderation", bar: "bg-fuchsia-500", button: "bg-fuchsia-500 hover:bg-fuchsia-400 text-white",
  },
  {
    icon: Zap, title: "Automod",
    desc: "Let AI handle the noise — automatically blocking spam, explicit content, and malicious links in real-time.",
    href: "automod", bar: "bg-teal-500", button: "bg-teal-500 hover:bg-teal-400 text-black",
  },
];

const streamlineTiles: ModuleTile[] = [
  {
    icon: UserCog, title: "Welcomer",
    desc: "Make a stunning first impression with automated custom embeds, personal banners, and personalized greeting cards.",
    href: "welcome", bar: "bg-sky-500", button: "bg-sky-500 hover:bg-sky-400 text-black",
  },
  {
    icon: Gift, title: "Giveaway",
    desc: "Host highly engaging, tamper-proof giveaways with automated verification, timers, and randomized draws.",
    href: "giveaway", bar: "bg-purple-500", button: "bg-purple-500 hover:bg-purple-400 text-white",
  },
  {
    icon: UserCog, title: "Custom Role",
    desc: "Streamline server management with custom role aliases, automated triggers, and smarter member sorting.",
    href: "customroles", bar: "bg-orange-500", button: "bg-orange-500 hover:bg-orange-400 text-black",
  },
  {
    icon: Users, title: "Autorole",
    desc: "Instantly assign starter roles to new members the second they join to speed up their onboarding.",
    href: "autorole", bar: "bg-yellow-500", button: "bg-yellow-500 hover:bg-yellow-400 text-black", premium: true,
  },
  {
    icon: Smile, title: "Auto React",
    desc: "Boost channel engagement effortlessly by assigning instant emoji reactions to specific keywords.",
    href: "autoreact", bar: "bg-emerald-500", button: "bg-emerald-500 hover:bg-emerald-400 text-black",
  },
  {
    icon: MessagesSquare, title: "Auto Responders",
    desc: "Save time and handle FAQs effortlessly with smart automated replies that trigger automatically.",
    href: "autoresponder", bar: "bg-pink-500", button: "bg-pink-500 hover:bg-pink-400 text-white",
  },
];

function ModuleCard({
  tile,
  guildId,
}: {
  tile: ModuleTile;
  guildId: string;
}) {
  const Icon = tile.icon;
  return (
    <div className="relative overflow-hidden rounded-2xl border border-white/[0.05] bg-[#0d0d12] flex items-stretch">
      <div className={cn("w-1.5 shrink-0", tile.bar)} />
      <div className="p-5 flex-1">
        <div className="flex items-start justify-between gap-3">
          <h4 className="text-sm font-black text-white font-outfit">{tile.title}</h4>
          {tile.premium && (
            <span className="px-2 py-0.5 rounded-md bg-amber-500 text-black text-[8px] font-black uppercase tracking-widest">Premium</span>
          )}
        </div>
        <p className="text-[11px] text-slate-500 leading-relaxed mt-2 mb-4">{tile.desc}</p>
        <Link
          href={`/dashboard/guild/${encodeURIComponent(guildId)}/${tile.href}`}
          className={cn(
            "inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg text-[10px] font-black uppercase tracking-widest transition-all active:scale-[0.98]",
            tile.button
          )}
        >
          Configure
        </Link>
      </div>
    </div>
  );
}

export default async function GuildOverviewPage({ params }: OverviewProps) {
  const { guildId } = await params;

  let guild: GuildDetails | null = null;
  let security: SecurityStatus | null = null;
  try {
    [guild, security] = await Promise.all([
      api.getGuildDetails(guildId),
      api.getSecurity(guildId),
    ]);
  } catch (err: any) {
    console.error("Failed to load overview data:", err);
    security = null;
  }

  if (!guild) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[300px] text-center">
        <p className="text-slate-400 text-sm">Failed to load server details. Try syncing again.</p>
      </div>
    );
  }

  const sec = security ?? {
    guild_id: guildId,
    antinuke_enabled: false,
    antinuke_whitelist_count: 0,
    antinuke_extraowner_count: 0,
    automod_enabled: false,
    automod_rules: [],
    verification_enabled: false,
    logging_events: [],
    score: 0,
  };

  const nukePct = modulePct(sec.antinuke_enabled, [
    sec.antinuke_whitelist_count > 0,
    sec.antinuke_extraowner_count > 0,
    sec.logging_events.length > 0,
  ]);
  const betrayPct = modulePct(sec.antinuke_enabled, [
    sec.antinuke_extraowner_count > 0,
    sec.antinuke_whitelist_count > 0,
  ]);
  const automodPct = modulePct(sec.automod_enabled, [
    sec.automod_rules.length > 0,
    sec.logging_events.length > 0,
  ]);

  const detailBoxes = [
    { label: "Type", value: "None", icon: Type },
    { label: "Members", value: guild.member_count.toLocaleString(), icon: Users },
    { label: "Channels", value: guild.channel_count.toLocaleString(), icon: Hash },
    { label: "Roles", value: guild.role_count.toLocaleString(), icon: Layers },
  ];

  const pctRows = [
    { name: "Nuke Protection", pct: nukePct },
    { name: "AntiBetray Mode", pct: betrayPct },
    { name: "Automod", pct: automodPct },
  ];

  return (
    <div className="space-y-8">
      {/* Module hero */}
      <div className="relative overflow-hidden rounded-[32px] border border-sky-500/20 bg-gradient-to-br from-sky-600/[0.16] via-[#0b1220] to-transparent p-8 md:p-10">
        <div className="absolute -right-8 -top-8 h-40 w-40 rounded-full bg-sky-500 blur-3xl opacity-20" />
        <div className="relative">
          <p className="text-[10px] font-black uppercase tracking-[0.35em] text-sky-400 mb-3">Overview</p>
          <h1 className="text-4xl md:text-5xl font-black text-white font-outfit tracking-tight uppercase">{guild.name}</h1>
          <p className="text-slate-400 text-sm mt-3 max-w-2xl">
            Real-time server protection posture with module-level security readiness.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Server details */}
        <div className="xl:col-span-2 rounded-[28px] border border-white/[0.05] bg-[#0d0d12] p-7 space-y-6">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-black text-white font-outfit">Server Details</h2>
            <SyncButton />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <CopyField label="Server Name" value={guild.name} />
            <CopyField label="Server ID" value={String(guild.id)} />
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {detailBoxes.map((box) => (
              <div key={box.label} className="px-4 py-3 rounded-xl border border-white/[0.05] bg-[#0d0d12]">
                <p className="flex items-center gap-1.5 text-[10px] font-black uppercase tracking-widest text-slate-500">
                  <box.icon className="h-3 w-3" /> {box.label}
                </p>
                <p className="text-sm font-bold text-white mt-1">{box.value}</p>
              </div>
            ))}
          </div>

          <div className="rounded-2xl border border-white/[0.05] bg-white/[0.02] p-4">
            {pctRows.map((row) => (
              <div key={row.name} className="py-2.5 px-2 border-b border-white/[0.04] last:border-b-0">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-bold text-slate-300">{row.name}</span>
                  <span className={cn("text-xs font-black", pctColor(row.pct))}>{row.pct}%</span>
                </div>
                <div className="h-1.5 rounded-full bg-white/[0.04] overflow-hidden">
                  <div
                    className={cn(
                      "h-full rounded-full transition-all duration-700",
                      row.pct < 40 ? "bg-red-500" : row.pct < 71 ? "bg-amber-500" : row.pct < 91 ? "bg-emerald-500" : "bg-teal-400"
                    )}
                    style={{ width: `${row.pct}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Protecton score */}
        <div className="rounded-[28px] border border-white/[0.05] bg-[#0d0d12] p-7 flex flex-col">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-base font-black text-white font-outfit">Overall Protection Score</h2>
            <span className="px-2.5 py-1 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-[9px] font-black uppercase tracking-widest text-emerald-400">Live</span>
          </div>
          <ProtectionRing score={sec.score} />
          <div className="mt-6 space-y-2.5 rounded-2xl border border-white/[0.05] bg-white/[0.02] p-4">
            {[
              { c: "bg-red-500", range: "0-39%", verdict: "High Risk" },
              { c: "bg-amber-500", range: "40-70%", verdict: "Moderate" },
              { c: "bg-emerald-500", range: "71-90%", verdict: "Protected" },
              { c: "bg-teal-400", range: "91-100%", verdict: "Fully Secured" },
            ].map((l) => (
              <div key={l.range} className="flex items-center justify-between text-[11px]">
                <span className="flex items-center gap-2 font-bold text-slate-400">
                  <span className={cn("h-2 w-2 rounded-full", l.c)} /> {l.range}%
                </span>
                <span className="font-black text-slate-300">{l.verdict}</span>
              </div>
            ))}
          </div>
          <p className="text-[10px] text-slate-600 mt-4 leading-relaxed">
            This score is based on {(process.env.NEXT_PUBLIC_BRAND_NAME || "Nylia").toLowerCase()} protection modules, not Discord server settings.
          </p>
        </div>
      </div>

      {/* Three module status cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="rounded-[28px] border border-amber-500/25 bg-amber-500/[0.04] p-6">
          <div className="flex items-start justify-between mb-4">
            <div>
              <h3 className="text-sm font-black text-white font-outfit">Nuke Protection</h3>
              <p className="text-[11px] text-slate-500 mt-1">{sec.antinuke_enabled ? "Antinuke is watching this server." : "Antinuke disabled"}</p>
            </div>
            <Shield className="h-5 w-5 text-amber-500" />
          </div>
          <div className="border-t border-white/[0.05] pt-2 divide-y divide-white/[0.04]">
            <StatusRow label="Enabled" ok={sec.antinuke_enabled} />
            <StatusRow label="Logging" ok={sec.logging_events.length > 0} />
            <StatusRow label="Whitelisted" ok={sec.antinuke_whitelist_count > 0} />
          </div>
        </div>

        <div className="rounded-[28px] border border-red-500/25 bg-red-500/[0.04] p-6">
          <div className="flex items-start justify-between mb-4">
            <div>
              <h3 className="text-sm font-black text-white font-outfit">AntiBetray Mode</h3>
              <p className="text-[11px] text-slate-500 mt-1">{sec.antinuke_extraowner_count > 0 ? "Extra owner trust layer active." : "Trust layer inactive"}</p>
            </div>
            <ShieldAlert className="h-5 w-5 text-red-500" />
          </div>
          <div className="border-t border-white/[0.05] pt-2 divide-y divide-white/[0.04]">
            <StatusRow label="Enabled" ok={sec.antinuke_enabled} />
            <StatusRow label="Extra Owners Set" ok={sec.antinuke_extraowner_count > 0} />
            <StatusRow label="Whitelist Active" ok={sec.antinuke_whitelist_count > 0} />
          </div>
        </div>

        <div className="rounded-[28px] border border-sky-500/25 bg-sky-500/[0.04] p-6">
          <div className="flex items-start justify-between mb-4">
            <div>
              <h3 className="text-sm font-black text-white font-outfit">Automod</h3>
              <p className="text-[11px] text-slate-500 mt-1">{sec.automod_enabled ? `${sec.automod_rules.length || 0} active rules configured.` : "Automod currently inactive"}</p>
            </div>
            <Cog className="h-5 w-5 text-sky-500" />
          </div>
          <div className="border-t border-white/[0.05] pt-2 divide-y divide-white/[0.04]">
            <StatusRow label="Enabled" ok={sec.automod_enabled} />
            <StatusRow label="Events Configured" ok={sec.automod_rules.length > 0} />
            <StatusRow label="Logging" ok={sec.logging_events.length > 0} />
          </div>
        </div>
      </div>

      {/* Intelligent security modules */}
      <div className="rounded-[28px] border border-white/[0.05] bg-[#0d0d12] p-7">
        <h2 className="text-base font-black text-white font-outfit mb-6">Protect your server with Intelligent Security modules</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
          {securityTiles.map((tile) => <ModuleCard key={tile.title} tile={tile} guildId={guildId} />)}
        </div>
      </div>

      {/* Management grid */}
      <div className="rounded-[28px] border border-white/[0.05] bg-[#0d0d12] p-7">
        <h2 className="text-base font-black text-white font-outfit mb-6">General Overview &amp; Management</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
          {managementTiles.map((tile) => <ModuleCard key={tile.title} tile={tile} guildId={guildId} />)}
        </div>
      </div>

      {/* Streamline / automate + orbit visual */}
      <div className="rounded-[28px] border border-white/[0.05] bg-[#0d0d12] p-7">
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-8 items-start">
          <div className="xl:col-span-2">
            <h2 className="text-base font-black text-white font-outfit mb-6">
              Streamline server management and automate essential operations across your server.
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              {streamlineTiles.map((tile) => <ModuleCard key={tile.title} tile={tile} guildId={guildId} />)}
            </div>
          </div>

          {/* Decorative orbital visual — honours reduced-motion preferences */}
          <div className="hidden xl:flex relative h-[420px] items-center justify-center motion-reduce:hidden" aria-hidden="true">
            {[220, 330, 440].map((size, i) => (
              <div
                key={size}
                className="absolute rounded-full border border-dashed border-white/[0.07] motion-safe:animate-[spin_40s_linear_infinite]"
                style={{ width: size, height: size, animationDuration: `${30 + i * 12}s` }}
              />
            ))}
            <div className="h-16 w-16 rounded-full overflow-hidden border border-red-500/40 shadow-[0_0_40px_rgba(239,68,68,0.25)]">
              {guild.icon ? (
                <img src={guild.icon} alt="" className="h-full w-full object-cover" />
              ) : (
                <div className="h-full w-full bg-[#15151b] flex items-center justify-center text-lg font-black text-white">
                  {guild.name.charAt(0).toUpperCase()}
                </div>
              )}
            </div>
            {[
              { top: "6%", left: "58%", color: "bg-emerald-500" },
              { top: "24%", right: "2%", color: "bg-sky-500" },
              { bottom: "18%", left: "30%", color: "bg-amber-500" },
              { bottom: "4%", right: "26%", color: "bg-purple-500" },
              { top: "40%", left: "4%", color: "bg-pink-500" },
            ].map((dot, i) => (
              <span key={i} className={cn("absolute h-2.5 w-2.5 rounded-full", dot.color)} style={{ top: dot.top, left: dot.left, right: dot.right, bottom: dot.bottom }} />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
