# Emoji Coverage Report

- Bot Python files audited: 232 (all `bot/**/*.py`, not a sample)
- Files with literal Discord custom-emoji markup (pre-patch audit): 34
- Hardcoded Unicode emoji lines: 515 across 67 files

## Classification of Unicode usage

Unicode remains in three classes; only class A is a candidate for future custom-emoji replacement and was intentionally not mass-replaced in this pass because each location needs per-message Discord visual testing:

### A. UI status markers (candidates for custom equivalents in a follow-up visual pass)

- `bot\cogs\Nylia\encryption.py` (3 lines)
- `bot\cogs\commands\automation_plus.py` (3 lines)
- `bot\cogs\commands\dump.py` (6 lines)
- `bot\cogs\commands\emojisync.py` (1 lines)
- `bot\cogs\commands\encryption.py` (3 lines)
- `bot\cogs\commands\fastgreet.py` (1 lines)
- `bot\cogs\commands\general.py` (4 lines)
- `bot\cogs\commands\help.py` (15 lines)
- `bot\cogs\commands\j2c.py` (13 lines)
- `bot\cogs\commands\leveling.py` (79 lines)
- `bot\cogs\commands\np.py` (4 lines)
- `bot\cogs\commands\owner.py` (11 lines)
- `bot\cogs\commands\playlist.py` (5 lines)
- `bot\cogs\commands\premium.py` (12 lines)
- `bot\cogs\commands\profile.py` (4 lines)
- `bot\cogs\commands\steal.py` (1 lines)
- `bot\cogs\commands\stickymessage.py` (2 lines)
- `bot\cogs\commands\tagrole.py` (5 lines)
- `bot\cogs\commands\ticket.py` (10 lines)
- `bot\cogs\commands\todo.py` (6 lines)
- `bot\cogs\commands\toolbox.py` (3 lines)
- `bot\cogs\commands\vcadmin.py` (9 lines)
- `bot\cogs\commands\voice.py` (6 lines)

### B. Content/subject emojis (intentional, e.g. fun/games/economy animals, AI/image subjects) — retained

- `bot\cogs\commands\ai.py` (57 lines)
- `bot\cogs\commands\confession.py` (3 lines)
- `bot\cogs\commands\economy.py` (31 lines)
- `bot\cogs\commands\extrafun.py` (11 lines)
- `bot\cogs\commands\extragames.py` (10 lines)
- `bot\cogs\commands\fun.py` (25 lines)
- `bot\cogs\commands\imagine.py` (29 lines)
- `bot\cogs\commands\marry.py` (7 lines)
- `bot\cogs\commands\ship.py` (6 lines)
- `bot\cogs\commands\starboard.py` (6 lines)
- `bot\games\button_games\lights_out.py` (2 lines)
- `bot\games\button_games\memory_game.py` (12 lines)
- `bot\games\button_games\twenty_48_buttons.py` (1 lines)
- `bot\games\connect_four.py` (2 lines)
- `bot\games\reaction_test.py` (1 lines)
- `bot\games\twenty_48.py` (1 lines)
- `bot\games\typeracer.py` (3 lines)

### C. Other decorative unicode — retained pending per-location visual review

- `bot\CodeX.py` (1 lines)
- `bot\api\routes\guilds.py` (6 lines)
- `bot\cogs\commands\Birthday.py` (1 lines)
- `bot\cogs\commands\automod.py` (6 lines)
- `bot\cogs\commands\blacklist.py` (8 lines)
- `bot\cogs\commands\booster.py` (2 lines)
- `bot\cogs\commands\branding.py` (1 lines)
- `bot\cogs\commands\core.py` (1 lines)
- `bot\cogs\commands\dms.py` (3 lines)
- `bot\cogs\commands\extra.py` (2 lines)
- `bot\cogs\commands\giveaway.py` (5 lines)
- `bot\cogs\commands\image.py` (4 lines)
- `bot\cogs\commands\jail.py` (2 lines)
- `bot\cogs\commands\joindm.py` (2 lines)
- `bot\cogs\commands\map.py` (6 lines)
- `bot\cogs\commands\minecraft.py` (6 lines)
- `bot\cogs\commands\music.py` (1 lines)
- `bot\cogs\commands\reactionroles.py` (2 lines)
- `bot\cogs\commands\securityplus.py` (1 lines)
- `bot\cogs\commands\socialrp.py` (4 lines)
- `bot\cogs\commands\tracking.py` (2 lines)
- `bot\cogs\commands\translate.py` (2 lines)
- `bot\cogs\commands\vanityroles.py` (2 lines)
- `bot\utils\emoji.py` (25 lines)
- `bot\utils\help.py` (3 lines)
- `bot\utils\main_logger.py` (1 lines)
- `bot\utils\sync_emojis.py` (3 lines)

## Fixes applied in this branch

- Restored the 162-emoji migration patches (33 files, 417 replacements) that exist on Altare/bot-hosting.zip but were missing from git HEAD/local source; verified byte-identical to the deployed Altare staging copies and 0 stale old IDs.
- Fixed `MODERATION_EMOJIS`: ban SWORD->ZBAN, kick SWORD->ICON_KICK (bot/utils/emoji.py).
- Fixed Nylia moderation help category: SWORD->ICON_MOD (bot/cogs/Nylia/moderation.py). SWORD constant retained only as a registered emoji; remaining references are in the dormant bot/cogs/commands/help_backup.txt (not executed).
- Added fallback/validation helpers to bot/utils/emoji.py: FALLBACK_EMOJI, is_valid_custom_emoji(), validate_emoji_registry(); get_action_emoji/get_button_emoji now fall back instead of returning None, get_badge_emoji returns '' instead of None.

## Intentionally without custom emoji

- Content emojis inside fun/games/AI/image/economy messages (subject matter, not UI icons).
- 17 retained application emojis (official badges + fun/proper names) and 2 external badge references (BugHunterLvl2 1122549925237375086, PartneredServerOwner 1122549945532297246) which are not owned by this application and must not be deleted/replaced via the app emoji API.