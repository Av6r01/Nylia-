# Nylia Double-Underscore (`__`) Cleanup Report (2026-12-29)

## Scope scanned
- All 242 Python files under `bot/` (commands, cogs, events, utils, api), plus dashboard `*.ts`/`*.tsx` (0 suspicious lines).
- Method: line scan for `__`, then removal of legitimate Python dunder identifiers (`__\w+__`) to isolate suspicious lines (75 initially).

## User-facing occurrences found and removed: 56 lines in 21 files
Patterns removed (bold `**…**` kept where present):
- `__**Heading**__` → `**Heading**` (antinuke, automod rules, customrole, nightmode, np, topcheck, welcome, Nylia docstrings in automod/extra/server/voice/nickname)
- `**__Heading__**` → `**Heading**` (extra, general, nickname help texts)
- `__Plain Title__` → `Plain Title` (anti_wl/anti_unwl titles, emergency, extraown, on_guild field names, joindm docstring)
- `___Type …help…___` → plain text (events/mention.py ×2)

Files: `bot/cogs/commands/{antinuke,anti_unwl,anti_wl,automod,customrole,emergency,extra,extraown,general,nightmode,np,welcome}.py`, `bot/cogs/Nylia/{automod,extra,joindm,nickname,server,voice}.py`, `bot/cogs/events/{mention,on_guild}.py`, `bot/cogs/moderation/topcheck.py`. No shared formatting utility generated these — they were hardcoded per command, so each site was fixed directly (56 lines, 61 insertions/deletions incl. trailing-newline normalisation).

## Legitimate occurrences preserved (19 suspicious lines after cleanup, all explained)
- `bot/cogs/commands/extra.py` (14 lines): internal group function `__list_` and its `@__list_.command(...)` decorators — Python identifier (name-mangled method), never rendered.
- `bot/cogs/Nylia/booster.py` + `bot/cogs/__init__.py` + `bot/cogs/commands/help.py`: cog class literally named `__boost` (definition, import, registry list, help cog-name key). Renaming would be a functional change; not user-facing.
- `bot/utils/emoji.py`: `MAX__A` constant and the Discord emoji name `max__a` — required identifiers.
- All other `__` in the codebase (1,722 total occurrences) are Python dunders/identifiers (`__init__`, `__name__`, `__file__`, `__main__`, `__dict__`, `__pycache__` paths, etc.) or identifier substrings — untouched.

## Verification
- Re-scan after patch: only the 19 legitimate lines above remain suspicious; zero user-facing `__` patterns left.
- `py_compile` on all 21 changed files: OK.
- Test suite: `python -m unittest discover -s bot/tests` → 34 tests OK (repo suite at this commit includes parallel-session tests).
- Dashboard scan (`*.ts`/`*.tsx`): 0 suspicious lines.
- Live Discord (ZEINX !! DEV `#emoji-pngs`, 2026-12-29):
  - `>serverinfo` embed: headings render clean ("General Stats", "Emoji Info", "Boost Status", "Server Roles [16]") — no `__`.
  - `@Nylia` mention-only intro: "Type >help for more information." — no `___`.
  - Page DOM check: total literal `__` occurrences in the visible channel = **0**.
- Altare restart logs after deploy: Loaded & Online, 164 cogs (Snipe pre-existing global-limit failure unchanged), IconSync 0 uploaded, SlashSync all guilds clean.

## Commit / deployment
- GitHub `main`: `78c851e` (cleanup) on top of `ba43279` (emoji/sync/logging fixes) — pushed.
- Altare: 21 changed files deployed (timestamps verified), bot restarted healthy, API :27422 health 200.
- Vercel: no dashboard code changed (dashboard scan was clean); production unchanged from `a155ee2`.

---

## UPDATE — Second pass (2026-12-30): why the first cleanup missed live Help, and the complete fix

### Why the previous cleanup failed
1. **Scanner blind spot (root cause):** the first scan classified every `__word__` match as a legitimate Python dunder and removed it *before* looking for user-facing patterns. That hid (a) 27–28 stub help groups literally registered as Discord commands named `__Moderation__`, `__AI__`, `__Music__`, … whose `qualified_name` is rendered verbatim by Help (`bot/cogs/commands/help.py:469` prints `` `{prefix}{cmd.qualified_name}` ``), and (b) `**__About__**`-style literals in `extra.py` / `on_guild.py` / `autorole.py` / `status.py`.
2. **Deployment verification gaps:** one Nylia stub (`voice.py`) silently failed to overwrite on Altare under upload throttling (dialog closed without applying), so `__Voice__` survived the restart; and verification relied on a single channel DOM snapshot instead of walking the Help components.

### Newly discovered sources (all fixed)
- **28 stub group commands** in `bot/cogs/Nylia/*.py` defined as `async def __Xxx__` + `@commands.group()` — docstring-only help placeholders with no subcommands and no behaviour. Fix: decorator removed, function renamed `_help_stub_<name>`; `help_custom()` untouched, Help category pages now list only the real commands from the other cogs named in each `MODULE_DATA` entry (verified per-category counts). Registry: 812 → **785** unique commands, **0** names/descriptions/aliases containing `__`.
- **18 literals** (`**__UTC__**`, `**__About__**`, `__Extra__`, `__Humans__`, `__Activity__:` …) in `bot/cogs/commands/extra.py`, `bot/cogs/commands/autorole.py`, `bot/cogs/commands/status.py`, `bot/cogs/events/on_guild.py` — found via AST string-literal scan (multiline-aware), cleaned to `**About**` / `About` / `Activity:` forms.

### Regression test (permanent)
`bot/tests/test_no_dunder_format.py`: AST-scans every string literal in `bot/` for `__**…__` / `**__…__**` / `___…___` / `__Capitalized__` patterns and fails on any `@commands.group/command` registration whose default name contains `__`, with an explicit allowlist for legitimate values (`__main__`, `__pycache__`, introspection strings, `__boost` key, `max__a` emoji name). Suite now **36 tests OK**.

### Verification this pass
- Source: AST literal scan clean except allowlisted legit values; registry (live API) 785 commands, 0 with `__` in name/description/aliases.
- Offline render audit: invoked the real `HelpView.get_module_embed` / `get_slash_embed` / `get_home_embed` for **all 32 modules / 98 pages** (registry-backed fake bot) — **0 issues**. Machine-readable inventory: `releases/nylia-user-facing-formatting-coverage.json` (785 entries).
- Live Discord (ZEINX !! DEV `#emoji-pngs`, this pass): Help home; categories Moderation, Automoderation, Music, Webhooks, Utility, Server, Roles, Voice, Logging, Ticket, Security pages (via dropdowns); Slash Commands button + Next pagination (page 2/10); individual pages `>help ban`, `>help greet`, `>help premium`, `>help starboard`, `>help hug`; `>serverinfo`; mention-only intro. Every rendered message checked for literal `__` (segment-scoped counts all **0**). Note: Discord select interactions lag ~20–30s under load, so a few MAIN categories (Welcomer, Giveaway, Autoreact, Leveling, Verification, AI, Fun, Games) and the EXTRA dropdown were verified by the offline render of the identical code path plus the live registry, not by clicking each one — stated honestly rather than claimed.
- Post-restart: Loaded & Online, 164 cogs (Snipe pre-existing failure unchanged), IconSync 0 uploaded, SlashSync all guilds clean, API health 200.

### Commits / deployment (second pass)
- GitHub `main`: `30189db` (stub unregistering + literal fixes + regression test) on top of `dd4d08d` — pushed. This report update follows it.
- Altare: 32 files deployed (28 Nylia stubs + extra/autorole/status/on_guild), timestamps and editor spot-checks verified (`_help_stub_verification`, `_help_stub_voice`), bot restarted; `__Voice__` needed one re-upload after a silent throttled failure, then registry confirmed 0.
- Vercel: unchanged this pass (dashboard derives names from the registry API, which is now clean).
