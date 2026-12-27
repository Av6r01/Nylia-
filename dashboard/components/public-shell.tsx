"use client";

/**
 * Shared public-site shell (nav + footer) for the multi-page public routes:
 * /about, /modules, /support, /login, /terms, /privacy.
 * Brand avatar and live status come from the public bot API — never hardcoded.
 */

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { signIn, useSession } from "next-auth/react";
import { Bot, LayoutDashboard } from "lucide-react";
import { cn } from "@/lib/utils";
import type { BotInfo } from "@/types/api";

const SUPPORT_URL =
  process.env.NEXT_PUBLIC_SUPPORT_SERVER || "https://discord.gg/TWtY6JDnVr";
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

const NAV = [
  ["About", "/about"],
  ["Modules", "/modules"],
  ["Commands", "/commands"],
  ["Docs", "/docs"],
  ["Support", "/support"],
] as const;

export function PublicShell({ children, active }: { children: React.ReactNode; active?: string }) {
  const { status } = useSession();
  const [info, setInfo] = useState<BotInfo | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetch(`${API_BASE}/bot/info`)
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (!cancelled && d) setInfo(d); })
      .catch(() => {});
    return () => { cancelled = true; };
  }, []);

  const brand = process.env.NEXT_PUBLIC_BRAND_NAME || "Nylia";

  return (
    <div className="min-h-screen bg-ink-950 text-slate-200 flex flex-col">
      <nav className="fixed top-0 inset-x-0 z-50 border-b border-white/[0.05] bg-ink-950/80 backdrop-blur-xl">
        <div className="max-w-7xl mx-auto px-5 sm:px-8 h-[72px] flex items-center justify-between gap-4">
          <Link href="/" className="flex items-center gap-3 min-w-0">
            {info?.avatar_url ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={info.avatar_url} alt="Nylia avatar" className="h-10 w-10 rounded-xl border border-white/15 object-cover" />
            ) : (
              <span className="h-10 w-10 rounded-xl bg-iris-sheen flex items-center justify-center shrink-0">
                <Bot className="h-5 w-5 text-white" />
              </span>
            )}
            <span className="leading-tight min-w-0">
              <span className="block font-display font-bold text-white tracking-tight truncate">{brand}</span>
              <span className="block text-[9px] font-bold uppercase tracking-[0.28em] text-iris-300">Bot Platform</span>
            </span>
          </Link>
          <div className="hidden lg:flex items-center gap-8 text-[13px] font-semibold text-slate-400">
            {NAV.map(([label, href]) => (
              <Link
                key={href}
                href={href}
                aria-current={active === href ? "page" : undefined}
                className={cn("hover:text-white transition-colors", active === href && "text-white")}
              >
                {label}
              </Link>
            ))}
          </div>
          <button
            onClick={() => signIn("discord", { callbackUrl: "/dashboard" })}
            className="inline-flex items-center gap-2 h-10 px-4 sm:px-5 rounded-xl bg-iris-600 hover:bg-iris-500 text-white text-[12px] font-bold uppercase tracking-wider shadow-glow transition-all active:scale-[0.98] shrink-0"
          >
            <LayoutDashboard className="h-4 w-4" />
            {status === "authenticated" ? "Open Dashboard" : "Sign in"}
          </button>
        </div>
      </nav>

      <div className="flex-1 pt-[72px]">{children}</div>

      <footer className="border-t border-white/[0.05] bg-ink-900/60">
        <div className="max-w-7xl mx-auto px-5 sm:px-8 py-12 grid gap-10 md:grid-cols-[1.4fr_1fr_1fr_1fr]">
          <div>
            <div className="flex items-center gap-3">
              {info?.avatar_url ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img src={info.avatar_url} alt="Nylia avatar" className="h-10 w-10 rounded-xl border border-white/15 object-cover" />
              ) : (
                <span className="h-10 w-10 rounded-xl bg-iris-sheen flex items-center justify-center"><Bot className="h-5 w-5 text-white" /></span>
              )}
              <span className="font-display font-bold text-white">{brand}</span>
            </div>
            <p className="mt-4 text-sm leading-relaxed text-slate-500 max-w-sm">
              The Discord management platform for security, moderation, music, tickets and automation.
            </p>
            <p className="mt-5 inline-flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.18em] text-slate-500">
              <span className={cn("h-2 w-2 rounded-full", info ? "bg-emerald-400" : "bg-slate-600")} />
              {info ? `Bot online · ${info.latency}` : "Bot status unavailable"}
            </p>
          </div>
          <nav aria-label="Product">
            <h4 className="text-[11px] font-bold uppercase tracking-[0.24em] text-slate-400">Product</h4>
            <ul className="mt-4 space-y-2.5 text-sm text-slate-500">
              <li><Link href="/commands" className="hover:text-white transition-colors">Command Explorer</Link></li>
              <li><Link href="/modules" className="hover:text-white transition-colors">Modules</Link></li>
              <li><Link href="/about" className="hover:text-white transition-colors">About Nylia</Link></li>
              <li><Link href="/dashboard" className="hover:text-white transition-colors">Dashboard</Link></li>
            </ul>
          </nav>
          <nav aria-label="Resources">
            <h4 className="text-[11px] font-bold uppercase tracking-[0.24em] text-slate-400">Resources</h4>
            <ul className="mt-4 space-y-2.5 text-sm text-slate-500">
              <li><a href="https://github.com/Av6r01/Nylia-" target="_blank" rel="noopener noreferrer" className="hover:text-white transition-colors">GitHub Repository</a></li>
              <li><Link href="/docs" className="hover:text-white transition-colors">Documentation</Link></li>
              <li><Link href="/support" className="hover:text-white transition-colors">Support</Link></li>
            </ul>
          </nav>
          <nav aria-label="Legal and community">
            <h4 className="text-[11px] font-bold uppercase tracking-[0.24em] text-slate-400">Community</h4>
            <ul className="mt-4 space-y-2.5 text-sm text-slate-500">
              <li><a href={SUPPORT_URL} target="_blank" rel="noopener noreferrer" className="hover:text-white transition-colors">Official Support Server</a></li>
              <li><Link href="/privacy" className="hover:text-white transition-colors">Privacy Policy</Link></li>
              <li><Link href="/terms" className="hover:text-white transition-colors">Terms of Service</Link></li>
            </ul>
          </nav>
        </div>
        <div className="border-t border-white/[0.04] py-5 px-5 sm:px-8">
          <p className="max-w-7xl mx-auto text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-600">
            © 2026 {brand} Development
          </p>
        </div>
      </footer>
    </div>
  );
}
