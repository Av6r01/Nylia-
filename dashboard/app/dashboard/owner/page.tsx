import React from "react";
import { getServerSession } from "next-auth/next";
import { authOptions } from "@/lib/auth";
import { redirect } from "next/navigation";
import { isAdmin } from "@/lib/utils";
import { api } from "@/lib/server-api";
import { AdminContent } from "@/components/dashboard/admin-content";

/**
 * /dashboard/owner — canonical Owner Control Center route.
 * Same server-side gate as /dashboard/admin: env allowlist or the
 * authoritative bot-side admin probe (OWNER_IDS enforced by the API).
 */
export default async function OwnerPage() {
  const session = await getServerSession(authOptions);
  if (!session) redirect("/dashboard");

  if (!isAdmin(session.user?.id)) {
    let allowed = false;
    try {
      await api.getAdminStats();
      allowed = true;
    } catch {
      allowed = false;
    }
    if (!allowed) redirect("/dashboard");
  }

  return <AdminContent />;
}
