"use client";

import React from "react";
import Link from "next/link";
import { LifeBuoy, BookOpen, Github, LayoutDashboard, MessageSquareText, ShieldCheck } from "lucide-react";
import { PublicShell } from "@/components/public-shell";

const SUPPORT_URL = process.env.NEXT_PUBLIC_SUPPORT_SERVER || "https://discord.gg/TWtY6JDnVr";

const CHANNELS = [
  {
    icon: LifeBuoy,
    title: "Official Support Server",
    desc: "Setup help, feature requests, bug reports and announcements. This is the fastest way to reach the project team.",
    href: SUPPORT_URL,
    cta: "Join the support server",
    external: true,
  },
  {
    icon: BookOpen,
    title: "Documentation",
    desc: "Hosting, configuration and dashboard guides for operators deploying Nylia themselves.",
    href: "/docs",
    cta: "Read the docs",
    external: false,
  },
  {
    icon: Github,
    title: "GitHub Repository",
    desc: "Source code, commit history and deployment guides for the bot and this website.",
    href: "https://github.com/Av6r01/Nylia-",
    cta: "View on GitHub",
    external: true,
  },
  {
    icon: LayoutDashboard,
    title: "Dashboard",
    desc: "Already invited Nylia? Sign in with Discord to configure your servers' modules.",
    href: "/dashboard",
    cta: "Open dashboard",
    external: false,
  },
];

export default function SupportPage() {
  return (
    <PublicShell active="/support">
      <main className="px-5 sm:px-8 py-16 sm:py-20">
        <div className="max-w-5xl mx-auto">
          <p className="text-[11px] font-bold uppercase tracking-[0.3em] text-iris-300 flex items-center gap-2">
            <LifeBuoy className="h-4 w-4" /> Support
          </p>
          <h1 className="mt-3 font-display text-4xl sm:text-5xl font-bold tracking-tight text-white max-w-3xl">
            Help from the people who build Nylia.
          </h1>
          <p className="mt-4 text-slate-400 leading-relaxed max-w-2xl">
            The official support server is the primary contact channel for setup help, bug reports
            and feature requests. For self-hosters, the documentation and GitHub repository cover
            deployment in detail.
          </p>

          <div className="mt-12 grid sm:grid-cols-2 gap-4">
            {CHANNELS.map((c) => (
              <div key={c.title} className="rounded-3xl border border-white/[0.07] bg-ink-850 p-6 flex flex-col">
                <span className="h-11 w-11 rounded-2xl border border-iris-500/25 bg-iris-500/10 text-iris-300 flex items-center justify-center animate-float">
                  <c.icon className="h-5 w-5" />
                </span>
                <h2 className="mt-4 font-display text-lg font-bold text-white">{c.title}</h2>
                <p className="mt-2 text-sm leading-relaxed text-slate-400 flex-1">{c.desc}</p>
                {c.external ? (
                  <a href={c.href} target="_blank" rel="noopener noreferrer" className="mt-5 inline-flex w-fit items-center gap-2 rounded-xl bg-iris-600 hover:bg-iris-500 px-4 py-2.5 text-[11px] font-bold uppercase tracking-wider text-white shadow-glow transition-all">
                    {c.cta}
                  </a>
                ) : (
                  <Link href={c.href} className="mt-5 inline-flex w-fit items-center gap-2 rounded-xl bg-iris-600 hover:bg-iris-500 px-4 py-2.5 text-[11px] font-bold uppercase tracking-wider text-white shadow-glow transition-all">
                    {c.cta}
                  </Link>
                )}
              </div>
            ))}
          </div>

          <section className="mt-10 rounded-3xl border border-white/[0.07] bg-ink-850 p-6 sm:p-8">
            <h2 className="font-display text-xl font-bold text-white flex items-center gap-2.5">
              <ShieldCheck className="h-5 w-5 text-iris-300" /> Before you report a bug
            </h2>
            <ul className="mt-4 space-y-2.5 text-sm leading-relaxed text-slate-400 list-disc pl-5">
              <li>Note the exact command or dashboard page, and what you expected to happen.</li>
              <li>Check whether the bot is online in your server (try <code className="text-slate-200">&gt;ping</code> or <code className="text-slate-200">/ping</code>).</li>
              <li>Include your guild ID and a timestamp — never post bot tokens, client secrets or session cookies.</li>
              <li>For configuration problems, open the guild&apos;s <strong className="text-slate-200">Audit Logs</strong> page: dashboard changes are recorded there with actor and time.</li>
            </ul>
            <p className="mt-5 text-[12px] text-slate-600 flex items-center gap-2">
              <MessageSquareText className="h-4 w-4" />
              Direct contact email: <span className="text-slate-400">[Project contact email — to be confirmed by the maintainer]</span>
            </p>
          </section>
        </div>
      </main>
    </PublicShell>
  );
}
