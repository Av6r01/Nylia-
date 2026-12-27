"use client";

import React, { use, useEffect, useState } from "react";
import { Gift, Plus, Trophy, RotateCcw, XCircle, RefreshCcw } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";

export default function GiveawaysPage({ params }: { params: Promise<{ guildId: string }> }) {
  const { guildId } = use(params);
  const [items, setItems] = useState<any[]>([]);
  const [channels, setChannels] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [channelId, setChannelId] = useState("");
  const [prize, setPrize] = useState("");
  const [winners, setWinners] = useState(1);
  const [minutes, setMinutes] = useState(60);

  const load = async () => {
    setLoading(true);
    try {
      const [g, c] = await Promise.all([api.listGiveaways(guildId), api.getChannels(guildId).catch(() => [])]);
      setItems(g as any[]); setChannels(c as any[]);
      if ((c as any[]).length > 0 && !channelId) setChannelId(String((c as any[])[0].id));
    } catch { toast.error("Failed to load giveaways."); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [guildId]);

  const create = async () => {
    if (!channelId) { toast.error("Pick a channel first."); return; }
    if (!prize.trim()) { toast.error("Prize is required."); return; }
    setBusy(true);
    try {
      const r = await api.createGiveaway(guildId, { channel_id: channelId, prize: prize.trim(), winners, duration_seconds: Math.max(1, minutes) * 60 });
      toast.success(`Giveaway posted (message ${r.message_id}). Members react 🎉 to enter.`);
      setPrize(""); await load();
    } catch (e: any) { toast.error(e?.message || "Giveaway creation failed."); }
    finally { setBusy(false); }
  };

  const act = async (kind: "end" | "reroll" | "cancel", g: any) => {
    if (kind === "cancel" && !window.confirm(`Cancel the "${g.prize}" giveaway? Its record will be removed.`)) return;
    setBusy(true);
    try {
      if (kind === "end") { const r = await api.endGiveaway(guildId, g.message_id); toast.success(r.winners?.length ? `Ended — winners: ${r.winners.map((w: string) => `<@${w}>`).join(", ")}` : "Ended with no valid entrants."); }
      else if (kind === "reroll") { const r = await api.rerollGiveaway(guildId, g.message_id); toast.success(`Rerolled (${r.entrants} entrants): ${r.winners.map((w: string) => `<@${w}>`).join(", ")}`); }
      else { await api.cancelGiveaway(guildId, g.message_id); toast.success("Giveaway cancelled."); }
      await load();
    } catch (e: any) { toast.error(e?.message || `${kind} failed.`); }
    finally { setBusy(false); }
  };

  const inputCls = "mt-1.5 block w-full h-11 rounded-xl border border-white/[0.08] bg-ink-900 px-3.5 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-iris-500/60";

  return (
    <div className="space-y-8 animate-in fade-in duration-500">
      <div>
        <h1 className="font-display text-3xl font-bold text-white flex items-center gap-3"><Gift className="h-7 w-7 text-iris-400" /> Giveaways</h1>
        <p className="mt-2 text-slate-400 max-w-3xl">Create giveaways that post a real 🎉 reaction message in Discord. Ending draws winners from actual reactions (bot excluded); reroll re-draws from current entrants while active.</p>
      </div>

      <section className="rounded-3xl border border-white/[0.07] bg-ink-850 p-6">
        <h2 className="font-display text-lg font-bold text-white flex items-center gap-2"><Plus className="h-5 w-5 text-iris-300" /> Create giveaway</h2>
        <div className="mt-4 grid md:grid-cols-4 gap-3 items-end">
          <label className="text-[12px] font-semibold text-slate-400">Channel
            <select value={channelId} onChange={(e) => setChannelId(e.target.value)} className={inputCls} aria-label="Giveaway channel">
              <option value="">— Select —</option>
              {channels.map((c: any) => <option key={c.id} value={String(c.id)}>#{c.name}</option>)}
            </select>
          </label>
          <label className="text-[12px] font-semibold text-slate-400">Prize
            <input value={prize} onChange={(e) => setPrize(e.target.value)} placeholder="e.g. Nitro" className={inputCls} />
          </label>
          <label className="text-[12px] font-semibold text-slate-400">Winners
            <input type="number" min={1} max={20} value={winners} onChange={(e) => setWinners(Math.max(1, parseInt(e.target.value || "1", 10)))} className={inputCls} />
          </label>
          <label className="text-[12px] font-semibold text-slate-400">Duration (minutes)
            <input type="number" min={1} value={minutes} onChange={(e) => setMinutes(Math.max(1, parseInt(e.target.value || "60", 10)))} className={inputCls} />
          </label>
        </div>
        <button onClick={create} disabled={busy} className="mt-4 inline-flex items-center gap-2 h-11 px-5 rounded-xl bg-iris-600 hover:bg-iris-500 text-white text-xs font-bold uppercase tracking-wider shadow-glow disabled:opacity-50"><Plus className="h-4 w-4" /> Post giveaway</button>
      </section>

      <section className="rounded-3xl border border-white/[0.07] bg-ink-850 overflow-hidden">
        <div className="px-6 py-5 border-b border-white/[0.05] flex items-center justify-between">
          <h2 className="font-display text-lg font-bold text-white">Active giveaways</h2>
          <button onClick={load} className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/[0.03] px-3 py-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-200 hover:bg-white/[0.07]"><RefreshCcw className="h-3.5 w-3.5" /> Refresh</button>
        </div>
        {loading ? <div className="p-6 space-y-3">{Array.from({ length: 3 }).map((_, i) => <div key={i} className="skeleton h-14" />)}</div>
          : items.length === 0 ? <p className="px-6 py-10 text-sm text-slate-500 text-center">No active giveaways recorded for this server.</p>
          : (
            <ul className="divide-y divide-white/[0.04]">
              {items.map((g) => (
                <li key={g.message_id} className="flex flex-wrap items-center gap-3 px-6 py-4">
                  <span className="font-semibold text-white">🎉 {g.prize}</span>
                  <span className="text-[12px] text-slate-500">{g.winners} winner(s) · ends {g.ends_at ? new Date(g.ends_at * 1000).toLocaleString() : "—"} · msg {g.message_id}</span>
                  <span className="ml-auto flex gap-2">
                    <button onClick={() => act("end", g)} disabled={busy} className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600/80 hover:bg-emerald-500 px-3 py-1.5 text-[11px] font-bold uppercase tracking-wider text-white disabled:opacity-50"><Trophy className="h-3.5 w-3.5" /> End</button>
                    <button onClick={() => act("reroll", g)} disabled={busy} className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/[0.03] px-3 py-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-200 hover:bg-white/[0.07] disabled:opacity-50"><RotateCcw className="h-3.5 w-3.5" /> Reroll</button>
                    <button onClick={() => act("cancel", g)} disabled={busy} className="inline-flex items-center gap-1.5 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-1.5 text-[11px] font-bold uppercase tracking-wider text-rose-300 hover:bg-rose-500/20 disabled:opacity-50"><XCircle className="h-3.5 w-3.5" /> Cancel</button>
                  </span>
                </li>
              ))}
            </ul>
          )}
      </section>
    </div>
  );
}
