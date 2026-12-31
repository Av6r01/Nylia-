# Nylia — Reaction Roles / Embed Generator / Lavalink Source Audit (Phase 1)

Date: 2026-12-30 · Baseline: `main@12a4bfb` · Work branch: `feature/rr-embed-lavalink`

## ZIP vs GitHub verification

Both supplied ZIPs were extracted and compared path-by-path (names + byte sizes)
against the GitHub `HEAD` recursive trees (unauthenticated GitHub API):

| ZIP | GitHub tree | Files (zip = github blobs) | Only-in-zip | Only-in-github | Size diffs |
|---|---|---|---|---|---|
| `discord-reaction-role-bot-main.zip` | `peterthehan/discord-reaction-role-bot@6c8bdb0` (default branch `main`, pushed 2022-01-29) | 11 = 11 | 0 | 0 | 0 |
| `embed-generator-main.zip` | `merlinfuchs/embed-generator@0a34e388` (default branch `main`, pushed 2026-12-25) | 1066 = 1066 | 0 | 0 | 0 |

Both ZIPs are exact mirrors of their GitHub HEAD trees. Licenses: both MIT
(Peter Han 2018; Merlin Fuchs 2023).

## Source project: discord-reaction-role-bot (TypeScript/discord.js)

- Standalone bot snippet meant to be dropped into `create-discord-bot`; no dashboard,
  no database, no tests, no guild abstraction — one static `config.json` list of rules.
- `ReactionRoleManager`: on `messageReactionAdd` only; policies `once` (claim only if
  member has none of the rule's roles), `any` (toggle), `unique` (set = remove all rule
  roles, add this emoji's roles). One emoji may map to **many** roles. Optional
  `removeReaction` deletes the user's reaction after handling.
- No reaction-remove handler, no buttons/selects, no hierarchy/permission validation,
  no @everyone/managed-role protection, no persistence beyond the JSON file.
- Useful concepts ported to Nylia's Python/SQLite architecture: the three policies,
  one-emoji-to-many-roles, and remove-reaction-on-claim (as a panel option).

## Source project: embed-generator (Go server + React app, Postgres + S3/MinIO)

- Full separate product: Go backend (Postgres, S3 image uploads, sharded Discord bot +
  webhook publishing), React/Vite frontend (visual editor, Components V2 layouts,
  button-role/form actions, scheduling, templates).
- Cannot be embedded into Nylia as-is (different stack, storage, auth, deployment).
- Concepts integrated natively instead: rich embed data model, live preview, reusable
  templates, publish/edit/delete of bot-owned messages, safe `{variables}`, publication
  history. Nylia publishing goes through the bot API (server-side authorization) rather
  than webhooks/standalone bot.

## What Nylia already had

| Area | Existing (main@12a4bfb) | Missing vs task |
|---|---|---|
| Reaction roles | `bot/cogs/commands/reactionroles.py`: legacy `reaction_roles` bindings (add/remove on react/unreact, optional DM), `>createrr/removerr/listrr/dmrr`, webhook `>rrpanel`, button `>selfrole` / dashboard `POST .../reactionroles/publish` (unpersisted, global `selfrole:<role>` custom ids) | No persisted panels, no select mode, no exclusive groups/prereqs/max-roles, no panel edit/update/unpublish/duplicate, no per-option emoji+label in dashboard publish, no assignment log, privileged-role guard incomplete |
| Embeds | Discord-side `>embed` builder (`bot/cogs/commands/Embed.py`, chat-prompt based, no persistence/templates/dashboard); per-module embed fields (welcome/tickets/etc.) | No dashboard editor or preview, no shared templates, no publish/edit/delete API, no variable system |
| Lavalink | wavelink 3.x music cog; env `LAVALINK_HOST/PASSWORD/SECURE/PORT`; `GET /guilds/{id}/lavalink` health endpoint + dashboard node page | Node config in `.env.example` still the old Jirayu `13592`/insecure example; no diagnostics (DNS/TCP/TLS/auth/version categorisation); single hardcoded node, no node name; live node unreachable from Altare at audit time (wavelink 429/connect retries in console) |

## Integration decision

Build natively on Nylia's stack (discord.py + FastAPI + SQLite `rr.db` + Next.js
dashboard), reusing the legacy reaction bindings and button view for backward
compatibility. New persisted panel system supports reaction/button/select modes;
new shared embed builder/templates/publishing; Lavalink diagnostics endpoint plus
the supplied Jirayu node config (`lavalink.jirayu.net:443`, secure) via server-side
environment secrets only.
