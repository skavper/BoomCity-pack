# The city menu

The menu at the squares of the lobby: a big turning city, five tabs, how hard, how many and Play. Nearly all of it is drawn by the shader
`menu.glsl` in every frame again, so it moves smoothly: the frame, the buttons, the sky, the wave after a click.

- `make.py ../boomcity` writes `pack/assets/boomlobby/`, `text.fsh` for 26.2, 26.3 and 26.4 in `pack/boomlobby_26_*`, and `city_menu.json` in BoomVoxels.
  After it: `python3 tools/build.py`. The words on the buttons and the prizes come from `lobby/src/main/resources/config.yml` of BoomCity.
- `turn.py` makes the pictures of the turning cities (`cities/*.png`) from generated cities. Only needed when the look of the cities changes.
- `text_26_*.fsh` are the game's own files with one line where our part goes in. A new Minecraft version needs its own.
- The letters in `letters.py` are drawn by us. The small letters are Noto Sans (Open Font License), only as pictures.
- Games that skip our shaders (Iris with shaders on) get the older page from `tools/menus`.
