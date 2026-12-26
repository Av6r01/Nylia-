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

import React, { useState } from "react";
import {
  Shield, ShieldAlert, ShieldCheck, UserCheck, Clock, Link as LinkIcon,
  RefreshCcw, Gauge, FileText, Crown
} from "lucide-react";
import { toast } from "sonner";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Switch } from "@/components/ui/switch";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { SecurityStatus } from "@/types/api";

interface SecurityFormProps {
  guildId: string;
  initial: SecurityStatus | null;
}

const MODULES = [
  {
    key: "antinuke" as const,
    name: "Anti-Nuke",
    href: "antinuke",
    icon: ShieldAlert,
    desc: "Bans rogue admins who mass-ban, mass-kick, nuke channels or roles.",
  },
  {
    key: "automod" as const,
    name: "Auto Moderation",
    href: "automod",
    icon: Shield,
    desc: "Filters links, invites, mentions, spam and bad words automatically.",
  },
  {
    key: "verification" as const,
    name: "Verification",
    href: "verification",
    icon: UserCheck,
    desc: "Gates the server behind buttons, captcha or role verification.",
  },
];

export function SecurityForm({ guildId, initial }: SecurityFormProps) {
  const [status, setStatus] = useState<SecurityStatus | null>(initial);
  const [busy, setBusy] = useState<string | null>(null);
  const router = useRouter();

  const refresh = async () => {
    setBusy("refresh");
    try {
      const data = await api.getSecurity(guildId);
      setStatus(data);
      toast.success("Security overview refreshed.");
    } catch (err) {
      console.error(err);
      toast.error("Could not refresh the security overview.");
    } finally {
      setBusy(null);
    }
  };

  // Toggles reuse the dedicated module endpoints (single source of truth).
  const toggleAntinuke = async (next: boolean) => {
    setBusy("antinuke");
    try {
      await api.updateAntiNuke(guildId, { status: next });
      toast.success(next ? "Anti-Nuke enabled." : "Anti-Nuke disabled.");
      await refresh();
    } catch (err) {
      console.error(err);
      toast.error("Failed to toggle Anti-Nuke.");
    } finally {
      setBusy(null);
    }
  };

  const toggleAutomod = async (next: boolean) => {
    setBusy("automod");
    try {
      await api.updateAutomod(guildId, { enabled: next });
      toast.success(next ? "Auto Moderation enabled." : "Auto Moderation disabled.");
      await refresh();
    } catch (err) {
      console.error(err);
      toast.error("Failed to toggle Auto Moderation.");
    } finally {
      setBusy(null);
    }
  };

  const toggleVerification = async (next: boolean) => {
    setBusy("verification");
    try {
      await api.updateVerification(guildId, { enabled: next });
      toast.success(next ? "Verification enabled." : "Verification disabled.");
      await refresh();
    } catch (err) {
      console.error(err);
      toast.error("Failed to toggle Verification.");
    } finally {
      setBusy(null);
    }
  };

  if (!status) {
    return (
      <div className="max-w-6xl mx-auto animate-in fade-in duration-500 pb-20">
        <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-10 text-center space-y-4">
          <ShieldAlert className="h-10 w-10 text-red-500 mx-auto" />
          <div>
            <p className="text-slate-300 font-bold">Security overview unavailable</p>
            <p className="text-xs text-slate-500 mt-1">The bot API did not respond.</p>
          </div>
          <Button variant="secondary" onClick={refresh} disabled={busy === "refresh"} className="gap-2">
            <RefreshCcw className={cn("h-4 w-4", busy === "refresh" && "animate-spin")} />
            Try Again
          </Button>
        </div>
      </div>
    );
  }

  const scoreColor =
    status.score >= 75 ? "text-emerald-500" : status.score >= 45 ? "text-amber-500" : "text-red-500";
  const scoreLabel =
    status.score >= 75 ? "Fortified" : status.score >= 45 ? "Partially Protected" : "Vulnerable";

  const effective = {
    antinuke: status.antinuke_enabled,
    automod: status.automod_enabled,
    verification: status.verification_enabled,
  };

  return (
    <div className="max-w-6xl mx-auto space-y-8 animate-in fade-in slide-in-from-bottom-2 duration-500 pb-20">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div>
          <h2 className="text-2xl font-bold text-white flex items-center gap-2">
            <Shield className="h-6 w-6 text-primary" />
            Security Center
          </h2>
          <p className="text-slate-400 mt-1">Master switches for every protective subsystem, all in one place.</p>
        </div>
        <Button variant="secondary" onClick={refresh} disabled={busy === "refresh"} className="gap-2 self-start">
          <RefreshCcw className={cn("h-4 w-4", busy === "refresh" && "animate-spin")} />
          Refresh
        </Button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
        <div className="lg:col-span-3 space-y-6">
          {/* Module toggles */}
          <div className="bg-[#141B2D] border border-slate-800 rounded-3xl overflow-hidden shadow-xl">
            <div className="p-8 space-y-4">
              <h3 className="text-sm font-black uppercase text-slate-500 tracking-widest">Master Control</h3>
              {MODULES.map((mod) => (
                <div
                  key={mod.key}
                  className="p-5 rounded-2xl bg-slate-900/30 border border-slate-800 flex items-center justify-between gap-4"
                >
                  <div className="flex items-center gap-4 min-w-0">
                    <div
                      className={cn(
                        "h-11 w-11 shrink-0 rounded-xl flex items-center justify-center border transition-colors",
                        effective[mod.key]
                          ? "bg-primary/20 text-primary border-primary/20"
                          : "bg-slate-800 text-slate-500 border-white/5"
                      )}
                    >
                      <mod.icon className="h-5 w-5" />
                    </div>
                    <div className="min-w-0">
                      <h4 className="font-bold text-white">{mod.name}</h4>
                      <p className="text-[11px] text-slate-500">{mod.desc}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => router.push(`/dashboard/guild/${guildId}/${mod.href}`)}
                      className="text-slate-400 hover:text-white gap-1.5 h-8 px-2"
                    >
                      Configure <LinkIcon className="h-3.5 w-3.5" />
                    </Button>
                    <Switch
                      checked={effective[mod.key]}
                      disabled={busy === mod.key}
                      onCheckedChange={(next) =>
                        mod.key === "antinuke"
                          ? toggleAntinuke(next)
                          : mod.key === "automod"
                            ? toggleAutomod(next)
                            : toggleVerification(next)
                      }
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Details */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-6 space-y-4">
              <h3 className="text-sm font-black uppercase text-slate-500 tracking-widest flex items-center gap-2">
                <ShieldAlert className="h-4 w-4 text-primary" /> Active Automod Rules
              </h3>
              {status.automod_rules.length > 0 ? (
                <div className="flex flex-wrap gap-2">
                  {status.automod_rules.map((rule) => (
                    <span key={rule} className="text-xs font-bold bg-slate-900/40 border border-slate-800 px-3 py-1.5 rounded-xl text-slate-200">
                      {rule}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-slate-500 italic">No automod rules configured yet.</p>
              )}
            </div>

            <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-6 space-y-4">
              <h3 className="text-sm font-black uppercase text-slate-500 tracking-widest flex items-center gap-2">
                <FileText className="h-4 w-4 text-primary" /> Logged Events
              </h3>
              {status.logging_events.length > 0 ? (
                <div className="flex flex-wrap gap-2">
                  {status.logging_events.map((evt) => (
                    <span key={evt} className="text-xs font-bold bg-slate-900/40 border border-slate-800 px-3 py-1.5 rounded-xl text-slate-200">
                      {evt}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-slate-500 italic">No logging events enabled.</p>
              )}
            </div>
          </div>
        </div>

        {/* Score panel */}
        <div className="space-y-6">
          <div className="bg-gradient-to-br from-primary/10 to-transparent border border-primary/20 rounded-3xl p-6 relative overflow-hidden">
            <div className="absolute -right-4 -top-4 opacity-[0.03]">
              <Shield className="h-32 w-32 text-primary" />
            </div>
            <div className="flex items-center gap-2 mb-4">
              <Gauge className="h-4 w-4 text-primary" />
              <h3 className="text-sm font-bold text-white">Security Score</h3>
            </div>
            <p className={cn("text-5xl font-black tracking-tighter", scoreColor)}>{status.score}</p>
            <p className={cn("text-[10px] font-black uppercase tracking-widest mt-1", scoreColor)}>{scoreLabel}</p>
            <p className="text-[11px] text-slate-500 mt-3 leading-relaxed">
              Based on Anti-Nuke, AutoMod enforcement, the number of configured rules, verification gate, logging
              coverage, plus trust hardening via Extra Owners and the whitelist.
            </p>
          </div>

          <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-6 space-y-3">
            <div className="flex items-center justify-between text-xs font-bold text-slate-300">
              <span className="flex items-center gap-2"><Crown className="h-4 w-4 text-amber-400" /> Extra Owners</span>
              <span className="text-slate-200">{status.antinuke_extraowner_count ?? 0}</span>
            </div>
            <div className="flex items-center justify-between text-xs font-bold text-slate-300">
              <span className="flex items-center gap-2"><ShieldAlert className="h-4 w-4 text-slate-500" /> Anti-Nuke Whitelist</span>
              <span className="text-slate-200">{status.antinuke_whitelist_count} user{status.antinuke_whitelist_count === 1 ? "" : "s"}</span>
            </div>
            <div className="flex items-center justify-between text-xs font-bold text-slate-300">
              <span className="flex items-center gap-2"><Clock className="h-4 w-4 text-slate-500" /> Automod Rules</span>
              <span className="text-slate-200">{status.automod_rules.length}</span>
            </div>
            <div className="flex items-center justify-between text-xs font-bold text-slate-300">
              <span className="flex items-center gap-2"><FileText className="h-4 w-4 text-slate-500" /> Logging Events</span>
              <span className="text-slate-200">{status.logging_events.length}</span>
            </div>
            <div className="pt-3 border-t border-slate-800 flex items-center justify-between">
              <span className="text-xs font-bold text-slate-400">Recent Discord audit log</span>
              <Button variant="secondary" size="sm" onClick={() => router.push(`/dashboard/guild/${guildId}/audit`)} className="h-7 px-2.5 text-xs gap-1.5">
                View <LinkIcon className="h-3 w-3" />
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
