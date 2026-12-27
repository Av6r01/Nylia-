"use client";

import React from "react";
import Link from "next/link";
import { ShieldCheck } from "lucide-react";
import { PublicShell } from "@/components/public-shell";

const SUPPORT_URL = process.env.NEXT_PUBLIC_SUPPORT_SERVER || "https://discord.gg/TWtY6JDnVr";

const SECTIONS: Array<[string, string[]]> = [
  [
    "1. Who we are",
    [
      "This Privacy Policy describes how the Nylia Discord bot and dashboard (the \"Service\") process personal data. The responsible party is the Nylia project maintainer; no separate legal entity or contact email is claimed on this page. Questions: use the official support server linked below.",
    ],
  ],
  [
    "2. Discord OAuth and account data",
    [
      "When you sign in, Discord's OAuth2 flow shares your Discord user ID, username, avatar and the list of servers you belong to (scopes: identify, guilds), as shown on Discord's consent screen. We do not receive your Discord password.",
      "Your OAuth access token is used server-side to verify your identity and guild permissions on API requests. It is held in the NextAuth session cookie for this website and is not stored in our bot databases.",
    ],
  ],
  [
    "3. Guild configuration and bot data",
    [
      "To operate features, the bot stores per-guild configuration in SQLite databases on the bot host: command prefix, automod rules, anti-nuke trust lists, ticket settings and records (including transcripts of tickets created through the bot), leveling/XP records, welcome/verification/logging settings, reaction-role mappings, moderation state such as warnings, and per-guild command restrictions.",
      "This data is scoped by Discord guild ID and is only used to provide the features for that guild.",
    ],
  ],
  [
    "4. Audit and technical logs",
    [
      "Dashboard configuration changes are recorded in an append-only audit log (actor Discord ID, guild ID, module, action, target, timestamp, result). A separate, strictly guild-scoped view is shown inside each guild's panel; only authorized bot owners can see the global view.",
      "The API also keeps short-lived technical request logs (timestamp, path, status, duration, client IP) for security and debugging.",
      "We do not log message contents for analytics. Message content is processed transiently by the bot to execute commands and moderation features you configure.",
    ],
  ],
  [
    "5. Cookies and security verification",
    [
      "This website uses essential cookies for the NextAuth session. If Cloudflare Turnstile is enabled for the dashboard gate, a short-lived HttpOnly verification cookie is set after successful server-side verification; Turnstile tokens themselves are single-use and expire within minutes (see section 7).",
      "We do not run advertising trackers.",
    ],
  ],
  [
    "6. External service providers",
    [
      "Discord (OAuth, bot gateway and APIs), Vercel (website hosting and session handling), Altare (bot and API hosting, including the nylia-api.go.altare.global hostname), and Cloudflare (edge network and, where enabled, Turnstile verification) process data on our behalf solely to operate the Service, each under their own privacy policies.",
    ],
  ],
  [
    "7. Cloudflare Turnstile",
    [
      "Where enabled, the dashboard access gate loads Cloudflare Turnstile in your browser. The resulting token is verified server-side against Cloudflare's Siteverify endpoint before dashboard access is granted. Cloudflare receives your IP address and browser signals as part of that check. Tokens are never reused as session credentials.",
    ],
  ],
  [
    "8. Retention",
    [
      "Guild configuration and feature data are kept while the bot remains in the guild and are deleted when you remove the bot or request deletion (see section 9), apart from backups taken for recovery which age out with the hosting rotation.",
      "Audit log entries are retained to preserve the accountability record of privileged actions. Technical request logs are short-lived operational data.",
    ],
  ],
  [
    "9. Your choices and deletion requests",
    [
      "You can stop all processing for a guild at any time by removing the bot from that guild. To request deletion of stored data (guild configuration, ticket/moderation records, audit entries that reference you), contact us via the official support server with your guild ID and user ID; we will delete or anonymize the data subject to legal retention duties.",
      "You can also review and revoke the app's access to your Discord account at any time in Discord's Authorized Apps settings.",
    ],
  ],
  [
    "10. Security",
    [
      "Access is protected by Discord OAuth, server-side guild-permission checks on every API request, an explicit bot-owner allowlist for global views, rate limiting, and secrets kept only in server-side environment variables. No system is perfectly secure; report suspected issues via the support server.",
    ],
  ],
  [
    "11. Children",
    [
      "The Service is intended for Discord users who meet Discord's minimum age requirements. We do not knowingly store data relating to children who do not meet those requirements.",
    ],
  ],
  [
    "12. Changes to this policy",
    [
      "We may update this policy as the Service evolves. Material changes will be announced in the support server and reflected by the date below.",
    ],
  ],
];

export default function PrivacyPage() {
  return (
    <PublicShell active="/privacy">
      <main className="px-5 sm:px-8 py-16 sm:py-20">
        <div className="max-w-4xl mx-auto">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full border border-iris-500/25 bg-iris-500/[0.08] text-iris-200 text-[10px] font-bold uppercase tracking-[0.2em] mb-7">
            <ShieldCheck className="h-3.5 w-3.5" /> Legal
          </div>
          <h1 className="font-display text-4xl sm:text-5xl font-bold tracking-tight text-white">Privacy Policy</h1>
          <p className="mt-3 text-sm text-slate-500">Last updated: 27 December 2026</p>
          <div className="mt-10 space-y-8">
            {SECTIONS.map(([title, paragraphs]) => (
              <section key={title}>
                <h2 className="font-display text-xl font-bold text-white">{title}</h2>
                {paragraphs.map((p) => (
                  <p key={p.slice(0, 40)} className="mt-3 text-[15px] leading-relaxed text-slate-400">{p}</p>
                ))}
              </section>
            ))}
          </div>
          <p className="mt-12 text-sm text-slate-500">
            See also our <Link href="/terms" className="text-iris-300 underline underline-offset-4 hover:text-iris-200">Terms of Service</Link> or join the{" "}
            <a href={SUPPORT_URL} target="_blank" rel="noopener noreferrer" className="text-iris-300 underline underline-offset-4 hover:text-iris-200">official support server</a>.
          </p>
        </div>
      </main>
    </PublicShell>
  );
}
