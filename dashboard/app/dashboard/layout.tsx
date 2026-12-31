/**
 * Nylia-CV2 AIO With Dashboard
 * © 2026 Nylia Devs — All Rights Reserved
 */

"use client";

import React, { useState, useEffect, useRef } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  LayoutDashboard, Server, ShieldCheck, Ticket, BarChart4, FileText, Settings,
  Menu, X, Bell, User, Search, ChevronRight, Star, Sparkles, LogOut,
  LifeBuoy, ChevronDown, Bot, Shield, Lock, Headphones, Activity,
  Gavel, ScrollText, RefreshCcw, ArrowLeft, LayoutGrid,
   UserCog, MessageSquareText, Hash, Terminal,
  Zap, Users, Wrench, CircleDot, Eye, BellRing, Gift, PartyPopper, HeartHandshake, FileText as EmbedIcon
} from "lucide-react";
import { useSession, signIn, signOut } from "next-auth/react";
import { Turnstile } from "@/components/turnstile";
import { cn, isAdmin } from "@/lib/utils";
import { api } from "@/lib/api";
import { AdminConfig, GuildDetails } from "@/types/api";

const ACC = {
  red: "text-red-500 bg-red-500/10 border-red-500/20",
  green: "text-emerald-500 bg-emerald-500/10 border-emerald-500/20",
  blue: "text-sky-400 bg-sky-400/10 border-sky-400/20",
  purple: "text-purple-400 bg-purple-400/10 border-purple-400/20",
  amber: "text-amber-400 bg-amber-400/10 border-amber-400/20",
  pink: "text-pink-400 bg-pink-400/10 border-pink-400/20",
  teal: "text-teal-400 bg-teal-400/10 border-teal-400/20",
  indigo: "text-indigo-400 bg-indigo-400/10 border-indigo-400/20",
  slate: "text-slate-300 bg-slate-500/10 border-slate-500/20",
} as const;
export type Accent = keyof typeof ACC;

interface SubItem {
  name: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  accent: Accent;
}

interface NavGroup { title: string; items: SubItem[] }

function moduleGroups(g: string): NavGroup[] {
  const item = (name: string, path: string, icon: SubItem["icon"], accent: Accent): SubItem =>
    ({ name, href: `/dashboard/guild/${g}${path}`, icon, accent });
  return [
    {
      title: "General",
      items: [
        item("Overview", "", LayoutGrid, "blue"),
        item("Server Settings", "/settings", Settings, "slate"),
        item("Commands", "/commands", Terminal, "indigo"),
        item("Setup Center", "/setup", LayoutGrid, "blue"),
        item("Roles", "/roles", Users, "purple"),
        item("Bot Statistics", "/stats", Activity, "green"),
      ],
    },
    {
      title: "Moderation",
      items: [
        item("Antinuke", "/antinuke", Shield, "red"),
        item("Automod", "/automod", Zap, "green"),
        item("Lockdown", "/moderation", Lock, "red"),
        item("Security Status", "/security", ShieldCheck, "red"),
        item("Audit Logs", "/audit", ScrollText, "indigo"),
      ],
    },
    {
      title: "Automation",
      items: [
        item("Welcomer", "/welcome", PartyPopper, "amber"),
        item("Verification", "/verification", ShieldCheck, "green"),
        item("Autorole", "/autorole", Users, "amber"),
        item("Logging", "/logging", FileText, "amber"),
        item("Reaction Roles", "/reactionroles", Hash, "pink"),
        item("Embed Builder", "/embed-builder", EmbedIcon, "indigo"),
        item("Vanity Roles", "/vanityroles", Star, "purple"),
        item("Autoreact", "/autoreact", Sparkles, "teal"),
        item("Automation & Events", "/automation", BellRing, "amber"),
        item("Giveaways", "/giveaways", Gift, "pink"),
      ],
    },
    {
      title: "Community",
      items: [
        item("Social Interactions", "/social", HeartHandshake, "pink"),
        item("Tickets", "/tickets", Ticket, "indigo"),
        item("Leveling", "/leveling", BarChart4, "purple"),
        item("Custom Role", "/customroles", UserCog, "pink"),
        item("Join DM", "/joindm", MessageSquareText, "blue"),
        item("Invites", "/invites", Eye, "teal"),
        item("Tracking", "/tracking", Activity, "amber"),
      ],
    },
    {
      title: "Music & Voice",
      items: [
        item("Join to Create", "/j2c", CircleDot, "teal"),
        item("Voice Role", "/invcrole", UserCog, "purple"),
        item("Lavalink", "/lavalink", Headphones, "purple"),
      ],
    },
  ];
}

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [isProfileOpen, setIsProfileOpen] = useState(false);
  const [showMore, setShowMore] = useState(false);
  const [guild, setGuild] = useState<GuildDetails | null>(null);
  const [globalNotification, setGlobalNotification] = useState<string | null>(null);
  const [isNotificationsOpen, setIsNotificationsOpen] = useState(false);
  const pathname = usePathname();
  const router = useRouter();
  const { data: session, status } = useSession();

  const bellRef = useRef<HTMLDivElement>(null);
  const profileRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (bellRef.current && !bellRef.current.contains(event.target as Node)) setIsNotificationsOpen(false);
      if (profileRef.current && !profileRef.current.contains(event.target as Node)) setIsProfileOpen(false);
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  React.useEffect(() => {
    setIsSidebarOpen(false);
    setIsProfileOpen(false);
  }, [pathname]);

  const match = pathname.match(/\/dashboard\/guild\/([^\/]+)/);
  const currentGuildId = match ? match[1] : null;

  useEffect(() => {
    let cancelled = false;
    if (currentGuildId) {
      api.getGuildDetails(currentGuildId).then((g: any) => { if (!cancelled && g) setGuild(g); }).catch(() => {});
    } else {
      setGuild(null);
    }
    return () => { cancelled = true; };
  }, [currentGuildId]);

  useEffect(() => {
    api.getAdminConfig().then((cfg) => setGlobalNotification(cfg.global_notification)).catch(() => {});
  }, []);

  // Owner visibility is authoritative on the server (bot OWNER_IDS /
  // NYLIA_OWNER_IDS enforced by the API). Probe admin stats: success means
  // this signed-in user may enter the Owner Control Center.
  const [showAdminPanel, setShowAdminPanel] = useState(false);
  useEffect(() => {
    if (status !== "authenticated") return;
    api.getAdminStats().then(() => setShowAdminPanel(true)).catch(() => setShowAdminPanel(false));
  }, [status]);

  // Cloudflare Turnstile gate: once per authenticated browser session.
  // The server decides enabled/verified (signed HttpOnly cookie); this UI
  // only collects the token. When Turnstile is not configured the API
  // reports enabled=false and the gate never appears.
  const [gateState, setGateState] = useState<"checking" | "challenge" | "open">("checking");
  const [gateError, setGateError] = useState<string | null>(null);
  const [gateToken, setGateToken] = useState<string | null>(null);
  const [gateBusy, setGateBusy] = useState(false);
  const [widgetKey, setWidgetKey] = useState(0);

  useEffect(() => {
    if (status !== "authenticated") return;
    let cancelled = false;
    fetch("/api/auth/turnstile")
      .then((r) => r.json())
      .then((d) => {
        if (cancelled) return;
        if (!d.enabled || d.verified) setGateState("open");
        else setGateState("challenge");
      })
      .catch(() => { if (!cancelled) setGateState("open"); });
    return () => { cancelled = true; };
  }, [status]);

  const submitGateToken = async () => {
    if (!gateToken) return;
    setGateBusy(true);
    setGateError(null);
    try {
      const res = await fetch("/api/auth/turnstile", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: gateToken }),
      });
      const data = await res.json().catch(() => ({}));
      if (res.ok && data.success) {
        window.location.reload();
        return;
      }
      setGateError(data.error || "Verification failed. Please retry — tokens are single-use and expire after five minutes.");
      setGateToken(null);
      setWidgetKey((k) => k + 1);
    } catch {
      setGateError("Verification request failed (network). Please retry.");
      setGateToken(null);
      setWidgetKey((k) => k + 1);
    } finally {
      setGateBusy(false);
    }
  };

  // Authentication is never triggered automatically — the user must click
  // the "Sign in with Discord" button on the login gate below.

  if (status === "loading") {
    return (
      <div className="min-h-screen bg-ink-950 flex items-center justify-center">
        <div className="animate-pulse flex flex-col items-center gap-4">
          <div className="h-12 w-12 rounded-xl bg-gradient-to-br from-iris-500 to-iris-700 flex items-center justify-center shadow-lg shadow-iris-500/25">
            <span className="font-black text-white italic text-xl">{process.env.NEXT_PUBLIC_BRAND_NAME_WORD || "ZX"}</span>
          </div>
          <p className="text-slate-400 font-bold tracking-widest uppercase text-xs">Loading...</p>
        </div>
      </div>
    );
  }

  if (status === "unauthenticated") {
    return (
      <div className="min-h-screen bg-ink-950 text-slate-200 flex items-center justify-center p-6 relative overflow-hidden">
        <div className="fixed inset-0 pointer-events-none">
          <div className="absolute top-[-20%] left-[-10%] w-[50%] h-[50%] bg-red-500/[0.06] blur-[140px] rounded-full" />
          <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] bg-indigo-500/[0.05] blur-[140px] rounded-full" />
        </div>
        <div className="relative z-10 w-full max-w-md text-center">
          <div className="mx-auto h-16 w-16 rounded-2xl bg-gradient-to-br from-iris-500 to-iris-700 flex items-center justify-center shadow-2xl shadow-iris-500/35 border border-white/10 mb-8">
            <Bot className="h-8 w-8 text-white" />
          </div>
          <h1 className="text-3xl font-black text-white font-outfit tracking-tight mb-2">
            {process.env.NEXT_PUBLIC_BRAND_NAME || "Nylia"} Dashboard
          </h1>
          <p className="text-slate-500 text-sm mb-10 font-medium">
            Sign in with Discord to manage antinuke protection, automod and every other module of your servers.
          </p>

          <button
            onClick={() => signIn("discord", { callbackUrl: "/dashboard" })}
            className="w-full flex items-center justify-center gap-3 h-14 rounded-2xl bg-gradient-to-r from-[#5865F2] to-[#4752c4] text-white font-black uppercase tracking-widest text-xs hover:brightness-110 active:scale-[0.98] transition-all shadow-[0_10px_40px_rgba(88,101,242,0.35)] mb-4"
          >
            <User className="h-5 w-5" />
            Sign in with Discord
          </button>

          <button
            onClick={() => router.refresh()}
            className="w-full flex items-center justify-center gap-3 h-14 rounded-2xl border border-white/10 bg-white/[0.03] text-slate-300 font-black uppercase tracking-widest text-xs hover:bg-white/[0.06] transition-colors"
          >
            <RefreshCcw className="h-5 w-5" />
            Resync session
          </button>

          <p className="text-[10px] text-slate-600 uppercase tracking-[0.2em] mt-8">
            The button above opens Discord&apos;s official OAuth consent screen
          </p>
        </div>
      </div>
    );
  }

  if (status === "authenticated" && gateState === "checking") {
    return (
      <div className="min-h-screen bg-ink-950 flex items-center justify-center">
        <div className="animate-pulse flex flex-col items-center gap-4">
          <div className="h-12 w-12 rounded-xl bg-iris-sheen flex items-center justify-center shadow-glow">
            <span className="font-black text-white italic text-xl">{process.env.NEXT_PUBLIC_BRAND_NAME_WORD || "NY"}</span>
          </div>
          <p className="text-slate-400 font-bold tracking-widest uppercase text-xs">Verifying session…</p>
        </div>
      </div>
    );
  }

  if (status === "authenticated" && gateState === "challenge") {
    const siteKey = process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY || "";
    return (
      <div className="min-h-screen bg-ink-950 text-slate-200 flex items-center justify-center p-6">
        <div className="w-full max-w-md rounded-[2rem] border border-white/[0.08] bg-ink-850 shadow-lift p-8 text-center">
          <span className="mx-auto h-14 w-14 rounded-2xl bg-iris-sheen flex items-center justify-center shadow-glow">
            <ShieldCheck className="h-7 w-7 text-white" />
          </span>
          <h1 className="mt-6 font-display text-2xl font-bold text-white">Verify you&apos;re human</h1>
          <p className="mt-2.5 text-sm leading-relaxed text-slate-400">
            One quick Cloudflare check protects the dashboard. Complete it once per session —
            your token is verified server-side and never reused.
          </p>
          <div className="mt-6 flex justify-center">
            {siteKey ? (
              <Turnstile
                key={widgetKey}
                siteKey={siteKey}
                onToken={(t) => { setGateToken(t); setGateError(null); }}
                onError={(m) => setGateError(m)}
                onExpire={() => { setGateToken(null); setGateError("Verification expired — please complete the new challenge."); setWidgetKey((k) => k + 1); }}
              />
            ) : (
              <p className="text-sm text-amber-300">Turnstile site key is not configured on this deployment.</p>
            )}
          </div>
          {gateError && (
            <p role="alert" className="mt-4 rounded-xl border border-rose-500/25 bg-rose-500/[0.08] px-4 py-3 text-[13px] text-rose-200">{gateError}</p>
          )}
          <button
            onClick={submitGateToken}
            disabled={!gateToken || gateBusy}
            className="mt-6 w-full h-12 rounded-xl bg-iris-600 hover:bg-iris-500 disabled:opacity-50 text-white text-sm font-bold uppercase tracking-wider shadow-glow transition-all"
          >
            {gateBusy ? "Verifying…" : "Enter dashboard"}
          </button>
          <button
            onClick={() => signOut({ callbackUrl: "/" })}
            className="mt-3 text-[12px] font-semibold text-slate-500 hover:text-white transition-colors"
          >
            Sign out instead
          </button>
        </div>
      </div>
    );
  }

  const topLabel = currentGuildId ? (guild?.name || "SERVER SETTINGS").toUpperCase() : "DASHBOARD";

  /* ---------------- No guild selected: slim landing shell ---------------- */
  if (!currentGuildId) {
    const landingItems = [
      { name: "Dashboard", href: "/dashboard", icon: LayoutDashboard, accent: "blue" as Accent },
      { name: "Servers", href: "/dashboard/guilds", icon: Server, accent: "green" as Accent },
      { name: "Command Explorer", href: "/commands", icon: Terminal, accent: "indigo" as Accent },
      ...(isAdmin(session?.user?.id) || showAdminPanel ? [{ name: "Owner Control Center", href: "/dashboard/admin", icon: Shield, accent: "red" as Accent }] : []),
    ];
    return (
      <div className="min-h-screen bg-ink-950 text-slate-300">
        {isSidebarOpen && (
          <div className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm lg:hidden" onClick={() => setIsSidebarOpen(false)} />
        )}
        <aside className={cn(
          "fixed left-0 top-0 bottom-0 z-50 w-[248px] border-r border-white/[0.05] bg-ink-850 flex flex-col transition-transform duration-300",
          isSidebarOpen ? "translate-x-0" : "-translate-x-[110%] lg:translate-x-0"
        )}>
          <div className="px-5 pt-6 pb-4">
            <div className="flex items-center gap-3">
              <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-iris-500 to-iris-700 flex items-center justify-center border border-white/10">
                <Bot className="h-5 w-5 text-white" />
              </div>
              <div className="min-w-0">
                <h1 className="text-sm font-black text-white font-outfit truncate">{(process.env.NEXT_PUBLIC_BRAND_NAME || "Nylia").toUpperCase()}</h1>
                <span className="text-[9px] font-black uppercase tracking-[0.25em] text-iris-300">Dashboard</span>
              </div>
            </div>
          </div>
          <nav className="px-3 space-y-1 flex-1 overflow-y-auto no-scrollbar">
            {landingItems.map((item) => {
              const isActive = pathname === item.href;
              return (
                <Link key={item.name} href={item.href}
                  className={cn(
                    "flex items-center gap-3 px-4 py-3 rounded-xl text-[13px] font-bold transition-all",
                    isActive ? "bg-white/[0.05] text-white border border-white/[0.06]" : "text-slate-500 hover:text-slate-200 hover:bg-white/[0.02]"
                  )}>
                  <span className={cn("h-7 w-7 rounded-lg flex items-center justify-center border", ACC[item.accent])}>
                    <item.icon className="h-3.5 w-3.5" />
                  </span>
                  {item.name}
                </Link>
              );
            })}
          </nav>
          <div className="p-3 border-t border-white/[0.05]">
            <SignedInBlock session={session} signOut={signOut} />
          </div>
        </aside>
        <div className="lg:pl-[248px] flex flex-col min-h-screen">
          <TopBar label={topLabel} onMenu={() => setIsSidebarOpen(true)}
            bell={{ ref: bellRef, open: isNotificationsOpen, setOpen: setIsNotificationsOpen, notification: globalNotification,
                    clear: () => setGlobalNotification(null) }} />
          <main className="flex-1 p-6 lg:p-10 animate-in fade-in duration-700 relative z-10">
            <div className="max-w-[1600px] mx-auto">{children}</div>
          </main>
        </div>
      </div>
    );
  }

  const navGroups = moduleGroups(currentGuildId);

  return (
    <div className="min-h-screen bg-ink-950 text-slate-300">
      {isSidebarOpen && (
        <div className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm lg:hidden" onClick={() => setIsSidebarOpen(false)} />
      )}

      <aside className={cn(
        "fixed left-0 top-0 bottom-0 z-50 w-[248px] border-r border-white/[0.04] bg-ink-850 flex flex-col transition-transform duration-300",
        isSidebarOpen ? "translate-x-0" : "-translate-x-[110%] lg:translate-x-0"
      )}>
        <div className="px-4 pt-5 pb-4 space-y-3 flex-shrink-0">
          <div className="flex items-center gap-3">
            {guild?.icon ? (
              <img src={guild.icon} alt="" className="h-10 w-10 rounded-xl object-cover border border-white/10" />
            ) : (
              <div className="h-10 w-10 rounded-xl bg-red-500/20 border border-red-500/20 flex items-center justify-center shrink-0">
                <Bot className="h-5 w-5 text-red-400" />
              </div>
            )}
            <div className="min-w-0 flex-1">
              <p className="text-sm font-black text-white truncate font-outfit">{guild?.name || "..."}</p>
              <p className="text-[9px] font-black uppercase tracking-[0.25em] text-iris-300">Server Settings</p>
            </div>
            <Link href="/dashboard/guilds" title="Switch server" className="h-8 w-8 rounded-lg bg-white/[0.04] border border-white/[0.06] flex items-center justify-center text-slate-400 hover:text-white transition-colors shrink-0">
              <ArrowLeft className="h-4 w-4" />
            </Link>
          </div>

          <button
            onClick={() => router.refresh()}
            className="w-full flex items-center justify-center gap-2 h-10 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-black text-xs font-black uppercase tracking-widest transition-colors"
          >
            <RefreshCcw className="h-3.5 w-3.5" /> Refresh Server
          </button>

          <Link href={`/dashboard/guild/${currentGuildId}/audit`}
            className={cn(
              "w-full flex items-center justify-center gap-2 h-10 rounded-xl border text-xs font-bold tracking-wide transition-colors",
              pathname.endsWith("/audit")
                ? "bg-white/[0.07] text-white border-white/10"
                : "bg-ink-800 border-white/[0.05] text-slate-300 hover:bg-white/[0.05]"
            )}>
            <Eye className="h-3.5 w-3.5" /> Audit Logs
          </Link>
        </div>

        <div className="px-5 pt-2 pb-1 flex-shrink-0">
          <p className="text-[10px] font-black uppercase tracking-[0.3em] text-slate-600 flex items-center gap-2">
            <LayoutGrid className="h-3 w-3" /> Modules
          </p>
        </div>

        <nav className="px-3 flex-1 overflow-y-auto no-scrollbar pb-4" aria-label="Guild management">
          {navGroups.map((group) => (
            <div key={group.title} className="mb-4">
              <p className="px-3 pt-3 pb-1.5 text-[10px] font-black uppercase tracking-[0.28em] text-slate-600">{group.title}</p>
              <div className="space-y-0.5">
                {group.items.map((item) => {
                  const isActive = pathname === item.href;
                  return (
                    <Link key={item.name} href={item.href}
                      aria-current={isActive ? "page" : undefined}
                      className={cn(
                        "flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-[13px] font-bold transition-all group",
                        isActive
                          ? "bg-white/[0.05] text-white border border-white/[0.07]"
                          : "text-slate-500 hover:text-slate-200 hover:bg-white/[0.02] border border-transparent"
                      )}>
                      <span
                        className={cn(
                          "h-7 w-7 rounded-lg flex items-center justify-center border shrink-0 transition-colors",
                          isActive ? ACC[item.accent] : "bg-ink-800 border-white/[0.05] text-slate-500 group-hover:text-slate-300"
                        )}
                      >
                        <item.icon className="h-3.5 w-3.5" />
                      </span>
                      <span className="truncate">{item.name}</span>
                      {isActive && <ChevronRight className="h-3.5 w-3.5 ml-auto text-slate-500 shrink-0" />}
                    </Link>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className="p-3 border-t border-white/[0.05] flex-shrink-0">
          <SignedInBlock session={session} signOut={signOut} />
        </div>
      </aside>

      <div className="lg:pl-[248px] flex flex-col min-h-screen">
        <TopBar label={topLabel} onMenu={() => setIsSidebarOpen(true)}
          bell={{ ref: bellRef, open: isNotificationsOpen, setOpen: setIsNotificationsOpen, notification: globalNotification,
                  clear: () => setGlobalNotification(null) }} />
        <main className="flex-1 p-5 lg:p-8 animate-in fade-in duration-700 relative z-10">
          <div className="max-w-[1450px] mx-auto">{children}</div>
        </main>
      </div>
    </div>
  );
}

interface BellState {
  ref: React.RefObject<HTMLDivElement | null>;
  open: boolean;
  setOpen: (v: boolean) => void;
  notification: string | null;
  clear: () => void;
}

function TopBar({
  label,
  onMenu,
  bell,
}: {
  label: string;
  onMenu: () => void;
  bell: BellState;
}) {
  return (
    <header className="h-16 sticky top-0 z-30 border-b border-white/[0.04] bg-ink-950/90 backdrop-blur-xl px-5 lg:px-8 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <button className="p-2 lg:hidden text-slate-400 hover:text-white" onClick={onMenu}>
          <Menu className="h-5 w-5" />
        </button>
        <p className="text-[11px] font-black uppercase tracking-[0.35em] text-slate-500 max-w-[60vw] truncate">{label}</p>
      </div>
      <div className="relative" ref={bell.ref as React.RefObject<HTMLDivElement>} >
        <button
          onClick={() => bell.setOpen(!bell.open)}
          className="relative h-9 w-9 rounded-xl bg-ink-800 border border-white/[0.06] flex items-center justify-center text-slate-400 hover:text-white transition-colors"
        >
          <Bell className="h-4 w-4" />
          {bell.notification && <span className="absolute top-2 right-2 h-2 w-2 rounded-full bg-red-500" />}
        </button>
        {bell.open && (
          <div className="absolute right-0 mt-3 w-80 bg-ink-850 border border-white/[0.06] rounded-2xl shadow-2xl p-4 z-20 animate-in fade-in zoom-in-95 duration-300 origin-top-right">
            <div className="flex items-center justify-between mb-3 border-b border-white/[0.05] pb-2">
              <p className="text-[10px] font-black text-slate-500 uppercase tracking-[0.2em]">Announcement</p>
              <button onClick={bell.clear} className="text-[10px] font-bold text-red-500/60 hover:text-red-500 uppercase">Clear</button>
            </div>
            {bell.notification ? (
              <div className="bg-red-500/5 border border-red-500/10 rounded-xl p-4">
                <div className="flex items-center gap-2 mb-2">
                  <Sparkles className="h-3 w-3 text-red-500" />
                  <span className="text-[10px] font-black uppercase text-red-500 tracking-widest">System Broadcast</span>
                </div>
                <p className="text-xs text-slate-300 leading-relaxed">{bell.notification}</p>
              </div>
            ) : (
              <div className="py-6 flex flex-col items-center text-center">
                <div className="h-10 w-10 rounded-full bg-ink-800 flex items-center justify-center mb-3">
                  <Bell className="h-5 w-5 text-slate-600" />
                </div>
                <p className="text-xs font-bold text-slate-500">No active broadcasts</p>
              </div>
            )}
          </div>
        )}
      </div>
    </header>
  );
}

function ProfileMenu({ session, signOut }: { session: any; signOut: (o?: any) => void }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const onClick = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);
  return (
    <div className="relative" ref={ref}>
      <button onClick={() => setOpen(!open)} className="h-9 w-9 rounded-xl overflow-hidden border border-white/10 bg-white/[0.04] hover:border-white/20 transition-colors">
        {session?.user?.image ? (
          <img src={session.user.image} alt="" className="h-full w-full object-cover" />
        ) : (
          <User className="h-4 w-4 m-auto text-slate-400" />
        )}
      </button>
      {open && (
        <div className="absolute right-0 mt-3 w-56 bg-ink-850 border border-white/[0.06] rounded-2xl shadow-2xl p-2 z-20 animate-in fade-in zoom-in-95 duration-300 origin-top-right">
          <div className="px-4 py-3 border-b border-white/[0.05] mb-2">
            <p className="text-[9px] font-black text-slate-500 uppercase tracking-[0.2em] mb-1">Signed in as</p>
            <p className="text-sm font-bold text-white truncate">{session?.user?.name || "Administrator"}</p>
          </div>
          <button
            onClick={() => signOut({ callbackUrl: "/" })}
            className="w-full flex items-center gap-3 px-4 py-3 rounded-xl text-xs font-black uppercase tracking-widest text-iris-300 hover:bg-red-500/10 hover:text-red-500 transition-all"
          >
            <LogOut className="h-4 w-4" /> Logout
          </button>
        </div>
      )}
    </div>
  );
}

function SignedInBlock({ session, signOut }: { session: any; signOut: (o?: any) => void }) {
  return (
    <div className="flex items-center gap-3 p-2 rounded-xl bg-white/[0.02] border border-white/[0.04]">
      <div className="h-9 w-9 rounded-full overflow-hidden bg-ink-800 border border-white/10 shrink-0">
        {session?.user?.image ? (
          <img src={session.user.image} alt="" className="h-full w-full object-cover" />
        ) : (
          <User className="h-4 w-4 m-auto text-slate-500" />
        )}
      </div>
      <div className="min-w-0 flex-1">
        <p className="text-xs font-bold text-white truncate">{session?.user?.name || "Administrator"}</p>
        <p className="text-[9px] font-black uppercase text-red-500/60 tracking-widest">Signed in</p>
      </div>
      <button onClick={() => signOut({ callbackUrl: "/" })} title="Logout" className="h-8 w-8 rounded-lg bg-ink-800 border border-white/[0.05] flex items-center justify-center text-slate-500 hover:text-red-400 transition-colors shrink-0">
        <LogOut className="h-3.5 w-3.5" />
      </button>
    </div>
  );
}
