# Nylia — Full Project Report (2026-12-26 rebuild)

## 1–7. Command inventory (recalculated live, not hardcoded)
Source: running bot registry (`GET /api/v1/bot/commands`, public read-only) +
dynamic audit of the loaded bot (164–165 cogs incl. jishaku at runtime).

| Metric | Count |
|---|---|
| Unique documented commands | **799** |
| Prefix-available entries | 799 (381 top-level + 418 subcommands in live registry) |
| Slash-available entries | 212 |
| Slash top-level (Discord limit 100) | 100 |
| Hybrid entries (incl. hybrid groups/subcommands) | 211 |
| Prefix-only entries | 587 |
| Slash-only entries | 0 (help merged: prefix+slash entry) |
| Aliases | 338 |
| Owner-only entries | 66 |
| Hidden entries | 1 |
| Cogs/modules inventoried | 165 at runtime (164 bot cogs + jishaku) |

Offline audit (bot cogs only, pre-jishaku): 757 unique, 380 prefix top-level,
100 slash top-level, 212 tree-walk, 305 aliases — difference is jishaku's commands
loaded by `main()` at runtime. Every entry carries: id, qualified name, cog/category,
type (prefix/hybrid/group/slash), prefix+slash availability, aliases, description
(from implementation docstrings/help), derived prefix/slash usage, parameters
(name/type/required from signatures), user+bot permissions (extracted from
discord.py check closures), cooldown, owner-only flag, parent, subcommands,
related commands. Descriptions are never invented; missing ones show an explicit
"No description provided by the implementation" in the UI.

Categories are the real cog names (Ban, Music, Moderation, … — one cog ≈ one module
in this codebase), derived live from the registry.

## Pages redesigned (Iris design system)
- **Public:** Landing (hero with real bot avatar + live stats, features, modules/catalog
  preview, why/FAQ, support CTA, new footer), Command Explorer (search, category
  sidebar, type/owner filters, pagination, detail dialog with usage/params/
  permissions/cooldown/subcommands/related), Docs/Privacy/Terms (new surfaces).
- **Dashboard shell:** new ink/iris tokens, responsive sidebar (mobile overlay fixed
  for the no-guild shell), Command Explorer nav item, Owner Control Center link
  (server-probed visibility), restyled loading/sign-in gate.
- **Dashboard overview + server selection:** swept to ink surfaces + iris actions.
- **Guild module pages (~20):** inherit new shell + `primary` token (PageHeader/icons,
  form elements, buttons) — layouts/forms unchanged functionally.
- **Owner Control Center** (`/dashboard/admin`): live stats, **guild inventory table
  for all 4 bot guilds** (members/channels/roles + Configure links), system nodes,
  maintenance/broadcast config (unchanged API), **privileged-action audit log**.
- Design tokens: ink surfaces, iris primary (#7c6cff), Inter+Sora, card/lift/glow
  shadows, focus-visible rings, reduced-motion support, skeleton/empty/error states.
  Red reserved for destructive/security semantics.

## Dashboard functionality implemented
- Command Explorer (public, live registry): search name/alias/description/category/cog,
  filters (slash/prefix-only/hybrid/owner), pagination, detail dialog.
- Owner Control Center: global stats, all-guild inventory, audit log.
- Server management: existing per-guild module pages (settings/prefix, antinuke,
  automod, welcome, logging, tickets, leveling, verification, moderation/lockdown,
  reaction roles, vanity, join-DM, invites, tracking, J2C, voice role, lavalink,
  stats, security, audit) — all read/write the existing guild APIs, now on the new shell.
- Ticket management: existing tickets module page/API (panel/categories/staff roles/
  embed config) on the new shell; no schema changes, records preserved.

## Owner management
- Identity: immutable Discord user ID. Server-side allowlist = `NYLIA_OWNER_IDS` ∪
  bot `OWNER_IDS` (+ `ADMIN_IDS` for admin endpoints), enforced in
  `bot/api/dependencies.py` for every `/admin/*` request; frontend visibility is only
  a probe of the same endpoint. Ordinary users only reach guilds where Discord
  reports owner/Admin/ManageGuild, re-checked on the API per request (IDOR-safe).
- Owner verified live: `justt_adu` sees Owner Control Center, guild inventory,
  and audit section. Non-owner unauthenticated access to
  `/api/v1/admin/owner/guilds` returns **401** (verified by curl).

## API endpoints (implemented/verified)
- `GET /api/v1/bot/commands` — full registry (now public read-only; counts, categories,
  cogs computed live). Verified via curl + browser Explorer.
- `GET /api/v1/bot/info` — now includes `avatar_url`, `cog_count`, `uptime_seconds`.
- `GET /api/v1/bot/status` — same additions.
- `GET /api/v1/admin/owner/guilds`, `GET /api/v1/admin/owner/overview`,
  `GET /api/v1/admin/owner/audit` — new, admin-gated; audit rows written on
  admin config PATCH.
- Existing guild/module/ticket/logging/admin-config endpoints unchanged.

## Database changes
- Additive only: `audit_log` table in existing `bot/db/admin_config.db`
  (created if absent). No migrations of existing guild/config/ticket data;
  Altare backups taken before restarts (`pre-command-fix-2026-12-26`,
  `pre-slash-guildsync`, both Ready).

## Security tests
- Unauthenticated owner endpoint → 401. Public catalog returns metadata only
  (hidden excluded from display by default filter state; owner-only flagged).
- CORS preflight from `https://nylia-eta.vercel.app` allowed; other origins not in
  allowlist. Authenticated routes require Discord OAuth Bearer (401 verified).
- No secrets in frontend env (`NEXT_PUBLIC_*` are public IDs/URLs only);
  `DISCORD_CLIENT_SECRET` is server-side only in Vercel.

## Test execution results
- `python -m py_compile` changed backend files: OK.
- Registry builder against real loaded bot: 757 offline / 799 live counts above; sample
  entries verified (`ban` permissions+cooldown, `snipe`, `info`, `help`, `ping`).
- `pnpm build` (Next 15.5.28): **passes** (lint warnings only, pre-existing).
- Browser (Edge, production): landing (real avatar/stats), Explorer search
  (`ban` → 26 results, detail dialog for `>urban` verified), OAuth login →
  dashboard → guild page (real data) → settings (synced) → logout ✅,
  Owner Control Center (inventory/audit/stats) ✅, mobile landing viewport ✅.
- Discord live (previous step, still valid): `/help`, `/ping`, `/info`, `>help`
  executed in ZEINX !! DEV; slash visible in all 4 guilds (100 each, fetch-verified).

## GitHub commits
- `10700ed` slash guild-sync + support invite · `366b3da` footer links ·
  `1bae761`/`1af1a66` reports · `230ecb4` registry + owner center + iris redesign ·
  this report commit. All pushed to `Av6r01/Nylia-` `main` (no force-push).

## Production URLs
- Website: https://nylia-eta.vercel.app (Vercel project `nylia`, root `dashboard/`)
- API: https://nylia-api.go.altare.global (Altare HTTPS subdomain → allocation 27422)
- Bot: Altare `ZEINX bot` (Python 3.14), support: https://discord.gg/TWtY6JDnVr

## Hosting ZIPs (regenerated & verified)
- `releases/bot-hosting.zip` (25,185,298 B, 1,075 files)
- `releases/website-dashboard.zip` (240,693 B, 102 files)
- `releases/altare-code-update.zip` (45 files: repair + slash + API changes)
- Root copies refreshed. No `.env`, caches, or `.git` included (zips git-ignored).

## Status per feature
- **Implemented + live-tested:** landing, Explorer, dashboard shell/overview,
  server selection, guild settings/module pages (existing APIs), OAuth login/logout,
  owner inventory/audit, bot API integration, guild slash commands.
- **Implemented, not live-tested this round:** every individual guild module form
  write (APIs unchanged from previously verified flows; reads verified via settings page).
- **Not implemented:** per-command enable/disable toggles & per-guild command
  availability editing (bot has no such config store — not faked in UI);
  Cloudflare Worker/tunnel (superseded by stable Altare HTTPS hostname);
  global slash registration (Discord quota, below).
- **Blocked:** global application commands (remote = 0) pending Discord daily-create
  reset — cooldown persisted in `bot/db/slash_sync_state.json`, next attempt
  2026-12-26T23:29Z; guild commands already live in all 4 guilds.
  Client-secret rotation after chat sharing (owner action, see previous report).
  Manual deletion of small test artifacts on Altare (fox overlay blocks row menus).

## Rollback
Altare backups above; Vercel previous deployments Ready (instant rollback);
git revert of `230ecb4` restores prior dashboard/API.
