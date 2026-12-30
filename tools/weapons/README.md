# 3D weapons

Eighteen weapons made in Gennie: `boomcity:pistol`, `rifle`, `smg`, `shotgun`, `sniper`, `minigun`, `flamethrower`, `rocket_launcher`,
`cannon`, `sledgehammer`, `grenade`, `molotov`, `dynamite`, `c4`, `landmine`, `bomb`, `missile` and `nuke`.
Try one with `/give @s stick[item_model="boomcity:rifle"]`, or use `m.setItemModel(new NamespacedKey("boomcity", "rifle"))` in a plugin.

- `specs/`: the models as Gennie saved them. Every moving part, such as a magazine, is its own `group`.
- `poses.mjs`: size and angle in the hand, in the inventory and on the ground.
- `export.mjs`: writes the models, textures and items to `pack/assets/boomcity/`. It needs the Gennie folder:
  `node tools/weapons/export.mjs C:/Users/you/gennie`, then `python3 tools/build.py`.

Don't change `models/weapon/`, `textures/item/weapon/` and the items above by hand. The menus use their own flat pictures from `tools/boomcity_ui/`.
