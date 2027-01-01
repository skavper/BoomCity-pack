# BoomCity texture pack

The one texture pack of the BoomCity server. Everyone who works on BoomCity, and their Claude, adds to this repo.

- `pack/` is the pack itself. Put your files in here.
- `BoomCity-voxels.zip` (the pieces of broken blocks, `assets/boom/`), `BoomCity-menus.zip` (the plain menus of `tools/menus`) and
  `BoomCity-pack.zip` (all the rest) are the finished pack that players download. The `.sha1` files are their codes for the server.
  Players only download a zip again when it changed. The menus are only for games
  that skip our shaders, so BoomVoxels sends that zip only to players who open such a page.
- `tools/build.py` checks the pack and makes those six files. It needs Pillow and numpy. On the way it makes the pack quick to load
  (`tools/pack_small.py` says how), so the zips are not a copy of `pack/`. `tools/check_small.py` proves that they look the same.
- What makes loading slow is mostly the number of files, not their size. Prefer one picture with many letters over many small ones.
  After that come the fonts: every letter with a picture of its own reads the whole picture again. `tools/build.py` prints how many pixels that are.

## Who uses which folder

| Folder | For | Rule |
| --- | --- | --- |
| `pack/assets/boom/` | Voxel pieces of broken blocks | Made by `tools/make_pack.py`. Do not change by hand, because the BoomVoxels plugin needs the exact same shapes. |
| `pack/assets/weapons/` | Models of the GennieWeapons plugin | Copied from `plugins/GennieWeapons/pack.zip`. Copy them again after you add a weapon there. |
| `pack/assets/boomcity/*/bomber/` | The stealth bomber | Made by `tools/bomber/make_bomber.py` from the Gennie model beside it. It uses the scale and the part names of the F-15. |
| `pack/assets/boomcity/textures/item/flames/`, `flames.json` of the jet, the nuke jet and the bomber | The moving flames of the planes | Made by `tools/flames/make_flames.py`. Run it again after `tools/bomber/make_bomber.py`, or after the scripts of the two jets in BoomCity, which still make the old flames. |
| `pack/assets/boomcity/*/planes/` | The jet and the bomber cut into bits that can break off | For BoomJet 1.3.0 and up. Made by `tools/planes/break_planes.py`: run it again after a change of one of the two models |
| `pack/assets/minecraft/blockstates/*_glazed_terracotta.json`, `pack/assets/boomcity/*/block/` | The support pillars as one massive steel bar | Made by `tools/pillars/make_pillars.py`. Light gray, gray, brown and cyan glazed terracotta are only for pillars. |
| `pack/assets/boomheist/`, and in `pack/assets/minecraft/blockstates/` the other glazed terracottas, `waxed_*_copper_grate`, `oxidized_copper_grate`, `waxed_copper_bulb` and `tripwire` | The bank heist: cash, gold, deposit boxes, screens, lasers, the vault door, cameras, safes | Made by `tools/heist/heist.py`. These blocks are only for the bank and the hidden rooms, see `HEIST` in `cities/assets.js` of BoomCity. |
| `pack/assets/boomhub/*/gennie/` | The models of the Hub and the helicopters | Made by `tools/hub/gennie.py` from `server/hub/gennie/` in BoomCity. `gennie.py ../boomcity rescue` makes only one again. The winch, rope, harness and crew of the helicopter (`rescue`) come from `tools/hub/rescue.py`, run that first. |
| `pack/assets/boomcity/font/map/`, `textures/font/map/` | The minimap | For BoomVoxels 1.50.0 and up. Made by `tools/map/make.py`. The shader parts are `map.vsh.glsl` and `map.fsh.glsl` beside it: afterwards run `weapons/tools/make_pack.py` in BoomCity, then `tools/hub/shader.py` (the first one deletes its files) and `tools/citymenu/make.py`. |
| `pack/assets/boomcity/*/lobby/`, `*/plaza/`, `font/hud/lobby.json` | The hotbar and the things of the lobby, the podium, the wheel, the crates, the icons of the signs | The hotbar is five boxes like the rest of the HUD, drawn by `make.py`, and there is nothing in the hand. Some models of the lobby are made in Gennie (`tools/lobbybar/gennie/`), the rest is painted by `props.py`. Run `make.py`, `props.py` and `letters.py`. The numbers are also in BoomLobby. |
| `pack/boomlobby_26_*/assets/minecraft/shaders/core/gui.*` | Takes away the white line that the game draws around a dialog after a click | Made by `tools/skills/line.py` from the files of the game. Run it again for every new version of Minecraft |
| `tools/skills/`, in `pack/assets/boomlobby/*/shop/` | The skills: the cards, their icons and letters | For BoomVoxels 1.95.0 and up. `icons.py` draws the icons, `skills.glsl` the page, and `smooth.py` the letters: those of the game, with smooth corners. It is a part of the shop: after a change run `tools/shop/make.py` and `tools/citymenu/make.py`. Names and colors come from `Skill.java` of BoomVoxels, in the folder `boomcity` beside this one. |
| `tools/citymenu/shader_check.py` | Checks the text shader | Run it after every change of a `.glsl` file. A big shader freezes the game of every player after an update. It says how big the shader is, and draws every menu picture with the old and the new one to see if they are the same. |
| `pack/assets/boomlobby/*/loading/` | The screen while a city is generated | Made by `tools/loading/make.py`, which also writes `loading.json` for BoomVoxels. Its list of colours belongs to `Making.java` in BoomCity. |
| `pack/assets/minecraft/textures/gui/container/inventory.png` | The own bag: the normal one in the dark look of the menus | Made by `tools/inventory/inventory.py`. Nothing in it moves, see `Lounge.java` in BoomCity. |
| `pack/assets/<your name>/` | Your own items, menus, sounds | Pick your own folder name, so two people never overwrite each other. |
| `pack/assets/minecraft/` | Changes to normal Minecraft textures | Shared. Tell the other person first. |

Read `CLAUDE.md` for the steps to change something.
