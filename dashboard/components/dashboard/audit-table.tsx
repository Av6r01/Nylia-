/**
 * ╔══════════════════════════════════════════════════════════════════╗
 * ║                                                                  ║
 * ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
 * ║   ░█░░░█░█░█░█░█░▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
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

"use client";

import React, { useState } from "react";
import { RefreshCcw, ScrollText, Search, User } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import { AuditEntry } from "@/types/api";

const DESTRUCTIVE = ["Ban", "Kick", "Delete", "Prune", "Overwrite", "Nuke"];

function actionTone(actionLabel: string) {
  const hit = DESTRUCTIVE.find((k) => actionLabel.includes(k));
  if (hit) return "bg-red-400/10 text-red-400 border-red-400/20";
  if (actionLabel.includes("Create")) return "bg-emerald-400/10 text-emerald-400 border-emerald-400/20";
  return "bg-slate-500/10 text-slate-300 border-slate-500/20";
}

function fmtTime(iso?: string | null) {
  if (!iso) return "—";
  try {
    const d = new Date(iso);
    return d.toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
  } catch {
    return iso;
  }
}

export function AuditTable({ initialEntries, guildId }: { initialEntries: AuditEntry[]; guildId: string }) {
  const [entries, setEntries] = useState<AuditEntry[]>(initialEntries || []);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [q, setQ] = useState("");

  const refresh = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getAudit(guildId, 50);
      setEntries(data || []);
      toast.success("Audit log refreshed.");
    } catch (err: any) {
      const detail = err?.response?.data?.detail || err?.detail || err?.message;
      setError(typeof detail === "string" ? detail : "Could not load the audit log.");
      toast.error("Could not load the audit log.");
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const filtered = entries.filter((e) => {
    if (!q.trim()) return true;
    const hay = `${e.action_label} ${e.executor_name ?? ""} ${e.target ?? ""} ${e.reason ?? ""}`.toLowerCase();
    return hay.includes(q.trim().toLowerCase());
  });

  return (
    <div className="bg-[#141B2D] border border-slate-800 rounded-3xl overflow-hidden shadow-xl">
      <div className="p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-800">
        <div className="relative flex-1 max-w-md">
          <Search className="h-4 w-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
          <Input
            placeholder="Filter by action, executor, target..."
            value={q}
            onChange={(e) => setQ(e.target.value)}
            className="bg-slate-900/50 pl-9"
          />
        </div>
        <Button variant="secondary" onClick={refresh} disabled={loading} className="gap-2 self-start">
          <RefreshCcw className={cn("h-4 w-4", loading && "animate-spin")} />
          Refresh
        </Button>
      </div>

      {error ? (
        <div className="p-10 text-center space-y-3">
          <ScrollText className="h-8 w-8 text-amber-400 mx-auto" />
          <p className="text-slate-300 font-bold text-sm">{error}</p>
          <p className="text-xs text-slate-500 max-w-sm mx-auto">
            The bot needs the <span className="text-slate-300">View Audit Log</span> permission to read this feed —
            re-invite it with that permission or fix its role if the error persists.
          </p>
          <Button variant="secondary" size="sm" onClick={refresh} disabled={loading} className="gap-2">
            <RefreshCcw className={cn("h-3.5 w-3.5", loading && "animate-spin")} /> Retry
          </Button>
        </div>
      ) : filtered.length === 0 ? (
        <div className="p-10 text-center space-y-2">
          <ScrollText className="h-8 w-8 text-slate-700 mx-auto" />
          <p className="text-sm text-slate-400 font-semibold">{entries.length === 0 ? "No audit entries found." : "No entries match your filter."}</p>
          <p className="text-xs text-slate-500">Discord records moderation actions here — try refreshing.</p>
        </div>
      ) : (
        <div className="divide-y divide-slate-800/70 max-h-[34rem] overflow-y-auto custom-scrollbar">
          {filtered.map((e, i) => (
            <div key={`${e.action}-${e.created_at}-${i}`} className="flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-4 px-6 py-4 hover:bg-slate-800/20 transition-colors">
              <div className="flex items-center gap-3 flex-1 min-w-0">
                <span className={cn("text-[10px] font-black uppercase px-2 py-1 rounded-lg border shrink-0", actionTone(e.action_label))}>
                  {e.action_label}
                </span>
                <div className="min-w-0">
                  <p className="text-sm text-white truncate">
                    {e.executor_name ? (
                      <span className="font-bold">{e.executor_name}</span>
                    ) : (
                      <span className="italic text-slate-500">Unknown executor</span>
                    )}
                    {e.target ? <span className="text-slate-400"> → {e.target}</span> : null}
                  </p>
                  {e.reason ? <p className="text-[11px] text-slate-500 truncate">Reason: {e.reason}</p> : null}
                </div>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                {e.executor_id && (
                  <span className="text-[10px] text-slate-600 font-mono hidden md:inline">{e.executor_id}</span>
                )}
                <span className="text-[11px] text-slate-500 whitespace-nowrap">{fmtTime(e.created_at)}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
