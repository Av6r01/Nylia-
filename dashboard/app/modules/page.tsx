"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Layers, Search, ArrowRight } from "lucide-react";
import { PublicShell } from "@/components/public-shell";
import { moduleDescription, moduleSlug } from "@/lib/module-info";
import type { CommandRegistry } from "@/types/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export default function ModulesPage() {
  const [registry, setRegistry] = useState<CommandRegistry | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");

  useEffect(() => {
    let cancelled = false;
    fetch(`${API_BASE}/bot/commands`)
      .then(async (r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json() as Promise<CommandRegistry>; })
      .then((d) => { if (!cancelled) setRegistry(d); })
      .catch(() => { if (!cancelled) setError("Could not reach the live bot API. The module directory is generated from the running bot, so it needs the bot online."); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, []);

  const modules = useMemo(() => {
    if (!registry) return [];
    const byCategory = new Map<string, { count: number; slash: number; sample: string[] }>();
    for (const c of registry.commands) {
      const cur = byCategory.get(c.category) ?? { count: 0, slash: 0, sample: [] as string[] };
      cur.count += 1;
      if (c.slash_available) cur.slash += 1;
      if (c.description && cur.sample.length < 3) cur.sample.push(c.description);
      byCategory.set(c.category, cur);
    }
    return [...byCategory.entries()]
      .map(([name, v]) => ({ name, ...v, description: moduleDescription(name, v.count, v.sample) }))
      .sort((a, b) => b.count - a.count);
  }, [registry]);

  const visible = modules.filter((m) => {
    const q = query.trim().toLowerCase();
    return !q || m.name.toLowerCase().includes(q) || m.description.toLowerCase().includes(q);
  });

  return (
    <PublicShell active="/modules">
      <main className="px-5 sm:px-8 py-14 sm:py-20">
        <div className="max-w-7xl mx-auto">
          <p className="text-[11px] font-bold uppercase tracking-[0.3em] text-iris-300 flex items-center gap-2">
            <Layers className="h-4 w-4" /> Module Directory
          </p>
          <h1 className="mt-3 font-display text-4xl sm:text-5xl font-bold tracking-tight text-white max-w-3xl">
            Every module Nylia actually ships.
          </h1>
          <p className="mt-4 text-slate-400 max-w-2xl leading-relaxed">
            Generated live from the running bot&apos;s command registry — {registry ? `${registry.cogs.length} cogs` : "cogs"} grouped by
            their real cog names. Open a module for its description and full command list.
          </p>

          <div className="relative mt-9 max-w-xl">
            <Search className="h-4 w-4 text-slate-500 absolute left-4 top-1/2 -translate-y-1/2" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search modules…"
              aria-label="Search modules"
              className="w-full h-12 pl-11 pr-4 rounded-2xl bg-ink-850 border border-white/[0.08] text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-iris-500/60 focus:ring-2 focus:ring-iris-500/25"
            />
          </div>

          {loading ? (
            <div className="mt-10 grid sm:grid-cols-2 lg:grid-cols-3 gap-4" aria-label="Loading modules">
              {Array.from({ length: 9 }).map((_, i) => <div key={i} className="skeleton h-44" />)}
            </div>
          ) : error ? (
            <div className="mt-10 rounded-2xl border border-rose-500/25 bg-rose-500/[0.07] p-6 text-sm text-rose-200">
              <p className="font-bold text-white">Live API unreachable</p>
              <p className="mt-1 text-rose-200/80">{error}</p>
            </div>
          ) : (
            <div className="mt-10 grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {visible.map((m) => (
                <Link
                  key={m.name}
                  href={`/modules/${moduleSlug(m.name)}`}
                  className="group rounded-3xl border border-white/[0.07] bg-ink-850 p-6 hover:border-iris-500/45 hover:shadow-lift transition-all"
                >
                  <div className="flex items-start justify-between gap-3">
                    <span className="h-11 w-11 rounded-2xl border border-iris-500/25 bg-iris-500/10 text-iris-300 flex items-center justify-center font-display font-bold animate-float">
                      {m.name.charAt(0).toUpperCase()}
                    </span>
                    <span className="text-[11px] font-bold text-slate-500">{m.count} cmds · {m.slash} slash</span>
                  </div>
                  <h2 className="mt-4 font-display text-lg font-bold text-white flex items-center gap-2">
                    {m.name}
                    <ArrowRight className="h-4 w-4 text-slate-500 group-hover:text-iris-300 group-hover:translate-x-0.5 transition-all" />
                  </h2>
                  <p className="mt-2 text-sm leading-relaxed text-slate-400 line-clamp-3">{m.description}</p>
                </Link>
              ))}
              {visible.length === 0 && (
                <p className="sm:col-span-2 lg:col-span-3 text-center text-sm text-slate-500 py-10">No module matches “{query}”.</p>
              )}
            </div>
          )}
        </div>
      </main>
    </PublicShell>
  );
}
