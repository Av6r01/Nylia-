import { NextRequest, NextResponse } from "next/server";
import { createHmac, timingSafeEqual } from "crypto";

/**
 * Cloudflare Turnstile — mandatory server-side verification for the
 * dashboard access gate.
 *
 * Env (server-only): TURNSTILE_SECRET_KEY, TURNSTILE_ENABLED ("true"),
 * TURNSTILE_ALLOWED_HOSTNAMES (comma list, default nylia-eta.vercel.app),
 * TURNSTILE_ACTION (optional expected action).
 * Public env: NEXT_PUBLIC_TURNSTILE_SITE_KEY (site key only).
 *
 * On success we issue a signed, expiring HttpOnly cookie. Turnstile
 * tokens themselves are single-use (5 min) and are never stored or reused
 * as session credentials — the cookie is an HMAC of the expiry using
 * NEXTAUTH_SECRET, bound to nothing client-forgeable.
 */

const COOKIE_NAME = "nylia_cf_verified";
const MAX_AGE_SECONDS = 60 * 60; // 1 hour per browser session window

function enabled() {
  return process.env.TURNSTILE_ENABLED === "true" && Boolean(process.env.TURNSTILE_SECRET_KEY) && Boolean(process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY);
}

function signingKey() {
  return process.env.NEXTAUTH_SECRET || "";
}

function sign(payload: string) {
  return createHmac("sha256", signingKey()).update(payload).digest("hex");
}

function makeCookieValue(): string {
  const exp = Math.floor(Date.now() / 1000) + MAX_AGE_SECONDS;
  const payload = String(exp);
  return `${payload}.${sign(payload)}`;
}

function verifyCookieValue(value: string | undefined): boolean {
  if (!value || !signingKey()) return false;
  const parts = value.split(".");
  if (parts.length !== 2) return false;
  const [expStr, sig] = parts;
  const exp = Number(expStr);
  if (!Number.isFinite(exp) || exp < Math.floor(Date.now() / 1000)) return false;
  const expected = sign(expStr);
  try {
    return timingSafeEqual(Buffer.from(sig), Buffer.from(expected));
  } catch {
    return false;
  }
}

export async function GET(request: NextRequest) {
  const isEnabled = enabled();
  // Disabled feature must never lock users out.
  if (!isEnabled) return NextResponse.json({ enabled: false, verified: true });
  const cookie = request.cookies.get(COOKIE_NAME)?.value;
  return NextResponse.json({ enabled: true, verified: verifyCookieValue(cookie) });
}

export async function POST(request: NextRequest) {
  if (!enabled()) {
    return NextResponse.json({ enabled: false, verified: true });
  }
  let token: string | undefined;
  try {
    const body = await request.json();
    token = typeof body?.token === "string" ? body.token : undefined;
  } catch {
    token = undefined;
  }
  if (!token) {
    return NextResponse.json({ success: false, error: "Missing verification token." }, { status: 400 });
  }

  const secret = process.env.TURNSTILE_SECRET_KEY || "";
  const forwarded = request.headers.get("x-forwarded-for") || "";
  const remoteip = forwarded.split(",")[0]?.trim() || undefined;

  let result: any = null;
  try {
    const resp = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({
        secret,
        response: token,
        ...(remoteip ? { remoteip } : {}),
      }),
      cache: "no-store",
    });
    result = await resp.json().catch(() => null);
  } catch {
    result = null;
  }

  if (!result || result.success !== true) {
    // Fail securely: no cookie, no access. Surface Cloudflare error codes
    // (never the secret) so misconfiguration is diagnosable from the UI.
    const codes = Array.isArray(result?.["error-codes"]) ? result["error-codes"].join(",") : "unavailable";
    return NextResponse.json(
      { success: false, error: `Verification failed (${codes}). Please retry — tokens expire after five minutes and are single-use.` },
      { status: 403 },
    );
  }

  const allowedHosts = (process.env.TURNSTILE_ALLOWED_HOSTNAMES || "nylia-eta.vercel.app")
    .split(",").map((h) => h.trim()).filter(Boolean);
  if (result.hostname && allowedHosts.length > 0 && !allowedHosts.includes(result.hostname)) {
    return NextResponse.json({ success: false, error: "Verification hostname mismatch." }, { status: 403 });
  }
  const expectedAction = process.env.TURNSTILE_ACTION || "";
  if (expectedAction && result.action && result.action !== expectedAction) {
    return NextResponse.json({ success: false, error: "Verification action mismatch." }, { status: 403 });
  }
  if (!signingKey()) {
    return NextResponse.json({ success: false, error: "Server verification state is not configured." }, { status: 503 });
  }

  const res = NextResponse.json({ success: true, enabled: true, verified: true });
  res.cookies.set(COOKIE_NAME, makeCookieValue(), {
    httpOnly: true,
    secure: true,
    sameSite: "lax",
    path: "/",
    maxAge: MAX_AGE_SECONDS,
  });
  return res;
}

