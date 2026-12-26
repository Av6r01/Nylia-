# Nylia — Performance & Management Upgrade Report (2026-12-26)

## Guild management gap analysis (Phase 1)
Compared bot functionality (164 cogs / 799 registry entries) against dashboard coverage:
- Already covered by existing guild APIs + pages: prefix, automod, antinuke, tickets,
  leveling, logging, welcome, verification, autorole, autoreact, vanityroles, tracking,
  J2C, invcrole, joindm, customroles, invites, reactionroles, moderation lockdown,
  lavalink, stats, security, Discord audit log.
- **Missing (implemented this round):** per-guild command enable/disable + role/channel
  restrictions + cooldowns (bot-enforced), dashboard configuration audit history
  (per-guild + owner-global, filterable), grouped guild navigation, animated guild strip.
- **Missing backend (still):** per-command usage analytics (bot does not record command
  execution history today — not faked in UI); ticket record listing beyond config
  (existing tickets API returns config + open count only).

## Features implemented
- **Per-guild command controls** (`bot/db/command_controls.db`, new):
  `GET/PUT/DELETE /api/v1/guilds/{id}/command-controls[/{qualified_name}]`
  (unknown commands 404, cooldown bounded 0–86400). Enforced in
  `bot/core/nylia.py` `cog_check` for prefix **and** slash/hybrid invocations:
  disabled → blocked with reason; allowed_roles/allowed_channels (incl. category
  parent) enforced; per-user cooldown enforced; parent-command restrictions inherit
  to subcommands; bot owners and guild admins/owners bypass. Controls are cached
  in-memory and reloaded only when the DB file mtime changes (checked ≤ every 2s).
  Unit-tested offline: disabled `ping` blocked, role-restricted `avatar` blocked
  without the role and allowed with it.
- **Audit system:** append-only `audit_log` in `db/admin_config.db` (actor, action,
  detail, guild_id, module, result, timestamp). API middleware records every
  successful dashboard mutation; column migration is idempotent in middleware,
  admin init, and the guild endpoint. Guild page: `GET /guilds/{id}/audit-logs`
  (paginated, module filter). Owner page: `GET /admin/owner/audit` with
  guild/actor/module filters + pagination. Live-verified: PUT then DELETE on
  `urban` in ZEINX !! DEV produced an audit entry with actor id, module
  `command-controls`, result `success`; test restriction was then reset (0 remaining).
- **Owner bypass:** bot owners (`NYLIA_OWNER_IDS` ∪ `OWNER_IDS`) may open any
  bot-installed guild API-side; guild layout probes the same server-side admin
  endpoint and retries transient Discord failures once.
- **Animated guild strip:** `components/guild-strip.tsx` on the dashboard overview —
  real managed bot guilds (icons/names/member counts), seamless right-to-left loop
  (duplicated presentation nodes, aria-hidden clones), pause on hover/focus,
  static scroll under `prefers-reduced-motion`, max 12 rendered. Verified live
  (1 manageable bot guild for the test user → static single card by design).
- **About/Developer:** landing `#about` section — architecture from real counts,
  developer card from public repo metadata only (Av6r01 / Nylia Development,
  GitHub + support links; no invented bio/contact details).
- **Guild nav:** grouped (General / Moderation / Automation / Community / Music & Voice)
  incl. new Commands page; landing shell sidebar now responsive (overlay on mobile).

## Performance — baseline → after (measured, curl from this machine)
| Endpoint | Before | After |
|---|---|---|
| `GET /bot/commands` payload | 551,970 B | **51,828 B gzipped (−91%)** |
| `GET /bot/commands` latency | p50 447ms (rebuild per request) | p50 572–756ms (network-bound; server build now cached 30s) |
| `GET /health` (latency floor) | p50 293ms | p50 291ms (proxy/network floor, unchanged) |
| `GET /` site (Vercel) | 44,593 B p50 256ms | 10,265 B gzipped p50 187ms |

Optimizations actually applied: registry TTL cache (30s, `Cache-Control: public, max-age=30`),
`GZipMiddleware` on the API, command-controls in-memory cache (mtime-gated reload),
existing prefix/no-prefix caches retained. Honest note: end-to-end latency is dominated
by the Altare/Cloudflare proxy path (~300ms floor); no further gains claimed.
Bot-side: no event-loop blockers were found in the hot paths audited
(`get_prefix` uses 30s caches; sync is hash-gated and guild-skip when already in sync —
verified in logs: all 4 guilds "already in sync, skipped" with zero creates burned).

## Security tests
- Owner endpoints unauthenticated → 401 (verified). Guild endpoints: Discord guild
  permission re-checked per request; owners bypass via server allowlist only.
- Command controls: unknown command → 404; cooldown bounds enforced; writes are
  audit-logged by middleware; no arbitrary code execution surface added.
- Audit middleware failures are swallowed by design (never breaks a response) —
  verified entries nonetheless appear for successful writes.

## Tests performed
- Backend: `py_compile` all changed files; offline cog load (164) + registry build;
  command-control enforcement unit test (block/block/allow cases above).
- Frontend: `pnpm build` passes (twice; lint warnings pre-existing only).
- Live browser: landing, Explorer (search/detail), OAuth login, dashboard overview
  (strip), guild Commands save→audit→reset cycle, guild Audit page (Discord log +
  config audit), Owner Control Center (inventory/audit), mobile landing.
- API: health/info/commands 200; owner audit 401 unauthenticated; guild audit-logs
  200 after migration fix.

## GitHub / deployment
- Commits: `230ecb4` registry+owner+redesign · `69ae140` controls/audit/strip/about ·
  `40c2c95` guild-layout owner bypass · `f6db5ad`/`dd061c3` audit migration fixes ·
  this report. Pushed to `Av6r01/Nylia-` `main` (no force-push).
- Vercel `nylia` production: Ready (`69ae140` and layout fix deployed; site 200).
- Altare bot: restarted on final code (164 cogs, API :27422, guilds in sync).
- ZIPs regenerated: `releases/bot-hosting.zip`, `releases/website-dashboard.zip`,
  `releases/altare-code-update.zip` (45 files incl. API+core), this report.
  Verified counts/sizes at generation; no `.env`/caches included.

## Remaining limitations (honest)
1. Global slash commands still pending Discord daily-create quota reset
   (cooldown persisted; guild commands live in all 4 guilds).
2. Per-command usage analytics / command history: not recorded by the bot today —
   not shown in UI rather than faked.
3. Ticket *records* management beyond config (list/close individual tickets via
   dashboard) is not exposed by existing APIs — config page only, as before.
4. `server.py` audit-migration deployed last; guild endpoint also self-migrates,
   so audit recording works regardless.
5. Stray test artifacts on Altare (fox-overlay-blocked deletions): root
   `codefix.zip`/`CodeX.py`, `bot/server.py`, `bot/config.py`, `bot/lang.en.json`,
   `bot/data/nylia.py`, `bot/api/guilds.py` — all harmless duplicates, delete manually.
6. Client-secret rotation after chat sharing remains recommended (owner action).
