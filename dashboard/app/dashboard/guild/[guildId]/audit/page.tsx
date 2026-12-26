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

import React from "react";
import { ScrollText } from "lucide-react";
import dynamic from "next/dynamic";
import { api } from "@/lib/server-api";

const AuditTable = dynamic(() => import("@/components/dashboard/audit-table").then(mod => mod.AuditTable), {
  loading: () => <div className="h-96 w-full animate-pulse bg-slate-800/20 rounded-3xl" />
});

export default async function AuditPage({ params }: { params: Promise<{ guildId: string }> }) {
  const { guildId } = await params;

  let initialEntries = null;
  try {
    initialEntries = await api.getAudit(guildId, 50);
  } catch {
    initialEntries = null;
  }

  let configEntries: any[] = [];
  try {
    const res = await api.getGuildAuditLogs(guildId, 50);
    configEntries = res.entries;
  } catch {
    configEntries = [];
  }

  return (
    <div className="max-w-6xl mx-auto space-y-8 animate-in fade-in slide-in-from-bottom-2 duration-500">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div>
          <h2 className="text-2xl font-bold text-white flex items-center gap-2">
            <ScrollText className="h-6 w-6 text-primary" />
            Discord Audit Log
          </h2>
          <p className="text-slate-400 mt-1">
            The moderation trail Discord records for your server — who banned, deleted, created what, and why.
          </p>
        </div>
      </div>
      <AuditTable initialEntries={initialEntries || []} guildId={guildId} />

      <section className="rounded-3xl border border-white/[0.07] bg-ink-850 overflow-hidden">
        <div className="px-6 py-5 border-b border-white/[0.05]">
          <h3 className="font-display text-lg font-bold text-white">Dashboard Configuration Changes</h3>
          <p className="mt-1 text-sm text-slate-500">
            Successful dashboard writes for this guild — actor, module, action and result. Recorded by the API audit middleware.
          </p>
        </div>
        {configEntries.length === 0 ? (
          <p className="px-6 py-8 text-sm text-slate-500">No dashboard configuration changes recorded yet.</p>
        ) : (
          <ul className="divide-y divide-white/[0.04]">
            {configEntries.map((e: any, i: number) => (
              <li key={i} className="flex flex-wrap items-center gap-x-4 gap-y-1 px-6 py-3.5 text-[13px]">
                <span className="font-semibold text-white">{e.module || "api"}</span>
                <code className="text-slate-400 break-all">{e.action}</code>
                <span className="text-slate-500">actor {e.actor_id || "server"}</span>
                <span className="ml-auto text-[11px] font-semibold text-slate-600">{e.created_at || ""} · {e.result || ""}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
