"""The big things that stand in the lobby: the podium, the lucky wheel, the crates, the golden bomb, the ball and the launch pads.
python3 tools/lobbybar/props.py      (needs Pillow), then python3 tools/build.py
Every model is a list of boxes, like in make.py: 16 units are a block, x to the right, y up, the front is +z. The middle of the foot is 8, 0, 8.
It writes {items,models/item,textures/item}/plaza/ in pack/assets/boomcity. Podium.java, Fun.java, Wheel.java and Toys.java of BoomLobby put them up."""
import json, math, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make import COLORS, MODELS as THINGS, sign, rgb

A = HERE.parents[1] / "pack/assets/boomcity"
COLORS = {**COLORS, "silver": "DCE3EC", "chrome": "AEB9C8", "frost": "F6F9FC", "bronze": "E0955A", "copper": "B26E3A", "peach": "F7C49A", "marble": "E9E6DF", "shade": "C9C5BC",
          "carpet": "C8302E", "wine": "8E1F20", "night": "15171D", "cyan": "46D5F2", "aqua": "1F9CC4", "purple": "8B4DE0", "plum": "6430B0"}
KEYS = list(COLORS)
DIGIT = {1: ["..##..", ".###..", "####..", "..##..", "..##..", "..##..", "######"], 2: [".####.", "##..##", "....##", "...##.", "..##..", ".##...", "######"],
         3: [".####.", "##..##", "....##", "..###.", "....##", "##..##", ".####."]}
STAR = ["...#...", "...#...", "#######", ".#####.", "..###..", ".##.##.", ".#...#."]


def mirror(boxes):
    """The same boxes, and once more on the other side of the middle."""
    return boxes + [((16 - b[0], a[1], a[2]), (16 - a[0], b[1], b[2]), c) for a, b, c in boxes]


def plinth(n, high, main, dark, light):
    """One step of the podium, 34 wide and 30 deep. The name of the player stands on the dark plate at the front."""
    x0, x1, z0, z1 = -9, 25, -7, 23
    top = high - 3
    out = [((x0, 0, z0), (x1, 2, z1), "night"), ((x0 + .6, 2, z0 + .6), (x1 - .6, 3.2, z1 - .6), dark),
           ((x0 + 2, 3.2, z0 + 2), (x1 - 2, top, z1 - 2), "marble"), ((x0 + 1.2, top, z0 + 1.2), (x1 - 1.2, top + 1, z1 - 1.2), dark),
           ((x0, top + 1, z0), (x1, high - .4, z1), main), ((x0 + 1, high - .4, z0 + 1), (x1 - 1, high, z1 - 1), light),
           ((x0 + 4, high, z0 + 4), (x1 - 4, high + .25, z1 - 4), "carpet"), ((x0 + 5, high + .25, z0 + 5), (x1 - 5, high + .4, z1 - 5), "wine")]
    # pillars on the corners
    out += mirror([((x0 + 1, 3.2, z1 - 4), (x0 + 4, top, z1 - 1), main), ((x0 + .7, 3.2, z1 - 4.3), (x0 + 4.3, 4.4, z1 - .7), dark), ((x0 + .7, top - 1.2, z1 - 4.3), (x0 + 4.3, top, z1 - .7), dark),
                   ((x0 + 1, 3.2, z0 + 1), (x0 + 4, top, z0 + 4), main)])
    front = z1 - 2
    # the plate for the name, and over it the number between two stars
    out += [((-3.6, 3.6, front), (19.6, 9.4, front + 1), dark), ((-3, 4.1, front + .5), (19, 8.9, front + 1.3), "night")]
    out += [((-4, 9.9, front), (20, top - .4, front + .3), "night")]
    room = top - 1 - 10
    px = min(1.75, room / 7)
    y = 10.2 + room / 2 + 3.5 * px
    out += sign(DIGIT[n], 8 - 3 * px + .3, y - .3, front, px, dark, .7) + sign(DIGIT[n], 8 - 3 * px, y, front + .5, px, light, .9)
    s = px * .62
    for x in (-1.2 - 3.5 * s, 17.2 - 3.5 * s):
        out += sign(STAR, x, y - 3.5 * px + 3.5 * s, front, s, main, .6)
    # studs on the sides
    for z in (0, 8, 16):
        out += mirror([((x0 + 1.6, high * .45, z - 1.5), (x0 + 2, high * .45 + 3, z + 1.5), main)])
    return out


def ring(r, x, y, z, deep, color, thick=1.0, parts=10):
    """A round thing of boxes, flat on the front."""
    out = []
    for i in range(-parts, parts):
        a = (i + .5) / parts
        h = math.sqrt(1 - a * a) * r
        out.append(((x + i * r / parts, y - h, z), (x + (i + 1) * r / parts, y + h, z + deep), color))
    return out


def ball(x, y, z, r, color, light):
    out = []
    for k, w in ((-.9, .42), (-.65, .75), (-.3, .95), (.1, 1), (.45, .88), (.75, .64), (.93, .36)):
        nxt = {-.9: -.65, -.65: -.3, -.3: .1, .1: .45, .45: .75, .75: .93, .93: 1}[k]
        a, b = w * r, w * r * .62
        c = light if k >= .75 else color
        out += [((x - a, y + k * r, z - b), (x + a, y + nxt * r, z + b), c), ((x - b, y + k * r, z - a), (x + b, y + nxt * r, z + a), c), ((x - a * .84, y + k * r, z - a * .84), (x + a * .84, y + nxt * r, z + a * .84), c)]
    return out


CRATE = [((-3, 0, 0), (19, 1.5, 16), "night"), ((-2.4, 1.5, .6), (18.4, 10, 15.4), "yellow"), ((-3, 1.5, 0), (-.6, 10, 2.4), "coal"), ((16.6, 1.5, 0), (19, 10, 2.4), "coal"),
         ((-3, 1.5, 13.6), (-.6, 10, 16), "coal"), ((16.6, 1.5, 13.6), (19, 10, 16), "coal"), ((-2, 3, 15.3), (18, 5, 15.7), "black"), ((-2.8, 9, .2), (18.8, 10, 15.8), "coal"),
         ((-1.6, 10, 1.4), (17.6, 10.1, 14.6), "sun")]
LID = [((-3, 0, 0), (19, 1.4, 16), "coal"), ((-2.4, 1.4, .6), (18.4, 4.2, 15.4), "yellow"), ((-1, 4.2, 2), (17, 5.2, 14), "amber"), ((-3, 0, 0), (-.6, 4.8, 16), "black"), ((16.6, 0, 0), (19, 4.8, 16), "black"),
       ((5.4, -3, 15.6), (10.6, 2.6, 17), "gold"), ((6.4, -2, 16.8), (9.6, 1.4, 17.4), "honey"), ((7.4, -1.2, 17.2), (8.6, .6, 17.6), "night")] + sign(STAR, 4.9, 4, 15.3, .3, "sun", .3)
GIFT = [((-1, 0, -1), (17, 12, 17), "purple"), ((5.8, 0, -1.4), (10.2, 12.1, 17.4), "gold"), ((-1.4, 0, 5.8), (17.4, 12.1, 10.2), "gold")]
BOW = [((-1.8, 0, -1.8), (17.8, 3.4, 17.8), "plum"), ((5.8, -.1, -2.2), (10.2, 3.8, 18.2), "gold"), ((-2.2, -.1, 5.8), (18.2, 3.8, 10.2), "gold"), ((6.2, 3.8, 6.2), (9.8, 6.4, 9.8), "honey"),
       ((1, 4, 6.4), (6.4, 5.2, 9.6), "gold"), ((1, 5.2, 6.4), (2.2, 8, 9.6), "gold"), ((2.2, 7, 6.4), (6.4, 8.2, 9.6), "sun"), ((9.6, 4, 6.4), (15, 5.2, 9.6), "gold"), ((13.8, 5.2, 6.4), (15, 8, 9.6), "gold"), ((9.6, 7, 6.4), (13.8, 8.2, 9.6), "sun")]
FUSE = [((6.6, 14.6, 6.6), (9.4, 16.2, 9.4), "steel"), ((7.5, 16.2, 7.5), (8.5, 18.4, 8.5), "paper"), ((8, 18, 7.5), (10, 19, 8.5), "paper"), ((9.6, 18.2, 7.2), (11.2, 19.8, 8.8), "red"), ((10, 18.6, 7.6), (10.8, 20.6, 8.4), "yellow")]

MODELS = {
    "podium1": plinth(1, 31, "gold", "honey", "sun"), "podium2": plinth(2, 26, "silver", "chrome", "frost"), "podium3": plinth(3, 22, "bronze", "copper", "peach"),
    # the floor under the three steps. It is 2.6 times as big in the game
    "stage": [((-15, 0, -1), (31, 1, 17), "night"), ((-14.6, 1, -.6), (30.6, 1.5, 16.6), "coal")]
             + [((-14.6 + i * 1.413, .1, 16.9), (-14.6 + (i + .5) * 1.413, .95, 17.1), "yellow") for i in range(32)] + [((5.5, 1.5, 9), (10.5, 1.55, 16.6), "carpet")],
    "crown": [((3, 0, 3), (13, 3, 4), "gold"), ((3, 0, 12), (13, 3, 13), "gold"), ((3, 0, 4), (4, 3, 12), "gold"), ((12, 0, 4), (13, 3, 12), "gold"), ((2.7, 0, 2.7), (13.3, .8, 13.3), "honey"), ((4, .7, 4), (12, .9, 12), "carpet")]
             + [((x - .9, 3, z - .5), (x + .9, 5, z + .5), "gold") for x in (3.9, 8, 12.1) for z in (3.5, 12.5)] + [((x - .4, 5, z - .4), (x + .4, 6.4, z + .4), "sun") for x in (3.9, 8, 12.1) for z in (3.5, 12.5)]
             + [((x - .5, 3, 7.1), (x + .5, 5, 8.9), "gold") for x in (3.5, 12.5)] + [((x - .4, 5, 7.6), (x + .4, 6.4, 8.4), "sun") for x in (3.5, 12.5)]
             + [((7.2, 1.1, 12.9), (8.8, 2.4, 13.3), "red"), ((4.6, 1.3, 12.9), (5.6, 2.2, 13.2), "cyan"), ((10.4, 1.3, 12.9), (11.4, 2.2, 13.2), "cyan")],
    "cup": THINGS["stats"],
    # a bowl on a pillar, the plugin makes the fire
    "fire": [((4, 0, 4), (12, 1.5, 12), "night"), ((5, 1.5, 5), (11, 3, 11), "honey"), ((6, 3, 6), (10, 18, 10), "coal"), ((5.4, 9, 5.4), (10.6, 10.4, 10.6), "gold"), ((5, 18, 5), (11, 19.4, 11), "honey"),
             ((3.4, 19.4, 3.4), (12.6, 21.4, 12.6), "black"), ((2.4, 21.4, 2.4), (13.6, 23.4, 13.6), "gold"), ((3.6, 23.4, 3.6), (12.4, 23.5, 12.4), "red")],
    "crate": CRATE, "crate_lid": LID, "gift": GIFT, "gift_lid": BOW,
    "bomb": ball(8, 7.6, 8, 7, "gold", "sun") + FUSE,
    "ball": ball(8, 8, 8, 8, "black", "coal") + [((-.2, 7, 5), (16.2, 9.4, 11), "yellow"), ((5, 7, -.2), (11, 9.4, 16.2), "yellow"), ((1.9, 7, 1.9), (14.1, 9.4, 14.1), "yellow")] + [((6.6, 15.6, 6.6), (9.4, 17, 9.4), "steel"), ((7.5, 17, 7.5), (8.5, 19, 8.5), "red")],
    # a plate that shoots people away, in the way of +z
    "pad": [((-6, 0, -6), (22, 1, 22), "night"), ((-5, 1, -5), (21, 1.6, 21), "coal")] + [((-6, .1, z), (-5.4, 1.5, z + 2), "yellow") for z in range(-6, 22, 4)] + [((21.4, .1, z), (22, 1.5, z + 2), "yellow") for z in range(-6, 22, 4)]
           + [b for k in (-3, 4, 11) for i in range(6) for b in (((8 - (6 - i) * 1.6, 1.6, k + i), (8 - (6 - i) * 1.6 + 3, 2, k + i + 1), "cyan"), ((8 + (6 - i) * 1.6 - 3, 1.6, k + i), (8 + (6 - i) * 1.6, 2, k + i + 1), "cyan"))],
    # where the Roof Run starts
    "start": [((-6, 0, -6), (22, .5, 22), "night"), ((-5, .5, -5), (21, .8, 21), "leaf"), ((-4, .8, -4), (20, .9, 20), "green")]
             + [((-4 + i * 4 + (j % 2) * 2, .9, 14 + j * 2), (-2 + i * 4 + (j % 2) * 2, 1, 16 + j * 2), "white") for j in range(2) for i in range(6)]
             + [((8 - w, .9, 11 - i), (8 + w, 1, 12 - i), "white") for i, w in enumerate((2, 2, 2, 2, 2, 2, 6, 5, 4, 3, 2, 1))],
    "pointer": [((8 - i - .5, i * 1.2, 6), (8 + i + .5, (i + 1) * 1.2, 10), "red") for i in range(6)] + [((1.6, 7.2, 5.4), (14.4, 9.4, 10.6), "gold")],
}

SLICES = [("250", "E8382F"), ("750", "F6F1E4"), ("1.5K", "2563BE"), ("500", "FFC62B"), ("5K", "8B4DE0"), ("250", "F6F1E4"), ("2.5K", "2B8A44"), ("1K", "FFC62B"), ("500", "E8382F"), ("10K", "23262E")]


def wheel():
    """Slice 0 is at the top, the others follow like a clock. Wheel.java has the same list."""
    big, n = 512, len(SLICES)
    im = Image.new("RGBA", (big, big))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, big - 1, big - 1], fill=rgb("15171D") + (255,))
    d.ellipse([8, 8, big - 9, big - 9], fill=rgb("E5A01E") + (255,))
    d.ellipse([28, 28, big - 29, big - 29], fill=rgb("15171D") + (255,))
    for i, (_, c) in enumerate(SLICES):
        a = 360 / n * (i - .5) - 90
        d.pieslice([36, 36, big - 37, big - 37], a, a + 360 / n, fill=rgb(c) + (255,), outline=rgb("15171D") + (255,), width=5)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
    for i, (t, c) in enumerate(SLICES):
        part = Image.new("RGBA", (big, big))
        light = c in ("F6F1E4", "FFC62B")
        ImageDraw.Draw(part).text((46, big / 2), "$" + t, anchor="lm", font=font, fill=(rgb("15171D") if light else (255, 236, 150) if t == "10K" else (255, 255, 255)) + (255,),
                                  stroke_width=0 if light else 4, stroke_fill=rgb("15171D"))
        im.alpha_composite(part.rotate(-90 - 360 / n * i, Image.Resampling.BICUBIC))
    for i in range(n * 2):
        a = math.radians(360 / n * i / 2 + 180 / n)
        x, y = big / 2 + math.sin(a) * 238, big / 2 - math.cos(a) * 238
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=rgb("FFF6CF") + (255,))
    d.ellipse([big / 2 - 58, big / 2 - 58, big / 2 + 58, big / 2 + 58], fill=rgb("15171D") + (255,))
    d.ellipse([big / 2 - 50, big / 2 - 50, big / 2 + 50, big / 2 + 50], fill=rgb("FFC62B") + (255,))
    d.regular_polygon((big / 2, big / 2, 34), 5, fill=rgb("15171D") + (255,))
    im = im.resize((256, 256), Image.Resampling.LANCZOS)
    im.putalpha(im.getchannel("A").point(lambda v: 255 if v > 127 else 0))
    return im


def main():
    for k in ("items", "models/item", "textures/item"):
        shutil.rmtree(A / k / "plaza", ignore_errors=True)
        (A / k / "plaza").mkdir(parents=True)
    im = Image.new("RGBA", (16, 16))
    for i, c in enumerate(KEYS):
        im.paste(rgb(COLORS[c]) + (255,), (i % 8 * 2, i // 8 * 2, i % 8 * 2 + 2, i // 8 * 2 + 2))
    im.save(A / "textures/item/plaza/colors.png")
    wheel().save(A / "textures/item/plaza/wheel.png")
    for name, boxes in MODELS.items():
        out = []
        for a, b, c in boxes:
            assert all(-16 <= v <= 32 for v in (*a, *b)) and all(p < q for p, q in zip(a, b)), (name, a, b)
            i = KEYS.index(c)
            uv = [i % 8 * 2 + .5, i // 8 * 2 + .5, i % 8 * 2 + 1.5, i // 8 * 2 + 1.5]
            out.append({"from": [round(v, 3) for v in a], "to": [round(v, 3) for v in b], "faces": {s: {"uv": uv, "texture": "#0"} for s in ("north", "south", "east", "west", "up", "down")}})
        (A / f"models/item/plaza/{name}.json").write_text(json.dumps({"textures": {"0": "boomcity:item/plaza/colors", "particle": "boomcity:item/plaza/colors"}, "elements": out}, separators=(",", ":")) + "\n", newline="\n")
    (A / "models/item/plaza/wheel.json").write_text(json.dumps({"parent": "minecraft:item/generated", "textures": {"layer0": "boomcity:item/plaza/wheel"}}) + "\n", newline="\n")
    for name in [*MODELS, "wheel"]:
        (A / f"items/plaza/{name}.json").write_text(json.dumps({"model": {"type": "minecraft:model", "model": f"boomcity:item/plaza/{name}"}}) + "\n", newline="\n")


if __name__ == "__main__":
    main()
