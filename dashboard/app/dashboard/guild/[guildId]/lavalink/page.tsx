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
import dynamic from "next/dynamic";
import { api } from "@/lib/server-api";

const LavalinkForm = dynamic(() => import("@/components/dashboard/lavalink-form").then(mod => mod.LavalinkForm), {
  loading: () => <div className="h-96 w-full animate-pulse bg-slate-800/20 rounded-3xl" />
});

export default async function LavalinkPage({ params }: { params: Promise<{ guildId: string }> }) {
  const { guildId } = await params;

  // The node can be offline; render the page and let the live form poll.
  let initial = null;
  try {
    initial = await api.getLavalink(guildId);
  } catch (err) {
    console.warn("Lavalink API unavailable on initial render:", err);
  }

  return <LavalinkForm guildId={guildId} initial={initial} />;
}
