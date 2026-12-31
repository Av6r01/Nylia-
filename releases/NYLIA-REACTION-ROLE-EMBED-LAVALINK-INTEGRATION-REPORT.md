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

- `python -m unittest bot.tests.test_rr_embed_lavalink` — **15 tests OK** (embed limits/variables/templates/storage isolation; RR validation incl. privileged/managed/hierarchy, button/select/reaction plans, exclusive groups, eligibility, storage round-trip + guild isolation; Lavalink classification + not-configured).
- Full suite `python -m unittest discover -s bot/tests` — **51 tests OK**.
- `python -m py_compile` on all touched backend files — clean.
- API route registration smoke test — 18 new routes present; panel view construction smoke test
  (button custom ids, select min/max/options, embed build) — passed.
- Dashboard `npm run build` — **exit 0**; routes `.../embed-builder` and `.../reaction-roles` present in the build manifest.
- Vercel: commit `6f9b899` status **success** (GitHub combined status); production site serves 200s.
  `481aa95` pushed afterwards with a clean local production build.

## Deployment status

- **Dashboard: deployed** to Vercel production via `main` (`6f9b899` verified success; `481aa95` pushed after, local build clean).
- **Bot (Altare): NOT yet deployed.** Blocked twice over on 2026-12-30/31: Altare's file/console APIs
  returned "receiving heavy traffic" for every upload/save/restart attempt, and in this session the
  paired browser profile is disconnected, so the Altare console cannot be driven. Files pending upload
  (single-file batches, verify each lands): `bot/utils/rr_panels.py`, `bot/utils/embed_builder.py`,
  `bot/utils/lavalink_diag.py`, `bot/cogs/commands/reactionroles.py`, `bot/cogs/commands/music.py`,
  `bot/api/routes/guilds.py`, `bot/api/schemas.py`, `bot/cogs/commands/ai.py`,
  `bot/cogs/commands/extra.py`, `bot/cogs/moderation/lock.py`; then set `LAVALINK_PORT=443` +
  `LAVALINK_SECURE=true` in Altare `bot/.env`, restart, and verify cog load + `[SlashSync]` clean.

## Blocked / not live-tested (honest list)

1. **Live Discord panel tests** (publish reaction/button/select panels in ZEINX !! DEV, click through,
   verify role add/remove, exclusive groups, restart persistence): blocked by the disconnected browser.
   Logic is unit-tested; live verification must be redone after Altare deploy.
2. **Actual Lavalink voice playback** (join VC, play/pause/skip/queue…): node protocol/auth verified
   live (above), but playback needs the deployed bot + a browser-driven voice session — not done.
3. **Altare bot deploy + restart** (above). Until then the live bot still runs the pre-integration code;
   dashboard panel/embed pages will surface API 404s for the new endpoints against the old bot API.
4. Embed scheduling: not implemented (no existing scheduler for arbitrary publish times in Nylia;
   publication history + templates are in place for reuse by welcome/ticket/verification modules).

## Security checks performed

Guild path authorization inherited from the global API dependency (Discord OAuth manageable-guilds);
panel roles re-validated server-side against the live guild on save, publish, and every interaction;
privileged/managed/@everyone roles refused; embed publishing checks bot send + embed-links permissions
and bot authorship on edit/delete; variables are a fixed whitelist substituted server-side only;
Lavalink password never serialised (diagnostics expose only `password_present`), and the example env
now uses a placeholder. No existing features were removed: legacy RR bindings/commands, `>embed`,
`>selfrole`, ticket publishing, and music commands remain intact.
