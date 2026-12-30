# BoomCity UI: coin popups, HUD and dialog menus

**The menus are made in `tools/menus/` now.** What this page says about menus is about the old ones.

Everything here is in `pack/assets/boomcity/`, plus changed Minecraft HUD textures in `pack/assets/minecraft/textures/gui/`.

## Plugin code (`plugin/`)

1. Copy `BoomUI.java`, `MenuArt.java` and `BoomMenus.java` into the plugin and change the package line.
2. Copy `boom_ui.json` into `src/main/resources/`. It belongs to the pack: if the art is rebuilt, copy the new one too.
3. In `onEnable()`:

```java
BoomUI ui = new BoomUI(this);
BoomMenus menus = new BoomMenus(this, new MyGame());   // MyGame implements BoomMenus.Game
```

| Call | What it does |
|---|---|
| `ui.coins(player, 25)` | Coins pop up at random spots around the hotbar |
| `ui.jackpot(player, 5000)` | One big popup in the middle |
| `ui.balance(player, 12450)` | Money counter at the top of the screen, in the style of the ammo box |
| `ui.quit(player)` | Call it in `PlayerQuitEvent` |
| `menus.open(player)` | Main menu. Also `openGuns`, `openBombs` and `openUpgrades` |

`BoomMenus.Game` is where the real guns, prices and levels come from. The menus check that the player owns or can afford something
before calling `buy`, `equip` or `upgrade`, but take the coins and save in the plugin.

Pictures for the tools in `Tools.make`: `m.setItemModel(new NamespacedKey("boomcity", "sledgehammer"))`, also `rocket_launcher` and
`dynamite`. All names are in `pack/assets/boomcity/items/`. These are flat pictures, in the hand too.

How busy the coins get: `MAX_POPUPS`, `MAX_LOOSE` and `TICKS_BETWEEN` at the top of `BoomUI.java`.

## Demo datapack (`demo-datapack/`)

For testing without the plugin. Put the folder in a test world's `datapacks` folder and restart the world (dialogs don't load with `/reload`).

- `/function boomcity:menu`: the menus with sample guns and prices. Buttons only move between pages
- `/function boomcity:rampage`: 8 seconds of coins all around. Everyone in the world sees them
- `/function boomcity:coin {amount:25}`, `/function boomcity:jackpot {amount:5000}`
- `/function boomcity:balance`, `/function boomcity:balance_off`, `/function boomcity:icons`

## Good to know

- The coin popups use the action bar, so other action bar messages fight with them.
- The coin counter uses a white boss bar, and the pack hides white boss bars. Use another colour for real ones.
- The art is made by the scripts in `art/`: `python3 build.py` there writes a new pack, datapack and `boom_ui.json` to `art/out/` (needs Pillow).
