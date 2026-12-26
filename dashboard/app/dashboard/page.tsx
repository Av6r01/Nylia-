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
import Image from "next/image";
import { redirect } from "next/navigation";
import { getServerSession } from "next-auth/next";
import { authOptions } from "@/lib/auth";
import { api } from "@/lib/server-api";
import { GuildSummary } from "@/types/api";
import { Settings, ShieldCheck, Bot } from "lucide-react";
import { GetPremiumButton, LogoutButton, RefreshButton } from "@/components/dashboard/action-buttons";
import { GuildStrip } from "@/components/guild-strip";

export const dynamic = "force-dynamic";
export const revalidate = 0;

interface UserGuild {
  id: string;
  name: string;
  icon: string | null;
  owner: boolean;
  permissions: string;
}

export default async function DashboardPage() {
  const session = await getServerSession(authOptions);
  if (!session?.accessToken) {
    redirect("/");
  }

  // Fetch the user's own guilds with their OAuth token and the bot's guilds
  // through the private API. Both must succeed before we render stats.
  let userGuilds: UserGuild[] = [];
  let discordError: string | null = null;
  let botGuilds: GuildSummary[] = [];
  let botError: string | null = null;

  const [discordResult, botResult] = await Promise.all([
    (async () => {
      try {
        const res = await fetch("https://discord.com/api/v10/users/@me/guilds", {
          headers: { Authorization: `Bearer ${session.accessToken}` },
          cache: "no-store",
        });
        if (res.ok) {
          return { guilds: (await res.json()) as UserGuild[], error: null as string | null };
        }
        return {
          guilds: [] as UserGuild[],
          error: "Discord session may have expired — sign in again to refresh your servers.",
        };
      } catch {
        return { guilds: [] as UserGuild[], error: "Could not reach Discord to verify your servers." };
      }
    })(),
    (async () => {
      try {
        return { guilds: await api.listGuilds(), error: null as string | null };
      } catch (err: any) {
        console.error("Failed to fetch bot guilds:", err);
        return { guilds: [] as GuildSummary[], error: err?.message || "Bot API unreachable." };
      }
    })(),
  ]);
  userGuilds = discordResult.guilds;
  discordError = discordResult.error;
  botGuilds = botResult.guilds;
  botError = botResult.error;

  const MANAGE_GUILD = BigInt(0x20);
  const ADMINISTRATOR = BigInt(0x8);
  const manageable = userGuilds.filter((g) => {
    try {
      const perms = BigInt(g.permissions);
      return g.owner === true || (perms & ADMINISTRATOR) !== BigInt(0) || (perms & MANAGE_GUILD) !== BigInt(0);
    } catch {
      return g.owner === true;
    }
  });

  const botGuildIds = new Set(botGuilds.map((g) => String(g.id)));
  const withBotCount = manageable.filter((g) => botGuildIds.has(String(g.id))).length;
  const ownedCount = manageable.filter((g) => g.owner === true).length;

  const stats = [
    { label: "Manageable", value: manageable.length },
    { label: "Owned", value: ownedCount },
    { label: "With Bot", value: withBotCount },
  ];

  const inviteUrl = `https://discord.com/oauth2/authorize?client_id=${process.env.DISCORD_CLIENT_ID}&permissions=8&scope=bot%20applications.commands`;

  const error = discordError || botError;

  return (
    <div className="space-y-10 animate-in fade-in slide-in-from-bottom-4 duration-700">
      {/* Welcome hero */}
      <div className="relative overflow-hidden rounded-[32px] border border-white/[0.05] bg-gradient-to-br from-iris-500/[0.08] via-[#101014] to-transparent p-8 md:p-10">
        <div className="absolute -top-24 -right-16 h-64 w-64 rounded-full bg-red-500/10 blur-[100px] pointer-events-none" />
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-8">
          <div className="flex flex-col sm:flex-row items-center sm:items-start gap-6">
            <div className="relative shrink-0">
              <div className="absolute -inset-1.5 rounded-full border-2 border-red-500/40" />
              <div className="h-24 w-24 rounded-full overflow-hidden bg-ink-800 border border-white/10">
                {session.user?.image ? (
                  <img src={session.user.image} alt="" className="h-full w-full object-cover" />
                ) : (
                  <div className="h-full w-full flex items-center justify-center text-2xl font-black text-white">
                    {(session.user?.name || "U").charAt(0).toUpperCase()}
                  </div>
                )}
              </div>
            </div>
            <div className="text-center sm:text-left">
              <h1 className="text-4xl font-black italic font-outfit text-white tracking-tight uppercase">
                {session.user?.name || "User"}
              </h1>
              <p className="text-slate-500 text-sm font-medium mt-1">Welcome back to your dashboard</p>
              <div className="flex flex-wrap items-center justify-center sm:justify-start gap-x-6 gap-y-2 mt-4">
                {stats.map((stat, i) => (
                  <React.Fragment key={stat.label}>
                    {i > 0 && <span className="hidden sm:block h-6 w-[1px] bg-white/10" />}
                    <span className="text-[11px] font-black uppercase tracking-[0.2em] text-slate-500">
                      {stat.label}: <span className="text-white text-base align-middle ml-1">{stat.value}</span>
                    </span>
                  </React.Fragment>
                ))}
              </div>
            </div>
          </div>
          <div className="flex flex-col items-stretch gap-3 shrink-0">
            <GetPremiumButton />
            <LogoutButton />
          </div>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-3 px-6 py-4 rounded-2xl bg-red-500/[0.06] border border-red-500/20 text-red-400 text-xs font-bold uppercase tracking-widest">
          <ShieldCheck className="h-4 w-4 shrink-0" />
          <span className="normal-case tracking-normal">{error}</span>
        </div>
      )}

      {/* Animated guild strip (real bot guilds the user can manage) */}
      <GuildStrip
        guilds={manageable
          .filter((g) => botGuildIds.has(String(g.id)))
          .map((g) => {
            const botGuild = botGuilds.find((b) => String(b.id) === String(g.id));
            return {
              id: String(g.id),
              name: g.name,
              iconUrl: g.icon ? `https://cdn.discordapp.com/icons/${g.id}/${g.icon}.png?size=128` : botGuild?.icon_url ?? null,
              members: botGuild?.member_count ?? 0,
            };
          })}
      />

      {/* Your Servers */}
      <div className="space-y-6">
        <div className="flex items-end justify-between gap-6 px-1">
          <div>
            <h2 className="text-xl font-black text-white font-outfit tracking-tight">Your Servers</h2>
            <p className="text-slate-500 text-xs mt-1">Select a server to configure {(process.env.NEXT_PUBLIC_BRAND_NAME || "Nylia").toLowerCase()} bot modules</p>
          </div>
          <RefreshButton />
        </div>

        {manageable.length === 0 ? (
          <div className="rounded-[32px] border border-dashed border-white/[0.08] bg-white/[0.02] p-16 text-center">
            <div className="h-16 w-16 rounded-2xl bg-white/[0.03] border border-white/[0.06] flex items-center justify-center mx-auto mb-6">
              <Bot className="h-7 w-7 text-slate-600" />
            </div>
            <h3 className="text-white font-bold text-lg">No manageable servers</h3>
            <p className="text-slate-500 text-sm mt-2 max-w-sm mx-auto">
              You need Administrator or Manage Server permission in a server the dashboard can see.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-5">
            {manageable.map((guild) => {
              const inBot = botGuildIds.has(String(guild.id));
              const iconUrl = guild.icon ? `https://cdn.discordapp.com/icons/${guild.id}/${guild.icon}.png?size=128` : null;
              return (
                <div
                  key={guild.id}
                  className="group relative overflow-hidden rounded-[28px] border border-white/[0.05] bg-ink-850 p-7 flex flex-col items-center text-center hover:border-white/[0.12] hover:shadow-[0_20px_60px_rgba(0,0,0,0.45)] transition-all duration-500"
                >
                  <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-iris-500/40 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />

                  <div className="h-16 w-16 rounded-2xl overflow-hidden bg-ink-800 border border-white/[0.08] flex items-center justify-center mb-4">
                    {iconUrl ? (
                      <img src={iconUrl} alt="" className="h-full w-full object-cover" />
                    ) : (
                      <span className="text-xl font-black text-white">{guild.name.charAt(0).toUpperCase()}</span>
                    )}
                  </div>

                  <h3 className="text-sm font-black text-white tracking-wide uppercase truncate max-w-full font-outfit">{guild.name}</h3>
                  <div className="mt-2 mb-5">
                    {guild.owner === true ? (
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-amber-500/10 border border-amber-500/25 text-[9px] font-black uppercase tracking-widest text-amber-400">
                        👑 Owner
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-red-500/10 border border-red-500/25 text-[9px] font-black uppercase tracking-widest text-red-400">
                        🛡 Admin
                      </span>
                    )}
                  </div>

                  <div className="mt-auto">
                    {inBot ? (
                      <Link
                        href={`/dashboard/guild/${guild.id}`}
                        className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-iris-600 to-iris-400 text-white text-[10px] font-black uppercase tracking-widest shadow-lg shadow-iris-500/30 hover:brightness-110 active:scale-[0.98] transition-all"
                      >
                        <Settings className="h-3.5 w-3.5" />
                        Configure
                      </Link>
                    ) : (
                      <a
                        href={inviteUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl border border-white/[0.08] bg-white/[0.03] text-slate-300 text-[10px] font-black uppercase tracking-widest hover:bg-white/[0.07] hover:text-white active:scale-[0.98] transition-all"
                      >
                        <Bot className="h-3.5 w-3.5" />
                        Add Bot
                      </a>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
