"""The big things that stand in the lobby: the podium, the lucky wheel, the crates, the golden bomb, the ball and the launch pads.
python3 tools/lobbybar/props.py      (needs Pillow), then python3 tools/build.py
Most models are lists of boxes, which paint.py gives their surface. The crate, the gift and the cup are made in Gennie (gennie.py). 16 units are a block, x to the right, y up, the front is +z. The middle of the foot is 8, 0, 8.
It writes {items,models/item,textures/item}/plaza/ in pack/assets/boomcity. Podium.java, Fun.java, Wheel.java and Toys.java of BoomLobby put them up."""
import json, math, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gennie
from paint import SIDES, Atlas

A = HERE.parents[1] / "pack/assets/boomcity"
COLORS = {"yellow": "FFC62B", "black": "2A2D36", "coal": "3B414E", "steel": "8C97A8", "white": "FFFFFF", "paper": "F4EFE2", "red": "E8382F",
          "green": "3FB55A", "leaf": "2B8A44", "gold": "F2B935", "honey": "C98A1C", "sun": "FFDF73", "silver": "C3CCD8", "chrome": "8F9BAC", "frost": "E4EAF1",
          "bronze": "D08048", "copper": "9C5B2E", "peach": "EDB283", "marble": "DDD8CC", "carpet": "BE2B28", "wine": "8E1F20", "night": "23262F", "cyan": "46D5F2", "rope": "CB8F4C", "ember": "FF7A1E"}
FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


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
    s = px * .5
    for x in (-3.5, 19.5 - 7 * s):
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


def ball(look, r=8):
    """A round thing around 8, 8, 8 of whole units. Its boxes never overlap, so nothing flickers. paint.balls gives it its colours."""
    full = {(x, y, z) for x in range(-r, r) for y in range(-r, r) for z in range(-r, r) if math.hypot(x + .5, y + .5, z + .5) <= r + .05}
    out, y = [], -r
    while y < r:
        layer = {(x, z) for x, q, z in full if q == y}
        top = y + 1
        while top < r and {(x, z) for x, q, z in full if q == top} == layer:
            top += 1
        rows = [(z, min(x for x, q in layer if q == z), max(x for x, q in layer if q == z) + 1) for z in sorted({z for _, z in layer})]
        while rows:                                 # rows of the same width are one box
            same = [row for row in rows if row[1:] == rows[0][1:] and row[0] - rows[0][0] == rows.index(row)]
            z, x0, x1 = rows[0]
            out.append(((8 + x0, 8 + y, 8 + z), (8 + x1, 8 + top, 8 + z + len(same)), look))
            rows = rows[len(same):]
        y = top
    return out


FUSE = [((5.5, 15.4, 5.5), (10.5, 16.6, 10.5), "steel"), ((6.2, 16.6, 6.2), (9.8, 17.6, 9.8), "chrome"), ((7.3, 17.6, 7.3), (8.7, 19.8, 8.7), "rope"), ((7.8, 19.6, 7.35), (10.4, 20.9, 8.65), "rope"), ((10.2, 19.8, 6.9), (12.2, 21.8, 9.1), "red"), ((10.7, 20.3, 7.4), (11.7, 23, 8.6), "yellow"), ((9.9, 20.4, 7.5), (12.5, 21.3, 8.5), "sun")]

MODELS = {
    "podium1": plinth(1, 31, "gold", "honey", "sun"), "podium2": plinth(2, 26, "silver", "chrome", "frost"), "podium3": plinth(3, 22, "bronze", "copper", "peach"),
    # the floor under the three steps. It is 2.6 times as big in the game
    "stage": [((-15, 0, -1), (31, 1, 17), "night"), ((-14.6, 1, -.6), (30.6, 1.5, 16.6), "coal")]
             + [((-14.6 + i * 1.413, .1, 16.9), (-14.6 + (i + .5) * 1.413, .95, 17.1), "yellow") for i in range(32)] + [((5.5, 1.5, 9), (10.5, 1.55, 16.6), "carpet")],
    "crown": [((3, 0, 3), (13, 3, 4), "gold"), ((3, 0, 12), (13, 3, 13), "gold"), ((3, 0, 4), (4, 3, 12), "gold"), ((12, 0, 4), (13, 3, 12), "gold"), ((2.7, 0, 2.7), (13.3, .8, 13.3), "honey"), ((4, .7, 4), (12, .9, 12), "carpet")]
             + [((x - .9, 3, z - .5), (x + .9, 5, z + .5), "gold") for x in (3.9, 8, 12.1) for z in (3.5, 12.5)] + [((x - .4, 5, z - .4), (x + .4, 6.4, z + .4), "sun") for x in (3.9, 8, 12.1) for z in (3.5, 12.5)]
             + [((x - .5, 3, 7.1), (x + .5, 5, 8.9), "gold") for x in (3.5, 12.5)] + [((x - .4, 5, 7.6), (x + .4, 6.4, 8.4), "sun") for x in (3.5, 12.5)]
             + [((7.2, 1.1, 12.9), (8.8, 2.4, 13.3), "red"), ((4.6, 1.3, 12.9), (5.6, 2.2, 13.2), "cyan"), ((10.4, 1.3, 12.9), (11.4, 2.2, 13.2), "cyan")],
    # a bowl on a pillar, the plugin makes the fire
    "fire": [((3, 0, 3), (13, 1.5, 13), "night"), ((4, 1.5, 4), (12, 3, 12), "honey"), ((5, 3, 5), (11, 4.2, 11), "coal"), ((6, 4.2, 6), (10, 18, 10), "coal"), ((5.4, 9, 5.4), (10.6, 10.4, 10.6), "gold"),
             ((5, 17, 5), (11, 18.4, 11), "honey"), ((4, 18.4, 4), (12, 20, 12), "black"), ((3, 20, 3), (13, 21.6, 13), "black"), ((3.6, 21.6, 3.6), (12.4, 22.2, 12.4), "wine")]
            + mirror([((2, 21.6, 2), (3.6, 23.4, 14), "gold")]) + [((3.6, 21.6, z), (12.4, 23.4, z + 1.6), "gold") for z in (2, 12.4)]
            + mirror([((1.4, 19.4, z), (3.6, 24.8, z + 2.2), "honey") for z in (1.4, 12.4)])
            + mirror([((5.4, 4.2, z), (6.6, 9, z + 1.2), "gold") for z in (5.4, 9.4)])
            + [((x, 22.2, z), (x + w, 22.2 + h, z + w), c) for x, z, w, h, c in ((4.2, 4.4, 2.6, 1.4, "coal"), (7.2, 4, 2.2, 1, "ember"), (9.6, 5, 2.4, 1.6, "coal"), (4, 7.4, 2, .9, "ember"), (6.4, 6.8, 3, 1.9, "coal"),
                                                                              (9.8, 8, 2, 1, "ember"), (4.4, 9.8, 2.4, 1.5, "coal"), (7.2, 10, 2, 1.1, "ember"), (9.4, 10.2, 2, 1.4, "coal"))],
    "bomb": ball("bomb") + FUSE,
    "ball": ball("ball"),
    # a plate that shoots people away, in the way of +z
    "pad": [((-6, 0, -6), (22, 1, 22), "night"), ((-5, 1, -5), (21, 1.6, 21), "coal")] + [((-6, .1, z), (-5.4, 1.5, z + 2), "yellow") for z in range(-6, 22, 4)] + [((21.4, .1, z), (22, 1.5, z + 2), "yellow") for z in range(-6, 22, 4)]
           + [b for k in (-3, 4, 11) for i in range(6) for b in (((8 - (6 - i) * 1.6, 1.6, k + i), (8 - (6 - i) * 1.6 + 3, 2, k + i + 1), "cyan"), ((8 + (6 - i) * 1.6 - 3, 1.6, k + i), (8 + (6 - i) * 1.6, 2, k + i + 1), "cyan"))],
    # where the Roof Run starts
    "start": [((-6, 0, -6), (22, .5, 22), "night"), ((-5, .5, -5), (21, .8, 21), "leaf"), ((-4, .8, -4), (20, .9, 20), "green")]
             + [((-4 + i * 4 + (j % 2) * 2, .9, 14 + j * 2), (-2 + i * 4 + (j % 2) * 2, 1, 16 + j * 2), "white") for j in range(2) for i in range(6)]
             + [((8 - w, .9, 11 - i), (8 + w, 1, 12 - i), "white") for i, w in enumerate((2, 2, 2, 2, 2, 2, 6, 5, 4, 3, 2, 1))],
    "pointer": [((8 - i - .5, i * 1.2, 6), (8 + i + .5, (i + 1) * 1.2, 10), "red") for i in range(6)] + [((1.6, 7.2, 5.4), (14.4, 9.4, 10.6), "gold")],
}

# made in Gennie: which model, which part of it, and how high its foot is there (a lid has its own foot). Fun.java has the same heights.
MADE = {"cup": ("stats", None, 0), "crate": ("crate", "", 0), "crate_lid": ("crate", "lid", 10), "gift": ("gift", "", 0), "gift_lid": ("gift", "lid", 12)}
DENSE = {"stage": 2, "crown": 2, "fire": 1.5}      # pixels in a unit, more for what is bigger in the game or smaller than a block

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
    font = ImageFont.truetype(str(FONT), 44)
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


def put(name, elements, texture):
    (A / f"models/item/plaza/{name}.json").write_text(json.dumps({"textures": {"0": f"boomcity:item/plaza/{texture}", "particle": f"boomcity:item/plaza/{texture}"},
                                                                  "elements": elements}, separators=(",", ":")) + "\n", newline="\n")


def main():
    disc = A / "textures/item/plaza/wheel.png"
    disc = wheel() if FONT.exists() else Image.open(disc).copy()      # without the font the wheel stays as it is
    for k in ("items", "models/item", "textures/item"):
        shutil.rmtree(A / k / "plaza", ignore_errors=True)
        (A / k / "plaza").mkdir(parents=True)
    disc.save(A / "textures/item/plaza/wheel.png")
    atlas = Atlas({n: rgb(c) for n, c in COLORS.items()})
    keys = {}
    for name, boxes in MODELS.items():
        for n, (a, b, c) in enumerate(boxes):
            assert all(-16 <= v <= 32 for v in (*a, *b)) and all(p < q for p, q in zip(a, b)), (name, a, b)
            for side in SIDES:
                keys[name, n, side] = atlas.side(c, a, b, side, DENSE.get(name, 1), n)
    atlas.pack().save(A / "textures/item/plaza/surfaces.png")
    for name, boxes in MODELS.items():
        put(name, [{"from": [round(v, 3) for v in a], "to": [round(v, 3) for v in b], "faces": {s: {"uv": atlas.uv(keys[name, n, s]), "texture": "#0"} for s in SIDES}}
                   for n, (a, b, _) in enumerate(boxes)], "surfaces")
    for name, (made, group, foot) in MADE.items():
        texture = name.removesuffix("_lid")
        gennie.texture(made).save(A / f"textures/item/plaza/{texture}.png")
        put(name, gennie.rounded(gennie.down(gennie.boxes(made, group), foot)), texture)
    (A / "models/item/plaza/wheel.json").write_text(json.dumps({"parent": "minecraft:item/generated", "textures": {"layer0": "boomcity:item/plaza/wheel"}}) + "\n", newline="\n")
    for name in [*MODELS, *MADE, "wheel"]:
        (A / f"items/plaza/{name}.json").write_text(json.dumps({"model": {"type": "minecraft:model", "model": f"boomcity:item/plaza/{name}"}}) + "\n", newline="\n")


if __name__ == "__main__":
    main()
