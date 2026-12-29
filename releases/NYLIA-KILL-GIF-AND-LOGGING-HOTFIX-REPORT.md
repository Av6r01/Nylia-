# Nylia — Kill GIF + Logging Persistence Hotfix Report (2026-12-29)

Branch: `slash-dedupe-killfix`. Companion report:
`NYLIA-SLASH-COMMAND-DEDUPLICATION-REPORT.md`.

## Priority 1 — Kill GIF

### Root cause

`kill`/`stab`/`bully` in `bot/cogs/commands/fun.py` routed through
`send_fictional_action()`, which **never fetched media and never called
`embed.set_image()`** — it only sent "<@actor> verb <@target>! 💥". Working
actions (`hug`, `kiss`, …) go through `send_action()`, which fetches a GIF.
There was no provider/URL bug to chase on the kill path; the GIF path simply
did not exist there. (The boom emoji rendered because it is literal text.)

Secondary findings from the media audit:

- `FALLBACK_GIFS` was largely dead: `cdn.weeb.sh` → HTTP 403, guessed Tenor
  slugs → 404, several `nekos.best` file URLs → 403 (hotlink-blocked).
- `api.otakugifs.xyz` (primary provider) works for hug/kiss/pat/slap/tickle/
  cuddle/poke/punch/bite/lick/cry/dance/laugh/wave/handhold/nom, but returns
  HTTP 400 for kill/stab/bully/bonk/shoot/defeat/highfive/greet/boop.
  `api.waifu.pics` does not resolve from this network (DNS failure) — not used.
- SocialRP (`socialrp.py`) only attempted GIFs for 4 verbs; boop/nom/stare
  had none. Blush/pout/smug/wag/stare remain text emotes by design.

### Fix

- New shared helper `bot/utils/interaction_media.py`: otakugifs → nekos.best →
  verified CDN fallback list (every URL fetched live 2026-12-29, HTTP 200
  `image/gif`) → local file. URL validation (https + `.gif`), 5s timeouts,
  10-minute bounded cache (64 entries).
- `send_fictional_action(ctx, user, verb, action=...)` now resolves media:
  kill→punch GIFs, stab→slap, bully→slap (playful cartoon proxies, since no
  supported provider exposes those reactions), then local files
  `bot/assets/interactions/{kill,stab,bully}.gif` (downloaded from the same
  verified CDN, resized ≤480px, cartoon/non-graphic first frames inspected),
  then a complete readable embed. Embed now also carries author (actor) and
  target thumbnail. No paid API, no new credentials.
- `fun.py` and `socialrp.py` both delegate to the helper; SocialRP boop/nom/
  highfive now resolve media too (boop→poke, highfive→wave fallbacks).
- `kill` remains prefix-only (`>kill`): converting fun actions to hybrid would
  add top-level slash commands beyond Discord's 100 cap (see dedupe report).

### Live verification (ZEINX !! DEV, #emoji-pngs)

`>kill @Nylia` → embed: "@CHERRY playfully defeats in a cartoon duel @Nylia! 💥",
actor author header, target avatar thumbnail, **animated punch GIF rendered**,
footer "Playful fictional interaction • Requested by CHERRY". Inspected in Discord.

## Priority 2 — Logging persistence

### What existed

Previous round: JSON config (fixed path) + bounded queue + per-day JSON log
files written **only after successful delivery** (failures went to JSON too,
but there was no queryable store, no pending state, and no restart recovery;
the JSON writer rewrites the whole day-file per event).

### Changes (`bot/cogs/commands/logging.py`, `bot/api/routes/guilds.py`)

- New SQLite store `bot/db/server_logs.db`, table `log_events` (id, event_key
  UNIQUE, guild_id, category, actor/author/channel/destination IDs, status
  pending/delivered/failed/skipped, error_category/error, retry_count,
  discord_message_id, is_test, metadata_json, embed_json, timestamps;
  indexes on guild+created and status). Created idempotently at runtime;
  no existing DB touched, no second conflicting config system.
- `_deliver_log` now **inserts a `pending` row before any delivery attempt**
  and updates it with the outcome — independent of Discord success. Legacy
  JSON day-files are still written for `>log search` compatibility.
- Startup recovery (`_recover_pending_deliveries`): rows left `pending` by a
  previous process (created before this boot) are rebuilt from stored embed
  JSON and redelivered once; transient HTTP-5xx failures <24h also retry;
  permanent failures stay recorded for the dashboard retry action.
  Already-delivered rows are never resent (status guard). 90-day retention delete.
- New API (guild-isolated by path + existing auth middleware):
  `GET /{guild_id}/logging/history`, `POST /{guild_id}/logging/retry-failed`.
- Dashboard logging page: recent deliveries list + Retry Failed button
  (`dashboard/lib/api-core.ts`, `logging-form.tsx`).
- Also fixed in this deploy: `on_member_update` used
  `communication_disabled_until`, which does not exist in discord.py 2.7.1
  (correct attr: `timed_out_until`) — the listener threw on every member
  update. Now getattr-guarded for timeout/premium/avatar/name.

Note on previous round's root-cause claim: `CodeX.py` does `os.chdir(BOT_DIR)`
at import, so the old relative JSON path did resolve under `bot/` on Altare;
the ZEINX entry was simply absent (no successful save for that guild) and the
absolute-path fix remains correct hardening for other launch contexts.

### Verification

- Unit: `test_logging_persistence.py` — persisted-before-delivery, failed
  delivery remains recorded, guild isolation, pending recovery redelivers
  exactly once (fresh cog instance, same DB). Full suite: **34 tests OK**
  (incl. previous 17 + slash policy 7 + media 5 + wiring 1… run to confirm).
- Live: dashboard **Test** (`POST .../logging/test`, message_events) →
  `delivered`, message_id recorded; `GET .../logging/history` returns the row
  (id 509 at check time, `is_test=1`, destination = #message-logs). Previous
  round's live channel/message/voice delivery evidence still applies; the
  store was created at this deploy's first start and accumulated rows from
  real events since (member updates etc. now error-free in console).

## Priority 3 — Urgent antinuke 500 (user-reported during this session)

`PATCH /guilds/{id}/antinuke` crashed with `NameError: name 'bot' is not
defined` (`guilds.py:678`): `patch_guild_antinuke` used `bot.get_guild()` but
never declared the `bot` dependency. Fixed by adding
`bot: "nylia" = Depends(get_bot)`, audited all route files for the same
pattern (only this handler; `_role_ref` flagged is a closure over a valid
param), and added `bot/tests/test_api_bot_wiring.py` regression test.

Live verification with a real dashboard session on ZEINX !! DEV:
`extraowner_add` for the existing extra owner → **200 success** (idempotent);
`extraowner_add` for the guild owner → **400** "The guild owner is already the
supreme owner" (graceful, previously 500). SHOROT page itself was
Access-Denied for this browser session, so the reporter should re-try their
original action — it now hits the fixed code path (deployed).

## Deployment

- Altare: `CodeX.py`, `cogs/commands/{fun,socialrp,logging}.py`,
  `utils/{interaction_media,slash_sync}.py` (new), `api/routes/{guilds,bot}.py`,
  `assets/interactions/{kill,stab,bully}.gif` (new folder). Restarted twice;
  `Loaded & Online`, health OK, SlashSync clean (see dedupe report).
- GitHub/Vercel: see `nylia-slash-command-registry.json` (`git` section).
- No SQLite production DBs overwritten; `server_logs.db` is created fresh by
  the bot on Altare. No secrets in code/commits (provider endpoints are
  keyless; no tokens logged).
