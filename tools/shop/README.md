# The menu with the weapons, the quests and the store

`/menu` on the server. Every weapon is its real model from the pack, cut into small cells, and the shader turns it in every frame. Nothing here is a picture of a weapon.

- `gear.py [NAME ...]` cuts the models into `gear/*.png`. Run it after a model changed. The clipboard, the crate and the coin are built in there too.
- `make.py ../boomcity` writes `pack/assets/boomlobby/*/shop/` and `shop.json` in BoomVoxels: where everything is, for six sizes of window.
- `shop.glsl` draws the buttons, the city behind the stage, the weapons and all that moves. `tools/citymenu/make.py ../boomcity` puts it in `text.fsh`, so run that
  after a change here. Its kinds are 40 to 50.
- After all of it: `python3 tools/build.py`.

A new weapon: add it to `THINGS` in `gear.py` and to `GUNS`, `BOMBS`, `GADGETS` or `HAMMERS` in `make.py`, in the order of `Arm.java`. There is room for 15 guns, 2 bombs, 10 gadgets and 4 hammers.
How big a window has to be for a size stands in `SIZES` in `make.py` and in `SHOP_SIZES` in `text.vsh` (`weapons/tools` in BoomCity makes that one). Keep them the same.
Games that skip our shaders (Iris with shaders on) get the older pages from `tools/menus`.
