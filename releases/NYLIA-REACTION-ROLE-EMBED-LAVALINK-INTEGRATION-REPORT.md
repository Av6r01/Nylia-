# Nylia — Reaction Role / Embed Generator / Lavalink Integration Report

Date: 2026-12-31 · Baseline: `main@12a4bfb` · Feature branch: `feature/rr-embed-lavalink@6f9b899`
Merged to `main`: `6f9b899` (RR/embed/Lavalink) + `481aa95` (dashboard SSR retry + hero, cherry-picked from the QA branch)

## Source audit (see NYLIA-RR-EMBED-LAVALINK-SOURCE-AUDIT.md)

- `discord-reaction-role-bot-main.zip` == `peterthehan/discord-reaction-role-bot@6c8bdb0` (11/11 files, sizes identical, MIT).
- `embed-generator-main.zip` == `merlinfuchs/embed-generator@0a34e388` (1066/1066 files, sizes identical, MIT).
- Neither was copied wholesale: the first is a static-config discord.js snippet, the second a Go/Postgres/S3 product.
  Their concepts (RR policies `once/any/unique`, one-emoji-many-roles; embed templates, variables, live preview,
  publish/edit/delete) were reimplemented natively on Nylia's Python/SQLite/Next.js stack.

## Implemented

### Reaction Role Management Center
- Persisted panels in `bot/db/rr.db` (`rr_panels`, `rr_assignment_log`) via `bot/utils/rr_panels.py`;
  legacy `reaction_roles` bindings retained and mirrored for reaction-mode panels.
- Three modes: **reaction** (policies any/unique/once, remove-on-unreact, remove-reaction-on-claim),
  **button** (toggle/add-only/remove-only, exclusive groups), **select** (single/multi via min/max,
  placeholder, option emoji/description, change-diffing).
- Rules: required roles (all), excluded roles (any), max roles per member, exclusive groups,
  server-side hierarchy/managed/@everyone/privileged-permission refusal (administrator, manage
  roles/channels/guild, kick/ban, mention-everyone, webhooks, etc.), assignment logging,
  optional log channel. Persistent views (`rrb:<panel>:<role>`, `rrs:<panel>`) re-registered on cog load.
- Dashboard: panels list + editor (mode, channel, title/description/color/images, per-option
  emoji/label/description/group with reorder, mode-specific settings, advanced rules), live preview
  (embed + button/select mocks), publish/update/unpublish/duplicate/delete, history. Routes:
  existing `/dashboard/guild/{id}/reactionroles` upgraded, plus `/reaction-roles` alias.
- API: `GET/POST /guilds/{id}/rr/panels`, `PATCH/DELETE /rr/panels/{id}`, `POST .../duplicate`,
  `POST .../publish`, `POST .../unpublish`, `GET .../logs`, `GET /rr/logs`. All guild-scoped through
  the existing global Discord-OAuth guild authorization; roles re-validated against the live guild.

### Embed Builder
- Shared model in `bot/utils/embed_builder.py`: Discord limit validation, color parsing, safe
  whitelisted variables (`{user} {username} {user_id} {server} {guild} {member_count} {channel}
  {channel_name} {guild_owner} {date} {time}` — unknown variables are rejected, no expressions),
  templates, publication history (SQLite).
- Dashboard page `/dashboard/guild/{id}/embed-builder`: visual editor (author/thumbnail/image/footer/
  timestamp/color/fields with inline+reorder+duplicate), live Discord-style preview that updates on
  every change, built-in templates (welcome, leave, moderation, announcement, giveaway, ticket,
  verification, server-info, blank) + custom template CRUD/duplicate, publish to a channel,
  edit/delete bot-owned messages, publication history, localStorage draft autosave.
- API: `GET/POST /guilds/{id}/embeds/templates`, `PATCH/DELETE .../templates/{id}`,
  `POST .../templates/{id}/duplicate`, `POST /embeds/publish`, `GET /embeds/publications`,
  `PATCH/DELETE /embeds/messages/{message_id}` (bot-author enforced; channel permission checks:
  send + embed-links).

### Lavalink
- Node identity from `LAVALINK_NODE_NAME` (default `jirayu`); `.env.example` updated to the supplied
  Jirayu config (`lavalink.jirayu.net`, port 443, secure=true) with a placeholder password — the real
  password stays only in server env files and is never returned by any API/dashboard surface.
- New diagnostics (`bot/utils/lavalink_diag.py`, `GET /guilds/{id}/lavalink/diagnostics` + dashboard
  "Run diagnostics" stages): config → DNS → TCP/TLS → auth (`/v4/info`, `/v4/stats`, `/version`),
  categorised as `not_configured|dns_failure|connection_timeout|connection_refused|tls_failure|
  auth_failure|unsupported_version|rate_limited|node_unavailable|http_error|ok`.
  Existing `GET /lavalink` gained `node_name/secure/port/error_category` (additive).
- **Live probe results (2026-12-31, this machine):** DNS ok (150.136.105.0); TLS handshake ok on 443;
  `GET /v4/stats` → 200 with real node stats (3,135 players) on both 443 and 13592;
  WebSocket upgrade `/v4/websocket` → `101 Switching Protocols` on both ports with the configured
  credentials; upstream `/v4/info` route currently 500s at the node's proxy (`symphony:2334`
  connection refused) — diagnostics therefore authenticate via `/v4/stats` and report `authenticated: true`.
  Actual voice playback was **not** live-tested (see Blocked).

### Also cherry-picked from the QA branch
Tickets API `staff_role_ids` JSON fix + publish persistence guard, `lock` `{BRAND_NAME}` f-string,
`userinfo` `{TICK}` literal, AI default-prompt f-string, guild-layout Discord retry (×3, Retry-After),
landing hero background. The QA branch's stub-callback approach was **not** merged: `main@30189db`
superseded it by unregistering `__X__` groups.

## Tests (actual results)

- `python -m unittest bot.tests.test_rr_embed_lavalink` — **18 tests OK** (embed limits/variables/templates/storage isolation, variable preservation + Embed build regressions; RR validation incl. privileged/managed/hierarchy, button/select/reaction plans, exclusive groups, eligibility, storage round-trip + guild isolation, Permissions `.value` regression; Lavalink classification + not-configured).
- Full suite `python -m unittest discover -s bot/tests` — **51 tests OK** (pre-dates the last 3 regression tests).
- `python -m py_compile` on all touched backend files — clean.
- API route registration smoke test — 18 new routes present; panel view construction smoke test
  (button custom ids, select min/max/options, embed build) — passed.
- Dashboard `npm run build` — **exit 0**; routes `.../embed-builder` and `.../reaction-roles` present in the build manifest.
- Vercel: commit `6f9b899` status **success** (GitHub combined status); production site serves 200s.
  `481aa95` pushed afterwards with a clean local production build.

## Deployment status

- **Dashboard: deployed** to Vercel production via `main` (commits `6f9b899`, `481aa95`, `2760ada`,
  `1c0fc73`, `502d803`, auth fix `f16a9b4` — OAuth URL verified live to request `offline_access`).
- **Bot (Altare): deployed 2026-12-31.** All 10 files uploaded and verified on the server
  (`utils/rr_panels.py`, `utils/embed_builder.py`, `utils/lavalink_diag.py`,
  `cogs/commands/reactionroles.py`, `cogs/commands/music.py`, `cogs/commands/ai.py`,
  `cogs/commands/extra.py`, `api/routes/guilds.py`, `api/schemas.py`, `cogs/moderation/lock.py`),
  plus the two remaining QA stub files (`cogs/Nylia/vanity.py`, `cogs/Nylia/extra.py`).
  Registry after deploy: **812 commands, 165 cogs, 100 global slash top-level**; health OK.
  Two live bugs were found and fixed during verification: `int(Permissions)` crash on panel
  create (`2760ada`) and `discord.Embed.Empty` AttributeError + template variable wiping
  (`1c0fc73`), plus persistent-view registration before guild cache ready (`502d803`).
- **Altare env fixed (2027-01-01):** `LAVALINK_PORT="443"` + `LAVALINK_SECURE="true"` set in
  `bot/.env` (the first blind edit dropped a digit to `:44`; corrected via Monaco's Replace
  widget with count verification, no secret lines displayed). Final `guilds.py` (with the
  `fetch_stats` 5s timeout) uploaded; bot restarted clean on `https://lavalink.jirayu.net:443`.

## Live test results (ZEINX !! DEV, 2026-12-31)

- **Button panel:** published from API → clicked Alpha (added), clicked again (removed),
  clicked Beta (added). Post-restart click also worked (persistent view re-registered).
- **Select panel:** chose Alpha → "Added @QA RR Alpha. Removed @QA RR Beta." (diffing correct).
- **Reaction panel:** 🔵 add → role added; 🔵 remove → role removed. Assignment log
  (`GET /rr/logs`) shows all button/select/reaction add+remove rows.
- **Embed publish:** welcome template published with variables substituted
  ("Welcome to ZEINX !! DEV! … Members 21"); custom template with `{guild_owner}` field saved OK.
- **Tickets:** `PATCH /tickets {staff_roles}` → 200 (previously crashed on missing column).
- **QA command spot checks:** `>userinfo` tick fixed, `>lock` title branded, `>__Vanity__` /
  `>__Utility__` stubs respond (27 stub groups live).
- **Lavalink diagnostics (authenticated, live):** `authenticated: true` via `/v4/stats`;
  DNS/TLS/TCP stages all pass from the test machine.

## Live results (2027-01-01 session)

- **Voice playback LIVE:** joined qa-voice, `>play https://www.youtube.com/watch?v=dQw4w9WgXcQ`
  → track loaded, "Now Playing" panel with controls; `>pause` → "Paused by @CHERRY",
  `>resume` → "Resumed by @CHERRY", `>stop` clean. (Before the env fix the same command
  returned "Music service is unavailable" — the node websocket from Altare only works
  on the supplied 443/TLS endpoint.)
- **Dashboard Access Denied: fixed and verified in-browser** — guild Reaction Roles page
  renders (Turnstile → Enter Dashboard → guild layout passes). Root causes were (a) no
  `offline_access`/refresh token — Discord tokens expire in ~7 days while the session
  lives 30, giving permanent 401s; fixed with refresh rotation in the jwt callback, and
  (b) the guild layout depended solely on the flaky Vercel→Discord fetch; it now falls
  back to bot-API guild verification and redirects to a fresh sign-in on definitive 401
  instead of a dead-end. Users with pre-fix sessions need one fresh Discord sign-in to
  receive a refresh token; after that, expiry is handled silently.
- **Cleanup done:** all 3 test panels unpublished (messages deleted) and deleted, test
  roles (QA RR Alpha/Beta) deleted, QA embed template and welcome test message deleted.
- **2027-01-02 recheck:** giveaway `content`+CV2 400 fixed (`c3d419b`, lifecycle verified
  prefix + slash); console-error regressions fixed (`77bca09`: customrole prefix-only
  IndexError, logging bulk-delete set subscript — both live-verified, bulk event now
  records normally); hardening pass (`0de4433`: Embed.Empty in Discord builder, guarded
  reaction reads in giveaway/timer, winner sampling bounds); multi-node Lavalink
  (`cf89849`, parsing tests + live legacy playback re-verified); QA reports generated
  (`nylia-every-command-test-results.json`: 667 responded / 47 no_reply / 98 pending of
  812 baseline; dashboard coverage for 45 routes).

## Remaining limitations

1. Embed scheduling: implemented 2027-01-01 (`2d1805b`) — persisted schedules, API CRUD,
   20s bot loop, dashboard UI; live-verified delivered at the scheduled time.
2. Lavalink multi-node: implemented 2027-01-02 (`cf89849`) — optional `LAVALINK_NODES`
   JSON env (max 5 nodes, passwords referenced by env-var name, never embedded) with
   legacy single-node fallback; per-node diagnostics + status summaries; dashboard nodes
   list. Playback re-verified live after the refactor (legacy path unchanged).
3. **Full embed variable system** (2027-01-02, `5ac3ec2`): the complete supplied
   placeholder specification (~200 names in 21 groups: user/server/channel/role/message/
   moderation/member/invite/boost/voice/date-time/bot/ticket/leveling/economy/giveaway/
   reaction/audit/autorole/advanced) with dotted resolution, case-insensitivity, filters
   (`upper/lower/capitalize/title/number/truncate:N/date:FORMAT` incl. bare
   `{date|DD/MM/YYYY}`), `{#if}/{#else}` conditionals, `{random.MIN.MAX}`,
   `{random_user}`, `{newline}`, `{args.N}`, guild **custom variables** (CRUD API +
   dashboard), safe `Unknown` fallback for missing data (save-time still rejects true
   unknowns), and legacy alias compatibility. Dashboard variable browser (searchable,
   grouped, click-to-insert) ships in the Embed Builder. Live-verified end-to-end.
4. **Dashboard latency** (2027-01-02): measured ~430–1580ms authenticated API calls and
   multi-leg SSR verification; fixes — bot-API identity cache 15s→120s, guild layout
   now verifies via bot-API list first (Discord leg only as fallback), bot-owner check
   cached 5 min per user. Re-measured: warm API ~214–228ms, guild page navigation ~0.94s.

## Security checks performed

Guild path authorization inherited from the global API dependency (Discord OAuth manageable-guilds);
panel roles re-validated server-side against the live guild on save, publish, and every interaction;
privileged/managed/@everyone roles refused; embed publishing checks bot send + embed-links permissions
and bot authorship on edit/delete; variables are a fixed whitelist substituted server-side only;
Lavalink password never serialised (diagnostics expose only `password_present`), and the example env
now uses a placeholder. No existing features were removed: legacy RR bindings/commands, `>embed`,
`>selfrole`, ticket publishing, and music commands remain intact.
