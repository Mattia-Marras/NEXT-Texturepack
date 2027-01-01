# Pack source assets and shared casino textures

These files were moved out of the four downloadable resource-pack ZIPs because
Minecraft does not consume them as runtime pack assets. They remain available
here for authors, future animations and model work. ZIP filenames and game
model IDs have not changed.

Identical casino textures now use these canonical paths, relative to
`assets/custom/textures/item/props/casino/`:

| Former path | Canonical path |
| --- | --- |
| highcard_table/cardface.png | blackjack_table/cardface.png |
| highcard_table/playingcards.png | blackjack_table/playingcards.png |
| roulette_table/chips.png | blackjack_table/chips.png |
| roulette_table/sandstone.png | coinflip_table/sandstone.png |
| snake_eyes_table/sandstone.png | coinflip_table/sandstone.png |
| slot_machine/granite.png | roulette_table/granite.png (modern NextFB) |

For new models, use canonical texture references (without the .png suffix).
Unique textures, including currently unreferenced casino art and existing
animation metadata, were intentionally retained for future use. Vanilla
GUI/HUD overrides retain their separate paths even when identical.

The four intentionally removed song assets were onemoretime, btmyh,
oops_song and hungry; their sound events were removed as applicable.
The legacy Hypixel goal whistle reference was corrected to its existing file.
Other pre-existing missing sound events in modern Hypixel were left intact.
