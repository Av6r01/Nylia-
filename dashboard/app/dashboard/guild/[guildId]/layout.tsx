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

export default async function GuildLayout({
  children,
  params,
}: GuildLayoutProps) {
  const { guildId } = await params;
  const session = await getServerSession(authOptions);
  if (!session?.accessToken) {
    redirect("/");
  }

  // Bot owners (server-side allowlist enforced by the API) may open any
  // bot-installed guild; everyone else needs Discord Manage/Admin here.
  let isBotOwner = false;
  try {
    await api.getOwnerOverview();
    isBotOwner = true;
  } catch {
    isBotOwner = false;
  }

  // Server-rendered pages forward the signed-in user's OAuth token; verify their
  // Discord guild permissions before requesting any guild configuration.
  let error: string | null = null;
  try {
    let discordResponse = await fetch("https://discord.com/api/v10/users/@me/guilds", {
      headers: { Authorization: `Bearer ${session.accessToken}` },
      cache: "no-store",
    });
    if (!discordResponse.ok && (discordResponse.status === 429 || discordResponse.status >= 500)) {
      await new Promise((r) => setTimeout(r, 1200));
      discordResponse = await fetch("https://discord.com/api/v10/users/@me/guilds", {
        headers: { Authorization: `Bearer ${session.accessToken}` },
        cache: "no-store",
      });
    }
    if (!discordResponse.ok && !isBotOwner) {
      error = "Unable to verify your Discord server permissions. Please sign in again.";
    } else if (discordResponse.ok) {
      const userGuilds: Array<{ id: string; owner?: boolean; permissions?: string }> = await discordResponse.json();
      const userGuild = userGuilds.find((item) => String(item.id) === String(guildId));
      const permissions = BigInt(userGuild?.permissions || "0");
      const canManageGuild = Boolean(
        isBotOwner || (userGuild && (userGuild.owner === true || (permissions & BigInt(0x8 | 0x20)) !== BigInt(0)))
      );
      if (!canManageGuild) {
        error = "You need Manage Server or Administrator permission in this Discord server.";
      }
    }
  } catch (err) {
    console.error("Discord permission check failed:", err);
    error = "Could not verify your Discord server permissions.";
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
