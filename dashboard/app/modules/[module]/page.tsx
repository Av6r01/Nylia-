"use client";

import React, { use, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ArrowRight, Sparkles } from "lucide-react";
import { PublicShell } from "@/components/public-shell";
import { moduleDescription, moduleSlug } from "@/lib/module-info";
import { cn } from "@/lib/utils";
import type { CommandRegistry } from "@/types/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export default function ModuleDetailPage({ params }: { params: Promise<{ module: string }> }) {
  const { module: slug } = use(params);
  const [registry, setRegistry] = useState<CommandRegistry | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetch(`${API_BASE}/bot/commands`)
      .then(async (r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json() as Promise<CommandRegistry>; })
      .then((d) => { if (!cancelled) setRegistry(d); })
      .catch(() => { if (!cancelled) setError("Could not reach the live bot API."); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, []);

  const match = useMemo(() => {
    if (!registry) return null;
    const name = Object.keys(registry.categories).find((c) => moduleSlug(c) === slug);
    if (!name) return null;
    const commands = registry.commands.filter((c) => c.category === name);
    return { name, commands, description: moduleDescription(name, commands.length, commands.map((c) => c.description)) };
  }, [registry, slug]);

  return (
    <PublicShell active="/modules">
      <main className="px-5 sm:px-8 py-14 sm:py-20">
        <div className="max-w-5xl mx-auto">
          <Link href="/modules" className="inline-flex items-center gap-2 text-[12px] font-bold uppercase tracking-[0.18em] text-slate-500 hover:text-white transition-colors">
            <ArrowLeft className="h-4 w-4" /> All modules
          </Link>

          {loading ? (
            <div className="mt-10 space-y-4" aria-label="Loading module">
              <div className="skeleton h-12 w-2/3" />
              <div className="skeleton h-24" />
              {Array.from({ length: 4 }).map((_, i) => <div key={i} className="skeleton h-16" />)}
            </div>
          ) : error || !match ? (
            <div className="mt-12 rounded-3xl border border-dashed border-white/[0.1] bg-white/[0.015] p-12 text-center">
              <h1 className="font-display text-2xl font-bold text-white">Module not found</h1>
              <p className="mt-2 text-sm text-slate-500">
                {error || "No live cog matches this name. Browse the directory — the module list is generated from the running bot."}
              </p>
              <Link href="/modules" className="mt-6 inline-flex items-center gap-2 rounded-xl bg-iris-600 hover:bg-iris-500 px-5 py-2.5 text-xs font-bold uppercase tracking-wider text-white transition-colors">
                Browse modules <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          ) : (
            <>
              <div className="mt-8 flex flex-col sm:flex-row sm:items-center gap-5">
                <span className="h-20 w-20 rounded-[1.6rem] border border-iris-500/25 bg-iris-500/10 text-iris-200 flex items-center justify-center font-display text-3xl font-bold animate-float shrink-0">
                  {match.name.charAt(0).toUpperCase()}
                </span>
                <div>
                  <h1 className="font-display text-4xl sm:text-5xl font-bold tracking-tight text-white">{match.name}</h1>
                  <p className="mt-2 text-[12px] font-bold uppercase tracking-[0.18em] text-slate-500">
                    {match.commands.length} commands · {match.commands.filter((c) => c.slash_available).length} slash-available · {match.commands.filter((c) => c.is_subcommand).length} subcommands
                  </p>
                </div>
              </div>
              <p className="mt-6 text-lg leading-relaxed text-slate-300 max-w-3xl">{match.description}</p>

              <div className="mt-8 flex flex-wrap gap-3">
                <Link href={`/commands?category=${encodeURIComponent(match.name)}`} className="inline-flex items-center gap-2 h-11 px-6 rounded-xl bg-iris-600 hover:bg-iris-500 text-white text-sm font-bold uppercase tracking-wider shadow-glow transition-all">
                  Open in Command Explorer <ArrowRight className="h-4 w-4" />
                </Link>
                <Link href="/dashboard" className="inline-flex items-center gap-2 h-11 px-6 rounded-xl border border-white/12 bg-white/[0.03] hover:bg-white/[0.07] text-white text-sm font-bold uppercase tracking-wider transition-colors">
                  Manage in dashboard
                </Link>
              </div>

              <h2 className="mt-12 font-display text-2xl font-bold text-white">Commands in this module</h2>
              <ul className="mt-5 divide-y divide-white/[0.05] rounded-3xl border border-white/[0.07] bg-ink-850 overflow-hidden">
                {match.commands.map((c) => (
                  <li key={c.id}>
                    <Link href={`/commands?q=${encodeURIComponent(c.qualified_name)}`} className="flex flex-wrap items-center gap-3 px-5 py-3.5 hover:bg-white/[0.025] transition-colors group">
                      <code className="font-bold text-white text-sm">
                        {c.is_subcommand && <span className="text-slate-500">↳ </span>}
                        {c.prefix_available ? ">" : ""}{c.qualified_name}
                      </code>
                      {c.slash_available && (
                        <span className="inline-flex items-center gap-1 rounded-full border border-iris-500/25 bg-iris-500/10 px-2 py-0.5 text-[10px] font-bold text-iris-200">
                          <Sparkles className="h-3 w-3" /> /{c.qualified_name}
                        </span>
                      )}
                      <span className={cn("ml-auto text-[13px] text-slate-500 truncate max-w-[420px] hidden md:block")}>{c.description}</span>
                      <ArrowRight className="h-4 w-4 text-slate-600 group-hover:text-iris-300 transition-colors" />
                    </Link>
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
      </main>
    </PublicShell>
  );
}
