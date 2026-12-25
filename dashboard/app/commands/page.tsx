"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Search, ArrowLeft, Terminal, Sparkles } from "lucide-react";

interface BotCommand {
  name: string;
  category: string;
  description: string;
  aliases: string[];
  is_subcommand: boolean;
  is_slash: boolean;
}

export default function CommandsPage() {
  const [commands, setCommands] = useState<BotCommand[]>([]);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("All");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
    fetch(`${apiBase}/bot/commands`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((data) => {
        setCommands(Array.isArray(data.commands) ? data.commands : []);
        setError(null);
      })
      .catch(() => {
        setError("Could not reach the live bot API. Make sure the bot is running with API_ENABLED=true.");
      })
      .finally(() => setLoading(false));
  }, []);

  const categories = useMemo(() => {
    const set = new Set<string>(["All"]);
    commands.forEach((c) => set.add(c.category));
    return Array.from(set).sort();
  }, [commands]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return commands.filter((c) => {
      if (category !== "All" && c.category !== category) return false;
      if (!q) return true;
      return (
        c.name.toLowerCase().includes(q) ||
        c.description.toLowerCase().includes(q) ||
        c.category.toLowerCase().includes(q) ||
        c.aliases.some((a) => a.toLowerCase().includes(q))
      );
    });
  }, [commands, query, category]);

  return (
    <div className="min-h-screen bg-[#0a0a0c] text-white px-6 py-12">
      <div className="max-w-6xl mx-auto">
        <div className="flex flex-wrap items-center justify-between gap-4 mb-10">
          <div>
            <Link
              href="/"
              className="inline-flex items-center gap-2 text-xs uppercase tracking-widest text-zinc-400 hover:text-white mb-4"
            >
              <ArrowLeft className="w-4 h-4" /> Back to Home
            </Link>
            <h1 className="text-4xl font-bold tracking-tight flex items-center gap-3">
              <Terminal className="w-8 h-8 text-red-500" />
              Nylia Commands
            </h1>
            <p className="text-zinc-400 mt-2">
              Browse every live prefix (<code className="text-zinc-200">&gt;</code>), slash (
              <code className="text-zinc-200">/</code>), and no-prefix command.
            </p>
          </div>
          <div className="px-4 py-2 rounded-xl border border-white/10 bg-white/5 text-sm text-zinc-300">
            Showing <span className="text-white font-semibold">{filtered.length}</span> of{" "}
            <span className="text-white font-semibold">{commands.length}</span> commands
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
          <div className="md:col-span-2 relative">
            <Search className="w-4 h-4 text-zinc-400 absolute left-4 top-1/2 -translate-y-1/2" />
            <input
              id="command-search"
              name="command-search"
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search commands, descriptions, or aliases..."
              className="w-full pl-11 pr-4 py-3 rounded-xl bg-zinc-900/80 border border-white/10 text-sm focus:outline-none focus:border-red-500"
            />
          </div>
          <select
            aria-label="Filter by category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="px-4 py-3 rounded-xl bg-zinc-900/80 border border-white/10 text-sm focus:outline-none focus:border-red-500"
          >
            {categories.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>
        </div>

        {loading ? (
          <div className="text-center py-20 text-zinc-400">Loading live commands...</div>
        ) : error ? (
          <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-6 text-red-200 text-sm">
            {error}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {filtered.map((cmd) => (
              <div
                key={cmd.name}
                className="rounded-xl border border-white/10 bg-zinc-900/50 p-4 hover:border-red-500/40 transition-colors"
              >
                <div className="flex items-start justify-between gap-2 mb-2">
                  <code className="text-sm font-semibold text-white">
                    {cmd.is_subcommand ? "↳ " : ""}&gt;{cmd.name}
                  </code>
                  {cmd.is_slash && (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                      <Sparkles className="w-3 h-3" /> /
                    </span>
                  )}
                </div>
                <p className="text-xs text-zinc-400 mb-3 leading-relaxed">{cmd.description}</p>
                <div className="flex items-center justify-between text-[11px] text-zinc-500">
                  <span>{cmd.category}</span>
                  {cmd.aliases.length > 0 && (
                    <span className="truncate max-w-[160px]">
                      aliases: {cmd.aliases.join(", ")}
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
