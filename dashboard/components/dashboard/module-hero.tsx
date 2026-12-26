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

"use client";

import React from "react";
import Link from "next/link";
import { cn } from "@/lib/utils";
import type { Accent } from "@/app/dashboard/layout";

const accentHex: Record<string, string> = {
  red: "#ef4444",
  green: "#10b981",
  blue: "#0ea5e9",
  purple: "#a855f7",
  amber: "#f59e0b",
  pink: "#ec4899",
  teal: "#14b8a6",
  indigo: "#6366f1",
  slate: "#a1a1aa",
};

const accentBorder: Record<string, string> = {
  red: "border-red-500/20",
  green: "border-emerald-500/20",
  blue: "border-sky-500/20",
  purple: "border-purple-500/20",
  amber: "border-amber-500/20",
  pink: "border-pink-500/20",
  teal: "border-teal-500/20",
  indigo: "border-indigo-500/20",
  slate: "border-slate-500/20",
};

export function ModuleHero({
  accent,
  tag,
  title,
  tagline,
  children,
}: {
  accent: Accent;
  tag: string;
  title: string;
  tagline: string;
  children?: React.ReactNode;
}) {
  const accentText: Record<string, string> = {
    red: "text-red-400",
    green: "text-emerald-400",
    blue: "text-sky-400",
    purple: "text-purple-400",
    amber: "text-amber-400",
    pink: "text-pink-400",
    teal: "text-teal-400",
    indigo: "text-indigo-400",
    slate: "text-slate-300",
  };
  const accentBg: Record<string, string> = {
    red: "from-red-600/[0.16] via-transparent to-transparent",
    green: "from-emerald-600/[0.16] via-transparent to-transparent",
    blue: "from-sky-500/[0.14] via-transparent to-transparent",
    purple: "from-purple-600/[0.16] via-transparent to-transparent",
    amber: "from-amber-500/[0.12] via-transparent to-transparent",
    pink: "from-pink-600/[0.16] via-transparent to-transparent",
    teal: "from-teal-500/[0.12] via-transparent to-transparent",
    indigo: "from-indigo-600/[0.16] via-transparent to-transparent",
    slate: "from-slate-500/[0.12] via-transparent to-transparent",
  };

  return (
    <div
      className={cn(
        "relative overflow-hidden rounded-[32px] border bg-[#101018] backdrop-blur-sm",
        accentBorder[accent]
      )}
    >
      <div className={cn("absolute inset-0 bg-gradient-to-br opacity-80", accentBg[accent])} />
      <div
        className="absolute -right-8 -top-8 h-40 w-40 rounded-full blur-3xl opacity-30"
        style={{ background: accentHex[accent] }}
      />
      <div className="relative p-8 md:p-10 flex flex-col md:flex-row md:items-center justify-between gap-8">
        <div className="max-w-2xl">
          <span className={cn("inline-flex items-center gap-2 px-3 py-1 rounded-full border bg-white/[0.03] text-[9px] font-black uppercase tracking-[0.3em]", accentBorder[accent], accentText[accent])}>
            <span
              className="h-1.5 w-1.5 rounded-full"
              style={{ background: accent === "red" ? "#ef4444" : accent === "green" ? "#10b981" : accent === "blue" ? "#0ea5e9" : accent === "purple" ? "#a855f7" : accent === "amber" ? "#f59e0b" : accent === "pink" ? "#ec4899" : accent === "teal" ? "#14b8a6" : accent === "indigo" ? "#6366f1" : "#a1a1aa" }}
            />
            {tag}
          </span>
          <h2 className="text-3xl md:text-4xl font-black text-white font-outfit tracking-tight mt-4 mb-3">{title}</h2>
          <p className="text-sm text-slate-400 leading-relaxed font-medium">{tagline}</p>
        </div>
        <div className="shrink-0 relative z-10">{children}</div>
      </div>
    </div>
  );
}

export function ModuleCard({
  accent,
  icon: Icon,
  title,
  desc,
  status,
  actionLabel,
  actionHref,
}: {
  accent: Accent;
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  desc: string;
  status?: boolean;
  actionLabel: string;
  actionHref: string;
}) {
  const accentText: Record<string, string> = {
    red: "text-red-400",
    green: "text-emerald-400",
    blue: "text-sky-400",
    purple: "text-purple-400",
    amber: "text-amber-400",
    pink: "text-pink-400",
    teal: "text-teal-400",
    indigo: "text-indigo-400",
    slate: "text-slate-300",
  };
  const accentDot: Record<string, string> = {
    red: "#ef4444",
    green: "#10b981",
    blue: "#0ea5e9",
    purple: "#a855f7",
    amber: "#f59e0b",
    pink: "#ec4899",
    teal: "#14b8a6",
    indigo: "#6366f1",
    slate: "#a1a1aa",
  };
  const accentBtn: Record<string, string> = {
    red: "from-red-600 to-red-900",
    green: "from-emerald-600 to-emerald-900",
    blue: "from-sky-500 to-sky-900",
    purple: "from-purple-600 to-purple-900",
    amber: "from-amber-500 to-amber-800",
    pink: "from-pink-600 to-pink-900",
    teal: "from-teal-600 to-teal-900",
    indigo: "from-indigo-600 to-indigo-900",
    slate: "from-slate-600 to-slate-900",
  };

  return (
    <Link href={actionHref}
      className={cn(
        "group relative overflow-hidden rounded-[32px] border border-white/[0.05] bg-[#101018] p-6 transition-all duration-500 hover:-translate-y-1 hover:border-white/[0.1] hover:shadow-[0_20px_60px_rgba(0,0,0,0.5)]"
      )}>
      <div
        className="absolute -top-10 -right-10 h-36 w-36 rounded-full blur-2xl opacity-20 transition-opacity duration-500 group-hover:opacity-40"
        style={{ background: accentDot[accent] }}
      />
      <div className="flex items-start justify-between mb-6 relative z-10">
        <div className={cn("h-12 w-12 rounded-2xl flex items-center justify-center border bg-white/[0.03]", accentBorder[accent], accentText[accent])}>
          <Icon className="h-5 w-5" />
        </div>
        <div className="flex items-center gap-2">
          <span className="text-[9px] font-black uppercase tracking-[0.25em] text-slate-500">Module</span>
          <span className="text-[10px] font-black uppercase tracking-[0.15em] px-2 py-0.5 rounded-full" style={{ background: `${accentHex[accent]}22`, color: accentHex[accent], border: `1px solid ${accentHex[accent]}44` }}>
            {title.split(" ")[0]}
          </span>
        </div>
      </div>
      <h3 className="text-lg font-bold text-white font-outfit mb-2 relative z-10">{title}</h3>
      <p className="text-xs text-slate-500 leading-relaxed mb-6 min-h-[2.5rem] relative z-10">{desc}</p>
      <div className="relative z-10">
        <span className={cn(
          "inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r text-[10px] font-black uppercase tracking-[0.2em] text-white transition-transform group-hover:scale-105",
          accentBtn[accent]
        )}>
          {actionLabel}
        </span>
      </div>
    </Link>
  );
}
