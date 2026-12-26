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

import React, { useMemo, useState } from "react";
import { Lock, LockOpen, RefreshCcw, Search, Hash, Ban, CheckCircle2 } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { Switch } from "@/components/ui/switch";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { ModerationState, ChannelLockStatus } from "@/types/api";

interface ModerationFormProps {
  initialConfig: ModerationState;
  guildId: string;
}

export function ModerationForm({ initialConfig, guildId }: ModerationFormProps) {
  const [state, setState] = useState<ModerationState>(initialConfig);
  const [query, setQuery] = useState("");
  const [pending, setPending] = useState<Record<string, boolean>>({});
  const [bulkBusy, setBulkBusy] = useState(false);

  const filtered = useMemo(() => {
    if (!query.trim()) return state.channels;
    const q = query.trim().toLowerCase();
    return state.channels.filter((c) => c.name.toLowerCase().includes(q));
  }, [state.channels, query]);

  const applyChannelState = (channelId: string, locked: boolean) => {
    setState((prev) => {
      const channels = prev.channels.map((c) =>
        c.id === channelId ? { ...c, locked } : c
      );
      const lockedCount = channels.filter((c) => c.locked).length;
      return { ...prev, channels, locked_count: lockedCount, unlocked_count: channels.length - lockedCount };
    });
  };

  const handleToggle = async (channel: ChannelLockStatus, next: boolean) => {
    if (pending[channel.id]) return;
    setPending((p) => ({ ...p, [channel.id]: true }));

    const promise = next ? api.lockChannel(guildId, channel.id) : api.unlockChannel(guildId, channel.id);
    toast.promise(promise, {
      loading: `${next ? "Locking" : "Unlocking"} #${channel.name}...`,
      success: next ? `#${channel.name} locked for @everyone.` : `#${channel.name} unlocked.`,
      error: `Failed to ${next ? "lock" : "unlock"} #${channel.name}`,
    });

    try {
      await promise;
      applyChannelState(channel.id, next);
    } catch (err) {
      console.error(err);
    } finally {
      setPending((p) => ({ ...p, [channel.id]: false }));
    }
  };

  const handleAll = async (lock: boolean) => {
    const targets = state.channels.filter((c) => c.locked !== lock);
    if (targets.length === 0) {
      toast.info(lock ? "All channels are already locked." : "No locked channels to unlock.");
      return;
    }
    if (lock && !window.confirm(`Lock ${targets.length} text channels for @everyone? The >lock command stays available.`)) {
      return;
    }

    setBulkBusy(true);
    let failed = 0;
    for (const channel of targets) {
      try {
        const promise = lock ? api.lockChannel(guildId, channel.id) : api.unlockChannel(guildId, channel.id);
        await promise;
        applyChannelState(channel.id, lock);
      } catch (err) {
        failed += 1;
        console.error(err);
      }
    }
    setBulkBusy(false);
    if (failed === 0) {
      toast.success(lock ? `Locked ${targets.length} channels.` : `Unlocked ${targets.length} channels.`);
    } else {
      toast.error(`${failed} of ${targets.length} channels failed. Check bot permissions.`);
    }
  };

  const refresh = async () => {
    try {
      const fresh = await api.getModeration(guildId);
      setState(fresh);
      toast.success("Channel state refreshed.");
    } catch (err) {
      console.error(err);
      toast.error("Could not refresh channel state.");
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
      <div className="lg:col-span-3 space-y-6">
        <div className="bg-[#141B2D] border border-slate-800 rounded-3xl overflow-hidden shadow-xl">
          <div className="p-8 space-y-6">
            {/* Summary + search */}
            <div className="flex flex-col sm:flex-row sm:items-center gap-4 justify-between">
              <div className="flex items-center gap-3">
                <div className="h-12 w-12 rounded-xl flex items-center justify-center bg-primary/20 text-primary">
                  <Lock className="h-6 w-6" />
                </div>
                <div>
                  <h3 className="font-bold text-white">Lockdown Control</h3>
                  <p className="text-xs text-slate-500">
                    {state.locked_count} locked · {state.unlocked_count} unlocked · {state.channels.length} text channels
                  </p>
                </div>
              </div>
              <div className="relative w-full sm:w-64">
                <Search className="absolute left-4 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-500" />
                <Input
                  placeholder="Search channels..."
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  className="bg-slate-900/50 pl-12"
                />
              </div>
            </div>

            {/* Channel list */}
            <div className="space-y-3 max-h-[32rem] overflow-y-auto pr-2 custom-scrollbar">
              {filtered.length === 0 ? (
                <p className="text-xs text-slate-500 italic text-center py-8">
                  {state.channels.length === 0 ? "No text channels found." : "No channels match your search."}
                </p>
              ) : (
                filtered.map((channel) => (
                  <div
                    key={channel.id}
                    className={cn(
                      "p-4 rounded-2xl border transition-all duration-300 flex items-center justify-between gap-4",
                      channel.locked
                        ? "bg-red-500/5 border-red-500/20"
                        : "bg-slate-900/30 border-slate-800 hover:border-slate-700"
                    )}
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <div
                        className={cn(
                          "h-9 w-9 shrink-0 rounded-xl flex items-center justify-center border transition-colors",
                          channel.locked
                            ? "bg-red-500/10 text-red-500 border-red-500/20"
                            : "bg-slate-800 text-slate-400 border-white/5"
                        )}
                      >
                        {channel.locked ? <Ban className="h-4 w-4" /> : <Hash className="h-4 w-4" />}
                      </div>
                      <div className="min-w-0">
                        <p className="text-sm font-bold text-white truncate"># {channel.name}</p>
                        <span
                          className={cn(
                            "text-[10px] font-black uppercase tracking-widest",
                            channel.locked ? "text-red-500" : "text-emerald-500"
                          )}
                        >
                          {channel.locked ? "Locked" : "Open"}
                        </span>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      {channel.locked ? (
                        <Lock className="h-4 w-4 text-red-500" />
                      ) : (
                        <LockOpen className="h-4 w-4 text-slate-500" />
                      )}
                      <Switch
                        checked={!channel.locked}
                        disabled={!!pending[channel.id]}
                        onCheckedChange={(open) => handleToggle(channel, !open)}
                      />
                    </div>
                  </div>
                ))
              )}
            </div>

            {/* Bulk actions */}
            <div className="pt-6 border-t border-slate-800 flex flex-col sm:flex-row gap-4 sm:items-center">
              <p className="text-[10px] font-black uppercase tracking-widest text-slate-600 flex-1">
                Bulk Actions
              </p>
              <div className="flex flex-wrap gap-3">
                <Button
                  variant="outline"
                  onClick={() => handleAll(false)}
                  disabled={bulkBusy}
                  className="gap-2 border-emerald-500/30 text-emerald-500 hover:bg-emerald-500/10 hover:text-emerald-400"
                >
                  <CheckCircle2 className="h-4 w-4" />
                  Unlock All
                </Button>
                <Button
                  variant="outline"
                  onClick={() => handleAll(true)}
                  disabled={bulkBusy}
                  className="gap-2 border-red-500/30 text-red-500 hover:bg-red-500/10 hover:text-red-400"
                >
                  <Lock className="h-4 w-4" />
                  Lock All
                </Button>
                <Button variant="secondary" onClick={refresh} disabled={bulkBusy} className="gap-2">
                  <RefreshCcw className="h-4 w-4" />
                  Refresh
                </Button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="space-y-6">
        <div className="bg-gradient-to-br from-red-500/10 to-transparent border border-red-500/20 rounded-3xl p-6 relative overflow-hidden group">
          <div className="absolute -right-4 -top-4 opacity-[0.03] group-hover:scale-110 transition-transform">
            <Lock className="h-32 w-32 text-red-500" />
          </div>
          <h3 className="text-sm font-bold text-red-400 mb-2">How Lockdown Works</h3>
          <p className="text-xs text-slate-400 leading-relaxed">
            Locking a channel denies <span className="text-slate-200 font-bold">@everyone</span> permission to send
            messages — exactly like the <code className="text-red-400">&gt;lock</code> and{" "}
            <code className="text-red-400">&gt;unlock</code> commands bot moderators run in Discord.
          </p>
        </div>
        <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-6 space-y-4">
          <h3 className="text-sm font-bold text-white">Module Commands</h3>
          {[
            { cmd: "lock | lockchannel", desc: "Lock a text channel" },
            { cmd: "unlock | unlockchannel", desc: "Unlock a text channel" },
          ].map((c) => (
            <div key={c.cmd} className="p-3 rounded-xl bg-slate-900/30 border border-slate-800/50">
              <p className="text-sm font-mono text-red-400">&gt;{c.cmd}</p>
              <p className="text-[10px] text-slate-500 font-medium mt-1">{c.desc}</p>
            </div>
          ))}
          <p className="text-[10px] text-slate-600 italic">
            Requires Manage Channels for you and the bot.
          </p>
        </div>
      </div>
    </div>
  );
}
