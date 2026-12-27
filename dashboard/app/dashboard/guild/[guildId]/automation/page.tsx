import React from "react";
import { BellRing } from "lucide-react";
import { api } from "@/lib/server-api";
import { AutomationForm } from "@/components/dashboard/automation-form";

export default async function AutomationPage({ params }: { params: Promise<{ guildId: string }> }) {
  const { guildId } = await params;
  const [auto, channelsData, rolesData] = await Promise.all([
    api.getAutomation(guildId).catch(() => ({ config: {} })),
    api.getChannels(guildId).catch(() => []),
    api.getRoles(guildId).catch(() => []),
  ]);
  const channels = (channelsData as any[]).map((c) => ({ id: String(c.id), name: c.name }));
  const roles = (rolesData as any[]).filter((r) => String(r.id) !== guildId).map((r) => ({ id: String(r.id), name: r.name }));

  return (
    <div className="max-w-6xl mx-auto space-y-8 animate-in fade-in slide-in-from-bottom-2 duration-500 pb-20">
      <div>
        <h2 className="text-2xl font-bold text-white flex items-center gap-2">
          <BellRing className="h-6 w-6 text-primary" /> Automation &amp; Events
        </h2>
        <p className="text-slate-400 mt-1 max-w-3xl">
          Leave/ban/unban/member/boost notifications, honeypot, role guard &amp; links, pin-on-join,
          nickname protection, bump reminders, starboard and partnerships — all enforced by the bot
          from this one saved configuration. Nothing sends unless you enable it and pick a channel.
        </p>
        {(auto as any)?.bump_last_ts ? (
          <p className="mt-2 text-[12px] text-slate-500">Last successful bump detected: {new Date((auto as any).bump_last_ts * 1000).toLocaleString()}</p>
        ) : null}
      </div>
      <AutomationForm guildId={guildId} initialConfig={(auto as any)?.config || {}} channels={channels} roles={roles} />
    </div>
  );
}
