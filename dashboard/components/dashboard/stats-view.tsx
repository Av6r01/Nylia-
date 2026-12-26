/**
 * ╔══════════════════════════════════════════════════════════════════╗
 * ║                                                                  ║
 * ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
 * ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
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
import {
  RefreshCcw, Users, Hash, Mic2, Layers, Crown, UserCheck, Activity,
  Globe, TerminalSquare, Gauge, Calendar, Sparkles
} from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { MetricCard } from "@/components/dashboard/metric-card";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { GuildStats } from "@/types/api";

interface StatsViewProps {
  guildId: string;
  initial: GuildStats | null;
}

function fmtUptime(seconds: number): string {
  const d = Math.floor(seconds / 86400);
  const h = Math.floor((seconds % 86400) / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  if (d > 0) return `${d}d ${h}h`;
  if (h > 0) return `${h}h ${m}m`;
  return `${m}m`;
}

export function StatsView({ guildId, initial }: StatsViewProps) {
  const [stats, setStats] = useState<GuildStats | null>(initial);
  const [loading, setLoading] = useState(false);

  const load = async (silent: boolean = true) => {
    if (!silent) setLoading(true);
    try {
      const data = await api.getGuildStats(guildId);
      setStats(data);
      if (!silent) toast.success("Statistics refreshed.");
    } catch (err) {
      if (!silent) {
        console.error(err);
        toast.error("Could not fetch statistics.");
      }
      setStats(null);
    } finally {
      if (!silent) setLoading(false);
    }
  };

  useEffect(() => {
    load(true);
    const timer = setInterval(() => load(true), 30000);
    return () => clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [guildId]);

  if (!stats) {
    return (
      <div className="max-w-6xl mx-auto animate-in fade-in duration-500 pb-20">
        <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-10 text-center">
          <Activity className="h-10 w-10 text-red-500 mx-auto mb-3" />
          <p className="text-slate-300 font-bold">Statistics unavailable</p>
          <p className="text-xs text-slate-500 mt-1 mb-6">The bot API did not respond. It may be restarting.</p>
          <Button variant="secondary" onClick={() => load(false)} disabled={loading} className="gap-2">
            <RefreshCcw className={cn("h-4 w-4", loading && "animate-spin")} />
            Try Again
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto space-y-8 animate-in fade-in slide-in-from-bottom-2 duration-500 pb-20">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div>
          <h2 className="text-2xl font-bold text-white flex items-center gap-2">
            <Activity className="h-6 w-6 text-primary" />
            Bot Statistics
          </h2>
          <p className="text-slate-400 mt-1">Live composition metrics for {stats.name} and the bot network.</p>
        </div>
        <Button variant="secondary" onClick={() => load(false)} disabled={loading} className="gap-2 self-start">
          <RefreshCcw className={cn("h-4 w-4", loading && "animate-spin")} />
          Refresh
        </Button>
      </div>

      {/* Server composition */}
      <div>
        <p className="text-xs font-black uppercase text-slate-500 tracking-widest mb-4 px-1">Server Composition</p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <MetricCard name="Members" value={stats.member_count} icon={Users} description={`${stats.bots} bots · ${stats.humans} humans`} />
          <MetricCard name="Text Channels" value={stats.text_channels} icon={Hash} description={`${stats.categories} categories`} />
          <MetricCard name="Voice Channels" value={stats.voice_channels} icon={Mic2} description="Stage + voice" />
          <MetricCard name="Roles" value={stats.role_count} icon={Layers} description="Assignable & managed" />
          <MetricCard name="Server Boosts" value={stats.boost_count} icon={Sparkles} description={`Level ${stats.boost_level} boost tier`} />
          <MetricCard
            name="Created"
            value={stats.created_at ?? "—"}
            icon={Calendar}
            description={stats.owner_id ? `Owner ID ${stats.owner_id}` : "Discord server"}
          />
        </div>
      </div>

      {/* Bot-wide metrics */}
      <div>
        <p className="text-xs font-black uppercase text-slate-500 tracking-widest mb-4 px-1">Bot Network</p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <MetricCard name="Servers" value={stats.bot_guilds} icon={Globe} description="Currently serving" />
          <MetricCard name="Users Reached" value={stats.bot_users} icon={UserCheck} description="Across all servers" />
          <MetricCard name="Commands" value={stats.bot_commands} icon={TerminalSquare} description="Prefix + slash modules" />
          <MetricCard name="API Latency" value={`${stats.bot_latency_ms}ms`} icon={Gauge} description="Gateway websocket" />
          <MetricCard name="Uptime" value={fmtUptime(stats.bot_uptime_seconds)} icon={Crown} description="Since last restart" />
        </div>
      </div>
    </div>
  );
}
