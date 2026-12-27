"use client";

import React from "react";
import Link from "next/link";
import { Scale } from "lucide-react";
import { PublicShell } from "@/components/public-shell";

const SUPPORT_URL = process.env.NEXT_PUBLIC_SUPPORT_SERVER || "https://discord.gg/TWtY6JDnVr";

const SECTIONS: Array<[string, string[]]> = [
  [
    "1. Service description",
    [
      "Nylia is a Discord bot and web dashboard (the \"Service\") operated at nylia-eta.vercel.app with its backend API. The Service provides server-management features inside Discord servers where the bot is installed, including moderation, security, music, tickets, leveling and automation tooling, plus a web dashboard for configuring those features.",
      "Features may change over time. The live Command Explorer at /commands, generated from the running bot, is the authoritative description of currently available commands.",
    ],
  ],
  [
    "2. Acceptance of these terms",
    [
      "By inviting the bot to a Discord server, signing in to the dashboard, or otherwise using the Service, you agree to these Terms of Service. If you do not agree, do not use the Service.",
      "These terms are provided by the Nylia project maintainer. The official support server is the contact point for questions about these terms (see the Support page). No separate legal entity is claimed on this page.",
    ],
  ],
  [
    "3. Eligibility",
    [
      "You must be at least 13 years old (or the minimum age required by Discord in your country, if higher) and able to form a binding agreement where you live.",
      "Discord's own Terms of Service and Community Guidelines apply to your use of Discord and remain in force at all times.",
    ],
  ],
  [
    "4. Permitted use",
    [
      "Use the Service only for managing Discord servers you own or administer, and only through its intended interfaces (Discord commands, slash commands and the dashboard).",
      "Configuration changes you make apply to the guild you selected and may affect other members of that guild — ensure you have permission to make them.",
    ],
  ],
  [
    "5. Prohibited behavior",
    [
      "Do not use the Service for harassment, raids, spam, token logging, evasion of moderation, or any illegal activity.",
      "Do not attempt to bypass authentication, authorization, rate limits or audit logging; do not probe or overload the API; do not impersonate the project team.",
      "Do not share or publish bot tokens, client secrets, session cookies or other credentials.",
    ],
  ],
  [
    "6. Abuse, security and enforcement",
    [
      "We may throttle, suspend or remove the bot from servers, and restrict dashboard access, where use violates these terms, Discord's terms, or threatens the Service's security or availability.",
      "Security-relevant dashboard actions are recorded in audit logs. Automated abuse signals (rate limits, failed authorization) may result in temporary restriction.",
    ],
  ],
  [
    "7. Availability",
    [
      "The Service is provided on a best-effort basis without uptime guarantees. Hosting is provided by third parties (Altare for the bot/API, Vercel for this website, Cloudflare where applicable for edge/security features); outages of those providers can affect availability.",
      "Features may be changed, limited or discontinued with reasonable notice in the support server where practicable.",
    ],
  ],
  [
    "8. User content and configurations",
    [
      "Guild configurations, ticket settings, moderation settings and similar data you store through the Service remain yours. You are responsible for their contents and for ensuring members of your server are informed where your local rules require it.",
      "We do not claim ownership of your server content. Licence rights needed to operate the Service (for example, displaying your server's name/icon in the dashboard) are granted by you by using it.",
    ],
  ],
  [
    "9. Third-party services",
    [
      "The Service depends on Discord (OAuth and bot APIs), Vercel (website hosting), Altare (bot/API hosting) and Cloudflare (edge/security). Your use of those services is governed by their own terms.",
    ],
  ],
  [
    "10. Liability",
    [
      "To the maximum extent permitted by law, the Service is provided \"as is\" without warranties of any kind, express or implied, including fitness for a particular purpose. We are not liable for indirect, incidental or consequential damages, or for data loss resulting from third-party outages, unless caused by wilful misconduct.",
      "Nothing in these terms limits liability that cannot be limited under applicable law.",
    ],
  ],
  [
    "11. Termination",
    [
      "You may stop using the Service at any time by removing the bot from your server and signing out. Data deletion requests are described in the Privacy Policy.",
      "We may suspend or terminate access for violations of these terms after notice where practicable, or immediately in cases of abuse or security risk.",
    ],
  ],
  [
    "12. Changes to these terms",
    [
      "We may update these terms as the Service evolves. Material changes will be announced in the support server and reflected by the date below. Continued use after changes take effect constitutes acceptance.",
    ],
  ],
  [
    "13. Contact",
    [
      `Questions about these terms: join the official support server at ${SUPPORT_URL} or use the contact options on the Support page.`,
    ],
  ],
];

export default function TermsPage() {
  return (
    <PublicShell active="/terms">
      <main className="px-5 sm:px-8 py-16 sm:py-20">
        <div className="max-w-4xl mx-auto">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full border border-iris-500/25 bg-iris-500/[0.08] text-iris-200 text-[10px] font-bold uppercase tracking-[0.2em] mb-7">
            <Scale className="h-3.5 w-3.5" /> Legal
          </div>
          <h1 className="font-display text-4xl sm:text-5xl font-bold tracking-tight text-white">Terms of Service</h1>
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
            See also our <Link href="/privacy" className="text-iris-300 underline underline-offset-4 hover:text-iris-200">Privacy Policy</Link> and join the{" "}
            <a href={SUPPORT_URL} target="_blank" rel="noopener noreferrer" className="text-iris-300 underline underline-offset-4 hover:text-iris-200">official support server</a>.
          </p>
        </div>
      </main>
    </PublicShell>
  );
}
