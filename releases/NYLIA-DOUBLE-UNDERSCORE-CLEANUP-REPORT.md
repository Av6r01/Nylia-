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
