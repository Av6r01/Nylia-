/**
 * ╔══════════════════════════════════════════════════════════════════╗
 * ║                                                                  ║
 * ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
 * ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█     ║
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

import React, { useEffect, useState } from "react";
import { Headphones, RefreshCcw, Music2, PauseCircle, PlayCircle, ListMusic, Volume2, Mic2, PowerCircle } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { MetricCard } from "@/components/dashboard/metric-card";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { LavalinkDiagnostics, LavalinkStatus } from "@/types/api";

interface LavalinkFormProps {
  guildId: string;
  initial: LavalinkStatus | null;
}

const mb = (bytes: number) => `${(bytes / 1024 / 1024).toFixed(1)} MB`;

function fmtUptime(ms: number): string {
  const total = Math.floor(ms / 1000);
  const d = Math.floor(total / 86400);
  const h = Math.floor((total % 86400) / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  if (d > 0) return `${d}d ${h}h ${m}m`;
  if (h > 0) return `${h}h ${m}m ${s}s`;
  return `${m}m ${s}s`;
}

export function LavalinkForm({ guildId, initial }: LavalinkFormProps) {
  const [status, setStatus] = useState<LavalinkStatus | null>(initial);
  const [loading, setLoading] = useState(false);
  const [diag, setDiag] = useState<LavalinkDiagnostics | null>(null);
  const [diagLoading, setDiagLoading] = useState(false);

  const runDiag = async () => {
    setDiagLoading(true);
    try {
      const data = await api.getLavalinkDiagnostics(guildId);
      setDiag(data);
      if (data.authenticated) toast.success(`Node ${data.node_name} authenticated (${data.version ?? "v4"}).`);
      else toast.error(`Node check: ${data.error_category ?? "unavailable"} — see stages below.`);
    } catch {
      toast.error("Diagnostics request failed.");
    } finally {
      setDiagLoading(false);
    }
  };

  const load = async (silent: boolean = true) => {
    if (!silent) setLoading(true);
    try {
      const data = await api.getLavalink(guildId);
      setStatus(data);
      if (!silent) toast.success("Node state refreshed.");
    } catch (err) {
      if (!silent) {
        console.error(err);
        toast.error("Could not reach the music node API.");
      }
      setStatus(null);
    } finally {
      if (!silent) setLoading(false);
    }
  };

  useEffect(() => {
    load(true);
    const timer = setInterval(() => load(true), 10000);
    return () => clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [guildId]);

  const stats = status?.stats ?? null;
  const player = status?.guild_player ?? null;

  return (
    <div className="max-w-6xl mx-auto space-y-8 animate-in fade-in slide-in-from-bottom-2 duration-500 pb-20">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div>
          <h2 className="text-2xl font-bold text-white flex items-center gap-2">
            <Headphones className="h-6 w-6 text-primary" />
            Lavalink — Music Node
          </h2>
          <p className="text-slate-400 mt-1">Real-time health of the music backend powering the <code className="text-red-400">/play</code> system.</p>
        </div>
        <div className="flex items-center gap-4">
          <div className={cn(
            "border px-4 py-2 rounded-2xl flex items-center gap-2",
            status?.connected ? "bg-emerald-500/10 border-emerald-500/20" : "bg-red-500/10 border-red-500/20"
          )}>
            <div className={cn("h-2 w-2 rounded-full animate-pulse", status?.connected ? "bg-emerald-500" : "bg-red-500")} />
            <span className={cn("text-xs font-bold uppercase", status?.connected ? "text-emerald-500" : "text-red-500")}>
              {status?.connected ? "Node Connected" : status?.configured ? "Node Offline" : "Not Configured"}
            </span>
          </div>
          <Button variant="secondary" onClick={() => load(false)} disabled={loading} className="gap-2">
            <RefreshCcw className={cn("h-4 w-4", loading && "animate-spin")} />
            Refresh
          </Button>
          <Button variant="secondary" onClick={runDiag} disabled={diagLoading} className="gap-2">
            <RefreshCcw className={cn("h-4 w-4", diagLoading && "animate-spin")} />
            Run diagnostics
          </Button>
        </div>
      </div>

      {!status ? (
        <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-10 text-center">
          <PowerCircle className="h-10 w-10 text-red-500 mx-auto mb-3" />
          <p className="text-slate-300 font-bold">Music API unreachable</p>
          <p className="text-xs text-slate-500 mt-1">The bot API did not respond. Refresh once the bot is back online.</p>
        </div>
      ) : !status.configured ? (
        <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-10 text-center">
          <Headphones className="h-10 w-10 text-amber-500 mx-auto mb-3" />
          <p className="text-slate-300 font-bold">Lavalink is not configured</p>
          <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">
            Set <code className="text-red-400">LAVALINK_HOST</code> and{" "}
            <code className="text-red-400">LAVALINK_PASSWORD</code> in the bot environment and restart to enable music
            features.
          </p>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Metrics */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <MetricCard
              name="Node Players"
              value={stats ? stats.players : "—"}
              icon={Music2}
              description={stats ? `${stats.playing} currently playing` : "Node metrics unavailable"}
            />
            <MetricCard
              name="Node Uptime"
              value={stats ? fmtUptime(stats.uptime) : "—"}
              icon={ListMusic}
              description={!status.connected ? "Node offline" : "Lavalink server uptime"}
            />
            <MetricCard
              name="Ping / Load"
              value={status.ping_ms != null ? `${status.ping_ms}ms` : "—"}
              icon={Mic2}
              description={stats ? `Lavalink load ${(stats.cpu_lavalink_load * 100).toFixed(0)}% of ${stats.cpu_cores} cores` : ""}
            />
          </div>

          {(status?.nodes?.length ?? 0) > 1 ? (
            <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-6 space-y-3">
              <h3 className="text-sm font-black uppercase text-slate-500 tracking-widest">Configured nodes</h3>
              <div className="flex flex-wrap gap-2">
                {(status?.nodes ?? []).map((n) => (
                  <span key={n.node_name} className="inline-flex items-center gap-2 rounded-full border border-slate-700 bg-slate-900/40 px-3 py-1 text-xs text-slate-200">
                    <span className={cn("h-2 w-2 rounded-full", n.connected === null ? "bg-slate-500" : n.connected ? "bg-emerald-500" : "bg-red-500")} />
                    {n.node_name} · {n.host ?? "—"}:{n.port ?? "—"}
                  </span>
                ))}
              </div>
            </div>
          ) : null}

          {diag ? (
            <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-6 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-black uppercase text-slate-500 tracking-widest">Node diagnostics</h3>
                <span className="text-xs text-slate-500">
                  {diag.node_name} · {diag.host ?? "—"}:{diag.port ?? "—"} · {diag.secure ? "TLS" : "plain"} · password {diag.password_present ? "set" : "missing"}
                  {diag.version ? ` · Lavalink ${diag.version}` : ""}
                </span>
              </div>
              {!diag.authenticated && diag.error_category ? (
                <p className="text-sm text-red-300">
                  Failure category: <span className="font-mono font-bold">{diag.error_category}</span>
                  {diag.error_detail ? <span className="text-slate-400"> — {diag.error_detail}</span> : null}
                </p>
              ) : null}
              <div className="space-y-1.5">
                {diag.stages.map((s) => (
                  <div key={s.name} className="flex items-center gap-2.5 text-sm">
                    <span className={cn("h-2 w-2 rounded-full shrink-0", s.ok ? "bg-emerald-500" : "bg-red-500")} />
                    <span className="font-bold text-slate-200 capitalize w-20">{s.name}</span>
                    <span className="text-slate-400 truncate">{s.detail}</span>
                  </div>
                ))}
              </div>
              <p className="text-[11px] text-slate-600">Checked {new Date(diag.checked_at * 1000).toLocaleTimeString()} · credentials are never shown here.</p>
            </div>
          ) : null}

          {/* Memory bar */}
          {stats && (
            <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-6 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-black uppercase text-slate-500 tracking-widest">Node Memory</h3>
                <span className="text-xs font-mono text-slate-400">
                  {mb(stats.memory_used)} used / {mb(stats.memory_allocated)} allocated
                </span>
              </div>
              <div className="h-3 w-full bg-slate-900/50 rounded-full overflow-hidden border border-slate-800">
                <div
                  className="h-full bg-gradient-to-r from-red-500 to-red-400 rounded-full transition-all duration-500"
                  style={{
                    width: `${Math.min(100, stats.memory_allocated > 0 ? (stats.memory_used / stats.memory_allocated) * 100 : 0).toFixed(1)}%`,
                  }}
                />
              </div>
            </div>
          )}

          {/* This guild's player */}
          <div className="bg-[#141B2D] border border-slate-800 rounded-3xl overflow-hidden shadow-xl">
            <div className="p-8 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-black uppercase text-slate-500 tracking-widest">This Server&apos;s Player</h3>
                {player?.connected ? (
                  <div className="flex items-center gap-2 bg-emerald-500/10 border border-emerald-500/20 px-3 py-1 rounded-xl">
                    {player.paused ? (
                      <PauseCircle className="h-4 w-4 text-amber-500" />
                    ) : (
                      <PlayCircle className="h-4 w-4 text-emerald-500" />
                    )}
                    <span className="text-[10px] font-black uppercase tracking-widest text-emerald-500">
                      {player.paused ? "Paused" : "Playing"}
                    </span>
                  </div>
                ) : (
                  <span className="text-[10px] font-black uppercase tracking-widest text-slate-600">Idle</span>
                )}
              </div>

              {player?.connected ? (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="p-4 rounded-2xl bg-slate-900/30 border border-slate-800">
                    <p className="text-[10px] font-black uppercase text-slate-500 tracking-widest mb-2">Now Playing</p>
                    <p className="text-sm font-bold text-white truncate">{player.track ?? "Nothing queued"}</p>
                    <p className="text-xs text-slate-500 mt-1">{player.author ?? "Unknown artist"}</p>
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="p-4 rounded-2xl bg-slate-900/30 border border-slate-800">
                      <p className="text-[10px] font-black uppercase text-slate-500 tracking-widest mb-2">Voice Channel</p>
                      <p className="text-sm font-bold text-white truncate">{player.channel ?? "—"}</p>
                    </div>
                    <div className="p-4 rounded-2xl bg-slate-900/30 border border-slate-800">
                      <p className="text-[10px] font-black uppercase text-slate-500 tracking-widest mb-2">Queue</p>
                      <p className="text-sm font-bold text-white">{player.queue_length} track{player.queue_length === 1 ? "" : "s"}</p>
                    </div>
                    <div className="p-4 rounded-2xl bg-slate-900/30 border border-slate-800 md:col-span-2">
                      <p className="text-[10px] font-black uppercase text-slate-500 tracking-widest mb-1">Volume</p>
                      <div className="flex items-center gap-3">
                        <Volume2 className="h-4 w-4 text-primary" />
                        <div className="flex-1 h-2 bg-slate-900/50 rounded-full overflow-hidden border border-slate-800">
                          <div className="h-full bg-primary/60 rounded-full" style={{ width: `${player.volume}%` }} />
                        </div>
                        <span className="text-xs font-mono text-slate-400">{player.volume}%</span>
                      </div>
                    </div>
                  </div>
                </div>
              ) : (
                <p className="text-xs text-slate-500 italic text-center py-6">
                  No active voice player for this server. Start one with <code className="text-red-400">/play</code>.
                </p>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
