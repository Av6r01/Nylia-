"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Bot, LifeBuoy, Globe2, ShieldCheck, Cpu, Database, Layers } from "lucide-react";
import { PublicShell } from "@/components/public-shell";
import type { BotInfo, CommandRegistry } from "@/types/api";

const SUPPORT_URL = process.env.NEXT_PUBLIC_SUPPORT_SERVER || "https://discord.gg/TWtY6JDnVr";
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export default function AboutPage() {
  const [info, setInfo] = useState<BotInfo | null>(null);
  const [registry, setRegistry] = useState<CommandRegistry | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [i, r] = await Promise.all([fetch(`${API_BASE}/bot/info`), fetch(`${API_BASE}/bot/commands`)]);
        if (!cancelled && i.ok) setInfo(await i.json());
        if (!cancelled && r.ok) setRegistry(await r.json());
      } catch { /* avatar/stats fall back to brand tile + dashes */ }
    })();
    return () => { cancelled = true; };
  }, []);

  const counts = registry?.counts;

  return (
    <PublicShell active="/about">
      <main className="px-5 sm:px-8 py-16 sm:py-20">
        <div className="max-w-5xl mx-auto">
          <p className="text-[11px] font-bold uppercase tracking-[0.3em] text-iris-300">About Nylia</p>
          <div className="mt-6 flex flex-col sm:flex-row gap-7 sm:items-center">
            {info?.avatar_url ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={info.avatar_url} alt="Nylia avatar" className="h-28 w-28 rounded-[2rem] border border-white/15 object-cover shadow-lift animate-float" />
            ) : (
              <span className="h-28 w-28 rounded-[2rem] bg-iris-sheen flex items-center justify-center animate-float shrink-0"><Bot className="h-14 w-14 text-white" /></span>
            )}
            <div>
              <h1 className="font-display text-4xl sm:text-5xl font-bold tracking-tight text-white">
                The Discord management platform that grew out of a utility bot.
              </h1>
              <p className="mt-3 text-slate-400 max-w-2xl leading-relaxed">
                Nylia combines anti-nuke security, moderation, automod, music, tickets, leveling
                and automation in one bot — configured per server from a live dashboard.
              </p>
            </div>
          </div>

          <div className="mt-12 grid sm:grid-cols-3 gap-4">
            {[
              [Cpu, "Loaded modules", info?.cog_count ?? counts?.cogs],
              [Layers, "Documented commands", counts?.total_unique],
              [ShieldCheck, "Slash top-level", counts?.slash_top_level],
            ].map(([Icon, label, value]: any) => (
              <div key={label} className="rounded-3xl border border-white/[0.07] bg-ink-850 p-6">
                <Icon className="h-5 w-5 text-iris-300" />
                <p className="mt-3 font-display text-3xl font-bold text-white">{value ?? "—"}</p>
                <p className="mt-1 text-[11px] font-bold uppercase tracking-[0.16em] text-slate-500">{label} (live)</p>
              </div>
            ))}
          </div>

          <section className="mt-14 space-y-6 text-slate-300 leading-relaxed">
            <h2 className="font-display text-3xl font-bold text-white">What Nylia is</h2>
            <p>
              Nylia is a multi-purpose Discord bot built around one idea: server management should be
              configured once, in one place, and enforced consistently. Security (anti-nuke trust tiers,
              whitelist and extra-owner layers, emergency lockdown), moderation (warnings, timeouts,
              lockdowns), automod (spam, caps, links, invites, keywords), tickets, leveling and economy,
              music and voice management, welcome/verification flows and logging are all first-class
              modules with per-guild configuration — not loose command scripts.
            </p>
            <h2 className="font-display text-3xl font-bold text-white pt-4">Architecture</h2>
            <p>
              A single discord.py process owns the Discord gateway connection and all feature logic.
              The same process serves a FastAPI backend (commands registry, guild configuration,
              statistics, audit trail) that this website consumes after Discord OAuth. Configuration
              lives in per-guild SQLite databases operated by the bot, so settings persist across
              restarts and servers never overwrite each other. The public Command Explorer and the
              dashboard module pages are generated from the bot&apos;s live registry — what the website
              shows is exactly what the running bot implements.
            </p>
            <h2 className="font-display text-3xl font-bold text-white pt-4 flex items-center gap-3">
              <Database className="h-7 w-7 text-iris-400" /> Data &amp; safety model
            </h2>
            <p>
              Every dashboard request is authorized server-side: Discord OAuth identity, guild
              Manage/Admin permissions, and an explicit bot-owner allowlist for global views.
              Dashboard mutations are recorded in an append-only audit log (global owner view and
              per-guild views are strictly separated by guild ID). Secrets never reach the browser.
              Details are in our <Link href="/privacy" className="text-iris-300 hover:text-iris-200 underline underline-offset-4">Privacy Policy</Link>.
            </p>
          </section>

          <section className="mt-14 rounded-3xl border border-white/[0.07] bg-ink-850 p-7 sm:p-8" id="developer">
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
            <p className="mt-5 text-slate-400 leading-relaxed">
              Nylia is built and maintained by the Nylia Development team. The public record of the
              project — source code, commit history and deployment guides — lives on GitHub, and
              community support runs through the official support server.
            </p>
            <div className="mt-6 flex flex-wrap gap-2.5">
              <a href="https://github.com/Av6r01/Nylia-" target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-2 rounded-xl border border-white/12 bg-white/[0.03] px-4 py-2.5 text-[12px] font-bold uppercase tracking-wider text-white hover:bg-white/[0.07] transition-colors">
                <Globe2 className="h-4 w-4 text-iris-300" /> GitHub repository
              </a>
              <a href={SUPPORT_URL} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-2 rounded-xl bg-iris-600 hover:bg-iris-500 px-4 py-2.5 text-[12px] font-bold uppercase tracking-wider text-white shadow-glow transition-colors">
                <LifeBuoy className="h-4 w-4" /> Support server
              </a>
            </div>
            <p className="mt-5 text-[11px] leading-relaxed text-slate-600">
              Maintainer details are taken from public project metadata (repository ownership and
              commit history). No personal contact details are published; please use the support server.
            </p>
          </section>
        </div>
      </main>
    </PublicShell>
  );
}
