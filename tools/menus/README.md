# The menus

`/menu` in BoomVoxels 1.4.0 and up: the guns page to pick, buy and upgrade weapons, the quests and the store.

**A weapon model changed, or there is a new weapon?**

1. Put the id from `Arm.java` and the model in `WEAPONS`, at the top of `menu.py`. Only for a new weapon.
2. `python3 tools/menus/menu.py ../boomcity` (needs Pillow and numpy). It takes the pictures from the pack's own models, and writes
   `font/menus/` and `textures/font/menus/` in the pack, and `menu.json` in the plugin.
3. `python3 tools/build.py`. The pack goes live first, then the plugin with the new `menu.json`.

Without a picture the menu still works, the place of the weapon is just empty. After 2 weapons of a kind the cards get a second page.

- **No scrolling:** the server can't see the screen or the GUI scale of a player. So a menu opens in the small size, 320 x 188, which
  fits on every normal screen. `- Size +` at the top makes it 1.5 or 2 times as big, and BoomVoxels remembers it.
- **No white border:** the game draws one around the text block of a dialog after a click. The page is exactly as big as that block, so its
  dark edge covers it. `MenuArt.java` in the plugin explains how a line can reach the edges.
- **The city** in `city/` is a picture of `boom_city.schem`. `city/picture.py` makes it again, for another place or another map.

- **The jet** on the banner of the store is `JET` in `menu.py`. The pictures of the packs are `STORE`, by the names in the plugin's `config.yml`.
- **The look** is that of the boxes on the screen (`tools/hud/hud.py`): see-through black with round corners, gold for what is chosen, green to buy.
  All words are written by the plugin, none are in the pictures.
- **The letters** are Minecraft's own: the fonts point at the game's `ascii.png`. Before BoomVoxels 1.6 they were Oswald, which is still in `font/`.

`font/menu/` and `textures/font/menu/` belong to BoomVoxels 1.3, `font/ui/` and `textures/font/ui/` to the ones before. They can go when no
server runs those any more.
