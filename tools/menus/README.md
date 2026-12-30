# The menus

`/menu` in BoomVoxels: a main menu with the city and what you carry, and one page to pick, buy and upgrade weapons.

**A weapon model changed, or there is a new weapon?**

1. Put the id from `Arm.java` and the model in `WEAPONS`, at the top of `menu.py`. Only for a new weapon.
2. `python3 tools/menus/menu.py ../boomcity` (needs Pillow and numpy). It takes the pictures from the pack's own models, and writes
   `font/menu/` and `textures/font/menu/` in the pack, and `menu.json` in the plugin.
3. `python3 tools/build.py`. The pack goes live first, then the plugin with the new `menu.json`.

Without a picture the menu still works, the place of the weapon is just empty. After 5 weapons the list gets a second page.

- **No scrolling:** the server can't see the screen or the GUI scale of a player. So a menu opens in the small size, 320 x 188, which
  fits on every normal screen. `- Size +` in the main menu makes it 1.5 or 2 times as big, and BoomVoxels remembers it.
- **No white border:** the game draws one around the text block of a dialog after a click. The page is exactly as big as that block, so its
  dark edge covers it. `MenuArt.java` in the plugin explains how a line can reach the edges.
- **The city** in `city/` is a picture of `boom_city.schem`. `city/picture.py` makes it again, for another place or another map.

`font/ui/` and `textures/font/ui/` belong to the menus from before. They can go when no server runs a BoomVoxels older than 1.3.0.
