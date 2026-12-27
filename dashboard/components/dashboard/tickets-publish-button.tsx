"use client";

import React, { useState } from "react";
import { Send } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";

export function TicketsPublishButton({ guildId }: { guildId: string }) {
  const [busy, setBusy] = useState(false);
  const publish = async () => {
    if (!window.confirm("Publish the ticket panel to the configured panel channel now? A new panel message will be posted with the live buttons/dropdown.")) return;
    setBusy(true);
    try {
      const r: any = await api.publishTicketPanel(guildId);
      toast.success(`Ticket panel published (message ${r.message_id}).`);
    } catch (e: any) { toast.error(e?.message || "Panel publish failed — save ticket settings (channel + categories) first."); }
    finally { setBusy(false); }
  };
  return (
    <button onClick={publish} disabled={busy} className="inline-flex items-center gap-2 h-10 px-4 rounded-xl bg-iris-600 hover:bg-iris-500 text-white text-xs font-bold uppercase tracking-wider shadow-glow disabled:opacity-50 transition-all">
      <Send className="h-4 w-4" /> {busy ? "Publishing…" : "Publish panel"}
    </button>
  );
}
