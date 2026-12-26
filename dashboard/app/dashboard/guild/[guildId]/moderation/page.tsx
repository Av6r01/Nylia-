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

import React from "react";
import { Lock } from "lucide-react";
import dynamic from "next/dynamic";
import { api } from "@/lib/server-api";

const ModerationForm = dynamic(() => import("@/components/dashboard/moderation-form").then(mod => mod.ModerationForm), {
  loading: () => <div className="h-96 w-full animate-pulse bg-slate-800/20 rounded-3xl" />
});

export default async function ModerationPage({ params }: { params: Promise<{ guildId: string }> }) {
  const { guildId } = await params;

  let config = null;
  try {
    config = await api.getModeration(guildId);
  } catch (err) {
    console.warn("Moderation API unavailable on initial render:", err);
  }

  if (!config) {
    return (
      <div className="max-w-6xl mx-auto animate-in fade-in duration-500 pb-20">
        <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-10 text-center">
          <Lock className="h-10 w-10 text-red-500 mx-auto mb-3" />
          <p className="text-slate-300 font-bold">Channel state unavailable</p>
          <p className="text-xs text-slate-500 mt-1">
            Could not load the live channel state. Sign in again or check that the bot is online.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto space-y-8 animate-in fade-in slide-in-from-bottom-2 duration-500 pb-20">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div>
          <h2 className="text-2xl font-bold text-white flex items-center gap-2">
            <Lock className="h-6 w-6 text-primary" />
            Moderation — Channel Lockdown
          </h2>
          <p className="text-slate-400 mt-1">
            The same controls as <code className="text-red-400">&gt;lock</code> / <code className="text-red-400">&gt;unlock</code>, live for every text channel.
          </p>
        </div>
        <div className="flex items-center gap-4">
          <div className="bg-amber-500/10 border border-amber-500/20 px-4 py-2 rounded-2xl flex items-center gap-2">
            <div className="h-2 w-2 rounded-full bg-amber-500 animate-pulse" />
            <span className="text-xs font-bold text-amber-500 uppercase">Live Channel State</span>
          </div>
        </div>
      </div>

      <ModerationForm initialConfig={config} guildId={guildId} />
    </div>
  );
}
