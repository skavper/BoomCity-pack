"""Turns the stealth bomber from Gennie into item models of the pack.   usage: python tools/bomber/make_bomber.py

bomber.json is what Gennie made: a block display of the middle and the right half. This script mirrors it, paints it in the
colours of the F-15 and writes it the way the F-15 is written: all parts share one origin and one scale.
Gennie: 16 units are 1 block, -Z is the nose, +Y is up, +X is the right wing.
"""
import json, math, pathlib, random, shutil
import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1] / "pack/assets/boomcity"
NAME = "bomber"
ORIGIN = np.array([0.0, 13.0, 0.0])         # what the bomber turns around
SCALE = 0.17835                             # the scale of the F-15, so both planes are shown with the same number
SHEET, GLOW_SHEET, FRAMES = 512, 64, 8
MOVING = ("aileron", "flap", "stab", "rudder", "door", "bomb")   # these get a right and a left model
MIDDLE = ("airbrake", "flames")                                  # both sides in one model
LIMIT = 24                                  # Minecraft: -16 to 32, seen from the middle

# The greys of the F-15, from dark to light. A paint is a place in this row.
GREYS = ["#15141f", "#201f2d", "#2d2c3d", "#32364b", "#3e3e51", "#4d5468", "#596173", "#6b7486", "#727b89", "#8b959f", "#98a1a8", "#a6afb3", "#bfc6c4", "#dde0d8"]
COPPER = ["#33242e", "#4d3539", "#6c4a45", "#8b6455", "#aa836a", "#cfa67f"]
STRIPE = ["#6e2f2c", "#7f3a31", "#8d4232", "#a04c38", "#bd6644", "#cf7a50"]
YELLOW = ["#6b4a22", "#8f6a2c", "#c9953f", "#f8c25a", "#ffe9a0"]
GREEN, RED, WHITE = ["#2c5a40", "#3f8f5c", "#6fd08a", "#a8efb4"], ["#6b2228", "#a02d2c", "#d9443a", "#ff8a70"], ["#8b959f", "#bfc6c4", "#dde0d8", "#f4f4ea"]
PAINTS = {                                  # block of Gennie: colours, place of the top side, how much panels differ
    "gray_concrete": (GREYS, 7, 1), "light_gray_concrete": (GREYS, 9, 1), "black_terracotta": (GREYS, 4, 0), "black_concrete": (GREYS, 1, 0),
    "orange_terracotta": (COPPER, 3, 0), "red_terracotta": (STRIPE, 3, 0), "yellow_concrete": (YELLOW, 3, 0), "lime_concrete": (GREEN, 2, 0),
    "white_concrete": (WHITE, 2, 0), "red": (RED, 2, 0),
}
LEFT_LIGHT = {"lime_concrete": "red"}     # the light of the left wing tip has its own colour
GLASS, FIRE = "cyan_stained_glass", "orange_concrete"
SPECK = "#8d8a9c"
HOT, COLD = ("#cf5c34", "#ee8f3c", "#f8c25a", "#fff4c8"), ("#8aa2dc", "#c5d4ee", "#fff4c8", "#fff4c8")
HAIR = 0.06                                 # sides that would lie in one plane are kept this far apart, or they flicker
FACES = {"north": ((0, 0, -1), 0, 1), "south": ((0, 0, 1), 0, 1), "east": ((1, 0, 0), 2, 1), "west": ((-1, 0, 0), 2, 1), "up": ((0, 1, 0), 0, 2), "down": ((0, -1, 0), 0, 2)}
OTHER = {"east": "west", "west": "east"}
AXES = {"x": 0, "y": 1, "z": 2}
CIRCLE = {"x": (1, 2, 0), "y": (2, 0, 1), "z": (0, 1, 2)}


def turn(axis, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])


def angles(m):
    """A turn as x, y and z, in the order Minecraft applies them."""
    y = math.asin(max(-1.0, min(1.0, -m[2][0])))
    if abs(m[2][0]) > 0.99999:
        return math.degrees(math.atan2(-m[1][2], m[1][1])), math.degrees(y), 0.0
    return math.degrees(math.atan2(m[2][1], m[2][2])), math.degrees(y), math.degrees(math.atan2(m[1][0], m[0][0]))


def around(block, mid, size, m):
    mid, half = np.array(mid, float), np.array(size, float) / 2
    return block, mid - half, mid + half, m


def expand(e):
    """The boxes of one entry of Gennie as (block, from, to, turn around the middle)."""
    if isinstance(e, list):
        a, b, m = np.array(e[1:4], float), np.array(e[4:7], float), np.eye(3)
        for axis, degrees in zip(e[7::2], e[8::2]):
            m = turn(axis, degrees) @ m
        return [(e[0], np.minimum(a, b), np.maximum(a, b), m)]
    if "beam" in e:
        a, b = np.array(e["from"], float), np.array(e["to"], float)
        length = np.linalg.norm(b - a)
        d = (b - a) / length
        v, c = np.cross([0, 1, 0], d), d[1]
        k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
        m = turn("x", 180) if c < -0.99999 else np.eye(3) + k + k @ k / (1 + c)
        return [around(e["beam"], (a + b) / 2, (e["thick"], length, e.get("depth", e["thick"])), m)]
    u, v, w = CIRCLE[e["axis"]]
    if "cylinder" in e:
        out, (first, second) = [], [i for i in range(3) if i != w]
        lo, hi = sorted((e["from"], e["to"]))
        for i, (wide, high) in enumerate(((1, .414), (.414, 1), (.707, .707))):
            step = i * min(.05, (hi - lo) / 8)
            a, b = np.zeros(3), np.zeros(3)
            a[w], b[w] = lo + step, hi - step
            for k, at, part in ((first, e["at"][0], wide), (second, e["at"][1], high)):
                a[k], b[k] = at - e["r"] * part, at + e["r"] * part
            out.append((e["cylinder"], a, b, np.eye(3)))
        return out
    kind = "ring" if "ring" in e else "blades"
    blocks, n, out, size = e[kind] if isinstance(e[kind], list) else [e[kind]], round(e["n"]), [], np.zeros(3)
    if kind == "ring":
        far, size[u], size[v] = e["r"], e["thick"], 2 * (e["r"] + e["thick"] / 2) * math.tan(math.pi / n)
    else:
        far, size[u], size[v] = (e["from"] + e["to"]) / 2, e["to"] - e["from"], e["width"]
    size[w] = e["depth"]
    for i in range(n):
        d = e.get("phase", 0) + 360 * i / n
        mid = np.array(e["at"], float)
        mid[u] += far * math.cos(math.radians(d))
        mid[v] += far * math.sin(math.radians(d))
        out.append(around(blocks[i % len(blocks)], mid, size, turn(e["axis"], d) @ turn("xyz"[u], e.get("pitch", 0))))
    return out


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def paint(block, w, h, up, tone, dice):
    """One side of a panel in the style of the F-15: spots, rivets, a light and a dark rim. up: 1 = looks up, -1 = looks down."""
    if block == GLASS:
        pic = Image.new("RGBA", (w, h), (135, 179, 191, 150))
        for x in range(w):                  # two slanted glints
            for y in range(h):
                if (x + 2 * y) % 31 in (9, 10, 11, 15):
                    pic.putpixel((x, y), (221, 236, 236, 150))
        return pic
    colours, place, _ = PAINTS[block]
    small = len(colours) < 8
    base = place + tone - round((1 - up) * (1 if small else 1.2))
    def colour(step):
        return rgb(colours[max(0, min(len(colours) - 1, base + step))])
    pic = Image.new("RGBA", (w, h), colour(0))
    if block == "black_concrete":
        return pic
    def spot(c, most):
        a, b = dice.randint(1, most), dice.randint(1, most)
        x, y = dice.randrange(w), dice.randrange(h)
        pic.paste(c, (x, y, min(w, x + a), min(h, y + b)))
    for _ in range(round(w * h / 26)):
        spot(colour(dice.choice((-1, -1, 1, 1, 2) if not small else (-1, 1))), 3)
    if not small and w * h > 60 and dice.random() < .45:
        spot(rgb(SPECK), 2)
    if min(w, h) >= 5:
        long, across = (w, h) if w > h else (h, w)
        for k in range(13, long - 5, 13):   # seams of a long panel
            pic.paste(colour(-1), (k, 0, k + 1, h) if w > h else (0, k, w, k + 1))
        for x in range(1, w - 1, 4):
            for y in (1, h - 2):
                pic.putpixel((x, y), colour(-1))
    if h >= 3:
        pic.paste(colour(1), (0, 0, w, 1))
        pic.paste(colour(-1), (0, h - 1, w, h))
    return pic


def fire(w, h, frame, colours):
    """A jet of fire that gets thin downwards. Colours: the rim, beside it, inside, the middle."""
    dice, pic = random.Random(frame), Image.new("RGBA", (w, h))
    for y in range(h):
        half = (w / 2) * (1 - (y / h) ** 1.3) + dice.choice((-.6, 0, .5))
        for x in range(w):
            d = abs(x + .5 - w / 2)
            if d < half:
                rim = d / max(half, .1)
                pic.putpixel((x, y), rgb(colours[0 if rim > .8 else 1 if rim > .6 else 2 if rim > .35 or (y + frame) % 5 else 3]))
    return pic


def flickers(p, q):
    """Two sides in one plane that look the same way and overlap."""
    (n, mid, *across), (n2, mid2, *across2) = p, q
    gap = mid2 - mid
    if n @ n2 < .9999 or abs(gap @ n) > HAIR * .7:
        return False
    def reach(sides, axis):
        return sum(abs(s @ axis) for s in sides)
    return all(reach(across, a) + reach(across2, a) - abs(gap @ a) > .2 for a in (s / np.linalg.norm(s) for s in across + across2))


def apart(lo, hi, m, planes):
    """How much a box has to grow so that none of its sides flickers with an earlier box."""
    mid = (lo + hi) / 2
    for step in range(12):
        half = (hi - lo) / 2 + step * HAIR
        mine = [(m @ np.array(n, float), mid + m @ (np.array(n) * half), m[:, a] * half[a], m[:, b] * half[b]) for n, a, b in FACES.values()]
        if not any(flickers(p, q) for p in mine for q in planes):
            break
    planes += mine
    return step * HAIR


class Sheet:
    """Puts the painted sides on one picture, row by row."""
    def __init__(self):
        self.sides = []

    def add(self, pic):
        self.sides.append(pic)
        return len(self.sides) - 1

    def pack(self, size):
        order = sorted(range(len(self.sides)), key=lambda i: (-self.sides[i].height, -self.sides[i].width))
        sheet, place, x, y, row = Image.new("RGBA", (size, size)), {}, 0, 0, 0
        for i in order:
            p = self.sides[i]
            if x + p.width > size:
                x, y, row = 0, y + row, 0
            if y + p.height > size:
                raise SystemExit("the sheet is too small")
            sheet.paste(p, (x, y))
            place[i] = (x, y, x + p.width, y + p.height)
            x, row = x + p.width, max(row, p.height)
        return sheet, place


def fine(v):
    return round(float(v), 4) + 0.0


def sides(block, lo, hi, m, sheet, dice):
    """Paints the six sides and says where they are: side -> (number on the sheet, turned upside down)."""
    size, tone = hi - lo, dice.randint(-PAINTS[block][2], PAINTS[block][2]) if block in PAINTS else 0
    out = {}
    for f, (n, a, b) in FACES.items():
        w, h = (max(1, round(size[i])) for i in (a, b))
        out[f] = sheet.add(paint(block, w, h, float((m @ np.array(n))[1]), tone, dice))
    return out


def element(lo, hi, m, faces, place, size, mirror, glow):
    mid, half = (lo + hi) / 2, (hi - lo) / 2
    if mirror:
        flip = np.diag([-1.0, 1.0, 1.0])
        mid, m = flip @ mid, flip @ m @ flip
    mid = (mid - ORIGIN) * SCALE + 8
    e = {"from": [fine(v) for v in mid - half * SCALE], "to": [fine(v) for v in mid + half * SCALE], "faces": {}}
    for f, n in faces.items():
        x0, y0, x1, y1 = (v * 16 / size for v in place[n])
        if mirror:
            x0, x1, f = x1, x0, OTHER.get(f, f)
        if glow and f == "down":            # the fire points backwards on both sides
            y0, y1 = y1, y0
        e["faces"][f] = {"uv": [fine(v) for v in (x0, y0, x1, y1)], "texture": "#skin"}
    x, y, z = angles(m)
    if abs(x) + abs(y) + abs(z) > 1e-3:
        e["rotation"] = {"origin": [fine(v) for v in mid], "x": fine(x), "y": fine(y), "z": fine(z)}
    if glow:
        e |= {"light_emission": 15, "shade_direction_override": "up"}
    if max(abs(v - 8) for v in e["from"] + e["to"]) > LIMIT:
        raise SystemExit(f"a box is too far from the middle: {e['from']} {e['to']}")
    return e


def main():
    spec = json.loads((HERE / "bomber.json").read_text(encoding="utf-8"))
    dice, skin, parts, boxes, planes, fires = random.Random(2), Sheet(), {}, [], [], []
    for p in spec["parts"]:
        kind = p["name"].lower()
        if kind not in MOVING + MIDDLE:
            kind = "body"
        for block, lo, hi, m in (b for e in p["boxes"] for b in expand(e)):
            if block == FIRE:
                fires.append((lo, hi, m))
            else:
                right = sides(block, lo, hi, m, skin, dice)
                left = sides(LEFT_LIGHT[block], lo, hi, m, skin, dice) if block in LEFT_LIGHT else right
                grow = apart(lo, hi, m, planes)
                boxes.append((kind, lo - grow, hi + grow, m, right, left))
    sheet, place = skin.pack(SHEET)
    def put(name, e):
        parts.setdefault(name, []).append(e)
    for kind, lo, hi, m, right, left in boxes:
        single = kind in MIDDLE or kind == "body"
        middle = abs(lo[0] + hi[0]) < .02 and lo[0] < 0
        for mirror in (False, True)[:1 if middle else 2]:
            put(kind if single else f"{kind}_{'l' if mirror else 'r'}", element(lo, hi, m, left if mirror else right, place, SHEET, mirror, False))
    bombs = [b for b in boxes if b[0] == "bomb"]
    if bombs:                               # one bomb around its own middle, for the fall
        mid = (np.min([b[1] for b in bombs], axis=0) + np.max([b[2] for b in bombs], axis=0)) / 2 - ORIGIN
        parts["bomb"] = [element(lo - mid, hi - mid, m, faces, place, SHEET, False, False) for _, lo, hi, m, faces, _ in bombs]
    parts["far"] = [e for n, es in parts.items() if n != "bomb" for e in es]    # one still model for the other players
    glow = Image.new("RGBA", (GLOW_SHEET, GLOW_SHEET * FRAMES))
    flat = [f for f in fires if f[1][0] - f[0][0] > 1]      # like the F-15: a hot fire, a cold one behind it, four sheets each
    x = 0
    for (lo, hi, m), colours, back in zip(flat, (HOT, COLD), (0, 5)):
        w, h = round(hi[0] - lo[0]), round(hi[2] - lo[2])
        for i in range(FRAMES):
            glow.paste(fire(w, h, i, colours), (x, i * GLOW_SHEET))
        for degrees in (0, 45, 90, 135):
            for mirror in (False, True):
                move = np.array([0, 0, back])
                put("flames", element(lo + move, hi + move, turn("z", degrees) @ m, {"up": 0, "down": 0}, {0: (x, 0, x + w, h)}, GLOW_SHEET, mirror, True))
        x += w + 1
    folders = {k: ROOT / k / "item" / NAME if k != "items" else ROOT / k / NAME for k in ("models", "items", "textures")}
    for f in folders.values():
        shutil.rmtree(f, ignore_errors=True)
        f.mkdir(parents=True)
    sheet.save(folders["textures"] / "b2.png", optimize=True)
    glow.save(folders["textures"] / "glow.png", optimize=True)
    (folders["textures"] / "glow.png.mcmeta").write_text(json.dumps({"animation": {"frametime": 1, "interpolate": False}}), newline="\n")
    for name, els in sorted(parts.items()):
        tex = f"boomcity:item/{NAME}/{'glow' if name == 'flames' else 'b2'}"
        (folders["models"] / f"{name}.json").write_text(json.dumps({"textures": {"particle": tex, "skin": tex}, "elements": els}, separators=(",", ":")), newline="\n")
        (folders["items"] / f"{name}.json").write_text(json.dumps({"model": {"type": "minecraft:model", "model": f"boomcity:item/{NAME}/{name}"}}, separators=(",", ":")), newline="\n")
        print(f"{name:12} {len(els):4} cubes")


if __name__ == "__main__":
    main()
