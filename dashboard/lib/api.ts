import { getSession } from "next-auth/react";
import { createApi } from "@/lib/api-core";

let pendingAccessToken: Promise<string | null> | null = null;

// Browser-side requests use the current user's Discord OAuth access token.
export const api = createApi(() => {
  if (!pendingAccessToken) {
    pendingAccessToken = getSession()
      .then((session) => session?.accessToken || null)
      .finally(() => {
        pendingAccessToken = null;
      });
  }
  return pendingAccessToken;
});
