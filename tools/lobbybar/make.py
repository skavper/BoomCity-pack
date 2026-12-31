"""The things of the lobby (play, shop, quests, stats, players) as 3D models, and the hotbar that shows them.
python3 tools/lobbybar/make.py      (needs Pillow and numpy), then python3 tools/build.py
The models are made in Gennie, see gennie.py. The pictures in the hotbar are taken from the same models, so both always look the same.

It writes {items,models/item,textures/item}/lobby/ and font/hud/lobby.json in pack/assets/boomcity. Lounge.java of BoomLobby puts the
bar together, with the numbers under BAR. Change both together. The bar is text in the action bar. The pictures of it are only in the
folders for the games where our shader hides the normal hotbar. Other games get empty pictures, and keep their own hotbar."""
import json, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "menus")]
from models import render
import clipping
import gennie

PACK = HERE.parents[1] / "pack"
A = PACK / "assets/boomcity"

DISPLAY = {"gui": {"rotation": [22, -28, 0], "translation": [0, 0, 0], "scale": [.95, .95, .95]},
           "firstperson_righthand": {"rotation": [4, -24, 0], "translation": [1.4, 3.4, 0], "scale": [.2, .2, .2]},
           "firstperson_lefthand": {"rotation": [4, -24, 0], "translation": [1.4, 3.4, 0], "scale": [.2, .2, .2]},
           "thirdperson_righthand": {"rotation": [70, 0, 0], "translation": [0, 2.5, 1.5], "scale": [.4, .4, .4]},
           "thirdperson_lefthand": {"rotation": [70, 0, 0], "translation": [0, 2.5, 1.5], "scale": [.4, .4, .4]},
           "ground": {"translation": [0, 3, 0], "scale": [.5, .5, .5]}, "fixed": {"rotation": [0, 180, 0], "scale": [.8, .8, .8]}}

# ---- BAR: in pixels of the interface. The same numbers are in Lounge.java ----
SHARP = 4                       # real pixels in one of those
SLOT, END, HIGH = 26, 2, 26     # one place, the round ends, and how high the bar is
BIG = 32                        # the picture of the chosen place, which stands out on all sides
LOW = 3                         # how far the bar is over the bottom
LINE = 72                       # the game writes the action bar this far over the bottom
NAME = 39                       # the letters of the name start this far over the bar. The level bar is in between, see tools/hud/hud.py
THINGS = ["play", "shop", "quests", "stats", "players", "players_off"]
DARK, EDGE, WELL = (0, 0, 0, 150), (255, 255, 255, 38), (255, 255, 255, 20)
GOLD, SHINE, GLOW = (255, 200, 48, 255), (255, 235, 150, 255), (70, 48, 6, 205)


def models():
    for k in ("items", "models/item", "textures/item"):
        shutil.rmtree(A / k / "lobby", ignore_errors=True)
        (A / k / "lobby").mkdir(parents=True)
    for name in THINGS:
        made = name.removesuffix("_off")        # the same model, without colours while the others are hidden
        pic = gennie.texture(made)
        (gennie.grey(pic) if made != name else pic).save(A / f"textures/item/lobby/{name}.png")
        (A / f"models/item/lobby/{name}.json").write_text(json.dumps({"textures": {"0": f"boomcity:item/lobby/{name}", "particle": f"boomcity:item/lobby/{name}"},
            "elements": clipping.settle(gennie.rounded(gennie.boxes(made))), "display": DISPLAY}, separators=(",", ":")) + "\n", newline="\n")
        (A / f"items/lobby/{name}.json").write_text(json.dumps({"model": {"type": "minecraft:model", "model": f"boomcity:item/lobby/{name}"}}) + "\n", newline="\n")


def icon(name, size):
    pic = render(str(PACK / "assets"), f"boomcity:item/lobby/{name}", size * SHARP, fill=1)
    shade = Image.new("RGBA", pic.size, (0, 0, 0, 0))
    shade.putalpha(pic.getchannel("A").point(lambda v: v * 110 // 255))
    return pic, shade


def put(im, name, size):
    pic, shade = icon(name, size)
    at = (im.width - pic.width) // 2, (im.height - pic.height) // 2
    im.alpha_composite(shade, (at[0], at[1] + SHARP))
    im.alpha_composite(pic, at)


def digit(im, n, x, y, color):
    rows = {1: [".#", "##", ".#", ".#", ".#"], 2: ["##.", "..#", ".#.", "#..", "###"], 3: ["##.", "..#", ".#.", "..#", "##."], 4: ["#.#", "#.#", "###", "..#", "..#"], 5: ["###", "#..", "##.", "..#", "##."]}[n]
    d = ImageDraw.Draw(im)
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            if v == "#":
                d.rectangle([(x + c) * SHARP, (y + r) * SHARP, (x + c + 1) * SHARP - 1, (y + r + 1) * SHARP - 1], fill=color)


def slot(name, n):
    """A place of the bar. The well has a thin edge."""
    s = SHARP
    im = Image.new("RGBA", (SLOT * s, HIGH * s), DARK)
    ImageDraw.Draw(im).rectangle([0, 0, SLOT * s, s - 1], fill=(38, 40, 48, 170))
    well = Image.new("RGBA", im.size)
    ImageDraw.Draw(well).rounded_rectangle([s, 2 * s, (SLOT - 1) * s - 1, (HIGH - 2) * s - 1], 2 * s, fill=WELL, outline=EDGE, width=s // 2)
    im.alpha_composite(well)
    if name:
        put(im, name, 18)
        digit(im, n, 4, 4, (255, 255, 255, 150))
    return im


def chosen(name, n):
    s, e = SHARP, BIG * SHARP - 1
    im = Image.new("RGBA", (BIG * s, BIG * s))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, e, e], 4 * s, fill=(20, 14, 4, 255))
    d.rounded_rectangle([s, s, e - s, e - s], 3 * s, fill=GOLD)
    d.rounded_rectangle([s, s, e - s, 8 * s], 3 * s, fill=SHINE)
    d.rectangle([s, 4 * s, e - s, 8 * s], fill=GOLD)
    d.rounded_rectangle([3 * s, 3 * s, e - 3 * s, e - 3 * s], 2 * s, fill=(0, 0, 0, 0))
    d.rounded_rectangle([3 * s, 3 * s, e - 3 * s, e - 3 * s], 2 * s, fill=GLOW)
    if name:
        put(im, name, 24)
        digit(im, n, 5, 5, SHINE)
    return im


def end(left):
    s = SHARP
    im = Image.new("RGBA", (6 * s, HIGH * s))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, 12 * s, HIGH * s - 1], 2 * s, fill=DARK)
    ImageDraw.Draw(im).rectangle([2 * s, 0, 12 * s, s - 1], fill=(38, 40, 48, 170))
    im = im.crop((0, 0, END * s, HIGH * s))
    return im if left else im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)


def bar():
    pics = {"left": end(True), "right": end(False), "empty": slot(None, 0), "big_empty": chosen(None, 0)}
    for i, t in enumerate(THINGS):
        pics[t], pics["big_" + t] = slot(t, min(i, 4) + 1), chosen(t, min(i, 4) + 1)
    mcmeta = json.loads((PACK / "pack.mcmeta").read_text())
    for e in mcmeta["overlays"]["entries"]:
        if e["directory"].startswith("boomlobby_"):
            d = PACK / e["directory"] / "assets/boomcity/textures/font/hud/lobby"
            shutil.rmtree(d, ignore_errors=True)
            d.mkdir(parents=True)
            for n, im in pics.items():
                im.save(d / (n + ".png"))
    d = A / "textures/font/hud/lobby"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    for n, im in pics.items():      # the game measures a picture up to its last pixel, so one that nobody sees keeps the size
        no = Image.new("RGBA", im.size)
        no.putpixel((im.width - 1, 0), (0, 0, 0, 1))
        no.save(d / (n + ".png"))

    def up(over):                   # over = how far the top of the picture is over the bottom of the screen
        return 7 - (LINE - over)

    normal = json.loads((A / "font/hud/sign.json").read_text())["providers"]
    providers = [normal[0]]
    order = ["left", "right", "empty"] + THINGS + ["big_empty"] + ["big_" + t for t in THINGS]
    for i, n in enumerate(order):
        big = n.startswith("big_")
        providers.append({"type": "bitmap", "file": f"boomcity:font/hud/lobby/{n}.png", "height": BIG if big else HIGH,
                          "ascent": up(LOW + HIGH + ((BIG - HIGH) // 2 if big else 0)), "chars": [chr(0xE000 + i)]})
    letters = dict(normal[-1])
    letters["ascent"] = up(LOW + HIGH + NAME)
    providers.append(letters)
    (A / "font/hud/lobby.json").write_text(json.dumps({"providers": providers}, separators=(",", ":")) + "\n", newline="\n")
    return pics


if __name__ == "__main__":
    models()
    pics = bar()
    if len(sys.argv) > 1:           # a picture to look at
        s, wide = SHARP, 5 * SLOT + 2 * END
        im = Image.new("RGBA", ((wide + 40) * s, 60 * s * 3), (126, 140, 120, 255))
        for row, held in enumerate((0, 3, 4)):
            y = row * 60 * s + 20 * s
            im.alpha_composite(pics["left"], (20 * s, y))
            im.alpha_composite(pics["right"], ((20 + wide - END) * s, y))
            names = THINGS[:4] + ["players_off" if row == 2 else "players"]
            for i, n in enumerate(names):
                im.alpha_composite(pics[n], ((20 + END + i * SLOT) * s, y))
            im.alpha_composite(pics["big_" + names[held]], ((20 + END + held * SLOT - 3) * s, y - 3 * s))
        im.save(sys.argv[1])
