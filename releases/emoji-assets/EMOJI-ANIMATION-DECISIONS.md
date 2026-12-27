# Emoji Animation Decisions

Registry constants: 188 | animated: 28 | static: 160

Policy: static for fixed labels/categories/buttons/status; animated only where the supplied asset was already an animated GIF and motion communicates loading, playback, sync, or live status. No new GIFs were generated in this pass because every animated slot already had a supplied GIF that passed size/format validation (all GIFs in the source library <= 86 KiB at inventory; Discord limit 256 KiB).

| Constant | Discord name | Animated | Decision basis |
|---|---|---|---|
| OFFLINE | offline | yes | supplied animated GIF, live-verified |
| ACTIVE_DEVELOPER | active_developer | yes | supplied animated GIF, live-verified |
| ARROWRED | arrowred | yes | supplied animated GIF, live-verified |
| BLACKCROWN | blackcrown | yes | supplied animated GIF, live-verified |
| BLOBPART | blobpart | yes | supplied animated GIF, live-verified |
| BOOSTS | boosts | yes | supplied animated GIF, live-verified |
| EARLY_VERIFIED_BOT_DEV | earlyverifiedbotdeveloper | yes | supplied animated GIF, live-verified |
| EMOTE | emote | yes | supplied animated GIF, live-verified |
| HYPESQUAD_BALANCE | a_hypesquad_balance | yes | supplied animated GIF, live-verified |
| HYPESQUAD_BRAVERY | a_hypesquad_bravery | yes | supplied animated GIF, live-verified |
| LOADING | loading | yes | supplied animated GIF, live-verified |
| LOADINGRED | loadingred | yes | supplied animated GIF, live-verified |
| LOADING_ALT1 | loading | yes | supplied animated GIF, live-verified |
| MAX__A | max__a | yes | supplied animated GIF, live-verified |
| MENTION_ALT1 | mention | yes | supplied animated GIF, live-verified |
| MINGLE | mingle | yes | supplied animated GIF, live-verified |
| MOBILE | mobile | yes | supplied animated GIF, live-verified |
| NITRO_BOOST | nitroboost | yes | supplied animated GIF, live-verified |
| ONLINE | online | yes | supplied animated GIF, live-verified |
| PREMIUM | premium | yes | supplied animated GIF, live-verified |
| RACECAR64 | racecar64 | yes | supplied animated GIF, live-verified |
| REDDOT | reddot | yes | supplied animated GIF, live-verified |
| REDHEART | redheart | yes | supplied animated GIF, live-verified |
| REDRULESBOOK | redrulesbook | yes | supplied animated GIF, live-verified |
| SG_RD | sg_rd | yes | supplied animated GIF, live-verified |
| TADAA | tadaa | yes | supplied animated GIF, live-verified |
| TIMER_ALT1 | timer | yes | supplied animated GIF, live-verified |
| _37496ALERT | 37496alert | yes | supplied animated GIF, live-verified |

Static constants are listed in EMOJI-PLACEMENT-MAP.json with animation=static.
