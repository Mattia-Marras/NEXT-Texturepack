# Casino 3D – staging v1
Additive models for the existing NextFootball casino. Source packs remain intact; all
four variants are generated in a separate directory. Do not merge this branch or
roll out to production until checking the rendering with the corresponding Soccer update.

## Build
From the repository root, with Python 3 (standard library only):
```sh
python3 casino/build.py --output /tmp/nextfootball-casino-packs
```
The script verifies ZIP integrity, checks for model ID/path collisions, validates
custom texture references, and confirms that every previous file except gold_ingot
routing is byte-identical. All four outputs retain their existing filenames.
The reviewed generated source models are in `models/`; the original textures
are reused from each pack.

## Contract
All new models use GOLD_INGOT (CustomModelData). See model-ids.json.
Existing 1005–1012 IDs are unchanged. 1025 restores the previous range-dispatch
behavior for higher IDs. The new IDs are 1013–1024. The wheel is a thin circular
surface at the original 9-pixel wheel's center; its UVs derive from the original
wheel. Card faces are blank and display the actual game rank through Soccer.
The reel panel supports three independently animated item symbols.
No new textures or dependencies are required.

## Verification and release
The build workflow runs only on casino-3d-v1 and publishes ZIP artifacts; it
commits the rebuilt ZIPs back to this staging branch, never to main.
Verify in a test lobby with the corresponding Soccer sources, clients on both
1.21 and 1.21.11, and both ball variants. Verify wheel alignment for 0/32/26,
reel positions and stops, dice values and Blackjack's hidden dealer card.
The original paid-result logic is not part of this texture repository.
