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
  MessageSquare,
  UserPlus,
  ShieldAlert,
  Mic,
  Settings,
  Hash,
  ChevronRight,
  BellRing,
  Info,
  Smile,
  Heart,
  Globe,
  FlaskConical,
  FolderPlus,
  RefreshCw
} from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { Select } from "@/components/ui/select";
import { cn } from "@/lib/utils";
import { LoggingConfig, DiscordChannel } from "@/types/api";

const LOG_CATEGORIES = [
  { id: "message_events", name: "Message Events", icon: MessageSquare, description: "Log message deletions, edits, and bulk removals." },
  { id: "join_leave_events", name: "Join & Leave Events", icon: UserPlus, description: "Track when members join or leave the server." },
  { id: "member_moderation", name: "Moderation Events", icon: ShieldAlert, description: "Log kicks, bans, and timeout updates." },
  { id: "voice_events", name: "Voice Events", icon: Mic, description: "Track members joining, leaving, or moving voice channels." },
  { id: "role_events", name: "Role Changes", icon: Settings, description: "Log role creation, deletion, and permission updates." },
  { id: "channel_events", name: "Channel Changes", icon: Hash, description: "Track channel creation, deletion, threads, and scheduled events." },
  { id: "emoji_events", name: "Emoji & Sticker Events", icon: Smile, description: "Track custom emoji and sticker creation, renames, and deletions." },
  { id: "reaction_events", name: "Reaction Events", icon: Heart, description: "Log reaction additions and removals with jump links." },
  { id: "system_events", name: "Server & Invite Events", icon: Globe, description: "Server settings changes, invites, boosts, and scheduled events." },
];

interface LoggingFormProps {
  initialConfig: LoggingConfig;
  channels: DiscordChannel[];
  guildId: string;
}

export function LoggingForm({ initialConfig, channels, guildId }: LoggingFormProps) {
  const [config, setConfig] = useState<LoggingConfig>(initialConfig);
  const [saving, setSaving] = useState(false);
  const [statusData, setStatusData] = useState<any>(null);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [history, setHistory] = useState<any[]>([]);

  const refreshStatus = async () => {
    try {
      const s = await api.getLoggingStatus(guildId);
      setStatusData(s);
      try {
        const h = await api.getLoggingHistory(guildId, 15);
        setHistory(h?.events || []);
      } catch {}
      return s;
    } catch {
      return null;
    }
  };

  const handleRetryFailed = async () => {
    setBusyAction("retry");
    try {
      const res = await api.retryLogging(guildId);
      const results: any[] = res?.results || [];
      const ok = results.filter((r) => r.status === "delivered").length;
      toast.success(`Retried ${results.length} failed log(s): ${ok} delivered`);
    } catch {
      toast.error("Retry failed — logging service unavailable");
    } finally {
      setBusyAction(null);
      await refreshStatus();
    }
  };

  useEffect(() => {
    refreshStatus();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [guildId]);

  const refreshConfigs = async () => {
    try {
      const fresh = await api.getLogging(guildId);
      if (fresh) setConfig(fresh);
    } catch {}
    await refreshStatus();
  };

  const handleCreateChannels = async () => {
    setBusyAction("create");
    const promise = api.createLoggingChannels(guildId);
    toast.promise(promise, {
      loading: "Creating / repairing log channels...",
      success: "Log channels ready — routing saved",
      error: "Could not create log channels (check bot Manage Channels permission)",
    });
    try {
      await promise;
      await refreshConfigs();
    } catch {} finally {
      setBusyAction(null);
    }
  };

  const handleTest = async (category?: string) => {
    setBusyAction(category || "all");
    try {
      const res = await api.testLogging(guildId, category);
      const results: any[] = res?.results || [];
      const delivered = results.filter((r) => r.status === "delivered").length;
      const failed = results.length - delivered;
      if (failed === 0 && delivered > 0) {
        toast.success(`Test log delivered to ${delivered} channel${delivered === 1 ? "" : "s"}`);
      } else if (delivered > 0) {
        toast.warning(`${delivered} delivered, ${failed} failed — see problems below`);
      } else {
        toast.error("Test log not delivered — see problems below");
      }
    } catch (err: any) {
      toast.error("Test failed — logging service unavailable");
    } finally {
      setBusyAction(null);
      await refreshStatus();
    }
  };

  const handleContentMode = async (mode: string) => {
    setConfig({ ...config, message_content_mode: mode });
    try {
      await api.updateLogging(guildId, { message_content_mode: mode });
      toast.success(mode === "metadata" ? "Metadata-only mode on — message content is never stored" : "Full-content logging on (truncated)");
    } catch {
      toast.error("Failed to update privacy mode");
      refreshConfigs();
    }
  };

  const handleToggle = async (categoryId: string, enabled: boolean) => {
    // Optimistic update
    const newLogEnabled = { ...config.log_enabled, [categoryId]: enabled };
    setConfig({ ...config, log_enabled: newLogEnabled });

    try {
      await api.updateLogging(guildId, {
        log_enabled: { [categoryId]: enabled }
      });
      toast.success(`${enabled ? 'Enabled' : 'Disabled'} ${categoryId.replace('_', ' ')} logging`);
    } catch (err: any) {
      setConfig(config);
      toast.error("Failed to update logging setting.");
    }
  };

  const handleChannelChange = async (categoryId: string, channelId: string) => {
    // Optimistic update
    const newLogChannels = { ...config.log_channels, [categoryId]: parseInt(channelId) };
    setConfig({ ...config, log_channels: newLogChannels });

    setSaving(true);
    const promise = api.updateLogging(guildId, {
      log_channels: { [categoryId]: parseInt(channelId) }
    });

    toast.promise(promise, {
      loading: 'Updating log channel...',
      success: 'Log channel updated successfully',
      error: 'Failed to update log channel',
    });

    try {
      await promise;
    } catch (err: any) {
      setConfig(config);
    } finally {
      setSaving(false);
    }
  };

  const channelOptions = channels.map(c => ({
    value: c.id.toString(),
    label: `#${c.name}`
  }));

  const problems: string[] = statusData?.problems || [];

  return (
    <div className="space-y-6">
      {problems.length > 0 && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-[28px] p-6">
          <h3 className="text-sm font-black text-red-300 uppercase tracking-widest mb-2">Delivery problems</h3>
          <ul className="list-disc pl-5 space-y-1">
            {problems.map((p) => (
              <li key={p} className="text-xs text-red-200/90 font-medium">{p}</li>
            ))}
          </ul>
          <p className="text-[11px] text-red-200/60 mt-3">Use “Create / Repair Channels” below, fix the channel, then run a test log.</p>
        </div>
      )}
      {statusData && problems.length === 0 && (
        <div className="bg-emerald-500/10 border border-emerald-500/25 rounded-[28px] px-6 py-4 text-xs text-emerald-200 font-medium">
          {statusData.active_categories} active categories · {statusData.configured_channels} channels configured · no delivery problems detected
        </div>
      )}
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
      <div className="lg:col-span-3 space-y-4">
         {LOG_CATEGORIES.map((cat) => (
            <div key={cat.id} className="bg-[#141B2D] border border-slate-800 p-8 rounded-[40px] shadow-xl hover:border-primary/20 transition-all group">
               <div className="flex flex-col md:flex-row md:items-center justify-between gap-8">
                  <div className="flex items-start gap-5">
                     <div className="h-14 w-14 rounded-2xl bg-slate-800/50 flex items-center justify-center text-slate-400 group-hover:text-primary transition-colors border border-white/5 shrink-0">
                        <cat.icon className="h-7 w-7" />
                     </div>
                     <div className="flex flex-col">
                        <h3 className="text-lg font-black text-white tracking-tight">{cat.name}</h3>
                        <p className="text-[12px] text-slate-500 font-medium leading-relaxed max-w-sm mt-1">
                          {cat.description}
                        </p>
                     </div>
                  </div>

                  <div className="flex flex-col sm:flex-row items-start sm:items-center gap-4 md:gap-8 lg:min-w-[320px]">
                     <div className="w-full sm:w-48 lg:w-56">
                        <p className="text-[10px] font-black uppercase text-slate-600 mb-2 tracking-widest pl-1">Destination</p>
                        <Select 
                          value={config.log_channels[cat.id]?.toString() || ""}
                          onValueChange={(val) => handleChannelChange(cat.id, val)}
                          options={channelOptions}
                          placeholder="Select channel..."
                          className="bg-black/20 border-slate-800 rounded-xl"
                        />
                     </div>

                     <div className="flex items-center gap-4 border-l border-slate-800/50 pl-4 md:pl-8">
                        <div className="flex-col items-end hidden sm:flex">
                           <span className={cn(
                             "text-[10px] font-black uppercase tracking-widest",
                             config.log_enabled[cat.id] ? "text-emerald-500" : "text-slate-600"
                           )}>
                             {config.log_enabled[cat.id] ? "Active" : "Silent"}
                           </span>
                        </div>
                        <Switch 
                          checked={!!config.log_enabled[cat.id]} 
                          onCheckedChange={(val) => handleToggle(cat.id, val)}
                        />
                        <Button variant="ghost" size="sm" onClick={() => handleTest(cat.id)} disabled={busyAction !== null} className="gap-1 text-[10px] font-black uppercase text-slate-400 hover:text-primary px-2">
                           <FlaskConical className="h-3 w-3" /> Test
                        </Button>
                     </div>
                  </div>
               </div>
            </div>
         ))}
      </div>

      <div className="space-y-6">
         <section className="bg-gradient-to-br from-primary/10 to-transparent border border-primary/20 rounded-[40px] p-8 relative overflow-hidden group">
            <div className="absolute -right-4 -top-4 opacity-[0.03] group-hover:scale-110 transition-transform">
              <BellRing className="h-32 w-32 text-white" />
            </div>
            <div className="flex items-center gap-2 mb-6">
              <Info className="h-5 w-5 text-primary" />
              <h3 className="font-bold text-white text-lg tracking-tight">Logging Engine</h3>
            </div>
            <div className="space-y-4 relative z-10">
               <div className="p-4 bg-black/20 rounded-2xl border border-white/5 space-y-2">
                  <p className="text-[10px] uppercase font-bold text-slate-500">Intelligent Routing</p>
                  <p className="text-xs text-slate-300 leading-relaxed font-medium">Assign specific channels to different event types for better organization.</p>
               </div>
               <div className="p-4 bg-black/20 rounded-2xl border border-white/5 space-y-3">
                  <p className="text-[10px] uppercase font-bold text-slate-500">Message Content Privacy</p>
                  <Select
                    value={config.message_content_mode || "full"}
                    onValueChange={(val) => handleContentMode(val)}
                    options={[
                      { value: "full", label: "Full content (truncated)" },
                      { value: "metadata", label: "Metadata only — hide content" },
                    ]}
                    className="bg-black/20 border-slate-800 rounded-xl"
                  />
                  <p className="text-[11px] text-slate-400 font-medium">Metadata-only never stores or displays message text in logs.</p>
               </div>
            </div>
            <Button variant="secondary" onClick={handleCreateChannels} disabled={busyAction !== null} className="w-full mt-8 py-6 rounded-[24px] font-black uppercase tracking-tighter text-xs gap-2">
               <FolderPlus className="h-4 w-4" /> Create / Repair Channels
            </Button>
            <Button variant="outline" onClick={() => handleTest()} disabled={busyAction !== null} className="w-full mt-3 py-6 rounded-[24px] font-black uppercase tracking-tighter text-xs gap-2 border-slate-700">
               <FlaskConical className="h-4 w-4" /> Test All Categories
            </Button>
            <Button variant="ghost" onClick={refreshConfigs} className="w-full mt-2 py-4 rounded-[24px] font-black uppercase tracking-tighter text-[11px] gap-2 text-slate-400">
               <RefreshCw className="h-3.5 w-3.5" /> Refresh Status
            </Button>
            <Button variant="outline" onClick={handleRetryFailed} disabled={busyAction !== null} className="w-full mt-2 py-5 rounded-[24px] font-black uppercase tracking-tighter text-[11px] gap-2 border-slate-700">
               <RefreshCw className="h-3.5 w-3.5" /> Retry Failed Deliveries
            </Button>
            {history.length > 0 && (
              <div className="p-4 bg-black/20 rounded-2xl border border-white/5 space-y-2">
                <p className="text-[10px] uppercase font-bold text-slate-500">Recent Deliveries</p>
                {history.slice(0, 8).map((h: any) => (
                  <div key={h.id} className="flex items-center justify-between gap-2 text-[11px]">
                    <span className="text-slate-300 font-medium truncate">{h.category}</span>
                    <span className={h.status === "delivered" ? "text-emerald-400 font-black" : h.status === "failed" ? "text-red-400 font-black" : "text-slate-400 font-black"}>
                      {h.status}
                    </span>
                  </div>
                ))}
                <p className="text-[10px] text-slate-500">{history.filter((h: any) => h.status === "failed").length} failed in recent history</p>
              </div>
            )}
         </section>

         <div className="bg-[#141B2D] border border-slate-800 rounded-[40px] p-8 shadow-xl">
           <h3 className="text-xs font-black uppercase text-slate-500 tracking-[0.15em] mb-6 flex items-center gap-2">
             <ShieldAlert className="h-4 w-4 text-amber-500" />
             Audit Protection
           </h3>
           <div className="space-y-4">
              <div className="flex items-center justify-between p-3 bg-slate-900/40 rounded-xl border border-slate-800 hover:border-slate-700 transition-colors">
                 <span className="text-xs font-bold text-slate-400">Protect Roles</span>
                 <span className="bg-slate-800 text-slate-300 px-2 py-1 rounded-md text-[10px] font-black">{config.ignore_roles.length}</span>
              </div>
              <div className="flex items-center justify-between p-3 bg-slate-900/40 rounded-xl border border-slate-800 hover:border-slate-700 transition-colors">
                 <span className="text-xs font-bold text-slate-400">Secure Channels</span>
                 <span className="bg-slate-800 text-slate-300 px-2 py-1 rounded-md text-[10px] font-black">{config.ignore_channels.length}</span>
              </div>
           </div>
           <p className="text-[10px] text-slate-600 mt-6 leading-relaxed italic text-center">
             Events from these entities are currently bypassed by the audit logger.
           </p>
         </div>
      </div>
    </div>
    </div>
  );
}
