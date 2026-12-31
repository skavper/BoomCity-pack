"""The things of the lobby (play, shop, quests, stats, players) as flat pictures, and the hotbar that shows them.
python3 tools/lobbybar/make.py      (needs Pillow and numpy), then python3 tools/build.py
They are made in Gennie, see gennie.py. A picture is the front of such a model with GRID pixels on a side and a dark line around it. The
hotbar and the bag show it. In the hand there is nothing, for everybody: the big gold place in the bar shows what is chosen.

It writes {items,models/item,textures/item}/lobby/ and font/hud/lobby.json in pack/assets/boomcity. Lounge.java of BoomLobby puts the
bar together, with the numbers under BAR. Change both together. The bar is text in the action bar. The pictures of it are only in the
folders for the games where our shader hides the normal hotbar. Other games get empty pictures, and keep their own hotbar."""
import json, shutil, sys, tempfile
from collections import Counter
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "menus")]
from models import render
import gennie

PACK = HERE.parents[1] / "pack"
A = PACK / "assets/boomcity"

GRID = 32                       # pixels of a picture, without the line around it
LINE_COLOR = (18, 15, 17, 255)

# ---- BAR: in pixels of the interface. The same numbers are in Lounge.java ----
SHARP = 4                       # real pixels in one of those
SLOT, END, HIGH = 34, 2, 30     # one place, the round ends, and how high the bar is
BIG = 40                        # the picture of the chosen place, which stands out on all sides
LOW = 6                         # how far the bar is over the bottom
LINE = 72                       # the game writes the action bar this far over the bottom
NAME = 37                       # the letters of the name start this far over the bar. That is as high as the game allows: LINE + 1 over the bottom. The level bar is in between, see tools/hud/hud.py
THINGS = ["play", "shop", "quests", "stats", "players", "players_off"]
DARK, EDGE, WELL = (0, 0, 0, 150), (255, 255, 255, 38), (255, 255, 255, 20)
GOLD, SHINE, GLOW = (255, 200, 48, 255), (255, 235, 150, 255), (70, 48, 6, 205)


def flat(name):
    """The front of a model as pixels. The colour of a pixel is the one that most of its place has, so nothing gets blurry."""
    grey, made = name.endswith("_off"), name.removesuffix("_off")
    fine = 8
    pic = gennie.texture(made)
    model = {"textures": {"0": "boomcity:item/flat"}, "elements": gennie.boxes(made)}
    with tempfile.TemporaryDirectory() as t:
        d = Path(t) / "boomcity"
        for k in ("models/item", "textures/item"):
            (d / k).mkdir(parents=True)
        (gennie.grey(pic) if grey else pic).save(d / "textures/item/flat.png")
        (d / "models/item/flat.json").write_text(json.dumps(model))
        big = render(t, "boomcity:item/flat", GRID * fine, rotation=[0, 0, 0], fill=1).convert("RGBA")
    im = Image.new("RGBA", (GRID + 2, GRID + 2))
    for y in range(GRID):
        for x in range(GRID):
            here = Counter(big.crop((x * fine, y * fine, (x + 1) * fine, (y + 1) * fine)).getdata()).most_common()
            solid = [(c, n) for c, n in here if c[3] > 127]
            if sum(n for _, n in solid) * 2 >= fine * fine:
                im.putpixel((x + 1, y + 1), solid[0][0][:3] + (255,))
    line = im.copy()
    for y in range(im.height):
        for x in range(im.width):
            if not im.getpixel((x, y))[3] and any(0 <= x + a < im.width and 0 <= y + b < im.height and im.getpixel((x + a, y + b))[3] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                line.putpixel((x, y), LINE_COLOR)
    return line


def models():
    for k in ("items", "models/item", "textures/item"):
        shutil.rmtree(A / k / "lobby", ignore_errors=True)
        (A / k / "lobby").mkdir(parents=True)
    for name in THINGS:
        flat(name).save(A / f"textures/item/lobby/{name}.png")
        (A / f"models/item/lobby/{name}.json").write_text(json.dumps({"parent": "minecraft:item/generated", "textures": {"layer0": f"boomcity:item/lobby/{name}"}}) + "\n", newline="\n")
        (A / f"items/lobby/{name}.json").write_text(json.dumps({"model": {"type": "minecraft:select", "property": "minecraft:display_context",
            "cases": [{"when": "gui", "model": {"type": "minecraft:model", "model": f"boomcity:item/lobby/{name}"}}], "fallback": {"type": "minecraft:empty"}}}) + "\n", newline="\n")


def put(im, name, sharp):
    """sharp = real pixels in one pixel of the picture."""
    pic = flat(name)
    pic = pic.resize((pic.width * sharp, pic.height * sharp), Image.Resampling.NEAREST)
    im.alpha_composite(pic, ((im.width - pic.width) // 2, (im.height - pic.height) // 2))


def slot(name):
    """A place of the bar. The well has a thin edge."""
    s = SHARP
    im = Image.new("RGBA", (SLOT * s, HIGH * s), DARK)
    ImageDraw.Draw(im).rectangle([0, 0, SLOT * s, s - 1], fill=(38, 40, 48, 170))
    well = Image.new("RGBA", im.size)
    ImageDraw.Draw(well).rounded_rectangle([s, 2 * s, (SLOT - 1) * s - 1, (HIGH - 2) * s - 1], 2 * s, fill=WELL, outline=EDGE, width=s // 2)
    im.alpha_composite(well)
    if name:
        put(im, name, 3)
    return im


def chosen(name):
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
        put(im, name, 4)
    return im


def end(left):
    s = SHARP
    im = Image.new("RGBA", (6 * s, HIGH * s))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, 12 * s, HIGH * s - 1], 2 * s, fill=DARK)
    ImageDraw.Draw(im).rectangle([2 * s, 0, 12 * s, s - 1], fill=(38, 40, 48, 170))
    im = im.crop((0, 0, END * s, HIGH * s))
    return im if left else im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)


def bar():
    pics = {"left": end(True), "right": end(False), "empty": slot(None), "big_empty": chosen(None)}
    for t in THINGS:
        pics[t], pics["big_" + t] = slot(t), chosen(t)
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
    # One picture that starts higher than it is high, and the game throws away the whole font: everybody sees empty boxes.
    assert letters["ascent"] <= letters["height"], "the name is too high over the bar"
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
            im.alpha_composite(pics["big_" + names[held]], ((20 + END + held * SLOT - (BIG - SLOT) // 2) * s, y - (BIG - HIGH) // 2 * s))
        im.save(sys.argv[1])
