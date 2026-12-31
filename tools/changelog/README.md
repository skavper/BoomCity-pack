# The changelog menu

`/changelog` on the server: all updates on the left, what is in one on the right. The words come from `CHANGELOG.md` in BoomCity, so a new update needs
nothing in this repo.

- `make.py ../boomcity` writes `pack/assets/boomlobby/*/changelog/` and `changelog.json` in BoomVoxels. After it: `python3 tools/build.py`.
- `changelog.glsl` draws the boxes, buttons, rows and heads, and how they move. `tools/citymenu/make.py` puts it in `text.fsh`, so run that after a change here.
  Its kinds are 20 to 25. The frame is the one of the city menu.
- The words are Minecraft's own letters, with its small capitals for titles and buttons.
- `flat_*.png` are for games that skip our shaders.
