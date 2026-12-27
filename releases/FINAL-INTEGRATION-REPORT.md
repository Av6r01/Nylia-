# Nylia — Final Integration Report (2026-12-27)

## Implemented and tested
- **Module Setup Center** (`/dashboard/guild/{id}/setup`): live status for 19 real modules
  (Active / Incomplete / Not configured / Disabled) derived from each module's stored
  configuration via existing guild APIs, with explicit missing-requirement lists
  (e.g. Tickets: panel channel, categories, support roles) and deep links into each
  module's existing management page (the actual forms that persist into the bot).
  Verified live on ZEINX !! DEV: 4 active, 4 incomplete, 9 not configured, 2 disabled.
- **Per-guild command controls** (previous round, re-verified): enable/disable,
  allowed roles/channels, cooldowns — enforced by the bot (`cog_check`), persisted
  in `command_controls.db`, dashboard save→audit→reset cycle tested live.
- **Role Management Center** (`/dashboard/guild/{id}/roles`): create/edit/delete roles
  through new bot-API endpoints with Manage-Roles + hierarchy checks server-side;
  role **backup/restore** (snapshot all non-managed roles; restore creates only
  missing roles, skips existing, never overwrites). Live-tested: created
  "Nylia Test Role" in ZEINX !! DEV via the dashboard (appeared in Discord role list),
  deleted it through the confirmation dialog (13 roles again) — both actions audit-logged.
- **Audit isolation (critical fix):** every `audit_log` row now carries
  `guild_id, actor_id, action, target_id, scope (guild|global), module, result,
  metadata` (idempotent migrations in middleware, admin init, guild endpoint;
  indexes on guild/scope). Global owner audit = all scopes; guild audit =
  `WHERE guild_id = <exact>` only (global rows have NULL guild_id and cannot leak).
  Discord-native audit uses that guild's own `guild.audit_logs()` only.
  Live-verified: ZEINX !! DEV guild audit shows only its 4 entries
  (roles POST/DELETE, command-controls PUT/DELETE with actor + timestamps);
  SHOROT guild audit shows none of them. Unauthenticated owner audit → 401.
- **Multi-page public site:** `/about`, `/modules`, `/modules/[module]`, `/support`,
  `/login`, `/dashboard/owner` (alias of the Owner Control Center) added;
  `/terms` and `/privacy` rewritten with project-specific content based on the actual
  implementation (OAuth scopes, SQLite stores, audit/technical logs, processors:
  Discord/Vercel/Altare/Cloudflare; placeholders where the maintainer must confirm
  legal entity/contact). Landing nav now routes to real pages.
- **Floating animations:** real vertical drift (`nylia-float` keyframes) on the hero
  identity card and staggered feature/module icons; disabled under
  `prefers-reduced-motion` (global rule). Guild strip marquee from the previous
  round retained (pause on hover/focus, reduced-motion static).
- **Cloudflare Turnstile:** widget **"Nylia Dashboard Gate"** created in the existing
  Cloudflare account for hostname `nylia-eta.vercel.app` (Managed mode, no domain
  purchase — Turnstile does not require proxying through Cloudflare). Client widget
  component + dashboard gate (once per session) + **mandatory server-side Siteverify**
  in `app/api/auth/turnstile/route.ts` (hostname/action checks, single-use tokens,
  signed HttpOnly 1-hour cookie via HMAC with `NEXTAUTH_SECRET`). Env:
  `NEXT_PUBLIC_TURNSTILE_SITE_KEY`, `TURNSTILE_ENABLED=true`,
  `TURNSTILE_ALLOWED_HOSTNAMES`, `TURNSTILE_SECRET_KEY` (secret entered by the owner
  in Vercel UI only). Live-tested: gate renders, wrong secret correctly rejected with
  Cloudflare error code `invalid-input-secret`, after correcting the secret the
  verification succeeded (`GET /api/auth/turnstile` → `{enabled:true, verified:true}`)
  and the dashboard opened. Fail-secure when enabled; public pages unaffected.
- **Icon asset package:** `releases/nylia-icon-assets.zip` — bot avatar (Discord CDN),
  bot backgrounds/fonts/emoji icons (182 files), `ICON-MAPPING.csv` (124 Lucide icons
  mapped to source files), `ASSET-MANIFEST.json` (format/dimensions/use/source per
  file), Pillow contact sheet, regeneration README. No AI-generated assets exist in
  the project (stated in the manifest).

## Performance (measured this round)
- Registry: 551,970 B → 51,828 B gzipped (−91%), 30 s cache; p50 ~0.45–0.75 s end-to-end
  dominated by the ~300 ms Altare/Cloudflare proxy floor (health p50 291 ms).
- Audit queries indexed (`idx_audit_guild`, `idx_audit_scope`); command controls cached
  in-memory with mtime-gated reload (≤ every 2 s stat).

## Database / security changes
- Additive only: `audit_log` columns (scope/target_id/metadata) + indexes;
  `command_controls` and `role_backups` tables created on demand. No existing data
  migrated or deleted. Backups on Altare from earlier rounds retained.
- Role mutations: bot Manage-Roles + hierarchy enforced server-side; @everyone and
  managed roles immutable; deletions require dashboard confirmation and are audited.

## Deployment
- GitHub `main`: `47b796a` setup center/roles/multi-page/turnstile code,
  `3967e3c` siteverify diagnostics, `dd061c3` audit migration commit fix — pushed.
- Vercel production Ready (incl. corrected-secret redeploy); Altare bot restarted on
  final backend (164 cogs, API :27422, health 200).
- ZIPs regenerated & verified: `bot-hosting.zip`, `website-dashboard.zip`,
  `altare-code-update.zip`, `nylia-icon-assets.zip` (no `.env`/caches).

## Not implemented / limitations (honest)
- Guided multi-step wizards inside each individual module page: existing module pages
  are full forms (tickets panel/categories/staff roles, leveling, welcome,
  verification, logging, antinuke, automod, reaction/auto-react rules) — the Setup
  Center wraps them with status + missing-requirement guidance rather than replacing
  each form with a step wizard. Panel *publishing* to Discord (sending the ticket/
  reaction-role panel message) remains a bot-command operation; configuration itself
  is fully dashboard-driven.
- Role position editing: not exposed (Discord position changes via dashboard are
  intentionally omitted; hierarchy-safe create/edit/delete/backup/restore are live).
- Leveling member-XP reset/export and ticket transcript download: APIs don't expose
  them; existing pages show real leaderboard/config data only.
- Turnstile step-up for individual sensitive actions (role delete etc.) beyond the
  session gate: not implemented; gate + Discord OAuth + server authorization apply.
- Global slash commands: still pending Discord daily-create quota reset
  (guild commands live in all 4 guilds, fetch-verified each restart).
- Client-secret rotation after chat sharing remains recommended (owner action).
