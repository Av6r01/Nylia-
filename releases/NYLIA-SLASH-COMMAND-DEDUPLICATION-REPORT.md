# Nylia — Slash Command Deduplication Report (2026-12-29)

Branch: `slash-dedupe-killfix` (from `main@146657a`). Companion hotfix report:
`NYLIA-KILL-GIF-AND-LOGGING-HOTFIX-REPORT.md`.

## Root cause (verified against live Discord registry)

`bot/CodeX.py:on_ready` ran a guild-first sync on every startup:
`client.tree.copy_global_to(guild=guild)` + `tree.sync(guild=guild)` for every
guild. Discord therefore held the **same 100 CHAT_INPUT commands twice** —
once global, once per guild — and the picker showed duplicates for every command.

Remote inventory before cleanup (fetched live, application `1552382272563576912`,
bot user `Nylia#6360` = same ID, so no wrong-application issue):

| Scope | Count | Types |
| --- | --- | --- |
| Global | 100 | 100×CHAT_INPUT |
| SHOROT `1362426611680674013` | 100 | identical names/descriptions/options to global (0 diffs) |
| Cherries `1410643885889290364` | 100 | identical |
| RENASCENCE `1433023973393694723` | 100 | identical |
| ZEINX !! DEV `1548953392192167984` | 100 | identical |

Local tree: 100 top-level app commands (214 slash entries incl. subcommands,
812 total commands). The only local top-level hybrid command missing from the
tree is `snipe` — its cog fails `CommandLimitReached` (101st top-level).

## Canonical strategy (policy)

**Global is the canonical production registry.** The existing remote global set
(all 100) is preserved untouched as canonical — no bulk overwrite, no re-create,
no quota burn. Guild scopes must stay empty of global names. The single
documented guild-only overflow exception is `snipe` (`GUILD_ONLY_OVERFLOW` in
`bot/utils/slash_sync.py`); it is not registered anywhere today because its cog
cannot load into the full global tree (prefix alternatives in other cogs carry
the feature; consolidating top-level parents to free a global slot is the
follow-up, not a silent restructure).

Capacity after cleanup: Global 100/100 CHAT_INPUT (full), 0/15 USER, 0/15 MESSAGE;
each guild 0/100 (empty). No slots were invented: the only genuinely missing
top-level command is `snipe` (above). Priority candidates from the brief
(help/ping/info/avatar/invite/support/moderation/logging/social/ranking/economy/
security) already exist as global tops or subcommands in the 214-entry slash
registry — verified against the live registry, none needed adding.

## Cleanup performed

1. Full before-manifest fetched and backed up (local `remote_slash_manifest_before.json`;
   bot-side `db/slash_remote_manifest_<ts>.json` written before mutations).
2. New authoritative controller (`bot/utils/slash_sync.py`, called once from
   `on_ready`) deleted guild duplicates target-by-target. Discord's per-route
   rate limit made this ~9/min, so after 75 verified deletions the remaining
   guild scopes were cleared with **one bulk-empty PUT per guild** under the
   verified-manifest conditions (every guild registration proven an exact
   global duplicate; all type-1; global scope untouched). 400 registrations removed.
3. Verified after: global = 100, every guild = 0.
4. Restarted the bot twice: sync now logs
   `Global registry already matches local tree; skipping global sync` and
   `no duplicates, already clean` for all 4 guilds — duplicates do not return,
   and routine restarts perform **zero writes** (payload-hash gate prevents
   quota burn; 30034/429 cooldown handling retained from the previous controller).

Removed remote IDs: all 400 guild registration IDs are recorded in the
before-manifest (`remote_slash_manifest_before.json`) and in
`db/slash_remote_manifest_*.json` on Altare; per-guild examples are in the
bot console `[SlashSync]` deletion lines. Global command IDs were preserved
(bulk sync matched by name/type; verified count + picker behaviour below).

## Sync architecture changes

- `bot/utils/slash_sync.py` (new): single controller — local inventory +
  duplicate detection, remote fetch, manifest backup, payload-hash-gated
  global sync (targeted no-op when unchanged), targeted guild DELETEs via
  `http.delete_guild_command`, 5-minute state-file run lock, persisted
  `last_success_at`/counts/errors in `db/slash_sync_state.json`.
- `bot/CodeX.py`: old `copy_global_to` guild-sync block replaced by one call
  to the controller. No other sync callers exist (searched); emoji `run_sync`
  is unrelated and remains.
- `bot/api/routes/bot.py`: registry response gains additive `scope_policy`
  field (canonical scope, overflow list, local duplicates).

## Tests

- `bot/tests/test_slash_policy.py`: cleanup planner (duplicates deleted,
  overflow kept, stale deleted), local duplicate detection, payload equality,
  capacity guard. All pass (33-test full suite OK).

## Discord client verification (live, ZEINX !! DEV)

- Picker search `/ping`: exactly **one** Nylia entry (other `/ping` rows are
  different bots: allinone/Luxo/Noctaly/spite).
- Executed Nylia `/ping` from that single entry → System Latency Report OK.
- After two restarts: remote guild scopes still 0, global still 100.

## Remaining limitations

- `snipe` slash remains unavailable (101st top-level; cog fails global limit).
  Freeing a slot needs parent consolidation (separate task, by design not forced here).
- Global CHAT_INPUT is full (100/100); new top-level slash commands must replace,
  group under a parent, or use the documented guild-only overflow list.
- Client-side picker caching may show stale guild entries briefly after deletion
  (Discord propagates guild command deletions quickly; verified live here).
