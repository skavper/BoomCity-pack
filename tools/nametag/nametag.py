"""Draws the box of the nametags over players: python3 tools/nametag/nametag.py (needs Pillow), then python3 tools/build.py
It writes font/hud/tag.json and textures/font/hud/tag/ in pack/assets/boomcity. Tags.java of BoomLobby puts the tag together.

The left part of the box, with the level, is white, so the plugin can give it the colour of the rank. The rest is black and see-through like all boxes
on the screen (tools/hud/hud.py). Parts of a box lie next to each other and never on each other, because in the world that flickers.
The box and the text are two text displays for the same reason."""
import importlib.util, json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "pack/assets/boomcity"
spec = importlib.util.spec_from_file_location("hud", ROOT / "tools/hud/hud.py")
hud = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hud)

# What the sellers at the Hub have in the block instead of a level (Hub.java of BoomVoxels): hammers, launchers, bombs, gadgets, vehicles, the pilot
ICONS = (
    "#######..|########.|#######..|...#.....|...#.....|...#.....|...#.....|...#.....|...#.....",
    "......###|.....####|....####.|.#.####..|.#####...|..###....|.#####...|#..#.....|#........",
    "......#.#|.....#...|...##..#.|..####...|.######..|.######..|.######..|..####...|.........",
    ".....##..|....##...|...##....|..#######|.....##..|....##...|...##....|..##.....|..#......",
    ".........|...####..|########.|...#####.|.........|.#######.|#.#.#.#.#|.#######.|.........",
    ".#######.|....#....|..####..#|.##..####|.#######.|..####...|...#.#...|.######..|.........",
)
HIGH = 23           # 3 + a line of 7 + 3 + a line of 7 + 3
TOP = 20            # the ascent that puts the top of the box 3 over the first of two lines


def main():
    pics, tex = OUT / "textures/font/hud/tag", "boomcity:font/hud/tag/"
    pics.mkdir(parents=True, exist_ok=True)
    dark = hud.box(HIGH)
    left = Image.new("RGBA", (3, HIGH), (255, 255, 255, 255))
    for x, y, a in ((0, 0, 0), (1, 0, 140), (0, 1, 140)):
        for yy in (y, HIGH - 1 - y):
            left.putpixel((x, yy), (255, 255, 255, a))
    parts = {"left": left, "right": dark["right"], "start": dark["left"]}
    parts |= {f"white{w}": Image.new("RGBA", (w, HIGH), (255, 255, 255, 255)) for w in hud.PIECES[:6]}
    parts |= {f"dark{w}": dark[f"mid{w}"] for w in hud.PIECES}
    providers = [json.loads((OUT / "font/hud/sign.json").read_text())["providers"][0]]       # the spaces
    first = {"left": 0xE000, "right": 0xE001, "start": 0xE00F, "white": 0xE002, "dark": 0xE010}
    for n, im in parts.items():
        im.save(pics / f"{n}.png")
        name = n.rstrip("0123456789")
        ch = first[name] + (hud.PIECES.index(int(n[len(name):])) if name != n else 0)
        providers.append({"type": "bitmap", "file": f"{tex}{n}.png", "height": HIGH, "ascent": TOP, "chars": [chr(ch)]})
    providers.append({"type": "bitmap", "file": "boomcity:font/hud/v2/coin.png", "height": 7, "ascent": 7, "chars": ["\ue020"]})
    # In the middle of both lines. The text with two lines stands one line higher than the box, so the top of an icon is 3 over the first line.
    icons = Image.new("RGBA", (9 * len(ICONS), 9), (0, 0, 0, 0))
    for n, icon in enumerate(ICONS):
        for y, row in enumerate(icon.split("|")):
            for x, p in enumerate(row):
                if p == "#":
                    icons.putpixel((9 * n + x, y), (255, 255, 255, 255))
        # so that every icon counts as 9 wide
        if not any(icons.getpixel((9 * n + 8, y))[3] for y in range(9)):
            icons.putpixel((9 * n + 8, 8), (255, 255, 255, 1))
    icons.save(pics / "sellers.png")
    providers.append({"type": "bitmap", "file": tex + "sellers.png", "height": 9, "ascent": 3, "chars": ["".join(chr(0xE030 + n) for n in range(len(ICONS)))]})
    letters = ["".join(chr(r * 16 + c) if 33 <= r * 16 + c <= 126 else "\0" for c in range(16)) for r in range(16)]
    providers.append({"type": "bitmap", "file": "minecraft:font/ascii.png", "height": 8, "ascent": 7, "chars": letters})
    (OUT / "font/hud/tag.json").write_text(json.dumps({"providers": providers}, ensure_ascii=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
