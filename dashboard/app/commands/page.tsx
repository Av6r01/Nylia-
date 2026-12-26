"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  Search, ArrowLeft, Terminal, Sparkles, ShieldCheck, Clock3, Layers,
  ChevronRight, X, AlertCircle, Crown,
} from "lucide-react";
import { cn } from "@/lib/utils";
import type { CommandRegistry, RegistryCommand } from "@/types/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
const PAGE_SIZE = 48;

type TypeFilter = "all" | "slash" | "prefix" | "hybrid" | "owner";

function typeLabel(cmd: RegistryCommand) {
  if (cmd.command_type === "hybrid" || cmd.command_type === "hybrid_group") return "Hybrid";
  if (cmd.command_type === "prefix_group") return "Prefix group";
  if (cmd.command_type === "slash" || cmd.command_type === "slash_group") return "Slash";
  return "Prefix";
}

function Explorer() {
  const searchParams = useSearchParams();
  const [registry, setRegistry] = useState<CommandRegistry | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState(searchParams.get("q") || "");
  const [category, setCategory] = useState(searchParams.get("category") || "All");
  const [typeFilter, setTypeFilter] = useState<TypeFilter>("all");
  const [ownerOnly, setOwnerOnly] = useState(false);
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<RegistryCommand | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetch(`${API_BASE}/bot/commands`)
      .then(async (res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json() as Promise<CommandRegistry>;
      })
      .then((data) => { if (!cancelled) { setRegistry(data); setError(null); } })
      .catch(() => { if (!cancelled) setError("Could not reach the live bot API. The bot may be restarting — please retry in a moment."); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, []);

  useEffect(() => { setPage(1); }, [query, category, typeFilter, ownerOnly]);

  const commands = registry?.commands ?? [];
  const categories = useMemo(() => {
    const counts = registry?.counts;
    const base = registry ? Object.entries(registry.categories) : [];
    return [["All", commands.length] as [string, number], ...base.sort((a, b) => b[1] - a[1])];
  }, [registry, commands.length]);
  void categories;

  const categoryList = useMemo(() => {
    if (!registry) return [["All", 0] as [string, number]];
    return [["All", registry.commands.length] as [string, number],
      ...Object.entries(registry.categories).sort((a, b) => b[1] - a[1])];
  }, [registry]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return commands.filter((c) => {
      if (category !== "All" && c.category !== category) return false;
      if (ownerOnly && !c.owner_only) return false;
      if (typeFilter === "slash" && !c.slash_available) return false;
      if (typeFilter === "prefix" && !(c.prefix_available && !c.slash_available)) return false;
      if (typeFilter === "hybrid" && !(c.command_type === "hybrid" || c.command_type === "hybrid_group")) return false;
      if (typeFilter === "owner" && !c.owner_only) return false;
      if (!q) return true;
      return (
        c.qualified_name.toLowerCase().includes(q) ||
        c.description.toLowerCase().includes(q) ||
        c.category.toLowerCase().includes(q) ||
        (c.cog || "").toLowerCase().includes(q) ||
        c.aliases.some((a) => a.toLowerCase().includes(q))
      );
    });
  }, [commands, query, category, typeFilter, ownerOnly]);

  const pageCount = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const pageItems = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
  const counts = registry?.counts;

  return (
    <div className="min-h-screen bg-ink-950 text-slate-200">
      <div className="max-w-7xl mx-auto px-5 sm:px-8 py-10 sm:py-14">
        <Link href="/" className="inline-flex items-center gap-2 text-[12px] font-bold uppercase tracking-[0.18em] text-slate-500 hover:text-white transition-colors">
          <ArrowLeft className="h-4 w-4" /> Back to home
        </Link>

        <div className="mt-6 flex flex-wrap items-end justify-between gap-5">
          <div>
            <h1 className="font-display text-4xl sm:text-5xl font-bold tracking-tight text-white flex items-center gap-3">
              <Terminal className="h-9 w-9 text-iris-400" /> Command Explorer
            </h1>
            <p className="mt-3 text-slate-400 max-w-2xl leading-relaxed">
              Every live command from the running bot — prefix, slash, hybrid, groups and
              subcommands — generated from the bot registry, not a static list.
            </p>
          </div>
          {counts && (
            <dl className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-center">
              {[
                ["Unique", counts.total_unique],
                ["Slash top-level", counts.slash_top_level],
                ["Subcommands", counts.subcommands],
                ["Cogs", counts.cogs],
              ].map(([label, value]) => (
                <div key={label as string} className="rounded-2xl border border-white/[0.07] bg-ink-850 px-4 py-3 min-w-[104px]">
                  <dt className="text-[10px] font-bold uppercase tracking-[0.14em] text-slate-500">{label}</dt>
                  <dd className="mt-0.5 font-display text-xl font-bold text-white">{value}</dd>
                </div>
              ))}
            </dl>
          )}
        </div>

        <div className="mt-9 grid lg:grid-cols-[260px_1fr] gap-6 items-start">
          {/* Sidebar */}
          <aside className="rounded-3xl border border-white/[0.07] bg-ink-850 p-4 lg:sticky lg:top-6">
            <p className="px-2 text-[10px] font-bold uppercase tracking-[0.22em] text-slate-500 flex items-center gap-2">
              <Layers className="h-3.5 w-3.5 text-iris-300" /> Categories (cogs)
            </p>
            <nav className="mt-3 flex lg:flex-col gap-1 overflow-x-auto no-scrollbar pb-1" aria-label="Command categories">
              {categoryList.map(([name, count]) => (
                <button
                  key={name}
                  onClick={() => setCategory(name)}
                  aria-pressed={category === name}
                  className={cn(
                    "flex items-center justify-between gap-3 whitespace-nowrap rounded-xl px-3.5 py-2.5 text-sm font-semibold transition-colors",
                    category === name
                      ? "bg-iris-600 text-white shadow-glow"
                      : "text-slate-400 hover:text-white hover:bg-white/[0.04]",
                  )}
                >
                  <span>{name}</span>
                  <span className={cn("text-[11px] font-bold", category === name ? "text-white/80" : "text-slate-600")}>{count}</span>
                </button>
              ))}
            </nav>

            <div className="mt-5 border-t border-white/[0.06] pt-4">
              <p className="px-2 text-[10px] font-bold uppercase tracking-[0.22em] text-slate-500">Invocation</p>
              <div className="mt-2.5 flex flex-wrap gap-1.5 px-1">
                {([
                  ["all", "All types"],
                  ["slash", "Slash available"],
                  ["prefix", "Prefix only"],
                  ["hybrid", "Hybrid"],
                  ["owner", "Owner-only"],
                ] as [TypeFilter, string][]).map(([value, label]) => (
                  <button
                    key={value}
                    onClick={() => setTypeFilter(value)}
                    aria-pressed={typeFilter === value}
                    className={cn(
                      "rounded-full px-3 py-1.5 text-[11px] font-bold transition-colors",
                      typeFilter === value
                        ? "bg-iris-600 text-white"
                        : "border border-white/10 bg-white/[0.03] text-slate-400 hover:text-white",
                    )}
                  >
                    {label}
                  </button>
                ))}
              </div>
              <label className="mt-4 flex items-center gap-2.5 px-2 text-[13px] font-semibold text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={ownerOnly}
                  onChange={(e) => setOwnerOnly(e.target.checked)}
                  className="h-4 w-4 rounded accent-iris-500"
                />
                Owner-only commands
              </label>
            </div>
          </aside>

          {/* Results */}
          <section>
            <div className="relative">
              <Search className="h-4 w-4 text-slate-500 absolute left-4 top-1/2 -translate-y-1/2" />
              <input
                id="command-search"
                name="command-search"
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search by name, alias, description, category or cog…"
                aria-label="Search commands"
                className="w-full h-12 pl-11 pr-4 rounded-2xl bg-ink-850 border border-white/[0.08] text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-iris-500/60 focus:ring-2 focus:ring-iris-500/25"
              />
            </div>
            <p className="mt-3.5 text-[12px] font-semibold text-slate-500" aria-live="polite">
              {loading ? "Loading live registry…" : `Showing ${filtered.length} of ${commands.length} unique commands`}
            </p>

            {loading ? (
              <div className="mt-6 grid sm:grid-cols-2 xl:grid-cols-3 gap-4" aria-label="Loading commands">
                {Array.from({ length: 9 }).map((_, i) => <div key={i} className="skeleton h-36" />)}
              </div>
            ) : error ? (
              <div className="mt-6 flex gap-3 rounded-2xl border border-rose-500/25 bg-rose-500/[0.07] p-5 text-sm text-rose-200">
                <AlertCircle className="h-5 w-5 shrink-0" />
                <div>
                  <p className="font-bold text-white">Live API unreachable</p>
                  <p className="mt-1 text-rose-200/80">{error}</p>
                  <button onClick={() => window.location.reload()} className="mt-3 rounded-lg bg-rose-500/20 px-3.5 py-2 text-xs font-bold uppercase tracking-wider text-white hover:bg-rose-500/30 transition-colors">
                    Retry
                  </button>
                </div>
              </div>
            ) : filtered.length === 0 ? (
              <div className="mt-6 rounded-3xl border border-dashed border-white/[0.1] bg-white/[0.015] p-14 text-center">
                <Search className="h-8 w-8 mx-auto text-slate-600" />
                <h2 className="mt-4 font-display text-lg font-bold text-white">No commands match</h2>
                <p className="mt-2 text-sm text-slate-500">Try a different search term or clear the filters.</p>
                <button
                  onClick={() => { setQuery(""); setCategory("All"); setTypeFilter("all"); setOwnerOnly(false); }}
                  className="mt-5 rounded-xl bg-iris-600 hover:bg-iris-500 px-5 py-2.5 text-xs font-bold uppercase tracking-wider text-white transition-colors"
                >
                  Clear filters
                </button>
              </div>
            ) : (
              <>
                <div className="mt-6 grid sm:grid-cols-2 xl:grid-cols-3 gap-4">
                  {pageItems.map((cmd) => (
                    <button
                      key={cmd.id}
                      onClick={() => setSelected(cmd)}
                      className="text-left rounded-3xl border border-white/[0.07] bg-ink-850 p-5 hover:border-iris-500/45 hover:shadow-lift transition-all group"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <code className="text-[15px] font-bold text-white break-all">
                          {cmd.is_subcommand && <span className="text-slate-500">↳ </span>}
                          {cmd.prefix_available ? ">" : ""}
                          {cmd.qualified_name}
                        </code>
                        <span className="inline-flex shrink-0 items-center gap-1 rounded-full border border-white/[0.08] bg-white/[0.03] px-2 py-0.5 text-[10px] font-bold text-slate-300">
                          {cmd.slash_available && <Sparkles className="h-3 w-3 text-iris-300" />}
                          {typeLabel(cmd)}
                        </span>
                      </div>
                      <p className="mt-2.5 text-[13px] leading-relaxed text-slate-400 line-clamp-3 min-h-[3.9em]">
                        {cmd.description || "No description provided by the implementation."}
                      </p>
                      <div className="mt-3.5 flex items-center justify-between text-[11px] font-semibold text-slate-500">
                        <span>{cmd.category}</span>
                        <span className="inline-flex items-center gap-1 text-iris-300 opacity-0 group-hover:opacity-100 transition-opacity">
                          Details <ChevronRight className="h-3.5 w-3.5" />
                        </span>
                      </div>
                      {cmd.owner_only && (
                        <p className="mt-2 inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider text-amber-300">
                          <Crown className="h-3 w-3" /> Owner only
                        </p>
                      )}
                    </button>
                  ))}
                </div>

                {pageCount > 1 && (
                  <nav className="mt-8 flex items-center justify-center gap-2" aria-label="Command pages">
                    <button disabled={page <= 1} onClick={() => setPage(page - 1)} className="rounded-xl border border-white/10 bg-white/[0.03] px-4 py-2.5 text-xs font-bold uppercase tracking-wider disabled:opacity-40 hover:bg-white/[0.07] transition-colors">Prev</button>
                    <span className="text-sm font-semibold text-slate-400">Page {page} of {pageCount}</span>
                    <button disabled={page >= pageCount} onClick={() => setPage(page + 1)} className="rounded-xl border border-white/10 bg-white/[0.03] px-4 py-2.5 text-xs font-bold uppercase tracking-wider disabled:opacity-40 hover:bg-white/[0.07] transition-colors">Next</button>
                  </nav>
                )}
              </>
            )}
          </section>
        </div>

        {/* Detail dialog */}
        {selected && (
          <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-0 sm:p-6" role="dialog" aria-modal="true" aria-label={`Command ${selected.qualified_name}`}>
            <button aria-label="Close details" onClick={() => setSelected(null)} className="absolute inset-0 bg-black/70 backdrop-blur-sm" />
            <div className="relative w-full max-w-2xl max-h-[88vh] overflow-y-auto rounded-t-3xl sm:rounded-3xl border border-white/[0.09] bg-ink-850 shadow-lift p-6 sm:p-8">
              <button onClick={() => setSelected(null)} aria-label="Close" className="absolute right-4 top-4 h-9 w-9 rounded-xl border border-white/10 bg-white/[0.04] flex items-center justify-center text-slate-400 hover:text-white transition-colors">
                <X className="h-4 w-4" />
              </button>
              <p className="text-[10px] font-bold uppercase tracking-[0.22em] text-iris-300">{selected.category}{selected.cog ? ` · ${selected.cog}` : ""}</p>
              <h2 className="mt-2 font-display text-3xl font-bold text-white break-all">
                {selected.prefix_available ? ">" : ""}{selected.qualified_name}
              </h2>
              <p className="mt-3 text-slate-300 leading-relaxed">{selected.description || "No description provided by the implementation."}</p>

              <dl className="mt-6 grid grid-cols-2 sm:grid-cols-3 gap-3 text-[12px]">
                <div className="rounded-xl border border-white/[0.06] bg-white/[0.02] px-3.5 py-3">
                  <dt className="font-bold uppercase tracking-wider text-slate-500">Type</dt>
                  <dd className="mt-1 font-semibold text-white">{typeLabel(selected)}</dd>
                </div>
                <div className="rounded-xl border border-white/[0.06] bg-white/[0.02] px-3.5 py-3">
                  <dt className="font-bold uppercase tracking-wider text-slate-500">Availability</dt>
                  <dd className="mt-1 font-semibold text-white">
                    {[selected.prefix_available && "Prefix", selected.slash_available && "Slash"].filter(Boolean).join(" + ") || "—"}
                  </dd>
                </div>
                <div className="rounded-xl border border-white/[0.06] bg-white/[0.02] px-3.5 py-3">
                  <dt className="font-bold uppercase tracking-wider text-slate-500">Cooldown</dt>
                  <dd className="mt-1 font-semibold text-white inline-flex items-center gap-1.5">
                    <Clock3 className="h-3.5 w-3.5 text-slate-500" />
                    {selected.cooldown ? `${selected.cooldown.rate} / ${selected.cooldown.per_seconds}s` : "None"}
                  </dd>
                </div>
              </dl>

              {(selected.usage_prefix || selected.usage_slash) && (
                <div className="mt-6 space-y-2.5">
                  {selected.usage_prefix && (
                    <div>
                      <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-slate-500">Prefix usage</p>
                      <code className="mt-1.5 block rounded-xl bg-black/40 border border-white/[0.06] px-4 py-3 text-sm text-emerald-200 break-all">{selected.usage_prefix}</code>
                    </div>
                  )}
                  {selected.usage_slash && (
                    <div>
                      <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-slate-500">Slash usage</p>
                      <code className="mt-1.5 block rounded-xl bg-black/40 border border-white/[0.06] px-4 py-3 text-sm text-iris-200 break-all">{selected.usage_slash}</code>
                    </div>
                  )}
                </div>
              )}

              {selected.parameters.length > 0 && (
                <div className="mt-6">
                  <h3 className="text-[11px] font-bold uppercase tracking-[0.2em] text-slate-500">Arguments</h3>
                  <ul className="mt-2.5 divide-y divide-white/[0.05] rounded-2xl border border-white/[0.06] overflow-hidden">
                    {selected.parameters.map((p) => (
                      <li key={p.name} className="flex items-center justify-between px-4 py-2.5 bg-white/[0.015] text-sm">
                        <code className="font-semibold text-white">{p.name}</code>
                        <span className="text-[12px] text-slate-500">{p.type} · {p.required ? "required" : "optional"}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="mt-6 grid sm:grid-cols-2 gap-4 text-sm">
                <div>
                  <h3 className="text-[11px] font-bold uppercase tracking-[0.2em] text-slate-500 flex items-center gap-1.5"><ShieldCheck className="h-3.5 w-3.5 text-iris-300" /> Permissions</h3>
                  <p className="mt-2 text-slate-300">
                    {selected.owner_only ? "Bot owner only. " : ""}
                    {selected.permissions.length ? `User: ${selected.permissions.join(", ")}` : "User: none beyond standard checks."}
                    {selected.bot_permissions.length ? ` · Bot: ${selected.bot_permissions.join(", ")}` : ""}
                  </p>
                </div>
                <div>
                  <h3 className="text-[11px] font-bold uppercase tracking-[0.2em] text-slate-500">Aliases</h3>
                  <p className="mt-2 text-slate-300">{selected.aliases.length ? selected.aliases.join(", ") : "None"}</p>
                </div>
              </div>

              {selected.subcommands.length > 0 && (
                <div className="mt-6">
                  <h3 className="text-[11px] font-bold uppercase tracking-[0.2em] text-slate-500">Subcommands</h3>
                  <div className="mt-2.5 flex flex-wrap gap-1.5">
                    {selected.subcommands.map((s) => (
                      <button
                        key={s}
                        onClick={() => {
                          const next = commands.find((c) => c.qualified_name === s);
                          if (next) setSelected(next);
                        }}
                        className="rounded-full border border-white/10 bg-white/[0.03] px-3 py-1.5 text-[12px] font-semibold text-slate-200 hover:border-iris-500/50 hover:text-white transition-colors"
                      >
                        {s}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {selected.related.length > 0 && (
                <div className="mt-6">
                  <h3 className="text-[11px] font-bold uppercase tracking-[0.2em] text-slate-500">Related commands</h3>
                  <div className="mt-2.5 flex flex-wrap gap-1.5">
                    {selected.related.map((r) => (
                      <button
                        key={r}
                        onClick={() => {
                          const next = commands.find((c) => c.qualified_name === r);
                          if (next) setSelected(next);
                        }}
                        className="rounded-full border border-white/10 bg-white/[0.03] px-3 py-1.5 text-[12px] font-semibold text-slate-300 hover:border-iris-500/50 hover:text-white transition-colors"
                      >
                        {r}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default function CommandsPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-ink-950 text-slate-400 flex items-center justify-center text-sm font-bold uppercase tracking-widest">Loading command explorer…</div>}>
      <Explorer />
    </Suspense>
  );
}
