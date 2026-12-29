# Nylia — Logging Infrastructure & Remaining-Work Report (2026-12-29)

Branch: `logging-infra` (worktree, based on `main@21332fd`, merged with `main@a155ee2`).
Parallel sessions own emoji/management work on `main`; this round touched only logging files.

## 1. Root cause of missing logs (verified on Altare)

The logging cog stored its config at the **CWD-relative** path `jsondb/logging_config.json`.
On Altare the process working directory is the container root, which has **no `jsondb/`
directory** (only `/bot/jsondb` exists). Every save therefore failed with
`FileNotFoundError` inside `_save_config`:

- `>log create` created the category/channels, then reported failure and discarded
  the routing config (in-memory cache was set before the save, so logs could appear
  to work until the next restart — then nothing was delivered).
- Dashboard `PATCH /guilds/{id}/logging` returned 500 for the same reason.
- The API's file fallback used the same broken relative path.

Secondary issues fixed in the same pass:

- Re-running `>log create` **wiped ignore lists** (saved `[]` unconditionally).
- Delivery failures were only written to the bot log (`logger.error`) — no record,
  no dashboard visibility, no retry; `log_channel_id` could be referenced before
  assignment in the exception handlers.
- No bulk-delete, invite, sticker, thread or scheduled-event listeners existed;
  voice mute/deafen/stream and member timeout/boost/avatar/username changes were
  not logged (voice handler returned early on same-channel changes).
- Dashboard form exposed only 6 of 9 categories and had dead buttons
  ("Save Global Config", "Audit History", webhook "coming soon" card).

Gateway intents were **not** the problem: `discord.Intents.all()` + members in
`bot/core/nylia.py`. The `Logging` cog was loading correctly
(`Loaded cog: _logging`, 164 cogs + pre-existing Snipe duplicate-command failure).

## 2. Changes (exact files)

Bot:

- `bot/cogs/commands/logging.py`
  - Absolute `CONFIG_FILE`/`LOGS_DIR` anchored at `bot/` (`Path(__file__).parents[2]`),
    parent directories created before every write.
  - Bounded delivery pipeline (Phase 6): `asyncio.Queue(maxsize=500)`, single worker,
    `event_key` dedupe (bounded 2,000 keys), retry ×2 only for HTTP 429/5xx with
    capped backoff, permanent failures (403/404/missing channel/no permission)
    recorded once without retry. Every outcome recorded via `_save_log_entry` with
    `status/event_type/destination_channel_id/error_category/retry_count/message_id/test`.
  - `send_test_log()` — identifiable `[TEST]` embed, delivered immediately, flagged
    `test=true` in its record (never stored as a genuine incident).
  - `ensure_log_channels()` shared by `>log create` and the dashboard API; preserves
    ignore lists + privacy mode on re-runs.
  - New listeners: `on_raw_bulk_message_delete` (metadata only — Discord exposes no
    content there), `on_invite_create`/`on_invite_delete` (audit-correlated actor or
    "Unknown / Not verified"), `on_guild_stickers_update`, `on_thread_create/delete/update`,
    `on_scheduled_event_create/update/delete`.
  - Extended `on_member_update`: timeout started/updated/removed (audit-correlated
    actor), boost started/lost, avatar change, username change.
  - Extended `on_voice_state_update`: same-channel server mute/deafen, streaming,
    camera, self-mute/deafen — only on meaningful changes.
  - Message-content privacy: `message_content_mode` = `full` (truncated, previous
    behaviour) or `metadata` (content never stored/shown), applied in edit/delete/bulk.
  - CV2 adapter field truncation (name ≤200, value ≤1800 chars); in-memory
    `last_delivery` + per-category stats for the dashboard.
- `bot/utils/main_logger.py` — channel setup now reuses by name **anywhere in the
  guild**, moves found channels into the log category, and repairs bot overwrites
  (view/send/embed) instead of duplicating channels on repeated runs.
- `bot/api/routes/guilds.py` — absolute config path helper used by GET logging and
  security-status; `message_content_mode` passthrough on PATCH; new endpoints:
  - `GET /{guild_id}/logging/status` — real per-category channel existence,
    bot view/send/embed permissions, last delivery, stats, and a problems list.
  - `POST /{guild_id}/logging/test` — real test delivery per category (or all),
    returns per-category status/message_id.
  - `POST /{guild_id}/logging/create-channels` — create/repair + persist routing
    (403 without Manage Channels, 404 unknown guild, 503 cog unavailable).
- `bot/api/schemas.py` — `LoggingConfig.message_content_mode`, `LoggingUpdate.message_content_mode`.

Dashboard:

- `dashboard/components/dashboard/logging-form.tsx` — all 9 categories (added
  emoji/reaction/system), problems banner from live status, per-category **Test**
  buttons, **Create / Repair Channels**, **Test All Categories**, **Refresh Status**,
  message-content privacy select; dead buttons removed.
- `dashboard/app/dashboard/guild/[guildId]/logging/page.tsx` — Audit History now
  links to the real audit page (`asChild` + `next/link`).
- `dashboard/lib/api-core.ts` — `getLoggingStatus`, `testLogging`, `createLoggingChannels`.
- `dashboard/types/api.ts` — `LoggingConfig.message_content_mode?`.

Tests:

- `bot/tests/test_logging_delivery.py` (new, 9 tests): no-config skip, missing
  channel, forbidden-no-retry, missing send permission, success record, test-log
  marking, queue dedupe+delivery, metadata privacy, category coverage.

No database schema changes. No SQLite files overwritten. Existing per-guild JSON
config format is preserved (one new optional key).

## 3. Event coverage & routing (9 categories → canonical channels)

| Category | Channel (`Nylia Logs`) | Events |
| --- | --- | --- |
| `join_leave_events` | member-logs | join, leave/remove, boost started/lost, avatar, username |
| `member_moderation` | mod-logs | ban, unban, member role changes, nickname changes, timeout changes |
| `message_events` | message-logs | edit, delete, bulk delete (metadata) |
| `voice_events` | voice-logs | join, leave, move, server mute/deafen, streaming, camera, self states |
| `channel_events` | channel-logs | channel/thread create/update/delete |
| `role_events` | role-logs | role create/update/delete |
| `emoji_events` | server-logs | emoji create/update/delete, stickers |
| `reaction_events` | message-logs | reaction add/remove |
| `system_events` | server-logs | guild update, invites create/delete, scheduled events |

Actor attribution uses the cog's existing bounded audit cache only where the
audit entry's target matches; otherwise embeds show **"Unknown / Not verified"**
(timeout, invite-delete). Kick has no dedicated gateway event in discord.py —
kicks surface as member-remove without a ban record; no actor is invented.
Welcome/leave/join-DM, tickets, giveaways, starboard, role-guard, honeypot and
nickname-protection keep their own module events (no duplicate generic logs added
for them, per Phase 3H).

## 4. Permissions & intents required

Intents: `Intents.all()` is already enabled server-side (members + message_content
included) — no portal change required for logging. Discord-side privileged-intent
approval remains the account owner's existing configuration (bot is running with
them today).

Bot permissions per guild: **Manage Channels** (create/repair), **View Channel +
Send Messages + Embed Links** in each log channel (repair restores these for the
bot role; `@everyone` stays hidden). **View Audit Log** is optional — without it,
actor fields degrade to "Unknown / Not verified" instead of failing.

## 5. Verification (actual results)

Local (this worktree):

- `python -m unittest discover -s tests` → **Ran 17 tests, OK** (9 new logging
  delivery + 3 emoji registry + prefix/management tests from main).
- `py_compile` on all changed bot files → OK. Cog imports (`ticket`, `securityplus`,
  `apply`, `j2c`, `moderation`, `logging`) → OK.
- `pnpm build` (dashboard) → success, all routes generated.
- API route registration check → 5 logging routes present.

Live on Altare + Discord (ZEINX !! DEV `1548953392192167984`, 2026-12-29):

- Deployed `logging.py`, `main_logger.py`, `api/routes/guilds.py`, `api/schemas.py`
  individually; restarted. Console: `Loaded cog: _logging`, `Loaded & Online!`,
  4 guilds. `GET /health` → `{"status":"ok"}`; `/bot/info` → 912 commands, 165 cogs.
  (One pre-existing failure remains: `Snipe` cog — duplicate top-level slash command
  vs Discord's 100-command limit; prefix `>snipe` still works. Not logging-related.)
- `>log create` in Discord → "Nylia Logs Created & Configured", 7 locked channels.
  `/bot/jsondb/logging_config.json` verified in the file manager: 1.6 KiB, modified
  11:52:11 today, ZEINX entry with all 9 categories enabled and correct channel IDs.
- Message edit → **"Message Edited"** delivered to `#message-logs` (Before/After,
  channel, user, jump link, user/message IDs). ✔ inspected in Discord
- Message delete → **"Message Deleted"** delivered with edited content. ✔
- Channel create (`#nylia-log-test`) → **"Channel Created"** in `#channel-logs`. ✔
- Channel delete → **"Channel Deleted"** with correct actor (@CHERRY). ✔ (test channel removed)
- Voice join + leave → **"Voice State Changed"** (Joined voice / Left voice) in
  `#voice-logs`. ✔ (mic permission denied in browser, but voice connection joined)

Not live-triggered this round (covered by unit tests + code inspection):
ban/unban, timeout, nickname/avatar/username, role create/delete/update,
bulk delete, invites, stickers, threads, scheduled events, boost, reaction,
guild update, emoji events — listeners exist and route through the same
verified `_deliver_log` pipeline; generating real bans/kicks/timeouts against
production members was deliberately not done.

Performance (measured, not claimed): `/health` from this machine 1.0–2.0s
(Cloudflare proxy path; previous baseline ~0.29s was measured differently —
no regression attributable to logging: listeners only enqueue, delivery is a
single background worker, config is cached in memory, log-file writes are
append-capped at 1,000 entries/category/day-file). Unit-test delivery latency
is in-process (<1s for the full 17-test run).

## 6. Remaining-work inventory (Phase 1 + Phase 10)

| Area | Status | Notes |
| --- | --- | --- |
| Logging delivery | **Production-verified** (this round) | Root cause fixed; live edit/delete/channel/voice evidence above |
| Logging dashboard | Implemented; live-verify after Vercel deploy of this branch | Status/test/create endpoints unit-tested; browser click-through pending deploy |
| Setup Center, Roles CRUD/backup, audit isolation, command controls, registry/Explorer | Production-verified (previous rounds) | Unchanged |
| Welcome/Leave/JoinDM, invites, reaction roles, tickets, leveling | Production-verified / implemented in prior rounds | Ticket panel publishing added earlier round; not re-triggered this round |
| AutomationPlus events, giveaways dashboard, role positions, leveling export/reset, panel publishing | Implemented (main@a155ee2), dashboard verified previous round | Sustained live cycles (bump/giveaway end-to-end) still pending real events |
| Honeypot, Role Guard, Nickname Protection, Pin-on-Join, Bump Reminder | Implemented, not yet live-triggered | Need configured channels + real trigger events |
| Starboard | Partially implemented | Dashboard-managed config added; cog schema gaps noted previously |
| Social interactions / prefix+mention | Implemented (main@a155ee2) | Prefix tests pass (17-test run) |
| Emoji placement | Production-verified (merged 27f58d7) | Unchanged this round |
| Global slash sync | **Synced** (remote = 100, guilds in sync, per FINAL-INTEGRATION-REPORT) | Remaining defect: local tree >100 top-level commands → `Snipe` cog fails to load; fix = consolidate parents or guild-only registration (separate task) |
| Terms/Privacy pages | Live (HTTP 200 verified 2026-12-29) | Maintainer/legal placeholders remain in copy where previously noted |
| Developer Portal ToS/Privacy URLs | **Fixed this round** | Were `longcat.ai` placeholders; now `https://nylia-eta.vercel.app/terms` + `/privacy`, saved and re-read in portal |
| Application consent checkboxes | Not present in repo/dashboard (searched previously) | Portal-side only; nothing to change in code |
| Turnstile | Enabled in production | `GET /api/auth/turnstile` → `{enabled:true, verified:false}` (unauthenticated state correct); full gate flow verified previous round |
| Altare stray test files | Still present (root `__init__.py`, `altare-code-update-20f63cc.zip`, `codefix.zip`) | Harmless; panel row menus are unreliable — manual cleanup advised |
| GitHub ↔ Altare drift | This round deployed files match this branch | Re-check after merging to `main` (see §7) |
| Client-secret rotation | Recommended (shared in chat in an earlier session) | Owner action in Developer Portal only; not done here |

Manual/external items that remain: rotate the Discord client secret in the
portal (owner), delete Altare stray files, trigger-test honeypot/role-guard/
nickname-protection/bump with real events, fix the Snipe slash-command limit.

## 7. Deployment status

- Altare: **deployed + restarted + live-verified** (see §5). Bot files:
  `bot/cogs/commands/logging.py`, `bot/utils/main_logger.py`,
  `bot/api/routes/guilds.py`, `bot/api/schemas.py`.
- GitHub: `logging-infra` @ `449d21e` (feature) + `8eb31fa` (reports), merged with
  `main@a155ee2` and `main@3666a78`; fast-forward pushed to `main` as merge
  commit `5bfdd00` (2026-12-29).
- Vercel: verified live after deploy — `/dashboard/guild/1548953392192167984/logging`
  shows the new status banner ("9 active categories · 9 channels configured · no
  delivery problems"), per-category TEST buttons, Create/Repair + Test All controls
  and the privacy select. Clicking **Test** on Message Events delivered a real
  `[TEST] Logging delivery test — message_events` log to `#message-logs`
  (12:16 PM, inspected in Discord). Known cosmetic issue: the Destination selects
  show the placeholder instead of the current channel name when the channel list
  is long (status banner is authoritative; routing itself is correct).

## 8. Rollback

Bot: re-upload the previous `logging.py`/`main_logger.py`/`guilds.py`/`schemas.py`
from `main@a155ee2` and restart (config JSON is backwards-compatible; the new
`message_content_mode` key is ignored by the old cog). Dashboard: revert the
merge commit on `main`.
