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
import Link from "next/link";
import {
  ShieldAlert
} from "lucide-react";
import { getServerSession } from "next-auth/next";
import { authOptions } from "@/lib/auth";
import { redirect } from "next/navigation";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/server-api";

interface GuildLayoutProps {
  children: React.ReactNode;
  params: Promise<{ guildId: string }>;
}

// Per-instance cache for the bot-owner check (avoids an API round-trip on
// every guild navigation; membership itself is still verified per request).
const _ownerCache = new Map<string, { v: boolean; at: number }>();

export default async function GuildLayout({
  children,
  params,
}: GuildLayoutProps) {
  const { guildId } = await params;
  const session = await getServerSession(authOptions);
  if (!session?.accessToken) {
    redirect("/");
  }

  // Verification order (latency): (1) bot API guild list with the user token
  // — one Altare round-trip, identity cached server-side; (2) bot-owner
  // overview (cached per user for 5 minutes in module scope); (3) direct
  // Vercel->Discord fetch, which is intermittently rate-limited and was the
  // source of both the old Access Denied dead-ends and slow page loads.
  // Membership is granted on positive evidence from any leg; a definitive
  // 401 everywhere means the token is dead -> fresh OAuth sign-in.
  const userId = (session.user as { id?: string } | undefined)?.id || "";
  let isBotOwner = false;
  const ownerCache = (_ownerCache as Map<string, { v: boolean; at: number }>);
  const cachedOwner = ownerCache.get(userId);
  if (cachedOwner && Date.now() - cachedOwner.at < 5 * 60_000) {
    isBotOwner = cachedOwner.v;
  } else {
    try {
      await api.getOwnerOverview();
      isBotOwner = true;
    } catch {
      isBotOwner = false;
    }
    if (userId) ownerCache.set(userId, { v: isBotOwner, at: Date.now() });
  }

  let error: string | null = null;
  let verified = isBotOwner;
  let tokenRejected = false;

  if (!verified) {
    try {
      const guilds = await api.listGuilds();
      if (guilds.some((g) => String(g.id) === String(guildId))) verified = true;
    } catch {
      tokenRejected = true;
    }
  }

  try {
    if (verified) throw new Error("skip-discord-leg");
    let discordResponse: Response | null = null;
    for (let attempt = 0; attempt < 2; attempt++) {
      try {
        discordResponse = await fetch("https://discord.com/api/v10/users/@me/guilds", {
          headers: { Authorization: `Bearer ${session.accessToken}` },
          cache: "no-store",
        });
      } catch {
        discordResponse = null;
      }
      if (discordResponse && discordResponse.ok) break;
      if (discordResponse && discordResponse.status === 401) {
        tokenRejected = true;
        break;
      }
      const retryAfter = Number(discordResponse?.headers?.get("retry-after") || 0);
      const delay = Math.min(Math.max(retryAfter * 1000, 1200 * (attempt + 1)), 3000);
      if (attempt < 1) await new Promise((r) => setTimeout(r, delay));
    }
    if (discordResponse && discordResponse.ok) {
      const userGuilds: Array<{ id: string; owner?: boolean; permissions?: string }> = await discordResponse.json();
      const userGuild = userGuilds.find((item) => String(item.id) === String(guildId));
      const permissions = BigInt(userGuild?.permissions || "0");
      verified = Boolean(
        isBotOwner || (userGuild && (userGuild.owner === true || (permissions & BigInt(0x8 | 0x20)) !== BigInt(0)))
      );
      if (!verified) {
        error = "You need Manage Server or Administrator permission in this Discord server.";
      }
    }
  } catch (err) {
    if (!(err instanceof Error) || err.message !== "skip-discord-leg") {
      console.error("Discord permission check failed:", err);
    }
  }

  if (!verified && !error && tokenRejected) {
    // Both legs rejected the token: fresh OAuth sign-in (with refresh-token
    // issuance under the new scope) instead of an Access Denied dead-end.
    redirect(`/api/auth/signin?callbackUrl=${encodeURIComponent(`/dashboard/guild/${guildId}`)}`);
  }
  if (!verified && !error) {
    error = "Could not verify your Discord server permissions. Please refresh this page; if it persists, sign in again.";
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] border border-red-500/20 rounded-[32px] bg-red-500/[0.04] p-12 text-center">
        <ShieldAlert className="h-16 w-16 text-red-500 mb-6 opacity-50" />
        <h2 className="text-2xl font-bold text-white">Access Denied</h2>
        <p className="text-slate-400 mt-2 max-w-md">{error}</p>
        <Link href="/dashboard" className="mt-8">
          <Button variant="outline">Back to Dashboard</Button>
        </Link>
      </div>
    );
  }

  // Navigation is provided by the dashboard sidebar (app/dashboard/layout.tsx);
  // module pages render their own heroes directly beneath it.
  return <div className="animate-in fade-in slide-in-from-bottom-4 duration-700">{children}</div>;
}
