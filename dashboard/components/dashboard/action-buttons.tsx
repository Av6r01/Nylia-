/**
 * ╔══════════════════════════════════════════════════════════════════╗
 * ║   Nylia Dashboard — shared client action buttons                 ║
 * ║           © 2026 Nylia Devs — All Rights Reserved                ║
 * ╚══════════════════════════════════════════════════════════════════╝
 */

"use client";

import React from "react";
import { useRouter } from "next/navigation";
import { signOut } from "next-auth/react";
import { Diamond, LogOut, RefreshCcw } from "lucide-react";
import { cn } from "@/lib/utils";

export function GetPremiumButton({ className }: { className?: string }) {
  return (
    <a
      href={process.env.NEXT_PUBLIC_SUPPORT_SERVER || "https://discord.gg/TWtY6JDnVr"}
      target="_blank"
      rel="noopener noreferrer"
      className={cn(
        "inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-iris-600 to-iris-400 text-white text-xs font-black uppercase tracking-widest shadow-lg shadow-iris-500/30 hover:brightness-110 active:scale-[0.98] transition-all",
        className
      )}
    >
      <Diamond className="h-3.5 w-3.5" />
      Get Premium
    </a>
  );
}

export function LogoutButton({ className }: { className?: string }) {
  return (
    <button
      onClick={() => signOut({ callbackUrl: "/" })}
      className={cn(
        "inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl border border-white/[0.08] bg-white/[0.03] text-slate-300 text-xs font-black uppercase tracking-widest hover:bg-white/[0.07] hover:text-white active:scale-[0.98] transition-all",
        className
      )}
    >
      <LogOut className="h-3.5 w-3.5" />
      Logout
    </button>
  );
}

export function RefreshButton({ className }: { className?: string }) {
  const router = useRouter();
  return (
    <button
      onClick={() => router.refresh()}
      className={cn(
        "inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-white/[0.08] bg-white/[0.03] text-slate-400 text-[11px] font-bold uppercase tracking-widest hover:bg-white/[0.07] hover:text-white active:scale-[0.98] transition-all",
        className
      )}
    >
      <RefreshCcw className="h-3.5 w-3.5" />
      Refresh
    </button>
  );
}
