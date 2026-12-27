# Nylia Emoji Animation Decisions (context-aware audit, 2026-12-27)

Scope: every Discord application emoji referenced in `bot/` (central registry
`bot/utils/emoji.py`: 192 constants, 176 unique emoji IDs, 2,067 usage
locations scanned — constants + literals). Visual meaning taken from the
supplied ZIP's `asset_manifest.csv` (`meaning`, `motion`, `palette`) and from
direct visual inspection of contact sheets, not filenames alone.

## Rule applied

- **Static** for fixed identifiers: security/moderation categories, role and
  server icons, configuration/module icons, help categories, navigation and
  music-player controls, success/error/warning status. Static icons stay
  readable at button/select size and do not distract in long-lived embeds.
- **Animated** only where motion adds meaning: loading/processing
  (`loading`, `loadingred` — silver loading ring, 12-frame spin supplied),
  online/idle status pulse, timeout countdown, music-activity/party/boost
  celebration moments, and retained official Discord badges whose supplied
  originals are animated.

Result on Discord: 27 animated / 156 static application emojis live
(183 total). No supplied static artwork was force-animated: every dynamic
case already has a supplied animated asset (`loading_silver_ring.gif`,
`online_pulse.gif`, `offline_dim.gif`, `timeout_timer.gif`,
`music_activity.gif`, `syncing_silver.gif`, …), so generating new GIFs would
have duplicated existing professionally-made animations. The one borderline
candidate, `repeat_loop.gif` for the Music Loop button, was **rejected** in
favour of the static `adwaita_media_playlist_repeat.png`: the player row is
otherwise all-static controls, and a spinning button icon would distract;
the button also carries the text label "Loop".

## Animated-but-looks-fixed exceptions (intentionally retained)

| Emoji | Why animated is kept |
|---|---|
| `active_developer`, `earlyverifiedbotdeveloper`, `a_hypesquad_*`, `37496alert` | Official Discord badge emojis; the originals are animated and are shown in profile/badge contexts (command responses), never as small controls. |
| `boosts`, `racecar64`, `blackcrown`, `arrowred`, `redheart`, `emote`, `tadaa` | Celebration/boost moments in command responses; motion = excitement, appropriate presentation location (not buttons/menus). |
| `redrulesbook`, `sg_rd` | Retained originals with no confident supplied equivalent; kept animated as-is rather than inventing a mismatch. |

## Static-but-processing-semantics review

- `iconload` (static curated `loading.png`) was **not** a loading indicator in
  practice: its only real use was the Music player **Loop** button
  (`bot/cogs/commands/music.py`). Fixed context-aware (below); the constant is
  retained in the registry for backward compatibility but is now unused.
- `sync` (static curated `refresh.png`) has no live code usage outside the
  registry; processing feedback is already covered by the animated `loading`
  constants. Left static.
- `music` / `zmusic` (static curated `music.png`) are used as module
  identifiers/help labels — static is correct. Active-playback expression is
  covered by animated music-activity assets elsewhere.

## Context-aware corrections made (Music player, `bot/cogs/commands/music.py`)

The player button row was audited callback-by-callback (`_build_ui`):

| Button (action) | Before | Problem | After (static, tile-consistent) |
|---|---|---|---|
| Loop (`_cb_loop`, queue loop mode) | `ICONLOAD` = loading spinner | Loading artwork does not mean loop/repeat | `MUSIC_LOOP` `<:musicloop:1586800130722635969>` — `adwaita_media_playlist_repeat.png` (double curved arrows) |
| Autoplay (`_cb_autoplay`) | `ZUNMUTE` = unmute/speaker | Volume icon says nothing about autoplay | `MUSIC_AUTOPLAY` `<:musicautoplay:1586800152868556999>` — `fa_magic.png` (magic wand = automatic) |
| Rewind −10s (`_cb_rewind`, seek) | `REWIND_ALT1` = skip-previous (|◀) | Identical icon to the Previous-track button | `MUSIC_REWIND` `<:musicrewind:1586800137483587694>` — `adwaita_media_seek_backward.png` (double small triangles = seek back) |
| Replay (`_cb_replay`, seek to 0) | `ICONS_MUSIC` = music note | Generic note does not mean restart/replay | `MUSIC_REPLAY` `<:musicreplay:1586800144383479991>` — `fa_history.png` (counter-clockwise history arrow = restart) |

Verified already-correct and left unchanged: Pause (`icons_pause`),
Skip (`skip` = skip-next), Stop (`musicstop_icons`), Previous track
(`rewind1` = skip-previous), Shuffle (`shuffle`), Forward +10s
(`forward` = double-triangle-right, correct seek-forward semantics).

All other modules were found context-correct after the semantic migration:
security uses shield/shield-check/lock/block (static), moderation uses
ban/kick/warn/warning/mute/hammer (static), tickets use ticket/claim
(handshake), roles use tag/crown/trophy, success is consistently the check
icon (`ztick`/`tick`, 305 usages) and error consistently the cross icon
(`zcross`/`cross`, 289 usages) — intentional consistent reuse of generic
status icons, per requirements.

## Fallback & validation

- Every referenced ID was validated against the live Discord application
  inventory: **166/166 newly uploaded emojis present, 0 missing**
  (183 live total = 166 new + 17 retained). CDN URLs for the 4 new emojis
  return valid 128×128 PNGs ≤256 KiB.
- Fallback policy (recorded per-emoji in `EMOJI-PLACEMENT-MAP.csv`):
  generic success → check icon, generic failure/warning → cross/warning icon,
  info → info icon. If an application emoji is deleted on Discord, the
  registry constant can be repointed to its fallback ID in the map without
  touching call sites (all call sites go through `bot/utils/emoji.py`
  constants or literal IDs recorded in the map).
- Retained with no confident supplied equivalent (17): official badges
  (`hypesquad*`, `bughunterlevel1`, `certifieddiscordmoderator`,
  `earlysupporter`, `37496alert`) and fun/brand names (`cute_cute_cute`,
  `happy_panda`, `heeriye`, `redrulesbook`, `red_button`, `sg_rd`, `zdil`,
  `zseed`, `ztada`) — kept as-is rather than silently discarding or forcing
  a mismatched replacement.
- Two foreign badge IDs referenced in the registry
  (`1122549925237375086`, `1122549945532297246`) are not owned application
  emojis; they render only where Discord permits and are documented in the map.
