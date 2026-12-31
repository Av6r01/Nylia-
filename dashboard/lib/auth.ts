/**
 * ╔══════════════════════════════════════════════════════════════════╗
 * ║                                                                  ║
 * ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
 * ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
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

import DiscordProvider from "next-auth/providers/discord";
import { AuthOptions } from "next-auth";

export const authOptions: AuthOptions = {
  providers: [
    DiscordProvider({
      clientId: process.env.DISCORD_CLIENT_ID || "",
      clientSecret: process.env.DISCORD_CLIENT_SECRET || "",
      // The manual issuer must declare its identity: Discord now appends
      // `iss=https://discord.com` to the OAuth callback, and openid-client
      // validates that parameter against `issuer.issuer`.
      issuer: "https://discord.com",
      // offline_access yields a refresh token: without it, Discord access
      // tokens expire after ~7 days while the NextAuth session lives on,
      // and every guild page then fails Discord verification permanently.
      authorization: { params: { scope: "identify guilds offline_access" } },
    }),
  ],
  callbacks: {
    async jwt({ token, account }) {
      if (account) {
        token.accessToken = account.access_token;
        // @ts-ignore - custom fields are read back in session/layout code
        token.refreshToken = account.refresh_token;
        // @ts-ignore
        token.accessTokenExpires = account.expires_at ? account.expires_at * 1000 : 0;
        // @ts-ignore
        token.error = undefined;
        return token;
      }
      // @ts-ignore
      const expires = Number(token.accessTokenExpires || 0);
      // @ts-ignore
      if (expires && Date.now() < expires - 60_000) return token;
      // @ts-ignore
      const refreshToken = token.refreshToken as string | undefined;
      if (!refreshToken) return token; // legacy login without offline_access
      try {
        const res = await fetch("https://discord.com/api/oauth2/token", {
          method: "POST",
          headers: { "Content-Type": "application/x-www-form-urlencoded" },
          body: new URLSearchParams({
            client_id: process.env.DISCORD_CLIENT_ID || "",
            client_secret: process.env.DISCORD_CLIENT_SECRET || "",
            grant_type: "refresh_token",
            refresh_token: refreshToken,
          }),
        });
        if (!res.ok) throw new Error(`Discord refresh failed: ${res.status}`);
        const data = await res.json();
        token.accessToken = data.access_token;
        // @ts-ignore
        token.accessTokenExpires = Date.now() + Number(data.expires_in || 0) * 1000;
        if (data.refresh_token) {
          // @ts-ignore
          token.refreshToken = data.refresh_token;
        }
        // @ts-ignore
        token.error = undefined;
      } catch (err) {
        console.error("Discord token refresh failed:", err);
        // @ts-ignore
        token.error = "RefreshAccessTokenError";
        token.accessToken = undefined;
      }
      return token;
    },
    async session({ session, token }) {
      if (session.user) {
        // @ts-ignore
        session.user.id = token.sub;
        // @ts-ignore
        session.accessToken = token.error ? undefined : token.accessToken;
        // @ts-ignore
        session.error = token.error;
      }
      return session;
    },
  },
  pages: {
    signIn: "/",
  },
};
