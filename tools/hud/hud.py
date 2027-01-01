"""Draws the boxes and icons of the screen: time, % destroyed, blocks and money at the top, the party list on the left, and
memory, CPU and tick time on the right for operators.
python3 tools/hud/hud.py ../boomcity      (needs Pillow), then python3 tools/build.py
It writes font/hud/ and textures/font/hud/v2/ in pack/assets/boomcity, and hud.txt in the plugin BoomVoxels: how wide every
picture and letter is. Hud.java there puts it all together. Change both together.

Fonts   hud/r1 to r5        the lines at the top: boxes, icons and Minecraft's own letters. A box of a building or a goal covers two of them
        hud/n0 to n7        the party list, one for each row: the box and the name
        hud/m0 to m7        the money in that row
        hud/s1 s2 s3        the three boxes for operators
        hud/t1              one of them under the minimap, in a match
        hud/b2 b3 b4        the box of the building that somebody attacks: all its pictures and its name. The number is the line where it starts
        hud/c2 c3 c4        the money in it
        hud/d2 d3 d4        the ID in it, in tiny letters
        hud/head            the pixels of the heads
        hud/level           the level bar at the bottom. hud/level_high is for the lobby: there it stands on our hotbar (tools/lobbybar)
        hud/goal            the arrow over the building that the objective is, in the world
        hud/sign            icons and letters for text in the world
Everything of the party list is LEFT too low, and the boxes for operators RIGHT. text.vsh (BoomCity, weapons/tools) brings them to
the edge of the screen and keeps their colours. In a game without that shader they are not there."""
import json, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "pack/assets/boomcity"
PLUGIN = Path(sys.argv[1]) / "voxels/src/main/resources/hud.txt" if len(sys.argv) > 1 else None
LEFT, RIGHT = -40000, -50000
BLACK = 122                      # how dark the boxes are, of 255
TOP, STEP, BOX = 4, 17, 14       # the first line, the next one, and how high a box is
ROWS, ROW, ROW_STEP = 8, 22, 24  # the party list
FIRST, SECOND = 3, 22            # where the game puts the names of the first and the second boss bar
MAP = 85                         # how much lower the one box for operators is in a match, under the minimap
BUILDING, STRIP = 32, 4          # how high the box of a building is, and the bar in it
PIECES = [1, 2, 4, 8, 16, 32, 64, 128]

# 13 x 13, '.' is empty. Every icon gets a dark line around it.
PALETTE = {"w": "FFFFFF", "l": "D9E6F2", "s": "A9BACB", "d": "6C7C90", "r": "E5533D", "R": "A92C2B", "o": "FF9D2E", "y": "FFE066", "g": "FFC21F",
           "G": "D98A0B", "b": "9C5A08", "c": "8FE3FF", "C": "3FA9F5", "B": "2463C9", "n": "B9793F", "N": "7A4A22", "e": "A5F06B", "E": "4FB848", "p": "2B7A3B"}
ICONS = {
    # an hourglass
    "time": ["RrrrrrrrR", ".lwcccws.", ".lwcccws.", "..lyygs..", "...lgs...", "...lgs...", "..lwgws..", ".lwwgyws.", ".lyygggs.", "RrrrrrrrR"],
    # a tower that breaks
    "city": ["....ss..l", "..sll.d..", "..slld..s", "sslBlds..", "slllldd..", "slBlBdsl.", "sllllddl.", "slBlBdsBd", "sllllddld", "slBlBdsBd"],
    # a hammer: blocks that you broke
    "block": ["...lls...", "..lwlssd.", ".lwllssdd", ".llllssdd", "..sllnsd.", "...snNdd.", "..nNN.dd.", ".nNN.....", "nNN......", "NN......."],
    # two piles of coins
    "money": ["....yyyyG", "....GGGGb", "....yyyyG", "....GGGGb", "yyyyoyyyG", "GGGGbGGGb", "yyyyoyyyG", "GGGGbGGGb", "yyyyoyyyG", "GGGGbGGGb"],
    # an explosion
    "boom": ["r...r...r", ".ro.r.or.", "..oyoyo..", ".roywyor.", "rroywwyrr", ".oywwwyo.", "..oywyo..", ".royoyor.", ".r.oro.r.", "r...r...r"],
    # two people
    "party": [".....ccc.", ".....cCC.", ".www.cCC.", ".wls..CB.", ".wls.CCCB", "..s..CCCB", ".wwls.CCB", "wwllss.CB", "wwllss.CB", "wllsss.BB"],
    # a memory stick. New icons go to the end, the plugin counts them.
    "ram": ["eeeeeeeee", "EddEddEdE", "EddEddEdE", "EddEddEdE", "EEEEEEEEE", "gggg.gggg", "gggg.gggg"],
    # a chip with legs
    "cpu": ["..s.s.s..", ".ddddddd.", "sdCCCCCds", ".dCcccCd.", "sdCcwcCds", ".dCcccCd.", "sdCCCCCds", ".ddddddd.", "..s.s.s.."],
    # a clock
    "tick": ["..sssss..", ".swwwwws.", "swwwrwwws", "swwwrwwws", "swwwrrrws", "swwwwwwws", "swwwwwwws", ".swwwwws.", "..sssss.."],
}
# The level bar. Everything of it is LEVEL too low and the part that fills FILL. text.vsh brings it to the bottom.
LEVEL, FILL = -70000, -80000
PANEL, BAR, SHINE = (190, 22), (182, 5), 28
SHINE_LOW, FLASH_LOW = -2000, -4000      # these two are the same place, but text.vsh has to know them
BAR_AT = 29                      # the top of the bar is this far over the bottom, exactly like Minecraft's XP bar
HIGHER = 18                      # so much higher it is in the lobby, over the five boxes
GOLDS = ["FFF0A8", "FFD95A", "FFC52E", "F0A51C", "C9790F"]
# The building box. Tiny letters, 5 high: for the rarity tags and the ID.
TINY = {
    "A": [".ww.", "w..w", "wwww", "w..w", "w..w"], "B": ["www.", "w..w", "www.", "w..w", "www."], "C": [".www", "w...", "w...", "w...", ".www"],
    "D": ["www.", "w..w", "w..w", "w..w", "www."], "E": ["wwww", "w...", "www.", "w...", "wwww"], "F": ["wwww", "w...", "www.", "w...", "w..."],
    "G": [".www", "w...", "w.ww", "w..w", ".www"], "H": ["w..w", "w..w", "wwww", "w..w", "w..w"], "I": ["www", ".w.", ".w.", ".w.", "www"],
    "J": ["..ww", "...w", "...w", "w..w", ".ww."], "K": ["w..w", "w.w.", "ww..", "w.w.", "w..w"], "L": ["w...", "w...", "w...", "w...", "wwww"],
    "M": ["w...w", "ww.ww", "w.w.w", "w...w", "w...w"], "N": ["w...w", "ww..w", "w.w.w", "w..ww", "w...w"], "O": [".ww.", "w..w", "w..w", "w..w", ".ww."],
    "P": ["www.", "w..w", "www.", "w...", "w..."], "Q": [".ww.", "w..w", "w..w", "w.w.", ".w.w"], "R": ["www.", "w..w", "www.", "w..w", "w..w"],
    "S": [".www", "w...", ".ww.", "...w", "www."], "T": ["wwwww", "..w..", "..w..", "..w..", "..w.."], "U": ["w..w", "w..w", "w..w", "w..w", ".ww."],
    "V": ["w...w", "w...w", ".w.w.", ".w.w.", "..w.."], "W": ["w...w", "w...w", "w.w.w", "ww.ww", "w...w"], "X": ["w..w", "w..w", ".ww.", "w..w", "w..w"],
    "Y": ["w...w", ".w.w.", "..w..", "..w..", "..w.."], "Z": ["wwww", "..w.", ".w..", "w...", "wwww"],
    "0": [".ww.", "w..w", "w..w", "w..w", ".ww."], "1": [".w.", "ww.", ".w.", ".w.", "www"], "2": ["www.", "...w", ".ww.", "w...", "wwww"],
    "3": ["www.", "...w", ".ww.", "...w", "www."], "4": ["w..w", "w..w", "wwww", "...w", "...w"], "5": ["wwww", "w...", "www.", "...w", "www."],
    "6": [".ww.", "w...", "www.", "w..w", ".ww."], "7": ["wwww", "...w", "..w.", ".w..", ".w.."], "8": [".ww.", "w..w", ".ww.", "w..w", ".ww."],
    "9": [".ww.", "w..w", ".www", "...w", ".ww."], "-": ["...", "...", "www", "...", "..."],
}
# The rarity tags: the edge, the light line under it, and the plate from top to bottom
TAGS = {
    "COMMON": ("3B424C", "98A3B0", "7C8794", "616B77"), "UNCOMMON": ("14501F", "62CF5C", "3FA944", "2B8236"), "RARE": ("12346F", "5FA6F7", "3479DB", "2459B0"),
    "EPIC": ("42146B", "BD78F5", "9143D6", "6C2BAB"), "LEGENDARY": ("753703", "FFC550", "EE9219", "C96C0B"),
}
# How hard it is to break: a happy face, a calm one, one that sweats, an angry one and a skull
FACE = ["..xxxxx..", ".x11111x.", "x1111111x", "x1111111x", "x2222222x", "x2222222x", "x2222223x", ".x33333x.", "..xxxxx.."]
FACES = [
    (("1C5A22", "B4F27A", "86DB58", "5DB446"), {(3, 3): "k", (5, 3): "k", (2, 5): "k", (6, 5): "k", (3, 6): "k", (4, 6): "k", (5, 6): "k"}),
    (("6B5A0C", "FFF08A", "F7D948", "D3AC2A"), {(3, 3): "k", (5, 3): "k", (3, 6): "k", (4, 6): "k", (5, 6): "k"}),
    (("7A4406", "FFDC6B", "FFBE3C", "DD9322"), {(3, 3): "k", (5, 3): "k", (3, 5): "k", (4, 5): "k", (5, 5): "k", (3, 6): "k", (4, 6): "k", (5, 6): "k", (7, 1): "c", (7, 2): "C", (8, 2): "C"}),
    (("6B1A0E", "FF9563", "F2653F", "C9422B"), {(2, 2): "k", (3, 3): "k", (6, 2): "k", (5, 3): "k", (3, 6): "k", (4, 5): "k", (5, 6): "k", (2, 7): "k", (6, 7): "k"}),
]
SKULL = ["..xxxxx..", ".xwwwwwx.", "xwwwwwwwx", "xwrkwrkwx", "xwkkwkkwx", "xlllkllsx", ".xlllllx.", ".xlklklx.", "..xxxxx.."]
# A steel beam that is cut, for the building box
BEAM = ["lllll.lll", "sssso.sss", "..dd...d.", "..d...dd.", "llll.olll", "sssss.sss"]
COIN = [".ygG.", "yyggG", "ygGgb", "yggGb", ".Ggb."]     # small, for the party list


def rgba(h, a=255):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def icon(grid, size):
    im = Image.new("RGBA", (size, size))
    w, h = max(map(len, grid)), len(grid)
    x0, y0 = (size - w) // 2, (size - h) // 2
    spots = {(x0 + x, y0 + y): PALETTE[c] for y, row in enumerate(grid) for x, c in enumerate(row) if c != "."}
    for (x, y) in spots:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in spots and 0 <= x + dx < size and 0 <= y + dy < size:
                im.putpixel((x + dx, y + dy), rgba("14100F"))
    for at, c in spots.items():
        im.putpixel(at, rgba(c))
    return im


def box(h):
    """The left end, the right end and the pieces between them. The corners are round."""
    left = Image.new("RGBA", (3, h), (0, 0, 0, BLACK))
    for x, y, a in ((0, 0, 0), (1, 0, .55), (0, 1, .55)):
        for yy in (y, h - 1 - y):
            left.putpixel((x, yy), (0, 0, 0, round(BLACK * a)))
    return {"left": left, "right": left.transpose(Image.Transpose.FLIP_LEFT_RIGHT),
            **{f"mid{w}": Image.new("RGBA", (w, h), (0, 0, 0, BLACK)) for w in PIECES}}


def tag(word):
    """A small plate with a word, like the rank tags of big servers."""
    edge, light, plate, low = map(rgba, TAGS[word])
    wide = sum(len(TINY[c][0]) + 1 for c in word) + 5
    im = Image.new("RGBA", (wide, 9), edge)
    for y in range(1, 8):
        for x in range(1, wide - 1):
            t = (y - 2) / 5
            im.putpixel((x, y), light if y == 1 else tuple(round(a + (b - a) * t) for a, b in zip(plate, low)))
    for x, y in ((0, 0), (wide - 1, 0), (0, 8), (wide - 1, 8)):
        im.putpixel((x, y), (0, 0, 0, 0))
    spots, at = [], 3
    for c in word:
        spots += [(at + x, 2 + y) for y, line in enumerate(TINY[c]) for x, p in enumerate(line) if p == "w"]
        at += len(TINY[c][0]) + 1
    for x, y in spots:                          # the shadow of the letters is the edge, but softer
        old = im.getpixel((x + 1, y + 1))
        im.putpixel((x + 1, y + 1), tuple(round(a * .35 + b * .65) for a, b in zip(old, edge)))
    for x, y in spots:
        im.putpixel((x, y), rgba("FFFFFF" if y < 5 else "EDF1F5"))
    return im


def goal():
    """An arrow that points down, in the two reds of the one in the box of the objective (kind 15 in tools/map/map.fsh.glsl)."""
    rows = ["...xxxxx...", "...xabbx...", "...xabbx...", "...xabbx...", "xxxxabbxxxx", "xaaaabbbbbx", ".xaaabbbbx.", "..xaabbbx..", "...xabbx...", "....xbx....", ".....x....."]
    colors = {"x": "120A0A", "a": "FF8A7E", "b": "E0503F"}
    im = Image.new("RGBA", (11, 11))
    for y, line in enumerate(rows):
        for x, c in enumerate(line):
            if c != ".":
                im.putpixel((x, y), rgba(colors[c]))
    return im


def face(n):
    im = Image.new("RGBA", (9, 9))
    grid, colors, more = (FACE, dict(zip("x123", FACES[n][0])), FACES[n][1]) if n < len(FACES) else (SKULL, {"x": "2A2230", "k": "2A2230", "r": "FF4A3D"}, {})
    for y, line in enumerate(grid):
        for x, c in enumerate(line):
            if c != ".":
                im.putpixel((x, y), rgba(colors.get(c) or PALETTE[c]))
    for at, c in more.items():
        im.putpixel(at, rgba("3A2412" if c == "k" else PALETTE[c]))
    return im


def panel():
    """The box of the level, with an empty groove for the bar."""
    w, h = PANEL
    im = Image.new("RGBA", PANEL, (0, 0, 0, BLACK))
    left, top = (w - BAR[0]) // 2, 13
    for x in range(BAR[0]):
        for y in range(BAR[1]):
            corner = x in (0, BAR[0] - 1) and y in (0, BAR[1] - 1)
            im.putpixel((left + x, top + y), (0, 0, 0, BLACK) if corner else (66, 69, 80, 235) if y else (42, 44, 52, 240))
    for x, y, a in ((0, 0, 0), (1, 0, .55), (0, 1, .55)):
        for xx in (x, w - 1 - x):
            for yy in (y, h - 1 - y):
                r, g, b, old = im.getpixel((xx, yy))
                im.putpixel((xx, yy), (r, g, b, round(old * a)))
    return im


def shine():
    """A slanted light that runs over the full bar. Soft in front and behind."""
    im = Image.new("RGBA", (SHINE, BAR[1]))
    for y in range(BAR[1]):
        for x in range(SHINE):
            far = abs(x - (SHINE - 1) / 2 + (y - 2) * 1.5) / 10
            im.putpixel((x, y), (255, 255, 255, max(1, round(190 * (1 - far)) if far < 1 else 0)))
    return im


def fill(white=False):
    """The full bar. text.vsh cuts it off where the XP end."""
    im = Image.new("RGBA", BAR)
    for y, c in enumerate(GOLDS):
        for x in range(BAR[0]):
            if not (x in (0, BAR[0] - 1) and y in (0, BAR[1] - 1)):
                im.putpixel((x, y), rgba("FFFFFF" if white else c))
    return im


def main():
    pics, tex = OUT / "textures/font/hud/v2", "boomcity:font/hud/v2/"
    pics.mkdir(parents=True, exist_ok=True)
    (OUT / "font/hud").mkdir(parents=True, exist_ok=True)
    space = {"type": "space", "advances": {" ": 4, **{chr(0xF100 + b): -(1 << b) for b in range(10)}, **{chr(0xF200 + b): 1 << b for b in range(10)}}}
    letters = ["".join(chr(r * 16 + c) if 33 <= r * 16 + c <= 126 else "\0" for c in range(16)) for r in range(16)]
    table = []

    def save(name, im):
        im.save(pics / (name + ".png"))

    def ascii_at(ascent):
        return {"type": "bitmap", "file": "minecraft:font/ascii.png", "height": 8, "ascent": ascent, "chars": letters}

    def pic(name, ch, h, ascent):
        return {"type": "bitmap", "file": tex + name + ".png", "height": h, "ascent": ascent, "chars": [ch]}

    def font(name, providers):
        (OUT / f"font/hud/{name}.json").write_text(json.dumps({"providers": [space] + providers}, ensure_ascii=True, separators=(",", ":")) + "\n")

    for size, h in (("line", BOX), ("row", ROW), ("building", BUILDING)):
        for n, im in box(h).items():
            save(f"{size}_{n}", im)
    for n, g in ICONS.items():
        save("icon_" + n, icon(g, 12))
    save("coin", icon(COIN, 7))
    save("beam", icon(BEAM, 11))
    for w in PIECES:                # white, the plugin gives it a colour. A little light at the top, darker at the bottom
        im = Image.new("RGBA", (w, STRIP))
        for y, c in enumerate((255, 236, 208, 172)):
            im.paste((c, c, c, 255), (0, y, w, y + 1))
        save(f"bar{w}", im)
    im = Image.new("RGBA", (9, 5))      # one of five parts of the bar that says how hard it is
    for y, c in enumerate((255, 238, 218, 196, 160)):
        im.paste((c, c, c, 255), (0, y, 9, y + 1))
    save("hard", im)
    for word in TAGS:
        save("tag_" + word.lower(), tag(word))
    for n in range(5):
        save(f"face{n + 1}", face(n))
    im = Image.new("RGBA", (6 * len(TINY), 5))
    for i, grid in enumerate(TINY.values()):
        for y, line in enumerate(grid):
            for x, c in enumerate(line):
                if c == "w":
                    im.putpixel((6 * i + x, y), (255, 255, 255, 255))
    save("tiny", im)
    pixels = Image.new("RGBA", (16 * 8, 2))
    for i in range(8):
        pixels.paste((255, 255, 255, 255), (16 * i, 0, 16 * i + 2 * (i + 1), 2))
    save("pixels", pixels)

    parts = ["left", "right"] + [f"mid{w}" for w in PIECES]

    def boxes(size, h, ascent):
        return [pic(f"{size}_{n}", chr(0xE000 + i), h, ascent) for i, n in enumerate(parts)]

    def line(up):               # up = how far the top of the box is over the line that letters stand on
        return boxes("line", BOX, up) + [pic("icon_" + n, chr(0xE020 + i), 12, up - 1) for i, n in enumerate(ICONS)] + [ascii_at(up - 4)]

    for r in range(5):
        font(f"r{r + 1}", line(FIRST + 7 - TOP - STEP * r))
    for r in range(3):
        font(f"s{r + 1}", line(FIRST + 7 - TOP - STEP * r + RIGHT))
    font("t1", line(FIRST + 7 - TOP - MAP + RIGHT))
    # In the world, glyphs on top of each other flicker. So there is no box here: the text display has its own background.
    font("sign", [pic("icon_" + n, chr(0xE020 + i), 9, 8) for i, n in enumerate(ICONS)] + [ascii_at(7)])
    save("goal", goal())
    font("goal", [pic("goal", "\ue000", 11, 10)])
    for r in range(2, 5):
        up = FIRST + 7 - TOP - STEP * (r - 1)
        font(f"b{r}", boxes("building", BUILDING, up) + [pic(f"bar{w}", chr(0xE011 + i), STRIP, up - 14) for i, w in enumerate(PIECES)]
             + [pic("tag_" + word.lower(), chr(0xE030 + i), 9, up - 3) for i, word in enumerate(TAGS)] + [pic(f"face{i + 1}", chr(0xE038 + i), 9, up - 20) for i in range(5)]
             + [pic("hard", "\ue040", 5, up - 22), pic("beam", "\ue041", 11, up - 19), pic("coin", "\ue010", 7, up - 21), ascii_at(up - 4)])
        font(f"c{r}", [ascii_at(up - 21)])
        font(f"d{r}", [{"type": "bitmap", "file": tex + "tiny.png", "height": 5, "ascent": up - 22, "chars": ["".join(TINY)]}])
    heads = []
    for r in range(ROWS):
        up = FIRST + 7 - TOP - ROW_STEP * r + LEFT
        font(f"n{r}", boxes("row", ROW, up) + [ascii_at(up - 3)])
        font(f"m{r}", [pic("coin", "\ue020", 7, up - 12), ascii_at(up - 12)])
        for y in range(8):
            first = 0xE000 + 8 * (8 * r + y)
            heads.append({"type": "bitmap", "file": tex + "pixels.png", "height": 2, "ascent": SECOND + 7 - TOP - ROW_STEP * r - 3 - 2 * y + LEFT,
                          "chars": ["".join(chr(first + i) for i in range(8))]})
    font("head", heads)

    save("level", panel())
    save("level_fill", fill())
    save("level_flash", fill(True))
    save("level_shine", shine())
    # A glyph at the top of the first boss bar with this ascent is `over` pixels over the bottom, when text.vsh has moved it.
    up = lambda over: FIRST + 7 + over
    font("level", [pic("level", "\ue000", PANEL[1], up(BAR_AT + 13) + LEVEL), pic("level_flash", "\ue001", BAR[1], up(BAR_AT) + FILL + FLASH_LOW),
                   pic("level_fill", "\ue002", BAR[1], up(BAR_AT) + FILL), pic("level_shine", "\ue003", BAR[1], up(BAR_AT) + FILL + SHINE_LOW), ascii_at(up(BAR_AT + 10) + LEVEL)])
    # In the lobby it stands on the five boxes of tools/lobbybar. text.vsh knows it by the 500 pixels that it is lower.
    high = lambda over: up(over + HIGHER) - 500
    font("level_high", [pic("level", "\ue000", PANEL[1], high(BAR_AT + 13) + LEVEL), pic("level_flash", "\ue001", BAR[1], high(BAR_AT) + FILL + FLASH_LOW),
                        pic("level_fill", "\ue002", BAR[1], high(BAR_AT) + FILL), pic("level_shine", "\ue003", BAR[1], high(BAR_AT) + FILL + SHINE_LOW), ascii_at(high(BAR_AT + 10) + LEVEL)])

    for i, n in enumerate(ICONS):
        table.append(f"icon {n} {icon(ICONS[n], 12).getbbox()[2]}")
    table.append(f"coin {icon(COIN, 7).getbbox()[2]}")
    table.append(f"beam {icon(BEAM, 11).getbbox()[2]}")
    table.append("tags " + " ".join(str(tag(word).width) for word in TAGS))
    table.append("tiny " + "".join(TINY) + " " + " ".join(str(len(g[0]) + 1) for g in TINY.values()))
    widths = json.loads((ROOT / "tools/boomcity_ui/art/minecraft_widths.json").read_text())
    table.append("letters " + " ".join(str(letter(widths, c)) for c in range(33, 127)))
    if PLUGIN:
        PLUGIN.write_text("\n".join(table) + "\n")
    print("\n".join(table))


def letter(widths, c):
    w = widths[chr(c)] if isinstance(widths, dict) else widths[c]
    return int(w)


if __name__ == "__main__":
    main()
