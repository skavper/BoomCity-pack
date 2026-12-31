# The menus

`/menu` in BoomVoxels 1.4.0 and up: the guns page to pick, buy and upgrade weapons, the quests and the store.

**A weapon model changed, or there is a new weapon?**

1. Put the id from `Arm.java` and the model in `WEAPONS`, at the top of `menu.py`. Only for a new weapon.
2. `python3 tools/menus/menu.py ../boomcity` (needs Pillow and numpy). It takes the pictures from the pack's own models, and writes
   `font/menus/` and `textures/font/menus/` in the pack, and `menu.json` in the plugin.
3. `python3 tools/build.py`. The pack goes live first, then the plugin with the new `menu.json`.

Without a picture the menu still works, the place of the weapon is just empty. With more than 2 weapons of a kind there are 4 smaller
rows on a page, and buttons to the other pages.

**A new world for the squares of the lobby?** Its picture is made from the map: a line in `VIEWS` in `city/worlds.py`, run that, add the name to `WORLDS` in
`menu.py`, and then step 2 and 3. Without a picture the page still works, with an empty box.

- **No scrolling:** the server is never told how big a window is, but a shader of the pack knows. So the first `/menu` shows a page with one
  `Open` button. It has a copy for every size, `text.vsh` only shows the one that fits, and a click on it tells the plugin the size. When the
  window changes later, the shader shows a `Resize` button. Games that skip our shader (Iris with shaders on) start small and get `- Size +`.
  The sizes are 320 x 188 (fits every normal screen), and 1.5, 2 and 2.4 times that.
- **No white border:** the game draws one around the text block of a dialog after a click. The page is exactly as big as that block, so its
  dark edge covers it. `MenuArt.java` in the plugin explains how a line can reach the edges.
- **The city** in `city/` is a picture of `boom_city.schem`. `city/picture.py` makes it again, for another place or another map.

- **The jet** on the banner of the store is `JET` in `menu.py`. The pictures of the packs are `STORE`, by the names in the plugin's `config.yml`.
- **The look** is that of the boxes on the screen (`tools/hud/hud.py`): see-through black with round corners, gold for what is chosen, green to buy.
  The plugin writes the words. Only the first page and the size button have them in the picture (`OWN` in `menu.py`), because the shader hides those.
- **The letters** are Minecraft's own: the fonts point at the game's `ascii.png`. Before BoomVoxels 1.7 they were Oswald, which is still in `font/`.
