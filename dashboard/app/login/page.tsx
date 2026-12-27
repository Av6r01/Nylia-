"use client";

import React from "react";
import { signIn } from "next-auth/react";
import { ShieldCheck, Bot } from "lucide-react";
import { PublicShell } from "@/components/public-shell";

export default function LoginPage() {
  return (
    <PublicShell active="/login">
      <main className="px-5 sm:px-8 py-20 sm:py-28">
        <div className="max-w-md mx-auto rounded-[2rem] border border-white/[0.08] bg-ink-850 shadow-lift p-8 text-center">
          <span className="mx-auto h-16 w-16 rounded-2xl bg-iris-sheen flex items-center justify-center shadow-glow animate-float">
            <Bot className="h-8 w-8 text-white" />
          </span>
          <h1 className="mt-6 font-display text-3xl font-bold text-white">Sign in to Nylia</h1>
          <p className="mt-3 text-sm leading-relaxed text-slate-400">
            Use Discord to authenticate. We request your identity and the list of servers
            you can manage — server-side checks re-verify them on every API request.
          </p>
          <button
            onClick={() => signIn("discord", { callbackUrl: "/dashboard" })}
            className="mt-7 w-full inline-flex items-center justify-center gap-2.5 h-12 rounded-xl bg-[#5865F2] hover:bg-[#4752c4] text-white text-sm font-bold uppercase tracking-wider shadow-[0_10px_40px_rgba(88,101,242,0.35)] transition-all active:scale-[0.98]"
          >
            <ShieldCheck className="h-4 w-4" />
            Continue with Discord
          </button>
          <p className="mt-5 text-[11px] leading-relaxed text-slate-600">
            After Discord sign-in, the dashboard gate may ask for a one-time Cloudflare
            Turnstile verification before granting access. Public pages never require it.
          </p>
        </div>
      </main>
    </PublicShell>
  );
}
