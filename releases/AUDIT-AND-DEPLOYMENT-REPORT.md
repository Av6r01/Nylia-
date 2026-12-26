# Nylia — Audit & Deployment Report (2026-12-26)

## Original problems discovered
1. **Slash commands inactive:** deployed Altare copy predated the command-system repair.
   Live log: `Failed to load extension cogs … CommandRegistrationError: The command sync
   is already an existing command or alias` → only 9 prefix commands, 0 slash commands.
2. **Global slash sync exhausted Discord quota:** repeated bulk-overwrite PUTs returned
   `429 code=30034 Max number of daily application command creates has been reached (200)`;
   at fetch time remote global application commands = **0**.
3. **Support invite stale in live env:** Altare `SUPPORT_SERVER` env pointed to an old
   invite (`discord.gg/avrox` in live Help links; repo default was `discord.gg/nylia`).
4. **No public API hostname:** Cloudflare account has no domain zone; Altare allocation
   `:27422` did not reach the API (bound to 8000 inside the container).

## Exact fixes implemented
- Deployed repair commit `af5e95e` files (38 bot `.py` files) to Altare over backup
  `pre-command-fix-2026-12-26`; resilient per-cog loader → **164 cogs loaded**.
- Rewrote slash sync (`bot/CodeX.py`): inventory local tree, fetch/diff remote global,
  guild-sync each guild (fetch-compare, skip if identical), global sync gated by payload
  hash + persisted cooldown state (`bot/db/slash_sync_state.json`); 30034 → retry after
  UTC midnight. Owner `>syncslash` now supports `status|guild|guilds|global` with
  fetch-verification (`bot/cogs/commands/core.py`).
- Converted `snipe` to hybrid command; added hybrid `/info` (Utility cog).
  (`clear`/`purge` group intentionally left prefix-only: it calls `ctx.message.delete()`,
  unsafe in slash context.)
- Support URL: replaced `https://discord.gg/nylia` with
  `https://discord.gg/TWtY6JDnVr` in 259 source files (central default
  `bot/utils/config.py:27`, `bot/lang/lang.en.json` help footer, dashboard fallback in
  `dashboard/components/dashboard/action-buttons.tsx`, env examples, READMEs, banners).
  Config normalizes any `discord.gg/*` env invite to the new official URL.
  Help view gained proper link buttons (Support Server / Invite Me, row 3).
- Domain-free API: startup command now prefixes
  `API_PORT=27422 CORS_ORIGINS=https://nylia-eta.vercel.app`; Altare HTTPS subdomain
  **`nylia-api.go.altare.global`** (Altare subdomain type, Active) reverse-proxies to
  the primary allocation. No Cloudflare Worker/Quick Tunnel needed (stable hostname).
- Vercel env: `NEXT_PUBLIC_API_URL=https://nylia-api.go.altare.global/api/v1`,
  `NEXTAUTH_URL`, `NEXTAUTH_SECRET` (generated), `DISCORD_CLIENT_ID`,
  `NEXT_PUBLIC_DISCORD_CLIENT_ID`, `NEXT_PUBLIC_BRAND_NAME(_WORD)`.

## Slash command registration counts (verified)
- Local (dynamic audit, discord.py 2.7.1): **164 cogs, 382 prefix commands,
  100 top-level app commands (= Discord limit), 212 incl. subcommands, no duplicates.**
- Remote global: **0** at last fetch (30034 daily-create quota; cooldown-gated retry).
- Remote guild (fetch-verified): **100 each** in SHOROT — শরৎ `1362426611680674013`,
  Cherries 🍒 `1410643885889290364`, RENASCENCE `1433023973393694723`,
  ZEINX !! DEV `1548953392192167984`.
- Newly activated: all 100 (previously 0 guild commands). Repaired: `sync` collision
  (Owner cog owns `sync`; Utility uses `syncslash`, no alias). Still unavailable
  globally until daily quota resets; guild commands are live immediately.

## Discord live test results (Edge, ZEINX !! DEV #emoji-pngs)
- `/help` selected from autocomplete (`/help … Nylia`) → executed as interaction →
  help dashboard embed (categories, 799 total / 382 top-level / 100 slash,
  Support Server + Invite Me buttons).
- `/ping` → `System Latency Report` (Bot 109ms, API 425ms).
- `/info` → Bot Info embed (Application ID, 4 servers, latency, support/invite links).
- Prefix `>help` → same dashboard. Support button href verified in DOM:
  `https://discord.gg/TWtY6JDnVr`.

## Altare deployment status
- Server `93e052cb-…` Running, Python 3.14.11, `Loaded 164 cogs`, `Loaded & Online`
  as Nylia#6360 (4 guilds). Backups: `pre-command-fix-2026-12-26` (86.2 MiB),
  `pre-slash-guildsync` (86.6 MiB), both Ready.
- API: `https://nylia-api.go.altare.global/health` → 200 `{"status":"ok"}`;
  CORS preflight from `https://nylia-eta.vercel.app` allowed; authed routes 401
  without Bearer token (correct).

## Cloudflare backend status
- Account inspected: no zones, tunnel `nylia-api` Inactive/0 routes (not used;
  route creation requires a zone). Worker/quick-tunnel investigated and **not used**:
  Altare `go.altare.global` HTTPS subdomain is the stable permanent domain-free
  hostname. No temporary tunnel is depended upon.

## Vercel deployment
- Project `nylia` (root `dashboard/`), production **https://nylia-eta.vercel.app**,
  latest deployment Ready. `/api/auth/providers` 200 with callback
  `https://nylia-eta.vercel.app/api/auth/callback/discord`.

## OAuth status — WORKING (live-tested)
- `NEXTAUTH_URL/SECRET`, `DISCORD_CLIENT_ID`, `NEXT_PUBLIC_DISCORD_CLIENT_ID` set;
  `DISCORD_CLIENT_SECRET` set in Vercel (Production, Secret; value not reproduced).
- Redirect URI `https://nylia-eta.vercel.app/api/auth/callback/discord` was added in
  Discord Developer Portal by the account owner, after which the full flow was tested
  in Edge: site → Discord consent (signed in as `justt_adu`) → Authorize → callback →
  `/dashboard` session created (Manageable: 2, With Bot: 1) → guild page for
  ZEINX !! DEV loaded real API data (22 members, 47 channels, 13 roles, protection
  scores) → Settings page prefix form synced → Logout returned to home signed-out.
- Bot invite link format matches `get_invite_url()` (permissions=8,
  `scope=bot applications.commands`).

## GitHub / packages
- See commit produced with this report (`git log -1`).
- `releases/bot-hosting.zip`, `releases/website-dashboard.zip`,
  `releases/altare-code-update.zip` (regenerated, no `.env`/caches; zips are
  git-ignored by repo convention and kept as local artifacts).

## Remaining blockers
1. Global slash sync pending Discord daily-create quota reset (cooldown in
   `bot/db/slash_sync_state.json`); guild slash commands already live in all 4 guilds.
2. OAuth is complete (see above). Because the client secret was shared in chat during
   setup, rotate it in the portal when convenient and paste the new value into the
   Vercel `DISCORD_CLIENT_SECRET` env var yourself, then redeploy.
3. Test artifacts on Altare to delete manually: `codefix.zip` (root),
   `bot/bot-update.zip`, `bot/hello.zip`, `bot/hello-marker.txt`, stray
   `bot/config.py`, `bot/lang.en.json`, root `CodeX.py` (<250 KiB, harmless).
4. Pre-existing modified SQLite DBs in the working tree were left uncommitted.
