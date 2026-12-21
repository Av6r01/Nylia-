/**
 * ╔══════════════════════════════════════════════════════════════════╗
 * ║   Nylia Dashboard — Overview page client widgets                 ║
 * ║           © 2026 Nylia Devs — All Rights Reserved                ║
 * ╚══════════════════════════════════════════════════════════════════╝
 */

"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { Copy, Check, RefreshCcw } from "lucide-react";
import { cn } from "@/lib/utils";

export function CopyField({
  label,
  value,
  className,
}: {
  label: string;
  value: string;
  className?: string;
}) {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // Clipboard API can be blocked (insecure context); fall back silently.
    }
  };

  return (
    <div className={cn(
      "flex items-center justify-between gap-3 px-4 py-3 rounded-xl border border-white/[0.05] bg-[#0d0d12]",
      className
    )}>
      <div className="min-w-0">
        <p className="text-[9px] font-black uppercase tracking-[0.25em] text-slate-600 mb-0.5">{label}</p>
        <p className="text-sm font-bold text-white truncate">{value}</p>
      </div>
      <button
        onClick={copy}
        title="Copy"
        className="h-8 w-8 rounded-lg bg-white/[0.04] border border-white/[0.06] flex items-center justify-center text-slate-500 hover:text-white shrink-0 transition-colors"
      >
        {copied ? <Check className="h-3.5 w-3.5 text-emerald-500" /> : <Copy className="h-3.5 w-3.5" />}
      </button>
    </div>
  );
}

export function SyncButton({ className }: { className?: string }) {
  const router = useRouter();
  const [spinning, setSpinning] = React.useState(false);
  return (
    <button
      onClick={() => {
        setSpinning(true);
        router.refresh();
        setTimeout(() => setSpinning(false), 800);
      }}
      className={cn(
        "inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-white/[0.08] bg-white/[0.03] text-slate-400 text-[11px] font-bold uppercase tracking-widest hover:bg-white/[0.07] hover:text-white transition-all",
        className
      )}
    >
      <RefreshCcw className={cn("h-3.5 w-3.5", spinning && "animate-spin")} />
      Sync
    </button>
  );
}

export function ProtectionRing({ score }: { score: number }) {
  const clamped = Math.max(0, Math.min(100, Math.round(score)));
  const circumference = 2 * Math.PI * 54;
  const dash = (clamped / 100) * circumference;
  const color = clamped < 40 ? "#ef4444" : clamped < 71 ? "#f59e0b" : clamped < 91 ? "#10b981" : "#14b8a6";

  return (
    <div className="relative h-40 w-40 mx-auto motion-safe:animate-in zoom-in duration-700">
      <svg viewBox="0 0 128 128" className="h-40 w-40 -rotate-90">
        <circle cx="64" cy="64" r="54" fill="none" stroke="rgba(255,255,255,0.05)" strokeWidth="10" />
        <circle
          cx="64" cy="64" r="54" fill="none"
          stroke={color}
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={`${dash} ${circumference}`}
          style={{ transition: "stroke-dasharray 900ms cubic-bezier(0.22,1,0.36,1)" }}
        />
      </svg>
      <div className="absolute inset-0 flex items-center justify-center gap-1">
        <span className="text-4xl font-black text-white font-outfit">{clamped}</span>
        <span className="text-lg font-black text-slate-500">%</span>
      </div>
    </div>
  );
}
