# Nylia — Management, Emoji, Prefix, Social, Ranking & Performance Completion Report (2026-12-29)

## Initial production baseline (verified, not assumed)
- GitHub `main` @ `21332fd` (clean except pre-existing SQLite DBs); branches: `emoji-placement` (merged), `fork/emoji-audit-complete` (parallel duplicate restoration, left untouched).
- Live API (`nylia-api.go.altare.global`): health 200; `/bot/info` 901 raw commands, 165 cogs, 4 guilds.
- Live registry recount: **801 unique commands** (not 799/901), 214 slash-available, **100 top-level**, 418 subcommands, 338 aliases, 1 hidden, 66 owner-only. The "901" figure is the un-deduplicated bot counter.
- Emoji migration from the previous round was present in `main` (162 replacements) but help-category icons and cog `help_custom` icons still contained wrong/duplicate entries (below).
- Altare running the merged emoji code; Vercel production from `21332fd`.

## Feature audit (status after this pass)
| Area | Status |
|---|---|
| Setup Center / Roles / Audit isolation / Turnstile / multi-page site | Fully implemented, production-verified (previous rounds; preserved) |
| Emoji registry + fallbacks + validator | Fully implemented (`validate_emoji_registry()` clean, tests pass) |
| Help category icons | **Fixed this pass** (17 categories in Discord help + 3 cog help_customs + 3 dashboard icons) |
| Prefix/mention system | Implemented; live-verified (see below); unit tests added |
| Social interactions | **Completed this pass**: 11 commands added in fun.py, GIF upgrade in socialrp.py, dashboard page wired to enforced command-controls |
| Ranking/Leveling | Implemented in cog; **dashboard completion this pass** (API + form expose ignored channels/roles, level message, DM toggle, role rewards; export/reset already existed) |
| Performance | Measured before/after (below); registry bytes-cache + leveling TTL cache |

## Emoji placement corrections (before → after)
Discord help (`bot/cogs/commands/help.py` MAIN_MODULES/EXTRA_MODULES), all static unless noted:
| Category | Before | After (asset / constant usage) |
|---|---|---|
| Automoderation | zbot (robot) | guard shield (`<:guard:1586635661035704355>`) |
| Moderation | zsowrd (sword) | mod shield (`<:mod:1586635759958368326>`) |
| Webhooks | 🪝 unicode | link (`<:link:1586635714559352903>`) |
| Server | zwifi (wifi) | server (`<:server:1586635844750409799>`) |
| Roles | starr (duplicate) | tag (`<:tag:1586635893324648540>`) |
| Welcomer | zseed (seed) | handshake (`<:handshake:1586635670099726356>`) |
| Giveaway | ztada (party-face) | reward/gift (`<:reward:1586635824693383353>`) |
| Logging | zcast (cast) | index/list (`<:index:1586636292131790900>`) |
| Verification | zyroxthunder (lightning) | check (`<:check:1586635559592263791>`) |
| Fun | zrocket (duplicate of Autoreact) | emote animated (`<a:emote:1586636120475832485>`) |
| Premium | 💎 unicode | crown (`<:crown:1586635606858145812>`) |
| Economy | 💰 unicode | **nylia_coin newly uploaded** (`<:nylia_coin:1587098917466546277>`, curated `coin.png`) |
| Social | 💞 unicode | zpeople (`<:zpeople:1586636752657842387>`) |
| Starboard | ⭐ unicode | star (`<:star:1586635867017969844>`) |
| InviteTracker | zpeople (duplicate of Social) | invite (`<:invite:1586635678811291690>`) |
| Vanityroles | starr (duplicate) | new/sparkle (`<:new:1586636401481482292>`) |
| Birthday | zcircle | tadaa animated (`<a:tadaa:1586636554531639497>`) |

Cog `help_custom` fixes: welcomer SEED→HANDSHAKE, giveaway ZTADA→ICON_REWARD, automod ZBOT→ICON_GUARD.
Dashboard: Anti-Nuke tab Sword→ShieldAlert, Welcomer/Welcome icons→PartyPopper.
Kept correct: Security (zSafe shield-check), Leveling (zlevelup), Ticket, Music, Games, Counting, Booster, Sticky, Encryption. Fallback behaviour unchanged (`get_*_emoji` → Unicode fallbacks; validator + tests).

## Prefix & mention (verified)
- Authoritative path: `bot/core/nylia.py:get_prefix` (per-guild DB `prefixes` table via `getConfig`, in-memory cache invalidated by the prefix command and by the dashboard API `guilds.py` PATCH; `when_mentioned_or` covers `<@id>` and `<@!id>`; no-prefix users from `np.db` cache + owners get the empty prefix).
- Mention-only intro (`bot/cogs/events/mention.py`): bot mentioned + single-token message → intro card showing the guild's configured prefix and `>help` hint. **Live-tested**: `@Nylia` alone → intro card with correct prefix `>`; `@Nylia ping` → pong/latency embed, no duplicate intro.
- Tests: `bot/tests/test_prefix.py` (both mention formats, mention-only condition, unrelated mentions) — pass.
- DM prefix remains the default `>` by design (guild prefixes are guild-scoped).

## Social Interactions (completed)
Existing (verified in registry): kiss, hug, cuddle, snuggle, handhold, highfive, pat, wave, boop, slap, tickle, nom, stare, blush, pout, shrug, smug, wag, spank, cookie/pray/curse (socialrp/fun).
Added in `bot/cogs/commands/fun.py` (same GIF provider pattern — otakugifs.xyz, then nekos.best, 5s timeouts, curated CDN fallbacks now actually used): **poke, punch, bite, lick, hold** (handhold GIFs), **cry, dance, laugh** (self actions), **kill, stab, bully** (playful fictional, non-graphic text embeds — no provider endpoint exists; no graphic media used). `greet` already exists as the welcome greet group.
socialrp.py actions (wave/handhold/highfive/snuggle) upgraded from text-only to GIF embeds when a provider matches.
Dashboard: new `/dashboard/guild/{id}/social` page — per-command enable/cooldown/allowed-roles/allowed-channels + group enable/disable + reset, all persisted via the existing command-controls API and enforced bot-side. **Live-tested in production**: set `wave` cooldown 7s → saved ("Restricted · updated by …"), then Reset → cleared.

## Ranking / Leveling (completed dashboard)
Cog already had `leveling_settings` (enabled, xp_per_message, cooldown, channel, level_message, thumbnail, dm_level_up), `level_rewards`/`level_roles`, `leveling_blacklist`, XP persistence in `user_xp`, and rank/level/leaderboard commands. This pass exposed them in the API (`GET/PATCH /guilds/{id}/leveling` now includes level_message, thumbnail_enabled, dm_level_up, ignored_channels/roles, level_role_rewards; rewards written to both reward tables the cog reads) and in the dashboard form (message template, DM toggle, ignored channel/role ID lists, role-reward editor). Export/reset (confirm-gated, audited) already existed and is preserved. Verified live: production leveling page renders all new sections for ZEINX !! DEV and loads real config.

## Performance (measured, with confounder noted)
Method: 25 sequential curl requests per endpoint, median (p50) and p95.
| Endpoint | Before (2026-12-28) | After (2026-12-29) |
|---|---|---|
| /health (unchanged code) | p50 325ms | p50 652ms |
| /api/v1/bot/info | p50 314ms | p50 643ms |
| /api/v1/bot/commands | p50 680ms (553KB; 52KB gz) | p50 1663ms (560KB; 52KB gz) |
The unchanged /health floor doubled between measurements (Altare/Cloudflare proxy variance by time of day), so absolute wall-clock comparisons are confounded; bot-reported gateway latency stayed ~107–113ms in both periods (/ping live: 113ms). Structural improvements shipped: registry endpoint now serves cached serialized bytes (no 560KB re-serialization per hit, 30s TTL retained), and leveling settings are cached 10s in-memory (removes a DB round-trip from every XP-bearing message; cog reads settings fresh per message otherwise).

## Tests executed
- `python -m unittest discover -s bot/tests` → **8 tests OK** (emoji registry validity, sword ban/kick regression, fallback lookups, prefix/mention formats).
- `py_compile` across all changed bot files → OK; cog imports (ticket, securityplus, apply, j2c, socialrp, fun, leveling) → OK (local import run).
- Dashboard `pnpm build` → OK (after fixing one type error).
- Ollama/other suites: repo has no other test suite.

## Live verification (actual, 2026-12-29, ZEINX !! DEV #emoji-pngs)
- `>help` — new category icons render (Main: shield/guard/mod/link/server/tag/handshake/gift/list/check; Extra: crown/coin/people/star/sparkle).
- `@Nylia` (mention-only) → intro card with correct prefix. `@Nylia ping` → latency embed.
- `>poke @Nylia` → GIF embed. `>cry` → GIF embed. `>kill @Nylia` → playful fictional embed.
- Production dashboard: Turnstile gate passed (single checkbox → Success), Social page save+reset cycle verified, Leveling page new sections render with real data, sidebar includes Social Interactions.
- Altare restart logs: `Loaded & Online`, 164 cogs (Snipe fails on the pre-existing global top-level limit of 100 — prefix command still works; remote global = 100 in sync, all 4 guilds in sync), prefix commands 383→394 (+11 new social), IconSync 184 app emojis.

## Deployment
- GitHub `main`: `a155ee2` (this feature set) + this report commit; DB files excluded.
- Altare: 11 changed bot files deployed (timestamps/sizes verified on server), bot restarted healthy, API :27422 health 200.
- Vercel: Production deployment `a155ee2` Ready; site 200.

## Remaining limitations
- Snipe cog startup failure on the 100 top-level slash-command limit (pre-existing; needs command consolidation or guild-scoped overflow registration).
- `greet` as a social *action* remains the welcome greet group (name taken; no duplicate created).
- kill/stab/bully intentionally have no GIF (no suitable provider endpoint; non-graphic text embeds).
- Leveling cache TTL is 10s: dashboard leveling changes apply within ~10s, not instantly.
- Perf wall-clock at deploy time was dominated by a doubled proxy floor; re-measure at a quieter hour for a clean before/after.
