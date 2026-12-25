# Nylia project audit report

## Scope

The uploaded archive was reviewed across the Python Discord bot, its FastAPI dashboard backend, the separate Next.js dashboard, configuration/data files, and bundled SQLite databases. Existing dashboard pages and visual components were retained.

## Repairs applied

- Corrected Pterodactyl entry-point and working-directory handling. The bot now anchors file/database/config paths to the folder containing `CodeX.py` and creates its database directory when needed.
- Fixed SQLite path handling in shared utilities and the dashboard database manager.
- Repaired the empty/legacy birthday JSON file and made birthday JSON reads/writes tolerate empty or old-encoding files.
- Removed unsupported Pycord-only constructor arguments while keeping the declared `discord.py` runtime.
- Cleaned and corrected Python requirements, including the published `discord-ext-menus` version and the Discord voice extras.
- Made Lavalink optional at startup, caught node connection/search errors, and kept an unavailable music service from stopping the other bot features.
- Moved Spotify and GIPHY API credentials out of source code into environment variables; enabled Spotify URL dispatch again.
- Prevented duplicate statistics loops and repeated slash-command sync jobs after Discord reconnects.
- Made optional AI provider configuration safe when no API key is supplied, corrected the DuckDuckGo async search call, and replaced the retired Groq model setting.
- Kept emoji synchronization and Cloudflare tunnel startup disabled by default unless explicitly configured.
- Removed the corrupt, NUL-filled inactive leveling backup file and kept the active leveling implementation.
- Reworked dashboard API requests to use the signed-in Discord OAuth session for both browser and server rendering, and enforced guild Manage Server/Administrator permissions in the backend.
- Removed the public shared API-key dependency from dashboard calls and made user-specific Discord guild fetches non-cacheable.
- Updated Next.js and its ESLint config to 15.5.28, and updated dynamic route parameter handling for Next.js 15. Dashboard visuals and existing pages were retained.
- Added `PTERODACTYL_SETUP.md` with file placement, Startup variables, bot environment settings, and separate dashboard deployment steps.

## Static validation completed

- Python 3.10 grammar parse of every bot Python file.
- JSON and YAML parsing.
- SQLite `PRAGMA integrity_check` for bundled database files.
- TypeScript/TSX syntax parse of dashboard source files.
- Local dashboard import-path review and embedded credential scan.

## Important deployment notes

- Extract the ZIP so `bot/` and `dashboard/` are directly inside `/home/container/` on the Pterodactyl bot server.
- Pterodactyl values: `PY_FILE=bot/CodeX.py`, `REQUIREMENTS_FILE=bot/requirements.txt`, `PY_PACKAGES` blank, `AUTO_UPDATE=0`.
- Copy `bot/.env.example` to `bot/.env`, then set a real Discord bot token, your own owner/admin IDs, and the allocated API port. Configure Lavalink/AI/Spotify/GIPHY/tunnel credentials only for features you use.
- Deploy `dashboard/` as a separate Next.js app and populate `dashboard/.env.example` values in the dashboard host.
- The old Spotify and GIPHY credentials were present in the uploaded source. They have been removed from code; rotate/reissue them before reconfiguring those integrations.

## Verification limitations

This was a static/source audit. A real Discord login, live bot connection, full pip installation, and production Next.js build were not run because the archive did not include runtime credentials and package-network installation was unavailable in the audit environment. Third-party integrations still require valid credentials and reachable services.

## Follow-up implementation completed

- Fixed the Anti-Nuke Pydantic schema import failure caused by undefined forward-reference models.
- Standardized the dashboard and bot on the canonical 25 Anti-Nuke whitelist permissions.
- Added dashboard role whitelist management with role selection, per-permission toggles, grant/revoke-all, removal, and reset controls.
- Added the missing role-whitelist fields to the dashboard TypeScript contract and API mutation payloads.
- Removed duplicate welcome and auto-react route registrations that produced duplicate FastAPI operation IDs.
- Removed sidebar entries for pages that were not implemented, preventing dead navigation links.
- Made the landing page Add to Server action functional through `NEXT_PUBLIC_DISCORD_CLIENT_ID` or `NEXT_PUBLIC_DISCORD_INVITE_URL`.
- Removed Google-hosted `next/font` build-time downloads so the dashboard builds reliably in offline or restricted deployment environments.
- Replaced unsupported landing-page infrastructure claims with descriptions of the features implemented by this project.
- Verified the Python API imports, OpenAPI generation, health endpoints, whitelist schema migration, Python syntax, TypeScript, and production Next.js build.


## Configuration placeholders retained

The bot and dashboard `.env.example` files retain all active environment variables referenced by their source. Owner IDs, Discord/OAuth credentials, Lavalink, webhooks, Cloudflare Tunnel, AI-provider keys, Spotify/GIPHY keys, API URL, and branding values remain as editable placeholders. `WEBHOOK_URL` is retained as a legacy/reference field; current command logging uses `CMD_WEBHOOK_URL`. The former `NEXT_PUBLIC_DASHBOARD_API_KEY` is documented as deprecated rather than enabled, because `NEXT_PUBLIC_*` values are exposed to browser code; dashboard authentication uses the Discord OAuth session instead.


## User-requested environment template preservation

- Restored `bot/.env.example` to the exact field names, grouping, comments, ordering, owner-ID list, and sample values supplied by the user.
- Retained `NEXT_PUBLIC_BRAND_NAME` in the bot sample and in the separate dashboard sample.
- Added a startup guard so Cloudflare Tunnel is skipped when `API_ENABLED=false`; a sample token such as `xxx_xxxx` is also treated as a placeholder and never passed to cloudflared.


## Command-system repair round (2026-12-26)

Root causes confirmed by executing the bot offline (Python 3.13 venv, discord.py 2.7.1):

- **Whole `cogs` extension died from one cog.** `cogs/__init__.py` added ~170 cogs sequentially with no per-cog error handling. The first failure (e.g. `Music` touching `client.loop` before loop binding) aborted `setup()` and discord.py rolled back every already-added cog. Result: only the bot-level commands in `CodeX.py` existed — shown as "No Category", `play`/`h` not found, custom help inactive, 0 slash commands.
- **Duplicate alias killed the Owner cog.** `Utility.syncslash` alias `sync` collided with Owner's primary `sync` command (`CommandRegistrationError`), losing all owner/team commands. Alias removed.
- **Plain chat logged as errors.** No-prefix users/owners get an empty prefix, so every message is parsed as a command; unknown words raise `CommandNotFound`. The Errors cog listener could not stop discord.py's default "Ignoring exception in command None" print. `nylia.on_command_error` now swallows `CommandNotFound` at Bot level; genuine errors still print tracebacks and still get cog replies.
- **Fragile loop access.** 38 `*.loop.create_task` sites (mostly cog `__init__`s) replaced with `asyncio.get_running_loop().create_task(...)`.
- **Help categories.** CodeX.py bot-level commands moved into `Utility` and `Webhooks` cogs (`bot/cogs/commands/core.py`); help module tables corrected to real cog names (incl. the `_Nylia/*` cogs) and a Webhooks category added, so no loaded cog is missing from help and no "No Category" group remains.
- **Empty stored prefix guard.** A guild prefix stored as `""` now falls back to `>` instead of making every user no-prefix.
- **Dashboard build.** `pnpm-workspace.yaml` `allowBuilds.unrs-resolver: true` (pnpm 11 ignores the old `package.json` field; this also broke fresh installs). Added `dashboard/vercel.json` (Next.js, pnpm install/build).

Verified offline after fixes: extension loads 164 cogs, 756 commands, 98 slash commands registered, no duplicate names/aliases, `help`/`h`/`play`/`ping` resolve, prefix variants (guild/DM/mention/no-prefix/empty-guard) correct, FastAPI `/health` 200 and authenticated endpoints 200 with a trusted key, Next.js production build + lint pass and pages serve 200 locally. Live Discord login/slash execution and live hosting deployment were not verified in this environment (no credentials/browser session available); see deployment notes in the final report.

**Secret hygiene:** the previously built `bot-hosting.zip` / `website-dashboard.zip` contained real `.env` files. Rebuilt archives exclude `.env`; rotate any credentials that were in shared copies of the old archives.

## Low-disk installation follow-up

- Removed unused NumPy import/dependency from the standard install.
- Moved the optional Google Generative AI SDK to `bot/requirements-ai.txt`; this prevents its `grpcio` wheel from being downloaded for every normal bot installation. Gemini methods now report how to enable the optional dependency.
- Removed `pycloudflared` from core requirements; the Cloudflare tunnel helper installs it without pip cache only when the API and tunnel are intentionally enabled.
- Added `.pip/pip.conf` to disable pip caching, version checks, and bytecode compilation for the standard Pterodactyl startup.
- Added `bot/start.sh` for hosts that allow a custom startup command; it clears only pip's disposable cache and installs core requirements without upgrading all packages on every restart.
- The project archive contains no Dockerfile, docker-compose file, Docker directory, image, or container build instructions. Pterodactyl's daemon still uses Docker internally to run every server; that platform-level image pull cannot be removed from a user project ZIP.
