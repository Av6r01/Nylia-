# Nylia — Full System QA and Completion Report

Date: 2027-01-01 · Baseline: `dee9aa5` (812-command live registry, 2026-12-29) ·
Final code state: `main@31f3ea3` + scheduling `2d1805b` (785-command registry)

## Method

- Baseline backup `backup/pre-qa-2026-12-29`; 1,226 tracked files SHA-256 manifest.
- Test guild ZEINX !! DEV (`1548953392192167984`); disposable QA category/channels/roles only.
- Every baseline command invoked live in Discord (prefix batches via Edge) with results read
  back through the Discord API (`assign_results.py`): **867 recorded invocations**.
- Dashboard: 34 guild-module GET endpoints + idempotent PATCH saves swept in ZEINX;
  role CRUD, command-controls, giveaway/partnership/vanity/ticket/RR flows exercised live.
- Auth/security/logging verified live in earlier rounds (guild isolation, owner/extra-owner,
  logging delivery + SQLite recovery, honeypot/nickname/role-guard configured; owner-exempt
  paths verified; non-owner trigger paths blocked by single-identity test account).
- Jishaku/remote-code and identity-mutating owner commands were **never** executed.

## Results (baseline 812)

| Status | Count | Meaning |
|---|---|---|
| responded | 667 | Bot replied (text, embed, or image-only) |
| no_reply | 47 | Sent, no bot reply observed that run (incl. stub groups before their fix and correctly-silent owner-gated commands for the non-bot-owner test account) |
| pending | 98 | Not reached: 66 owner-only (identity-gated), destructive/hierarchy-blocked cycles, music at the time the Lavalink node was down |

Per-command detail: `releases/nylia-every-command-test-results.json`.
Dashboard coverage: `releases/nylia-full-dashboard-coverage.json` (45 routes; 26 individually
API-verified in the sweep, rest route-exists).

## Bugs found by QA and fixed

1. 28 `__X__` help-group stubs had empty callbacks (silent) → initially given help callbacks;
   superseded by `30189db` which deliberately unregisters them (cleaner registry; Help sections
   still render via `help_custom()`). Live Altare aligned to main on 2027-01-01 (registry 785).
2. Literal placeholders: `{BRAND_NAME}` in `lock.py` and AI default prompt, `{TICK}/{CROSS}` in
   `userinfo` — all fixed and live-verified (`>lock` title, `>userinfo` tick).
3. Tickets API wrote non-existent `staff_roles` column → switched to JSON `staff_role_ids`
   (+ publish persistence guard). Live-verified: PATCH 200.
4. Dashboard SSR "Access Denied" flakiness → Discord token refresh (`offline_access`, jwt
   rotation), bot-API fallback verification in the guild layout, dead-token redirect to
   re-login. Verified in-browser 2027-01-01 (guild pages load).
5. RR panel create crashed on `int(Permissions)` → `.value` conversion + regression test.
6. Embed publish crashed on removed `discord.Embed.Empty` → None icons; template saving wiped
   variable-only field values → variables preserved without context. Both regression-tested.
7. Persistent RR views didn't register after restart (guild cache not ready in `cog_load`)
   → register without guild + re-register on `on_ready`. Verified post-restart click.

## Live verification (2026-12-31 – 2027-01-01)

- RR button/select/reaction panels: publish from dashboard API, real Discord clicks toggling
  roles on/off, exclusive/diff behavior, assignment logs, post-restart persistence. PASS.
- Embed builder: welcome template published with substituted variables; custom template CRUD;
  **scheduled publication** delivered at the scheduled time (status `sent`, message recorded).
- Music: qa-voice join, `>play` YouTube URL → playing with controls, pause/resume/stop PASS
  (after Altare env switched to Jirayu `443`/TLS; previously "Music service unavailable").
- Slash: global 100 preserved, guild scopes clean, restart-idempotent sync (verified repeatedly).
- Cleanup: all QA panels/roles/templates/test messages created in this round deleted afterwards.

## Known limitations (current)

- 66 owner-only commands remain identity-gated (test account is guild owner, not bot owner);
  jishaku remote-code commands intentionally never executed in QA.
- Lavalink: single env-configured node (Jirayu-primary, live). Multi-node requires a config
  store beyond env vars; diagnostics endpoint reports per-stage health for the configured node.
- `snipe` remains the documented slash-overflow exception (101st top-level; prefix works).
- Embed scheduling uses a 20s polling loop in the Embed cog (same pattern as giveaways);
  schedules persist in SQLite and survive restarts.
