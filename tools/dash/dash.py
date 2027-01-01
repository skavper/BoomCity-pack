"""Draws the HUD of everything that a player can sit in or be: vehicles, planes and monsters. Round dark boxes like those at the top of the screen.
python3 tools/dash/dash.py ../boomcity [look.png]      (needs Pillow and numpy), then python3 tools/build.py
It writes font/hud/dash*.json and textures/font/hud/dash/ in pack/assets/boomcity, and dash.txt in the plugin BoomVoxels: how wide every picture is.
Dash.java there puts it together, with the numbers under BOX. Change both together.

Guns are pictures of their models. Everything else is drawn here. A new gun of BoomVehicles gets a picture by itself: run this again."""
import json, shutil, sys
from pathlib import Path
from PIL import Image
import art
from art import ASSETS, ROOT, SHARP, Pen, hud, rgb

A = ASSETS / "boomcity"
# ---- BOX: in pixels of the interface. The same numbers are in Dash.java ----
LINE = 72                       # the game writes the action bar this far over the bottom
BOTTOM, HIGH = 4, 34            # the boxes stand so far over the bottom, and are so high
ICON = 3, 24, 17                # the place of an icon: from the top of the box, how wide and how high it can be
LABEL, STRIP = 22, 29           # the tiny word and the line that loads, from the top of the box
STRIP_HIGH = 2
KEYS = 3, 10                    # the three rows of keys in the box of a plane
NOTE_GAP = 3                    # between the boxes and a message over them

MAIN = ["gun_mg", "gun_minigun", "gun_autocannon", "gun_cannon", "gun_missiles", "gun_twin", "gun_rail"]
TURNS = {"gun_cannon": (16, 104, 0), "gun_twin": (18, 112, 0), "gun_rail": (16, 104, 0), "gun_autocannon": (16, 104, 0), "side_missiles": (14, 104, 0)}


def drawn():
    """name: a picture"""
    o = {}
    p = Pen()                                                           # three flames out of an engine
    p.shape([(4, 5), (15, 16), (4, 27), (4, 20), (8, 16), (4, 12)], "FF7A1F").shape([(16, 5), (28, 16), (16, 27), (16, 19.5), (20, 16), (16, 12.5)], "FFC21F")
    p.shape([(16, 5), (28, 16), (16, 16), (20, 16), (16, 12.5)], "FFE58A").shape([(4, 5), (15, 16), (8, 16), (4, 12)], "FFA04A")
    o["boost"] = p
    p = Pen()                                                           # rounds of a gun
    for x in (3, 12.5, 22):
        p.box(x, 11, 7, 17, "D98A0B").box(x, 11, 3, 17, "FFC21F").box(x - .5, 26, 8, 3, "9C5A08").shape([(x, 11), (x + 3.5, 2), (x + 7, 11)], "B5552E").shape([(x, 11), (x + 3.5, 2), (x + 3.5, 11)], "F08A4A")
    o["rounds"] = p
    p = Pen()                                                           # a rocket that stands
    p.shape([(9, 20), (16, 15), (23, 20), (23, 27), (9, 27)], "A92C2B").box(12, 9, 8, 18, "A9BACB").box(12, 9, 4, 18, "F2F6FA").shape([(12, 9.4), (16, 1), (20, 9.4)], "A92C2B").shape([(12, 9.4), (16, 1), (16, 9.4)], "E5533D")
    p.box(12, 12, 8, 2.4, "FFC21F").box(13.5, 27, 5, 3, "FF9D2E").shape([(9, 20), (12, 17.6), (12, 27), (9, 27)], "E5533D")
    o["rocket"] = p
    p = Pen()                                                           # a fat yellow bomb that falls
    p.shape([(8, 2), (24, 2), (21, 9), (11, 9)], "6C7C90").box(14.5, 2, 3, 8, "A9BACB").dot(16, 15, 8, "D98A0B").box(8, 14, 16, 9, "D98A0B").dot(16, 22.5, 7.9, "D98A0B")
    p.dot(13.6, 15, 5.4, "FFC21F").box(8.2, 14, 7, 9, "FFC21F").dot(14, 22.4, 5.6, "FFC21F").box(8, 17, 16, 4.4, "2A2622").shape([(11, 17), (14, 17), (12, 21.4), (9, 21.4)], "FFE066").shape([(18, 17), (21, 17), (19, 21.4), (16, 21.4)], "FFE066")
    o["nuke"] = p
    p = Pen()                                                           # a plane that turns over
    p.arc(16, 16, 13, 200, 320, 3.4, "3FA9F5").shape([(22.5, 8), (31, 9.5), (28, 1.5)], "3FA9F5").arc(16, 16, 13, 20, 140, 3.4, "8FE3FF").shape([(9.5, 24), (1, 22.5), (4, 30.5)], "8FE3FF")
    p.shape([(16, 5.5), (18.4, 12), (26, 18), (26, 20.5), (18.4, 18.6), (18, 23), (21, 25.4), (11, 25.4), (14, 23), (13.6, 18.6), (6, 20.5), (6, 18), (13.6, 12)], "A9BACB")
    p.shape([(16, 5.5), (16, 25.4), (11, 25.4), (14, 23), (13.6, 18.6), (6, 20.5), (6, 18), (13.6, 12)], "F2F6FA")
    o["roll"] = p
    p = Pen()                                                           # four bright stars
    for x, y, r, a, b in ((16, 12, 11, "FF9D2E", "FFE58A"), (6, 24, 6.4, "E5533D", "FFC21F"), (26, 24, 6.4, "E5533D", "FFC21F")):
        for s, c in ((1, a), (.62, b), (.25, "FFFFFF")):
            q = r * s
            p.shape([(x, y - q), (x + q * .28, y - q * .28), (x + q, y), (x + q * .28, y + q * .28), (x, y + q), (x - q * .28, y + q * .28), (x - q, y), (x - q * .28, y - q * .28)], c)
    o["flares"] = p
    p = Pen()                                                           # a shield
    p.shape([(16, 2), (28, 6), (27, 18), (16, 30), (5, 18), (4, 6)], "3E8F46").shape([(16, 2), (16, 30), (5, 18), (4, 6)], "7BE06B").shape([(16, 7), (23.5, 9.5), (23, 17), (16, 24.5)], "59B84C").shape([(16, 7), (16, 24.5), (9, 17), (8.5, 9.5)], "B4F27A")
    o["hull"] = p
    o["hull_half"], o["hull_low"] = (recolour(p, t) for t in ({"3E8F46": "A56A08", "7BE06B": "FFC21F", "59B84C": "D98A0B", "B4F27A": "FFE58A"}, {"3E8F46": "7A1D1C", "7BE06B": "E5533D", "59B84C": "A92C2B", "B4F27A": "FF9563"}))
    p = Pen()                                                           # an hourglass
    p.shape([(7, 5), (25, 5), (17.6, 16), (25, 27), (7, 27), (14.4, 16)], "D9E6F2").shape([(10, 9), (22, 9), (16.6, 15.6), (15.4, 15.6)], "FFC21F").shape([(16, 18), (22.5, 27), (9.5, 27)], "FFC21F").shape([(16, 18), (16, 27), (9.5, 27)], "FFE58A")
    p.box(4, 2, 24, 4, "A92C2B", 1).box(4, 26, 24, 4, "A92C2B", 1).box(4, 2, 15, 4, "E5533D", 1).box(4, 26, 15, 4, "E5533D", 1)
    o["time"] = p
    skin, shade, light = "7A5A48", "553C30", "9C7860"
    p = Pen()                                                           # a fist that comes down on the ground
    p.box(10, 1, 11, 9, shade, 1).box(10, 1, 6, 9, skin, 1).box(7, 8, 17, 12, shade, 2).box(7, 8, 13, 11, skin, 2)
    for x in (8, 12, 16, 20):
        p.box(x, 14, 3.2, 6.4, light, 1.2)
    p.box(4, 22.5, 24, 3.4, "FF9D2E", 1).shape([(1, 15), (5, 20), (0, 21)], "FFC21F").shape([(31, 15), (27, 20), (32, 21)], "FFC21F").shape([(9, 26), (15, 26), (11, 31)], "E5533D").shape([(17, 26), (23, 26), (21, 31)], "E5533D")
    o["slam"] = p
    p = Pen()                                                           # up, over the ground
    p.shape([(16, 2), (28, 14), (21, 14), (21, 22), (11, 22), (11, 14), (4, 14)], "4FB848").shape([(16, 2), (16, 22), (11, 22), (11, 14), (4, 14)], "A5F06B").box(5, 25, 22, 4.4, "6C7C90", 1).box(5, 25, 13, 2, "A9BACB", 1)
    o["leap"] = p
    p = Pen()                                                           # a big stone
    p.shape([(8, 6), (19, 3), (28, 10), (29, 21), (21, 29), (9, 28), (3, 19)], "5D6570").shape([(8, 6), (19, 3), (17, 14), (6, 17), (4, 17)], "C4CBD4").shape([(4, 17), (17, 14), (16, 27), (9, 28), (3, 19)], "8B95A3").shape([(19, 3), (28, 10), (17, 14)], "98A2AF").line([(21, 15), (23, 19), (21, 23)], 1.6, "3B414C")
    o["rock"] = p
    p = Pen()                                                           # an angry face of a gorilla
    p.box(4, 4, 24, 24, "3A3A44", 7).box(4, 4, 15, 20, "50505C", 7).box(7, 9, 18, 9, "8A6A58", 3).box(8, 17, 16, 9, "A98570", 4)
    p.shape([(8, 9), (15, 13), (9, 15)], "E5533D").shape([(24, 9), (17, 13), (23, 15)], "E5533D").dot(11.4, 13, 1, "FFE066").dot(20.6, 13, 1, "FFE066").box(10.5, 20, 11, 4, "5A1418", 1).box(11.5, 20, 2, 2, "FFFFFF").box(18.5, 20, 2, 2, "FFFFFF")
    o["rage"] = p

    def flame(p, x, y, s, hot):
        for k, c in zip((1, .68, .36), hot):
            q = s * k
            p.shape([(x + dx * q, y + (1 - k) * s * .8 + dy * q) for dx, dy in ((0, -1.25), (.35, -.6), (.75, -.75), (.85, .1), (.6, .7), (0, 1), (-.6, .7), (-.85, .1), (-.6, -.45), (-.3, -.3))], c)
    p = Pen()
    flame(p, 16, 17.5, 13, ("E5533D", "FF9D2E", "FFE58A"))
    o["fire"] = p
    p = Pen()                                                           # a ball with a tail
    p.shape([(30, 1), (22, 21), (9, 9)], "E5533D").shape([(31, 9), (20, 25), (13, 13)], "A92C2B").shape([(26, 4), (19, 19), (11, 12)], "FF9D2E").dot(12, 20, 10.5, "E5533D").dot(11.4, 20.6, 7.8, "FF9D2E").dot(10.6, 21.2, 4.6, "FFE58A")
    o["ball"] = p
    p = Pen()                                                           # wind
    p.line([(2, 11), (20, 11)], 3.4, "D9E6F2").arc(20, 7, 4, 90, -170, 3.4, "D9E6F2").line([(2, 18), (25, 18)], 3.4, "8FE3FF").arc(25, 22, 4, -90, 130, 3.4, "8FE3FF").line([(5, 25), (15, 25)], 3.4, "A9BACB")
    o["gust"] = p
    p = Pen()                                                           # a wing
    p.shape([(3, 25), (8, 6), (14, 3), (30, 8), (24, 11), (25, 16), (19, 17), (18, 23), (12, 21)], "7E2AA8").shape([(3, 25), (8, 6), (14, 3), (30, 8), (12, 8)], "C77DF2").line([(10, 8), (24, 15)], 1.4, "5A1A7E").line([(10, 9), (17, 22)], 1.4, "5A1A7E")
    o["wing"] = p
    return {n: q.small() for n, q in o.items()}


def recolour(p, table):
    import numpy as np
    a = np.array(p.im)
    out = a.copy()
    for f, t in table.items():
        out[(a == rgb(f)).all(-1)] = rgb(t)
    q = Pen()
    q.im = Image.fromarray(out)
    return q


def fit(im):
    """Cut to even sizes, so that it never stands on half a pixel."""
    w, h = ICON[1] * SHARP, ICON[2] * SHARP
    if im.width > w or im.height > h:
        im = im.crop((max(0, (im.width - w) // 2), max(0, (im.height - h) // 2), min(im.width, (im.width + w) // 2), min(im.height, (im.height + h) // 2)))
    out = Image.new("RGBA", ((im.width + 1) // 2 * 2, h))
    out.alpha_composite(im, (0, (h - im.height) // 2))
    return out


def icons():
    """The drawn ones, the weapons, and the vehicles themselves."""
    out = drawn()
    have = art.gear.garage()
    for n in have:
        if n.startswith(("gun_", "side_")):
            out[n] = art.model(art.gear.vehicle(n), 48, 32, TURNS.get(n, (18, 118, 0)), 1.3)
        if n.startswith("veh_"):
            out[n] = art.model(art.gear.vehicle(n), 48, 34, (20, 132, 0), 1.25)
    return {n: fit(im) for n, im in out.items()}


def cap(word):
    """A key of the keyboard: white line, like the one of the Home button. 11 high."""
    t = art.tiny(word, rgb("FFFFFF"), 1)
    im = art.rounded(max(11, t.width + 6), 11, rgb("FFFFFF"), 1)
    im.alpha_composite(Image.new("RGBA", (im.width - 2, 9), (0, 0, 0, 0)), (1, 1))
    im.paste((20, 22, 26, 200), (1, 1, im.width - 1, 10))
    im.alpha_composite(t, ((im.width - t.width) // 2, 3))
    return im


def mouse(right):
    grid = ["..wwwww..", ".w..w..w.", "w...w...w", "w...w...w", "wwwwwwwww", "w.......w", "w.......w", "w.......w", "w.......w", ".w.....w.", "..wwwww.."]
    im = Image.new("RGBA", (9, 11))
    for y, r in enumerate(grid):
        for x, c in enumerate(r):
            inside = 0 < x < 8 and 0 < y < 10 and "w" in r[:x] and "w" in r[x:]
            if c == "w":
                im.putpixel((x, y), rgb("FFFFFF"))
            elif inside:
                im.putpixel((x, y), rgb("FFC21F") if y < 4 and (x > 4) == right else (20, 22, 26, 200))
    return im


CAPS = {"left": lambda: mouse(False), "right": lambda: mouse(True), **{k: (lambda k=k: cap(k)) for k in ("Q", "F", "SPACE", "SHIFT")}}


def row(keys, word, on):
    """A row in the box of a plane: small keys and what they do. 9 high. A pressed one is white."""
    wide = sum(10 for _ in keys)
    t = art.tiny(word, rgb("FFFFFF") if on else rgb("C8CDD5"), 1)
    im = Image.new("RGBA", (wide + 1 + t.width, 9))
    for i, k in enumerate(keys):
        b = art.rounded(9, 9, rgb("FFFFFF") if on else rgb("3C4048"), 1)
        q = art.tiny(k, rgb("16181C") if on else rgb("D9E6F2"), 1)
        b.alpha_composite(q, ((10 - q.width) // 2, 2))
        im.alpha_composite(b, (i * 10, 0))
    im.alpha_composite(t, (wide + 1, 2))
    return im


ROWS = [("W", "BOOST"), ("S", "BRAKE"), ("AD", "TURN")]


def main():
    d = A / "textures/font/hud/dash"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    table, pics = [], icons()
    space = {"type": "space", "advances": {" ": 4, **{chr(0xF100 + b): -(1 << b) for b in range(10)}, **{chr(0xF200 + b): 1 << b for b in range(10)}}}
    letters = ["".join(chr(r * 16 + c) if 33 <= r * 16 + c <= 126 else "\0" for c in range(16)) for r in range(16)]
    top = BOTTOM + HIGH

    def up(over):                       # the ascent of a picture whose top is so far over the bottom of the screen
        return 7 - (LINE - over)

    def pic(name, ch, im, over, high=None):
        im.save(d / (name + ".png"))
        # The game measures a picture up to its last pixel that is not empty.
        return {"type": "bitmap", "file": f"boomcity:font/hud/dash/{name}.png", "height": high or im.height, "ascent": up(over), "chars": [chr(ch)]}

    def width(im):
        return im.getbbox()[2]

    def font(name, providers):
        assert all(p["type"] == "space" or p["ascent"] <= p["height"] for p in providers)
        (A / f"font/hud/{name}.json").write_text(json.dumps({"providers": [space] + providers}, separators=(",", ":")) + "\n")

    def boxes(name, h, over):
        return [pic(f"{name}_{n}", 0xE000 + i, im, over) for i, (n, im) in enumerate(hud.box(h).items())]

    main = boxes("box", HIGH, top)
    for i, w in enumerate(hud.PIECES):
        main.append(pic(f"line{w}", 0xE011 + i, Image.new("RGBA", (w, STRIP_HIGH), rgb("FFFFFF")), top - STRIP))
    for i, (n, im) in enumerate(pics.items()):
        main.append(pic(n, 0xE100 + i, im, top - ICON[0], ICON[2]))
        table.append(f"icon {n} {(width(im) + 1) // SHARP}")
    for i, (n, f) in enumerate(CAPS.items()):
        im = f()
        main.append(pic("key_" + n.lower(), 0xE020 + i, im, top - ICON[0] - 3))
        table.append(f"key {n.lower()} {im.width}")
    for i, (keys, word) in enumerate(ROWS):
        for on in (0, 1):
            im = row(keys, word, on)
            main.append(pic(f"row_{keys.lower()}_{on}", 0xE040 + 2 * i + on, im, top - KEYS[0] - i * KEYS[1]))
        table.append(f"row {keys.lower()} {im.width}")
    main.append({"type": "bitmap", "file": "boomcity:font/hud/v2/tiny.png", "height": 5, "ascent": up(top - LABEL), "chars": ["".join(hud.TINY)]})
    font("dash", main)
    # Numbers twice as big as the normal letters, and the messages over the boxes.
    font("dash_big", [{"type": "bitmap", "file": "minecraft:font/ascii.png", "height": 16, "ascent": up(top - ICON[0] - 1), "chars": letters}])
    over = top + NOTE_GAP + hud.BOX
    font("dash_note", boxes("note", hud.BOX, over) + [{"type": "bitmap", "file": "minecraft:font/ascii.png", "height": 8, "ascent": up(over - 3), "chars": letters}])
    if len(sys.argv) > 1:
        (Path(sys.argv[1]) / "voxels/src/main/resources/dash.txt").write_text("\n".join(table) + "\n")
    if len(sys.argv) > 2:
        im = Image.new("RGBA", (640, 260), rgb("58667A"))
        x = y = 4
        for p in [*pics.values(), *(f().resize((f().width * 2, 22), 0) for f in CAPS.values()), *(row(*r, o).resize((row(*r, o).width * 2, 18), 0) for r in ROWS for o in (0, 1))]:
            if x + p.width > 636:
                x, y = 4, y + 42
            im.alpha_composite(p, (x, y))
            x += p.width + 6
        im.resize((1920, 780), 0).save(sys.argv[2])


if __name__ == "__main__":
    main()
