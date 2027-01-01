# The city menu

The menu at the squares of the lobby: a big turning city, five tabs, how hard, how many and Play. Nearly all of it is drawn by the shader
`menu.glsl` in every frame again, so it moves smoothly: the frame, the buttons, the sky, the wave after a click.

- `make.py ../boomcity` writes `pack/assets/boomlobby/`, `text.fsh` for 26.2, 26.3 and 26.4 in `pack/boomlobby_26_*`, and `city_menu.json` in BoomVoxels.
  After it: `python3 tools/build.py`. The words on the buttons and the prizes come from `lobby/src/main/resources/config.yml` of BoomCity.
- `city.py` makes `cities/*.png` from generated cities. Such a file is no picture to look at: it holds the whole city as small blocks, and the shader walks through it
  with rays, with sun, shadows and smooth borders. Only needed when the look of the cities changes.
- `text_26_*.fsh` are the game's own files with one line where our part goes in. A new Minecraft version needs its own.
- The letters in `letters.py` are drawn by us in the style of the game: lines of one pixel and a shadow, and tiny capitals for names and buttons. The shader snaps them to whole pixels of the screen.
- Games that skip our shaders (Iris with shaders on) get the older page from `tools/menus`.

The pictures with the secret pixel are 256 x 256 here. `tools/build.py` makes them as small as what is in them (`smaller_marks` in `pack_small.py`), because the game
reads and keeps each one once for every letter. So in the shaders read them only with `menuTexel(place in the 256 x 256)`, never with `texelFetch(Sampler0, ...)`.
`text.vsh` (`weapons/tools` in BoomCity) finds where the picture is in the texture and how big, and hands that on in `menuBox`.
