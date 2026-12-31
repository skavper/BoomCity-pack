"""Draws the boxes and icons of the screen: time, % destroyed, blocks and money at the top, the party list on the left, and
memory, CPU and tick time on the right for operators.
python3 tools/hud/hud.py ../boomcity      (needs Pillow), then python3 tools/build.py
It writes font/hud/ and textures/font/hud/v2/ in pack/assets/boomcity, and hud.txt in the plugin BoomVoxels: how wide every
picture and letter is. Hud.java there puts it all together. Change both together.

Fonts   hud/r1 r2 r3        the three lines at the top: boxes, icons and Minecraft's own letters
        hud/n0 to n7        the party list, one for each row: the box and the name
        hud/m0 to m7        the money in that row
        hud/s1 s2 s3        the three boxes for operators
        hud/b2 b3 b4        the box of the building that somebody attacks: box, icon, bar and its first line. The number is the line where it starts
        hud/c2 c3 c4        the last line in it, with a coin
        hud/head            the pixels of the heads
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
BUILDING, BAR = 36, 6            # how high the box of a building is, and the bar in it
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
    for w in PIECES:                # white, the plugin gives it a colour. A little light at the top, darker at the bottom
        im = Image.new("RGBA", (w, BAR))
        for y, c in enumerate((255, 255, 232, 214, 196, 176)):
            im.paste((c, c, c, 255), (0, y, w, y + 1))
        save(f"bar{w}", im)
    pixels = Image.new("RGBA", (16 * 8, 2))
    for i in range(8):
        pixels.paste((255, 255, 255, 255), (16 * i, 0, 16 * i + 2 * (i + 1), 2))
    save("pixels", pixels)

    parts = ["left", "right"] + [f"mid{w}" for w in PIECES]

    def boxes(size, h, ascent):
        return [pic(f"{size}_{n}", chr(0xE000 + i), h, ascent) for i, n in enumerate(parts)]

    def line(up):               # up = how far the top of the box is over the line that letters stand on
        return boxes("line", BOX, up) + [pic("icon_" + n, chr(0xE020 + i), 12, up - 1) for i, n in enumerate(ICONS)] + [ascii_at(up - 4)]

    for r in range(3):
        font(f"r{r + 1}", line(FIRST + 7 - TOP - STEP * r))
    for r in range(3):
        font(f"s{r + 1}", line(FIRST + 7 - TOP - STEP * r + RIGHT))
    # In the world, glyphs on top of each other flicker. So there is no box here: the text display has its own background.
    font("sign", [pic("icon_" + n, chr(0xE020 + i), 9, 8) for i, n in enumerate(ICONS)] + [ascii_at(7)])
    for r in range(2, 5):
        up = FIRST + 7 - TOP - STEP * (r - 1)
        font(f"b{r}", boxes("building", BUILDING, up) + [pic("icon_city", chr(0xE020 + list(ICONS).index("city")), 12, up - 1)]
             + [pic(f"bar{w}", chr(0xE011 + i), BAR, up - 15) for i, w in enumerate(PIECES)] + [ascii_at(up - 4)])
        font(f"c{r}", [pic("coin", "\ue010", 7, up - 25), ascii_at(up - 25)])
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

    for i, n in enumerate(ICONS):
        table.append(f"icon {n} {icon(ICONS[n], 12).getbbox()[2]}")
    table.append(f"coin {icon(COIN, 7).getbbox()[2]}")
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
