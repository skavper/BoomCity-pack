"""The big things that stand in the lobby: the podium, the lucky wheel, the crates, the golden bomb, the ball and the launch pads.
python3 tools/lobbybar/props.py      (needs Pillow), then python3 tools/build.py
Most models are lists of boxes, which paint.py gives their surface. The crate, the gift, the cup, the bombs, the pad and the stand of the wheel are made in Gennie (gennie.py); wheel.py and boards.py draw the wheel and the boards. 16 units are a block, x to the right, y up, the front is +z. The middle of the foot is 8, 0, 8.
It writes {items,models/item,textures/item}/plaza/ in pack/assets/boomcity. Podium.java, Fun.java, Wheel.java and Toys.java of BoomLobby put them up."""
import json, math, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import boards
import clipping
import gennie
import simple
import wheel
from paint import SIDES, Atlas

A = HERE.parents[1] / "pack/assets/boomcity"
COLORS = {"yellow": "FFC62B", "black": "2A2D36", "coal": "3B414E", "steel": "8C97A8", "white": "FFFFFF", "paper": "F4EFE2", "red": "E8382F",
          "green": "3FB55A", "leaf": "2B8A44", "gold": "F2B935", "honey": "C98A1C", "sun": "FFDF73", "silver": "C3CCD8", "chrome": "8F9BAC", "frost": "E4EAF1",
          "bronze": "D08048", "copper": "9C5B2E", "peach": "EDB283", "marble": "DDD8CC", "carpet": "BE2B28", "wine": "8E1F20", "night": "23262F", "cyan": "46D5F2", "rope": "CB8F4C", "ember": "FF7A1E", "iron": "5A6170", "lit": "FFE08A", "unlit": "7A4A1C"}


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


def stripes(x0, x1, y0, y1, z, wide=1.6, deep=.25):
    """A warning band on the front: yellow and black, every piece a little slanted by two steps."""
    out, n = [((x0, y0, z), (x1, y1, z + deep), "black")], int((x1 - x0) // (2 * wide))
    gap, half = (x1 - x0) / n, (y1 - y0) / 2
    for i in range(n):
        x = x0 + i * gap + .1
        out += [((x, y0 + .05, z + deep), (x + wide, y0 + half, z + deep + .1), "yellow"), ((x + .5, y0 + half, z + deep), (min(x1, x + wide + .5), y1 - .05, z + deep + .1), "yellow")]
    return out


def plinth(n, high, main, dark, light):
    """One step of the podium, 34 wide and 30 deep: a steel box with a frame in the metal of the medal. The name of the player stands on the dark plate at the front."""
    x0, x1, z0, z1 = -9, 25, -7, 23
    top = high - 3
    out = [((x0, 0, z0), (x1, 2, z1), "night"), ((x0 + .6, 2, z0 + .6), (x1 - .6, 3.2, z1 - .6), dark),
           ((x0 + 2, 3.2, z0 + 2), (x1 - 2, top, z1 - 2), "iron"), ((x0 + 1.2, top, z0 + 1.2), (x1 - 1.2, top + 1, z1 - 1.2), dark),
           ((x0, top + 1, z0), (x1, high - .4, z1), main), ((x0 + 1, high - .4, z0 + 1), (x1 - 1, high, z1 - 1), light),
           ((x0 + 3, high, z0 + 3), (x1 - 3, high + .2, z1 - 3), "coal"), ((x0 + 4, high + .2, z0 + 4), (x1 - 4, high + .4, z1 - 4), "carpet"), ((x0 + 5, high + .4, z0 + 5), (x1 - 5, high + .5, z1 - 5), "wine")]
    out += stripes(x0 + .8, x1 - .8, .35, 1.65, z1)
    # pillars on the corners, with bolts, rings and a lamp
    for z, out_z in ((z1 - 4, .3), (z0 + 1, -.3)):
        out += mirror([((x0 + 1, 3.2, z), (x0 + 4, top, z + 3), main), ((x0 + .7, 3.2, z - .3), (x0 + 4.3, 4.6, z + 3.3), dark), ((x0 + .7, top - 1.4, z - .3), (x0 + 4.3, top, z + 3.3), dark),
                       ((x0 + .8, high * .5 - .5, z - .2), (x0 + 4.2, high * .5 + .7, z + 3.2), dark)])
    out += mirror([((x0 + 2, y, z1 - 1), (x0 + 3, y + 1, z1 - .6), light) for y in (5.4, top - 3.2)])
    # the plate for the name, and over it the number between two stars
    front = z1 - 2
    out += [((-3.6, 3.6, front), (19.6, 9.4, front + 1), dark), ((-3, 4.1, front + .5), (19, 8.9, front + 1.3), "night")]
    out += mirror([((-3.45, y, front + 1), (-3.05, y + .4, front + 1.45), light) for y in (3.7, 8.9)])
    out += [((-4.3, 9.7, front), (20.3, top - .2, front + .3), "coal"), ((-3.8, 10.1, front + .3), (19.8, top - .6, front + .45), "night")]
    out += mirror([((-4.2, y, front + .3), (-3.4, y + .8, front + .8), "steel") for y in (9.8, top - 1.1)])
    room = top - 1 - 10
    px = min(1.75, room / 7)
    y = 10.2 + room / 2 + 3.5 * px
    out += sign(DIGIT[n], 8 - 3 * px + .3, y - .3, front + .2, px, dark, .7) + sign(DIGIT[n], 8 - 3 * px, y, front + .7, px, light, .9)
    s = px * .5
    for x in (-3.3, 19.3 - 7 * s):
        out += sign(STAR, x + .15, y - 3.5 * px + 3.5 * s - .15, front + .2, s, dark, .5) + sign(STAR, x, y - 3.5 * px + 3.5 * s, front + .5, s, main, .5)
    # lamps under the edge that shine on the number
    for x in (1, 13):
        out += [((x - .4, top - .9, front + .4), (x + 2.4, top - .1, front + 2.4), "coal"), ((x - .1, top - 1.1, front + .8), (x + 2.1, top - .9, front + 2.1), "lit")]
    # a sheet with bolts and a vent on both sides
    out += mirror([((x0 + 1.6, 5, z0 + 6), (x0 + 2, top - 1.6, z1 - 6), "coal")] + [((x0 + 1.2, y, z), (x0 + 1.6, y + .8, z + .8), "steel") for y in (5.4, top - 2.8) for z in (z0 + 6.5, z1 - 7.3)]
                  + [((x0 + 1.1, 7 + i * 1.7, z0 + 9), (x0 + 1.6, 7.8 + i * 1.7, z1 - 9), dark) for i in range(int((top - 10) / 1.7))])
    return out


def spike(x, z, big):
    """A point of the crown: three steps and a pearl."""
    w = 1.3 if big else 1
    out = [((x - w, 3, z - .5), (x + w, 4.4, z + .5), "gold"), ((x - w * .65, 4.4, z - .45), (x + w * .65, 5.8, z + .45), "gold")]
    top = 5.8
    if big:
        out.append(((x - .4, 5.8, z - .4), (x + .4, 7, z + .4), "gold"))
        top = 7
    return out + [((x - .55, top, z - .55), (x + .55, top + 1.1, z + .55), "sun")]


CROWN = [((3, 0, 3), (13, 3, 4), "gold"), ((3, 0, 12), (13, 3, 13), "gold"), ((3, 0, 4), (4, 3, 12), "gold"), ((12, 0, 4), (13, 3, 12), "gold"), ((2.6, 0, 2.6), (13.4, .8, 13.4), "honey"), ((4, .8, 4), (12, 2.2, 12), "carpet"), ((5, 2.2, 5), (11, 3.2, 11), "carpet")]
CROWN += [b for z in (3.5, 12.5) for x in (3.9, 8, 12.1) for b in spike(x, z, x == 8)] + mirror([((3, 3, 7), (4, 4.6, 9), "gold"), ((3.05, 4.6, 7.4), (3.95, 5.8, 8.6), "gold"), ((2.95, 5.8, 7.45), (4.05, 6.9, 8.55), "sun")])
CROWN += [((x, .25, z), (x + .5, .65, z + .25), "sun") for z in (13.4, 2.35) for x in (3.4, 4.8, 6.2, 9.3, 10.7, 12.1)]
CROWN += [((6.9, .95, 13), (9.1, 2.75, 13.2), "honey"), ((7.2, 1.15, 13.2), (8.8, 2.55, 13.6), "red"), ((7.4, 2.1, 13.6), (7.9, 2.4, 13.7), "peach")]
CROWN += mirror([((4.3, 1.15, 13), (5.9, 2.45, 13.2), "honey"), ((4.6, 1.35, 13.2), (5.6, 2.25, 13.45), "cyan"), ((2.7, 1.1, 7.2), (3, 2.6, 8.8), "red")])

MODELS = {
    "podium1": plinth(1, 31, "gold", "honey", "sun"), "podium2": plinth(2, 26, "silver", "chrome", "frost"), "podium3": plinth(3, 22, "bronze", "copper", "peach"),
    # the floor under the three steps. It is 2.6 times as big in the game
    "stage": [((-15, 0, -1), (31, 1, 17), "night"), ((-14.6, 1, -.6), (30.6, 1.5, 16.6), "coal")]
             + [((-14.6 + i * 1.413, .1, 16.9), (-14.6 + (i + .5) * 1.413, .95, 17.1), "yellow") for i in range(32)] + [((5.5, 1.5, 9), (10.5, 1.55, 16.6), "carpet")],
    "crown": CROWN,
    # a bowl on a pillar, the plugin makes the fire
    "fire": [((2.6, 0, 2.6), (13.4, 1, 13.4), "night"), ((3.4, 1, 3.4), (12.6, 2, 12.6), "honey"), ((4.4, 2, 4.4), (11.6, 3.4, 11.6), "coal"), ((6, 3.4, 6), (10, 18, 10), "iron"), ((5.4, 9, 5.4), (10.6, 10.4, 10.6), "gold"), ((5.6, 13.6, 5.6), (10.4, 14.4, 10.4), "coal"),
             ((5, 17, 5), (11, 18.4, 11), "honey"), ((4, 18.4, 4), (12, 20, 12), "black"), ((3, 20, 3), (13, 21.6, 13), "coal"), ((3.6, 21.6, 3.6), (12.4, 22.2, 12.4), "wine")]
            + stripes(3.2, 12.8, 20.2, 21.4, 13, 1.1, .15) + mirror([((2, 21.6, 2), (3.6, 23.4, 14), "gold")]) + [((3.6, 21.6, z), (12.4, 23.4, z + 1.6), "gold") for z in (2, 12.4)]
            + mirror([((1.4, 19.4, z), (3.6, 24.8, z + 2.2), "honey") for z in (1.4, 12.4)]) + mirror([((1.7, 24.8, z), (3.3, 25.6, z + 1.6), "sun") for z in (1.7, 12.7)])
            + mirror([((5.2, 3.4, z), (6.4, 9, z + 1.2), "gold") for z in (5.2, 9.6)]) + mirror([((4, 4.2, z), (5.2, 6.4, z + 1.2), "steel") for z in (5.2, 9.6)])
            # a gas pipe up the side with two clamps, and a small gauge
            + [((10.4, 3, 7.4), (11.4, 18.4, 8.4), "copper"), ((9.8, 5.6, 7), (11.7, 6.4, 8.8), "steel"), ((9.8, 15.4, 7), (11.7, 16.2, 8.8), "steel"), ((10.2, 11, 7), (12, 12.8, 8.8), "coal"), ((10.5, 11.3, 8.8), (11.7, 12.5, 9.05), "paper"), ((11, 11.8, 9.05), (11.2, 12.4, 9.15), "red")]
            + mirror([((4.8, y, 11.6), (5.6, y + .8, 11.9), "steel") for y in (2.3,)])
            + [((x, 22.2, z), (x + w, 22.2 + h, z + w), c) for x, z, w, h, c in ((4.2, 4.4, 2.6, 1.4, "coal"), (7.2, 4, 2.2, 1, "ember"), (9.6, 5, 2.4, 1.6, "coal"), (4, 7.4, 2, .9, "ember"), (6.4, 6.8, 3, 1.9, "coal"),
                                                                              (9.8, 8, 2, 1, "ember"), (4.4, 9.8, 2.4, 1.5, "coal"), (7.2, 10, 2, 1.1, "ember"), (9.4, 10.2, 2, 1.4, "coal"))],
    # where the Roof Run starts: a steel plate with lamps, and an arrow on green tread
    "start": [((-6, 0, -6), (22, .6, 22), "night"), ((-5.4, .6, -5.4), (21.4, .9, 21.4), "coal"), ((-3.4, .9, -3.4), (19.4, 1.1, 19.4), "leaf"), ((-2.8, 1.1, -2.8), (18.8, 1.2, 18.8), "green")]
             + [((x + (i % 2) * .8, 1.2, z), (x + (i % 2) * .8 + .7, 1.28, z + .25), "leaf") for i, z in enumerate(range(-2, 18, 2)) for x in range(-2, 18, 2)]
             + [((-5 + i * 2.65, .9, z), (-3.7 + i * 2.65, .98, z + 1.4), "yellow") for z in (-5.1, 19.7) for i in range(10)] + mirror([((-5.1, .9, -2.4 + i * 2.65), (-3.7, .98, -1.1 + i * 2.65), "yellow") for i in range(8)])
             + mirror([((-5.6, .6, z), (-2.8, 1.5, z + 2.8), "iron") for z in (-5.6, 18.8)]) + mirror([((-4.9, 1.5, z), (-3.5, 2.1, z + 1.4), "lit") for z in (-4.9, 19.5)])
             + [((-1.6 + i * 1.6 + (j % 2) * .8, 1.28, 14.4 + j * 1.6), (-.8 + i * 1.6 + (j % 2) * .8, 1.36, 16 + j * 1.6), "white") for j in range(2) for i in range(12)]
             + [((8 - w - .5, 1.28, 10.8 - i), (8 + w + .5, 1.4, 12.1 - i), "night") for i, w in enumerate((2, 2, 2, 2, 2, 2, 6, 5, 4, 3, 2, 1))]
             + [((8 - w, 1.4, 11 - i), (8 + w, 1.62, 12 - i), "white") for i, w in enumerate((2, 2, 2, 2, 2, 2, 6, 5, 4, 3, 2, 1))],
    "pointer": [((8 - i - .5, i * 1.2, 6), (8 + i + .5, (i + 1) * 1.2, 10), "red") for i in range(6)] + [((1.6, 7.2, 5.4), (14.4, 9.4, 10.6), "gold")],
    "lamps_on": wheel.lamps(True), "lamps_off": wheel.lamps(False),
    # a post with an arm, a plate hangs on it
    "post": [((5, 0, 5), (11, 1.2, 11), "night"), ((5.8, 1.2, 5.8), (10.2, 2.2, 10.2), "honey"), ((7, 2.2, 7), (9, 31, 9), "steel"), ((6.6, 12, 6.6), (9.4, 13.2, 9.4), "coal"), ((6.4, 24, 6.4), (9.6, 25.2, 9.6), "yellow"),
             ((6.4, 30.6, 6.4), (9.6, 31.4, 9.6), "honey"), ((7.2, 31.4, 7.2), (8.8, 32, 8.8), "lit")],
    **{name: boards.boxes(name)[0] for name in boards.BOARDS},
}

# made in Gennie: which model, which part of it, and how high its foot is there (a lid has its own foot). Fun.java has the same heights.
MADE = {"cup": ("stats", None, 0), "crate": ("crate", "", 0), "crate_lid": ("crate", "lid", 10), "gift": ("gift", "", 0), "gift_lid": ("gift", "lid", 12),
        "bomb": ("bomb", None, 0), "ball": ("ball", None, 0), "pad": ("pad", None, 0), "stand": ("stand", None, 0)}
DENSE = {"podium1": 1.5, "podium2": 1.5, "podium3": 1.5, "start": 1.5, "pointer": 2, "stage": 2, "crown": 2, "fire": 1.5, "lamps_on": 2, "lamps_off": 2, "board": 2, "board_top": 2, "post": 1.5}      # pixels in a unit, more for what is bigger in the game or smaller than a block

def face(name):
    """The screen of a board. Its picture is not on the one with all the surfaces."""
    if name not in boards.BOARDS:
        return []
    a, b = boards.boxes(name)[1]
    boards.screen(name).save(A / f"textures/item/plaza/{name}.png")
    return [{"from": [round(v, 3) for v in a], "to": [round(v, 3) for v in b], "faces": {"south": {"uv": [0, 0, 16, 16], "texture": "#1"}, "north": {"uv": [0, 0, .1, .1], "texture": "#1"}}}]


def put(name, elements, texture, second=None):
    more = {"1": f"boomcity:item/plaza/{second}"} if second else {}
    (A / f"models/item/plaza/{name}.json").write_text(json.dumps({"textures": {"0": f"boomcity:item/plaza/{texture}", **more, "particle": f"boomcity:item/plaza/{texture}"},
                                                                  "elements": clipping.settle(elements)}, separators=(",", ":")) + "\n", newline="\n")


def main():
    for k in ("items", "models/item", "textures/item"):
        shutil.rmtree(A / k / "plaza", ignore_errors=True)
        (A / k / "plaza").mkdir(parents=True)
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
                   for n, (a, b, _) in enumerate(boxes)] + face(name), "surfaces", name if name in boards.BOARDS else None)
    for name, (made, group, foot) in MADE.items():
        texture = name.removesuffix("_lid")
        gennie.texture(made).save(A / f"textures/item/plaza/{texture}.png")
        put(name, gennie.rounded(gennie.down(gennie.boxes(made, group), foot)), texture)
    for name, draw in wheel.PICTURES.items():
        draw().save(A / f"textures/item/plaza/{name}.png")
        (A / f"models/item/plaza/{name}.json").write_text(json.dumps({"parent": "minecraft:item/generated", "textures": {"layer0": f"boomcity:item/plaza/{name}"}}) + "\n", newline="\n")
    for name in [*MODELS, *MADE, *wheel.PICTURES]:
        (A / f"items/plaza/{name}.json").write_text(json.dumps({"model": {"type": "minecraft:model", "model": f"boomcity:item/plaza/{name}"}}) + "\n", newline="\n")
    simple.main()


if __name__ == "__main__":
    main()
