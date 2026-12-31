/**
 * ╔══════════════════════════════════════════════════════════════════╗
 * ║            Nylia — Discord Bot Platform (public site)            ║
 * ║   discord  ──  https://discord.gg/TWtY6JDnVr                      ║
 * ╚══════════════════════════════════════════════════════════════════╝
 */

"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { signIn, useSession } from "next-auth/react";
import {
  ShieldCheck, Zap, BarChart3, Ticket, MessageSquareText, Terminal,
  ArrowRight, Bot, Layers, Sparkles, Users2, Server, Cpu, Globe2,
  ChevronDown, LifeBuoy, LayoutDashboard, Plus, Search, Music4, Gavel, Eye,
} from "lucide-react";
import { cn } from "@/lib/utils";
import type { BotInfo, CommandRegistry } from "@/types/api";

const SUPPORT_URL =
  process.env.NEXT_PUBLIC_SUPPORT_SERVER || "https://discord.gg/TWtY6JDnVr";
const CLIENT_ID =
  process.env.NEXT_PUBLIC_DISCORD_CLIENT_ID || process.env.NEXT_PUBLIC_DISCORD_CLIENT_ID;
const INVITE_URL =
  process.env.NEXT_PUBLIC_DISCORD_INVITE_URL ||
  `https://discord.com/oauth2/authorize?client_id=${CLIENT_ID || "1552382272563576912"}&permissions=8&integration_type=0&scope=bot+applications.commands`;

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

const FEATURES = [
  {
    icon: ShieldCheck,
    title: "Security & Antinuke",
    desc: "Trust-tier anti-nuke, whitelists, emergency lockdown and security scoring that stops rogue admins and raid bots before damage spreads.",
    href: "/commands?category=Antinuke",
    accent: "text-rose-400 bg-rose-500/10 border-rose-500/20",
  },
  {
    icon: Gavel,
    title: "Moderation & Automod",
    desc: "Bans, kicks, timeouts, warnings, lockdowns and spam/link/invite filtering with per-server rules and bypass roles.",
    href: "/commands?category=Moderation",
    accent: "text-amber-400 bg-amber-500/10 border-amber-500/20",
  },
  {
    icon: Music4,
    title: "Music & Voice",
    desc: "Lavalink playback with queues, playlists and filters — plus VoiceMaster temp channels, VC moderation and guard roles.",
    href: "/commands?category=Music",
    accent: "text-emerald-400 bg-emerald-500/10 border-emerald-500/20",
  },
  {
    icon: Ticket,
    title: "Tickets & Applications",
    desc: "Persistent support tickets with categories, staff claim/close flows and transcripts, plus modal application forms with review queues.",
    href: "/dashboard",
    accent: "text-iris-300 bg-iris-500/10 border-iris-500/25",
  },
  {
    icon: BarChart3,
    title: "Leveling, Economy & Games",
    desc: "XP leaderboards, coins and shop, hunting/zoo progression, betting games, trivia and interactive game commands.",
    href: "/commands?category=Economy",
    accent: "text-sky-400 bg-sky-500/10 border-sky-500/20",
  },
  {
    icon: Zap,
    title: "Automation & Webhooks",
    desc: "Auto responders, autoresonce roles, reaction roles, sticky messages, scheduled events, logging and full webhook management.",
    href: "/commands?category=Utility",
    accent: "text-fuchsia-400 bg-fuchsia-500/10 border-fuchsia-500/20",
  },
];

const FAQS = [
  {
    q: "Is Nylia free to use?",
    a: "The core bot is free for every community. Premium features (lifetime or timed) unlock extras such as no-prefix access and priority modules, redeemable with keys from the bot itself.",
  },
  {
    q: "How secure is my server data?",
    a: "Dashboard access uses Discord OAuth; every API request is re-validated server-side against your Discord permissions. Settings are scoped per-guild, the bot token never reaches the browser, and privileged actions are audit-logged.",
  },
  {
    q: "Can I migrate from another bot?",
    a: "Nylia stores its own per-guild configuration (prefix, automod, logging, leveling and more) in its SQLite databases. Re-importing a server is a matter of inviting Nylia and configuring the modules you use — nothing is overwritten silently.",
  },
  {
    q: "Prefix or slash commands?",
    a: "Both. Hybrid commands work with your server prefix (default >) and as slash commands; team members can also be granted no-prefix access. The public Command Explorer lists exactly how every command is invoked.",
  },
];

function formatCount(n?: number) {
  if (n === undefined || n === null) return "—";
  return n.toLocaleString("en-US");
}

export default function LandingPage() {
  const { status } = useSession();
  const [info, setInfo] = useState<BotInfo | null>(null);
  const [registry, setRegistry] = useState<CommandRegistry | null>(null);
  const [openFaq, setOpenFaq] = useState(0);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [infoRes, regRes] = await Promise.all([
          fetch(`${API_BASE}/bot/info`),
          fetch(`${API_BASE}/bot/commands`),
        ]);
        if (!cancelled && infoRes.ok) setInfo(await infoRes.json());
        if (!cancelled && regRes.ok) setRegistry(await regRes.json());
      } catch {
        /* stats simply remain em-dashes; the site never invents numbers */
      }
    })();
    return () => { cancelled = true; };
  }, []);

  const counts = registry?.counts;
  const topCategories = registry
    ? Object.entries(registry.categories).sort((a, b) => b[1] - a[1]).slice(0, 8)
    : [];

  const stats = [
    { icon: Server, label: "Servers served", value: formatCount(info?.guilds) },
    { icon: Users2, label: "Users reached", value: formatCount(info?.users) },
    { icon: Cpu, label: "Loaded modules (cogs)", value: formatCount(info?.cog_count ?? counts?.cogs) },
    { icon: Terminal, label: "Documented commands", value: formatCount(counts?.total_unique) },
  ];

  return (
    <div className="min-h-screen bg-ink-950 text-slate-200 overflow-x-hidden">
      {/* Ambient background */}
      <div className="fixed inset-0 pointer-events-none z-0" aria-hidden>
        <div className="absolute -top-40 left-1/2 -translate-x-1/2 w-[900px] h-[480px] rounded-full bg-iris-600/[0.13] blur-[140px]" />
        <div className="absolute bottom-0 right-[-10%] w-[560px] h-[380px] rounded-full bg-cyan-500/[0.05] blur-[120px]" />
        <div className="absolute inset-0 bg-[linear-gradient(to_right,rgba(255,255,255,0.025)_1px,transparent_1px),linear-gradient(to_bottom,rgba(255,255,255,0.025)_1px,transparent_1px)] bg-[size:72px_72px] [mask-image:radial-gradient(ellipse_70%_50%_at_50%_0%,black,transparent)]" />
      </div>

      {/* Navigation */}
      <nav className="fixed top-0 inset-x-0 z-50 border-b border-white/[0.05] bg-ink-950/80 backdrop-blur-xl">
        <div className="max-w-7xl mx-auto px-5 sm:px-8 h-[72px] flex items-center justify-between gap-4">
          <Link href="/" className="flex items-center gap-3 min-w-0">
            {info?.avatar_url ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={info.avatar_url} alt="Nylia avatar" className="h-10 w-10 rounded-xl border border-white/15 object-cover" />
            ) : (
              <span className="h-10 w-10 rounded-xl bg-iris-sheen flex items-center justify-center shadow-glow shrink-0">
                <Bot className="h-5 w-5 text-white" />
              </span>
            )}
            <span className="leading-tight min-w-0">
              <span className="block font-display font-bold text-white tracking-tight truncate">
                {process.env.NEXT_PUBLIC_BRAND_NAME || "Nylia"}
              </span>
              <span className="block text-[9px] font-bold uppercase tracking-[0.28em] text-iris-300">Bot Platform</span>
            </span>
          </Link>

          <div className="hidden lg:flex items-center gap-8 text-[13px] font-semibold text-slate-400">
            <Link href="#features" className="hover:text-white transition-colors">Features</Link>
            <Link href="#about" className="hover:text-white transition-colors">About</Link>
            <Link href="#modules" className="hover:text-white transition-colors">Modules</Link>
            <Link href="/commands" className="hover:text-white transition-colors">Commands</Link>
            <Link href="/docs" className="hover:text-white transition-colors">Docs</Link>
            <a href={SUPPORT_URL} target="_blank" rel="noopener noreferrer" className="hover:text-white transition-colors">Support</a>
          </div>

          <div className="flex items-center gap-2 sm:gap-3 shrink-0">
            <a
              href={INVITE_URL}
              target="_blank"
              rel="noopener noreferrer"
              className="hidden sm:inline-flex items-center gap-2 h-10 px-4 rounded-xl border border-white/10 bg-white/[0.03] text-[12px] font-bold uppercase tracking-wider text-slate-200 hover:bg-white/[0.07] transition-colors"
            >
              <Plus className="h-4 w-4" /> Add to Discord
            </a>
            <button
              onClick={() => signIn("discord", { callbackUrl: "/dashboard" })}
              className="inline-flex items-center gap-2 h-10 px-4 sm:px-5 rounded-xl bg-iris-600 hover:bg-iris-500 text-white text-[12px] font-bold uppercase tracking-wider shadow-glow transition-all active:scale-[0.98]"
            >
              <LayoutDashboard className="h-4 w-4" />
              <span className="hidden sm:inline">{status === "authenticated" ? "Open Dashboard" : "Sign in"}</span>
              <span className="sm:hidden">Sign in</span>
            </button>
          </div>
        </div>
      </nav>

      <main className="relative z-10">
        {/* Hero */}
        <header className="relative overflow-hidden px-5 sm:px-8 pt-36 sm:pt-44 pb-20">
          {/* Supplied-library background (music_violet_wave, optimized) */}
          <img
            src="/assets/hero-music-violet-wave.jpg"
            alt=""
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 h-full w-full object-cover opacity-60"
          />
          <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-ink-950/40 via-ink-950/70 to-ink-950" aria-hidden="true" />
          <div className="relative max-w-7xl mx-auto grid lg:grid-cols-[1.15fr_0.85fr] gap-14 items-center">
            <div>
              <div className="inline-flex items-center gap-2.5 px-4 py-2 rounded-full border border-iris-500/25 bg-iris-500/[0.08] text-iris-200 text-[11px] font-bold uppercase tracking-[0.18em]">
                <span className="relative flex h-2 w-2">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-400" />
                </span>
                {info ? "Live — connected to the running bot" : "Discord management platform"}
              </div>
              <h1 className="mt-7 font-display text-5xl sm:text-6xl xl:text-7xl font-bold tracking-tight text-white leading-[1.02]">
                Run your server<br />
                <span className="bg-iris-sheen bg-clip-text text-transparent">without the chaos.</span>
              </h1>
              <p className="mt-6 text-lg text-slate-400 leading-relaxed max-w-2xl">
                Nylia is a full Discord management platform — antinuke security, moderation,
                automod, music, tickets, leveling and automation — managed from one live
                dashboard that reflects the actual running bot, command by command.
              </p>
              <div className="mt-9 flex flex-col sm:flex-row gap-3">
                <a
                  href={INVITE_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center justify-center gap-2 h-12 px-7 rounded-xl bg-iris-600 hover:bg-iris-500 text-white text-sm font-bold uppercase tracking-wider shadow-glow transition-all active:scale-[0.98]"
                >
                  <Plus className="h-4 w-4" /> Add to Discord
                </a>
                <Link
                  href="/commands"
                  className="inline-flex items-center justify-center gap-2 h-12 px-7 rounded-xl border border-white/12 bg-white/[0.04] hover:bg-white/[0.08] text-white text-sm font-bold uppercase tracking-wider transition-colors"
                >
                  <Terminal className="h-4 w-4" /> Explore commands
                </Link>
                <a
                  href={SUPPORT_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center justify-center gap-2 h-12 px-7 rounded-xl text-slate-300 hover:text-white text-sm font-bold uppercase tracking-wider transition-colors"
                >
                  <LifeBuoy className="h-4 w-4" /> Support server
                </a>
              </div>
              <div className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-[12px] font-semibold text-slate-500">
                <span className="inline-flex items-center gap-1.5"><ShieldCheck className="h-3.5 w-3.5 text-emerald-400" /> Per-guild permission checks</span>
                <span className="inline-flex items-center gap-1.5"><Zap className="h-3.5 w-3.5 text-iris-300" /> Prefix, slash & no-prefix</span>
                <span className="inline-flex items-center gap-1.5"><Eye className="h-3.5 w-3.5 text-sky-400" /> Audit-logged admin actions</span>
              </div>
            </div>

            {/* Identity card */}
            <div className="relative">
              <div className="absolute -inset-6 bg-iris-600/15 blur-[70px] rounded-full" aria-hidden />
              <div className="relative rounded-3xl border border-white/[0.08] bg-ink-850/90 shadow-lift p-7 animate-float-slow">
                <div className="flex items-center gap-4">
                  {info?.avatar_url ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img src={info.avatar_url} alt="Nylia bot avatar" className="h-20 w-20 rounded-2xl border border-white/15 object-cover" />
                  ) : (
                    <span className="h-20 w-20 rounded-2xl bg-iris-sheen flex items-center justify-center shrink-0">
                      <Bot className="h-10 w-10 text-white" />
                    </span>
                  )}
                  <div className="min-w-0">
                    <p className="font-display text-2xl font-bold text-white truncate">{info?.name || process.env.NEXT_PUBLIC_BRAND_NAME || "Nylia"}</p>
                    <p className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500 mt-1">Discord application{info?.id ? ` · ${info.id}` : ""}</p>
                    <p className="mt-2 inline-flex items-center gap-1.5 text-[11px] font-bold text-emerald-300">
                      <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                      {info ? `Online · ${info.latency}` : "Connecting to live bot…"}
                    </p>
                  </div>
                </div>
                <dl className="mt-7 grid grid-cols-2 gap-3">
                  {stats.map((s) => (
                    <div key={s.label} className="rounded-2xl border border-white/[0.06] bg-white/[0.025] px-4 py-3.5">
                      <dt className="text-[10px] font-bold uppercase tracking-[0.16em] text-slate-500 flex items-center gap-1.5">
                        <s.icon className="h-3.5 w-3.5 text-iris-300" /> {s.label}
                      </dt>
                      <dd className="mt-1 font-display text-xl font-bold text-white">{s.value}</dd>
                    </div>
                  ))}
                </dl>
                <div className="mt-5 flex items-center justify-between rounded-2xl border border-white/[0.06] bg-white/[0.02] px-4 py-3 text-[12px]">
                  <span className="font-semibold text-slate-400">Slash commands registered</span>
                  <span className="font-bold text-white">{formatCount(counts?.slash_top_level)} top-level · {formatCount(counts?.slash_available)} incl. subcommands</span>
                </div>
              </div>
            </div>
          </div>
        </header>

        {/* Features */}
        <section id="features" className="px-5 sm:px-8 py-20 border-t border-white/[0.04]">
          <div className="max-w-7xl mx-auto">
            <p className="text-[11px] font-bold uppercase tracking-[0.3em] text-iris-300">What Nylia does</p>
            <h2 className="mt-3 font-display text-4xl sm:text-5xl font-bold text-white tracking-tight max-w-2xl">
              One bot for security, fun and server care.
            </h2>
            <p className="mt-4 text-slate-400 max-w-2xl leading-relaxed">
              Every module below is implemented in the running bot. Open any card to see its
              real commands in the Command Explorer — nothing here is a mockup.
            </p>
            <div className="mt-12 grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
              {FEATURES.map((f) => (
                <Link key={f.title} href={f.href} className="group rounded-3xl border border-white/[0.07] bg-ink-850 p-6 hover:border-iris-500/40 hover:shadow-lift transition-all">
                  <span
                    className={cn("inline-flex h-11 w-11 items-center justify-center rounded-2xl border animate-float", f.accent)}
                    style={{ animationDelay: `${FEATURES.indexOf(f) * 0.7}s` }}
                  >
                    <f.icon className="h-5 w-5" />
                  </span>
                  <h3 className="mt-5 font-display text-lg font-bold text-white flex items-center gap-2">
                    {f.title}
                    <ArrowRight className="h-4 w-4 text-slate-500 group-hover:text-iris-300 group-hover:translate-x-0.5 transition-all" />
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-400">{f.desc}</p>
                </Link>
              ))}
            </div>
          </div>
        </section>

        {/* Modules / catalog preview */}
        <section id="modules" className="px-5 sm:px-8 py-20 border-t border-white/[0.04] bg-white/[0.012]">
          <div className="max-w-7xl mx-auto grid lg:grid-cols-2 gap-12 items-start">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-[0.3em] text-iris-300">Command catalog</p>
              <h2 className="mt-3 font-display text-4xl font-bold text-white tracking-tight">Every command, documented live.</h2>
              <p className="mt-4 text-slate-400 leading-relaxed">
                The explorer is generated from the running bot — prefix, slash and hybrid
                commands, subcommands, aliases, permissions, cooldowns and usage. Search by
                name, alias or description, then open a command for its full reference.
              </p>
              <div className="mt-7 flex flex-col sm:flex-row gap-3">
                <Link href="/commands" className="inline-flex items-center justify-center gap-2 h-11 px-6 rounded-xl bg-iris-600 hover:bg-iris-500 text-white text-sm font-bold uppercase tracking-wider shadow-glow transition-all">
                  <Search className="h-4 w-4" /> Open Command Explorer
                </Link>
                <Link href="/docs" className="inline-flex items-center justify-center gap-2 h-11 px-6 rounded-xl border border-white/12 bg-white/[0.03] hover:bg-white/[0.07] text-white text-sm font-bold uppercase tracking-wider transition-colors">
                  <MessageSquareText className="h-4 w-4" /> Documentation
                </Link>
              </div>
              <dl className="mt-9 grid grid-cols-3 gap-3 max-w-lg">
                {[
                  ["Prefix commands", formatCount(counts?.prefix)],
                  ["Slash-available", formatCount(counts?.slash_available)],
                  ["Aliases", formatCount(counts?.aliases)],
                ].map(([label, value]) => (
                  <div key={label} className="rounded-2xl border border-white/[0.06] bg-ink-850 px-4 py-3.5">
                    <dt className="text-[10px] font-bold uppercase tracking-[0.14em] text-slate-500">{label}</dt>
                    <dd className="mt-1 font-display text-2xl font-bold text-white">{value}</dd>
                  </div>
                ))}
              </dl>
            </div>
            <div className="rounded-3xl border border-white/[0.07] bg-ink-850 p-6">
              <p className="text-[11px] font-bold uppercase tracking-[0.24em] text-slate-500 flex items-center gap-2">
                <Layers className="h-4 w-4 text-iris-300" /> Largest live categories
              </p>
              {registry ? (
                <ul className="mt-5 space-y-1">
                  {topCategories.map(([name, count]) => (
                    <li key={name}>
                      <Link href={`/commands?category=${encodeURIComponent(name)}`} className="flex items-center justify-between rounded-xl px-3.5 py-2.5 hover:bg-white/[0.04] transition-colors group">
                        <span className="text-sm font-semibold text-slate-200 group-hover:text-white">{name}</span>
                        <span className="text-xs font-bold text-slate-500">{count} commands</span>
                      </Link>
                    </li>
                  ))}
                </ul>
              ) : (
                <div className="mt-5 space-y-3" aria-label="Loading categories">
                  {[0, 1, 2, 3, 4].map((i) => <div key={i} className="skeleton h-10" />)}
                </div>
              )}
            </div>
          </div>
        </section>

        {/* About Nylia + Developer */}
        <section id="about" className="px-5 sm:px-8 py-20 border-t border-white/[0.04]">
          <div className="max-w-7xl mx-auto">
            <p className="text-[11px] font-bold uppercase tracking-[0.3em] text-iris-300">About Nylia</p>
            <h2 className="mt-3 font-display text-4xl sm:text-5xl font-bold text-white tracking-tight max-w-3xl">
              A modular bot platform, not a pile of commands.
            </h2>
            <div className="mt-8 grid lg:grid-cols-2 gap-10 items-start">
              <div className="space-y-5 text-slate-400 leading-relaxed">
                <p>
                  Nylia started as a Discord utility bot and grew into a full server-management
                  platform: <strong className="text-slate-200">security and anti-nuke enforcement</strong>, moderation
                  and automod, music and voice management, tickets, leveling and economy, welcome
                  and verification flows, logging, webhooks and per-server automation — all configured
                  per guild from one dashboard.
                </p>
                <p>
                  Architecturally it is deliberately straightforward: a single discord.py process
                  (currently <strong className="text-slate-200">{formatCount(info?.cog_count ?? counts?.cogs)} loaded cogs</strong>) owns the
                  Discord gateway connection and the feature logic; its built-in FastAPI backend
                  exposes the same live state the bot uses — command registry, guild configuration
                  and statistics — over authenticated HTTP. This website is a Next.js application
                  that renders that live registry and writes configuration back through the same API,
                  so what you see is always what the bot will actually do.
                </p>
                <p>
                  Configuration is stored per guild in SQLite databases owned by the bot
                  (prefix, automod, antinuke trust, ticket panels, leveling, logging and more),
                  so settings survive restarts and servers never overwrite each other. Dashboard
                  writes are permission-checked server-side and recorded in an audit log.
                </p>
              </div>
              <div className="rounded-3xl border border-white/[0.07] bg-ink-850 p-7">
                <p className="text-[11px] font-bold uppercase tracking-[0.24em] text-slate-500">Developer / Maintainer</p>
                <div className="mt-5 flex items-center gap-4">
                  {info?.avatar_url ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img src={info.avatar_url} alt="Nylia avatar" className="h-16 w-16 rounded-2xl border border-white/15 object-cover" />
                  ) : (
                    <span className="h-16 w-16 rounded-2xl bg-iris-sheen flex items-center justify-center shrink-0"><Bot className="h-8 w-8 text-white" /></span>
                  )}
                  <div>
                    <p className="font-display text-xl font-bold text-white">Av6r01 — Nylia Development</p>
                    <p className="text-sm text-slate-500">Project maintainer · Repository owner</p>
                  </div>
                </div>
                <p className="mt-5 text-sm leading-relaxed text-slate-400">
                  Nylia is built and maintained by the Nylia Development team. The public record of
                  the project — source, commit history and releases — lives on GitHub; community
                  support and announcements run through the official support server.
                </p>
                <div className="mt-6 flex flex-wrap gap-2.5">
                  <a href="https://github.com/Av6r01/Nylia-" target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-2 rounded-xl border border-white/12 bg-white/[0.03] px-4 py-2.5 text-[12px] font-bold uppercase tracking-wider text-white hover:bg-white/[0.07] transition-colors">
                    <Globe2 className="h-4 w-4 text-iris-300" /> GitHub repository
                  </a>
                  <a href={SUPPORT_URL} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-2 rounded-xl bg-iris-600 hover:bg-iris-500 px-4 py-2.5 text-[12px] font-bold uppercase tracking-wider text-white shadow-glow transition-colors">
                    <LifeBuoy className="h-4 w-4" /> Support server
                  </a>
                  <Link href="/docs" className="inline-flex items-center gap-2 rounded-xl border border-white/12 bg-white/[0.03] px-4 py-2.5 text-[12px] font-bold uppercase tracking-wider text-white hover:bg-white/[0.07] transition-colors">
                    <MessageSquareText className="h-4 w-4 text-iris-300" /> Documentation
                  </Link>
                </div>
                <p className="mt-5 text-[11px] leading-relaxed text-slate-600">
                  Developer details shown here are taken from public project metadata (repository
                  ownership and commit history). No personal contact details are published.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* Why / FAQ */}
        <section className="px-5 sm:px-8 py-20 border-t border-white/[0.04]">
          <div className="max-w-7xl mx-auto grid lg:grid-cols-[0.9fr_1.1fr] gap-12">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-[0.3em] text-iris-300">Why Nylia</p>
              <h2 className="mt-3 font-display text-4xl font-bold text-white tracking-tight">Built like a platform, not a plugin.</h2>
              <ul className="mt-8 space-y-5">
                {[
                  [ShieldCheck, "Security-first defaults", "Antinuke trust tiers, whitelist and extra-owner layers, and audit logging on privileged dashboard actions."],
                  [Sparkles, "One command, every surface", "Hybrid commands work by prefix and slash; the website catalog is generated from the same live registry Discord uses."],
                  [Globe2, "Per-server configuration", "Prefix, automod, logging, leveling, tickets and more are scoped per guild and applied by the bot immediately."],
                ].map(([Icon, title, desc]: any) => (
                  <li key={title} className="flex gap-4">
                    <span className="h-10 w-10 shrink-0 rounded-xl border border-iris-500/25 bg-iris-500/10 text-iris-300 flex items-center justify-center">
                      <Icon className="h-5 w-5" />
                    </span>
                    <span>
                      <span className="block font-display font-bold text-white">{title}</span>
                      <span className="block mt-1 text-sm leading-relaxed text-slate-400">{desc}</span>
                    </span>
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <h3 className="font-display text-2xl font-bold text-white">Frequently asked questions</h3>
              <div className="mt-6 space-y-3">
                {FAQS.map((faq, i) => (
                  <div key={faq.q} className="rounded-2xl border border-white/[0.07] bg-ink-850 overflow-hidden">
                    <button
                      onClick={() => setOpenFaq(openFaq === i ? -1 : i)}
                      aria-expanded={openFaq === i}
                      className="w-full flex items-center justify-between gap-4 px-5 py-4 text-left font-semibold text-white hover:bg-white/[0.02] transition-colors"
                    >
                      {faq.q}
                      <ChevronDown className={cn("h-4 w-4 shrink-0 text-slate-500 transition-transform", openFaq === i && "rotate-180")} />
                    </button>
                    {openFaq === i && <p className="px-5 pb-5 text-sm leading-relaxed text-slate-400">{faq.a}</p>}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* Support CTA */}
        <section className="px-5 sm:px-8 pb-24">
          <div className="max-w-7xl mx-auto relative overflow-hidden rounded-[2rem] border border-iris-500/20 bg-gradient-to-br from-iris-600/[0.16] via-ink-850 to-ink-850 p-8 sm:p-12 text-center">
            <div className="absolute -top-24 left-1/2 -translate-x-1/2 w-[520px] h-[260px] rounded-full bg-iris-500/20 blur-[100px]" aria-hidden />
            <div className="relative">
              <h2 className="font-display text-3xl sm:text-4xl font-bold text-white tracking-tight">Questions? Meet the community.</h2>
              <p className="mt-3 text-slate-400 max-w-xl mx-auto">Setup help, feature requests and announcements live on the official Nylia support server.</p>
              <div className="mt-8 flex flex-col sm:flex-row justify-center gap-3">
                <a href={SUPPORT_URL} target="_blank" rel="noopener noreferrer" className="inline-flex items-center justify-center gap-2 h-12 px-7 rounded-xl bg-iris-600 hover:bg-iris-500 text-white text-sm font-bold uppercase tracking-wider shadow-glow transition-all">
                  <LifeBuoy className="h-4 w-4" /> Join the support server
                </a>
                <a href={INVITE_URL} target="_blank" rel="noopener noreferrer" className="inline-flex items-center justify-center gap-2 h-12 px-7 rounded-xl border border-white/15 bg-white/[0.04] hover:bg-white/[0.08] text-white text-sm font-bold uppercase tracking-wider transition-colors">
                  <Plus className="h-4 w-4" /> Add Nylia to Discord
                </a>
              </div>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="relative z-10 border-t border-white/[0.05] bg-ink-900/60">
        <div className="max-w-7xl mx-auto px-5 sm:px-8 py-14 grid gap-10 md:grid-cols-[1.4fr_1fr_1fr_1fr]">
          <div>
            <div className="flex items-center gap-3">
              {info?.avatar_url ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img src={info.avatar_url} alt="Nylia avatar" className="h-10 w-10 rounded-xl border border-white/15 object-cover" />
              ) : (
                <span className="h-10 w-10 rounded-xl bg-iris-sheen flex items-center justify-center"><Bot className="h-5 w-5 text-white" /></span>
              )}
              <span className="font-display font-bold text-white">{process.env.NEXT_PUBLIC_BRAND_NAME || "Nylia"}</span>
            </div>
            <p className="mt-4 text-sm leading-relaxed text-slate-500 max-w-sm">
              The Discord management platform for security, moderation, music, tickets and automation.
            </p>
            <p className="mt-5 inline-flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.18em] text-slate-500">
              <span className={cn("h-2 w-2 rounded-full", info ? "bg-emerald-400" : "bg-slate-600")} />
              {info ? `Bot online · ${info.latency}` : "Bot status unavailable"}
            </p>
          </div>
          <nav aria-label="Product">
            <h4 className="text-[11px] font-bold uppercase tracking-[0.24em] text-slate-400">Product</h4>
            <ul className="mt-4 space-y-2.5 text-sm text-slate-500">
              <li><Link href="/commands" className="hover:text-white transition-colors">Command Explorer</Link></li>
              <li><Link href="#modules" className="hover:text-white transition-colors">Modules</Link></li>
              <li><Link href="/dashboard" className="hover:text-white transition-colors">Dashboard</Link></li>
              <li><a href={INVITE_URL} target="_blank" rel="noopener noreferrer" className="hover:text-white transition-colors">Add to Discord</a></li>
            </ul>
          </nav>
          <nav aria-label="Resources">
            <h4 className="text-[11px] font-bold uppercase tracking-[0.24em] text-slate-400">Resources</h4>
            <ul className="mt-4 space-y-2.5 text-sm text-slate-500">
              <li><a href="https://github.com/Av6r01/Nylia-" target="_blank" rel="noopener noreferrer" className="hover:text-white transition-colors">GitHub Repository</a></li>
              <li><Link href="/docs" className="hover:text-white transition-colors">Documentation</Link></li>
              <li><Link href="/docs" className="hover:text-white transition-colors">API References</Link></li>
            </ul>
          </nav>
          <nav aria-label="Legal and community">
            <h4 className="text-[11px] font-bold uppercase tracking-[0.24em] text-slate-400">Community</h4>
            <ul className="mt-4 space-y-2.5 text-sm text-slate-500">
              <li><a href={SUPPORT_URL} target="_blank" rel="noopener noreferrer" className="hover:text-white transition-colors">Official Support Server</a></li>
              <li><Link href="/privacy" className="hover:text-white transition-colors">Privacy Policy</Link></li>
              <li><Link href="/terms" className="hover:text-white transition-colors">Terms of Service</Link></li>
            </ul>
          </nav>
        </div>
        <div className="border-t border-white/[0.04] py-5 px-5 sm:px-8">
          <p className="max-w-7xl mx-auto text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-600">
            © 2026 {process.env.NEXT_PUBLIC_BRAND_NAME || "Nylia"} Development
          </p>
        </div>
      </footer>
    </div>
  );
}
