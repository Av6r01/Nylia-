"use client";

/**
 * Cloudflare Turnstile widget (client side only).
 * The token produced here is single-use: it must be verified server-side
 * via POST /api/auth/turnstile/verify (Siteverify) — never trusted on its own.
 */

import React, { useEffect, useRef } from "react";

declare global {
  interface Window {
    turnstile?: {
      render: (el: HTMLElement, opts: Record<string, unknown>) => string;
      reset: (id?: string) => void;
      remove: (id?: string) => void;
    };
    onTurnstileLoad?: () => void;
  }
}

interface Props {
  siteKey: string;
  onToken: (token: string) => void;
  onError?: (message: string) => void;
  onExpire?: () => void;
}

export function Turnstile({ siteKey, onToken, onError, onExpire }: Props) {
  const hostRef = useRef<HTMLDivElement>(null);
  const widgetRef = useRef<string | null>(null);
  const callbacksRef = useRef({ onToken, onError, onExpire });
  callbacksRef.current = { onToken, onError, onExpire };

  useEffect(() => {
    if (!siteKey) return;
    let cancelled = false;

    const render = () => {
      if (cancelled || !hostRef.current || !window.turnstile) return;
      if (widgetRef.current) return;
      try {
        widgetRef.current = window.turnstile.render(hostRef.current, {
          sitekey: siteKey,
          theme: "dark",
          callback: (token: string) => callbacksRef.current.onToken(token),
          "error-callback": () => callbacksRef.current.onError?.("Verification widget error — please retry."),
          "expired-callback": () => callbacksRef.current.onExpire?.(),
        });
      } catch {
        callbacksRef.current.onError?.("Could not load the verification widget.");
      }
    };

    if (window.turnstile) {
      render();
    } else {
      const previous = window.onTurnstileLoad;
      window.onTurnstileLoad = () => { previous?.(); render(); };
      if (!document.querySelector('script[src*="challenges.cloudflare.com/turnstile"]')) {
        const script = document.createElement("script");
        script.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
        script.async = true;
        script.defer = true;
        script.onload = render;
        script.onerror = () => callbacksRef.current.onError?.("Could not load Cloudflare verification. Check your connection and retry.");
        document.head.appendChild(script);
      }
    }

    return () => {
      cancelled = true;
      if (widgetRef.current && window.turnstile) {
        try { window.turnstile.remove(widgetRef.current); } catch { /* already gone */ }
        widgetRef.current = null;
      }
    };
  }, [siteKey]);

  return <div ref={hostRef} className="min-h-[65px]" aria-label="Cloudflare Turnstile verification" />;
}
