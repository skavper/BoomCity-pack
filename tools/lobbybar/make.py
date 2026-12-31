"""The things of the lobby (play, shop, quests, stats, players) as 3D models, and the hotbar that shows them.
python3 tools/lobbybar/make.py      (needs Pillow and numpy), then python3 tools/build.py
Every model is a list of boxes below. The pictures in the hotbar are taken from the same models, so both always look the same.

It writes {items,models/item,textures/item}/lobby/ and font/hud/lobby.json in pack/assets/boomcity. Lounge.java of BoomLobby puts the
bar together, with the numbers under BAR. Change both together. The bar is text in the action bar. The pictures of it are only in the
folders for the games where our shader hides the normal hotbar. Other games get empty pictures, and keep their own hotbar."""
import json, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "menus"))
from models import render

PACK = HERE.parents[1] / "pack"
A = PACK / "assets/boomcity"

# ---- the models: 16 units are a block, the front is south ----
COLORS = {"yellow": "FFC62B", "amber": "E8951A", "black": "23262E", "coal": "343945", "steel": "8C97A8", "light": "C9D2DF", "white": "FFFFFF", "paper": "F4EFE2",
          "red": "E8382F", "cherry": "B4211F", "pink": "FF7A66", "green": "3FB55A", "leaf": "2B8A44", "mint": "7BE08C", "gold": "FFCF3F", "honey": "E5A01E", "sun": "FFEB94",
          "wood": "9A6236", "bark": "744626", "ink": "A9A392", "skin": "E9B48C", "hair": "5A3825", "blue": "3C8DF0", "navy": "2563BE", "eye": "2B2F3A",
          "fog": "8D94A1", "mist": "A9B0BC", "dusk": "6B717D", "soot": "4B505B"}
KEYS = list(COLORS)


def sign(rows, x, y, z, px, color, deep=.4):
    """Pixels on the front, as thin boxes. x, y is the top left corner."""
    out = []
    for r, row in enumerate(rows):
        c = 0
        while c < len(row):
            if row[c] == "#":
                e = c
                while e < len(row) and row[e] == "#":
                    e += 1
                out.append(((x + c * px, y - (r + 1) * px, z), (x + e * px, y - r * px, z + deep), color))
                c = e
            else:
                c += 1
    return out


def person(skin, hair, shirt, sleeve, eye):
    return [((4.5, 7.5, 4.5), (11.5, 14, 11.5), skin), ((4, 12, 4), (12, 15, 12), hair), ((4, 9, 4), (12, 12, 7), hair),
            ((5.5, 9.8, 11.4), (6.9, 11.2, 11.8), eye), ((9.1, 9.8, 11.4), (10.5, 11.2, 11.8), eye),
            ((3.5, 1, 5), (12.5, 7.5, 11), shirt), ((1, 1, 5.5), (3.5, 6.9, 10.5), sleeve), ((12.5, 1, 5.5), (15, 6.9, 10.5), sleeve)]


MODELS = {
    # a box with a big red button
    "play": [((1.5, 1, 1.5), (14.5, 2.4, 14.5), "black"), ((2, 2.4, 2), (14, 8, 14), "yellow"), ((1.5, 8, 1.5), (14.5, 9.2, 14.5), "black"),
             ((4.4, 9.2, 4.4), (11.6, 10, 11.6), "light"), ((4.6, 10, 5.6), (11.4, 13, 10.4), "red"), ((5.6, 10, 4.6), (10.4, 13, 11.4), "red"),
             ((5.8, 13, 5.8), (10.2, 13.5, 10.2), "pink"), ((5, 2.4, 13.9), (11, 8, 14.3), "black")]
            + sign(["##...", "####.", "#####", "####.", "##..."], 6.2, 7.2, 14.1, .8, "white"),
    # a shopping bag
    "shop": [((2.5, 1, 4.5), (13.5, 11, 11.5), "green"), ((2.2, 10, 4.2), (13.8, 11.4, 11.8), "leaf"), ((3.2, 11.4, 5.2), (12.8, 11.5, 10.8), "black"),
             ((5, 11, 11), (6, 14.6, 11.8), "white"), ((10, 11, 11), (11, 14.6, 11.8), "white"), ((5, 14, 11), (11, 15, 11.8), "white"),
             ((5, 11, 4.2), (6, 14.6, 5), "ink"), ((10, 11, 4.2), (11, 14.6, 5), "ink"), ((5, 14, 4.2), (11, 15, 5), "ink")]
            + sign([".###.", "#.#..", ".###.", "..#.#", ".###."], 5, 8.9, 11.3, 1.2, "gold", .6) + [((7.4, 2, 11.3), (8.6, 9.8, 11.7), "gold")],
    # a clipboard with things to do
    "quests": [((2.5, .5, 6.5), (13.5, 14.5, 8), "wood"), ((2.5, .5, 6.3), (13.5, 1.3, 8.1), "bark"), ((3.4, 1.4, 8), (12.6, 13.2, 8.4), "paper"),
               ((5.5, 13, 7.6), (10.5, 15, 9.2), "steel"), ((6.8, 14.6, 7.6), (9.2, 15.7, 9), "light")]
              + [b for i, y in enumerate((11.4, 8, 4.6)) for b in
                 [((7.4, y - 1.5, 8.3), (11.8 - i % 2, y - .5, 8.6), "ink"), ((4.2, y - 2.1, 8.3), (6.5, y + .2, 8.7), "green" if i < 2 else "ink")]],
    # a cup for the best player
    "stats": [((4, .5, 4), (12, 3, 12), "coal"), ((4.4, 3, 4.4), (11.6, 3.7, 11.6), "honey"), ((7, 3.7, 7), (9, 6.4, 9), "honey"), ((5.8, 5.8, 5.8), (10.2, 7, 10.2), "gold"),
              ((4.4, 7, 4.4), (11.6, 13.6, 11.6), "gold"), ((3.9, 13.6, 3.9), (12.1, 15, 12.1), "sun"), ((4.9, 15, 4.9), (11.1, 15.1, 11.1), "honey"),
              ((1.4, 12, 7.2), (4.4, 13.2, 8.8), "honey"), ((1.4, 8.6, 7.2), (2.6, 13.2, 8.8), "honey"), ((1.4, 8.2, 7.2), (4.4, 9.4, 8.8), "honey"),
              ((11.6, 12, 7.2), (14.6, 13.2, 8.8), "honey"), ((13.4, 8.6, 7.2), (14.6, 13.2, 8.8), "honey"), ((11.6, 8.2, 7.2), (14.6, 9.4, 8.8), "honey")]
             + sign(["..#..", ".###.", "#####", ".###.", ".#.#."], 5.75, 12.7, 11.5, .9, "white"),
    # somebody else, and the same without colours while the others are hidden
    "players": person("skin", "hair", "blue", "navy", "eye"),
    "players_off": person("mist", "dusk", "fog", "dusk", "soot"),
}
DISPLAY = {"gui": {"rotation": [22, -28, 0], "translation": [0, 0, 0], "scale": [.95, .95, .95]},
           "firstperson_righthand": {"rotation": [4, -24, 0], "translation": [.5, 3.9, 0], "scale": [.28, .28, .28]},
           "firstperson_lefthand": {"rotation": [4, -24, 0], "translation": [.5, 3.9, 0], "scale": [.28, .28, .28]},
           "thirdperson_righthand": {"rotation": [70, 0, 0], "translation": [0, 2.5, 1.5], "scale": [.4, .4, .4]},
           "thirdperson_lefthand": {"rotation": [70, 0, 0], "translation": [0, 2.5, 1.5], "scale": [.4, .4, .4]},
           "ground": {"translation": [0, 3, 0], "scale": [.5, .5, .5]}, "fixed": {"rotation": [0, 180, 0], "scale": [.8, .8, .8]}}

# ---- BAR: in pixels of the interface. The same numbers are in Lounge.java ----
SHARP = 4                       # real pixels in one of those
SLOT, END, HIGH = 26, 2, 26     # one place, the round ends, and how high the bar is
BIG = 32                        # the picture of the chosen place, which stands out on all sides
LOW = 3                         # how far the bar is over the bottom
LINE = 72                       # the game writes the action bar this far over the bottom
NAME = 13                       # the letters of the name start this far over the bar
THINGS = ["play", "shop", "quests", "stats", "players", "players_off"]
DARK, EDGE, WELL = (0, 0, 0, 150), (255, 255, 255, 38), (255, 255, 255, 20)
GOLD, SHINE, GLOW = (255, 200, 48, 255), (255, 235, 150, 255), (70, 48, 6, 205)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def models():
    for k in ("items", "models/item", "textures/item"):
        shutil.rmtree(A / k / "lobby", ignore_errors=True)
        (A / k / "lobby").mkdir(parents=True)
    im = Image.new("RGBA", (16, 16))
    for i, c in enumerate(KEYS):
        im.paste(rgb(COLORS[c]) + (255,), (i % 8 * 2, i // 8 * 2, i % 8 * 2 + 2, i // 8 * 2 + 2))
    im.save(A / "textures/item/lobby/colors.png")
    for name, boxes in MODELS.items():
        out = []
        for a, b, c in boxes:
            i = KEYS.index(c)
            uv = [i % 8 * 2 + .5, i // 8 * 2 + .5, i % 8 * 2 + 1.5, i // 8 * 2 + 1.5]
            out.append({"from": [round(v, 3) for v in a], "to": [round(v, 3) for v in b],
                        "faces": {s: {"uv": uv, "texture": "#0"} for s in ("north", "south", "east", "west", "up", "down")}})
        (A / f"models/item/lobby/{name}.json").write_text(json.dumps(
            {"textures": {"0": "boomcity:item/lobby/colors", "particle": "boomcity:item/lobby/colors"}, "elements": out, "display": DISPLAY}, separators=(",", ":")) + "\n", newline="\n")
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
