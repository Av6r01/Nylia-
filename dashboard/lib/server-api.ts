import { getServerSession } from "next-auth/next";
import { authOptions } from "@/lib/auth";
import { createApi } from "@/lib/api-core";

// Server Components also use the current user's OAuth token; never use a
// shared secret to fetch guild data on behalf of an unverified visitor.
export const api = createApi(async () => {
  const session = await getServerSession(authOptions);
  return session?.accessToken || null;
});
