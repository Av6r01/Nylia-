"use client";

import React, { useState } from "react";
import { Download, Eraser } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";

export function LevelingAdmin({ guildId }: { guildId: string }) {
  const [userId, setUserId] = useState("");
  const [busy, setBusy] = useState(false);

  const exportXp = async () => {
    setBusy(true);
    try {
      const data: any = await api.exportLeveling(guildId);
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = `leveling-export-${guildId}.json`; a.click();
      URL.revokeObjectURL(url);
      toast.success(`Exported ${data.count} XP row(s).`);
    } catch (e: any) { toast.error(e?.message || "Export failed."); }
    finally { setBusy(false); }
  };

  const reset = async (scope: "user" | "guild") => {
    if (scope === "user" && !userId.trim()) { toast.error("Enter a user ID to reset that user's XP."); return; }
    const label = scope === "user" ? `user ${userId.trim()}` : "ALL leveling XP in this server";
    if (!window.confirm(`Reset leveling XP for ${label}? This deletes stored XP rows and is audit-logged. This cannot be undone.`)) return;
    setBusy(true);
    try {
      const r: any = await api.resetLeveling(guildId, scope === "user" ? { user_id: userId.trim(), confirm: true } : { confirm: true });
      toast.success(`XP reset complete — ${r.deleted_rows} row(s) removed (${r.scope}).`);
      setUserId("");
    } catch (e: any) { toast.error(e?.message || "Reset failed."); }
    finally { setBusy(false); }
  };

  return (
    <section className="rounded-3xl border border-white/[0.07] bg-ink-850 p-6">
      <h3 className="font-display text-lg font-bold text-white">XP administration</h3>
      <p className="mt-1 text-[12px] text-slate-500">Export returns the guild&apos;s real stored XP rows as JSON. Resets require confirmation and are recorded in Audit Logs.</p>
      <div className="mt-4 flex flex-wrap items-end gap-3">
        <button onClick={exportXp} disabled={busy} className="inline-flex items-center gap-2 h-11 px-5 rounded-xl bg-iris-600 hover:bg-iris-500 text-white text-xs font-bold uppercase tracking-wider shadow-glow disabled:opacity-50">
          <Download className="h-4 w-4" /> Export XP (JSON)
        </button>
        <label className="text-[12px] font-semibold text-slate-400">User ID (for single reset)
          <input value={userId} onChange={(e) => setUserId(e.target.value)} placeholder="Discord user ID" className="mt-1.5 block h-11 w-52 rounded-xl border border-white/[0.08] bg-ink-900 px-3.5 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-iris-500/60" />
        </label>
        <button onClick={() => reset("user")} disabled={busy} className="inline-flex items-center gap-2 h-11 px-5 rounded-xl border border-amber-500/40 bg-amber-500/10 text-amber-200 text-xs font-bold uppercase tracking-wider hover:bg-amber-500/20 disabled:opacity-50">
          <Eraser className="h-4 w-4" /> Reset user XP
        </button>
        <button onClick={() => reset("guild")} disabled={busy} className="inline-flex items-center gap-2 h-11 px-5 rounded-xl border border-rose-500/40 bg-rose-500/10 text-rose-200 text-xs font-bold uppercase tracking-wider hover:bg-rose-500/20 disabled:opacity-50">
          <Eraser className="h-4 w-4" /> Reset whole guild
        </button>
      </div>
    </section>
  );
}
