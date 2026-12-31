"""The player list that comes with the Tab key: one table with the badge of the rank, the level, the head, the name and the numbers.
python3 tools/tab/tab.py client.jar      (needs Pillow), then python3 tools/build.py
It writes font/tab/ and textures/font/tab/ in pack/assets/boomcity. TabList.java in the plugin BoomLobby puts it all together and has
the same places. Change both together.

The jar is only read, to know where the small capital letters are in the picture of Minecraft. Nothing of Minecraft is copied.

Fonts   tab/top         the title, the line with the names of the columns, and everything around them
        tab/r0 to r9    one for each row: its part of the table, the badges, the letters, the pixels of the head, the bars of the ping,
                        and the end of the table right under the row
Everything that lies on top of something else is in the same font. Two fonts on top of each other can flicker."""
import json, sys, zipfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/hud"))
sys.dont_write_bytecode = True
import hud

OUT = ROOT / "pack/assets/boomcity"
WIDE, HALF = 375, 188           # a glyph can not be wider than 256, so there is a left and a right half
TOP = 2                         # the first line of the table, from the top of the screen
STRIP, HEAD, ROW, END = 24, 38, 16, 4       # the title, the title with the names of the columns, a row, the round end
LINE = 17                       # the game writes the first line of the list here
DARK, GOLD, EDGE = 200, (255, 210, 74, 255), "14100F"
TITLE = "ʙᴏᴍᴄɪᴛʏ"
COLOURS = ["8E94A6", "6CC24A", "4FA8F0", "F29A38", "E2503F", "A35CE6", "F5BE2E"]     # of the badges, from Rookie to Legend
ART = [     # 10 wide and 9 high, with the colours of the icons: brick, hammer, wrecking ball, dynamite, bomb, falling tower, crown
    ["..........", ".wwww.www.", ".ssss.sss.", "..........", ".www.wwww.", ".sss.ssss.", "..........", ".wwww.www.", ".ssss.sss."],
    [".wwwwww...", ".wwwwwww..", ".sswwwsww.", "...ww...w.", "...ww.....", "...nn.....", "...nn.....", "...nn.....", "...NN....."],
    ["yyyyyyyy..", "yy....s...", "......w...", "y.....s...", "....wwwww.", "...wwwwwss", "...wwwssss", "....sssss.", ".....sss.."],
    [".......yo.", "......s...", ".rrwrrwrr.", ".rrwrrwrr.", ".RRsRRsRR.", ".rrwrrwrr.", ".rrwrrwrr.", ".RRsRRsRR.", ".........."],
    [".......yo.", "......s.y.", ".....ss...", "..wwwws...", ".wwwwwws..", ".wwwwwss..", ".wwwwsss..", ".swwssss..", "..sssss..."],
    ["....www...", "....wss...", "...wwwss..", "...ycycs..", "...wwwss..", "..wwwwsss.", "..ycycycs.", "..wwwwsss.", "..wwwwsss."],
    ["....yy....", "....yy....", "y..yyyy..y", "yy.yyyy.yy", "yyyyyyyyyy", "yyyyyyyyyy", ".gggggggg.", ".grggcggr.", ".GGGGGGGG."]]


def shade(c, k):
    return tuple(int(max(0, min(255, v * k + max(0, k - 1) * 60))) for v in c[:3]) + (255,)


def badge(r):
    c, im = hud.rgba(COLOURS[r]), Image.new("RGBA", (16, 14))
    for y in range(14):
        for x in range(16):
            ex, ey = min(x, 15 - x), min(y, 13 - y)
            if ex + ey == 0:
                continue
            q = c
            if ex == 0 or ey == 0 or ex == ey == 1:
                q = hud.rgba(EDGE)
            elif y == 1 or x == 1:
                q = shade(c, 1.3)
            elif y >= 11 or x == 14:
                q = shade(c, .68)
            elif y >= 8 and (x + y) % 2 == 0 or y >= 10:
                q = shade(c, .82)
            im.putpixel((x, y), q)
    art = {(3 + x, 2 + y): hud.rgba(hud.PALETTE[ch]) for y, line in enumerate(ART[r]) for x, ch in enumerate(line) if ch != "."}
    for x, y in art:
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if q not in art and 1 <= q[0] < 15 and 1 <= q[1] < 13:
                im.putpixel(q, shade(c, .35))
    for p, q in art.items():
        im.putpixel(p, q)
    return im


def inside(x, y, w, h, r):
    """How much of this pixel is in a box with round corners."""
    x, y = min(x, w - 1 - x), min(y, h - 1 - y)
    return max(0.0, min(1.0, r + .4 - ((r - x - .5) ** 2 + (r - y - .5) ** 2) ** .5)) if x < r and y < r else 1.0


def row(fill, line=None):
    """A part of the table with the lighter box of a player in it."""
    im, box, w = Image.new("RGBA", (WIDE, ROW), (0, 0, 0, DARK)), Image.new("RGBA", (WIDE, ROW)), WIDE - 8
    for y in range(ROW - 1):
        for x in range(w):
            a = inside(x, y, w, ROW - 1, 3)
            c = line if line and (min(x, w - 1 - x) == 0 or min(y, ROW - 2 - y) == 0 or a > .3 and inside(x - 1, y - 1, w - 2, ROW - 3, 3) < .5) else fill
            box.putpixel((4 + x, y), c[:3] + (round(c[3] * a),))
    im.alpha_composite(box)
    return im


def head():
    """Solid, because the game draws a small dark box of its own behind it, and the boxes at the top of the screen are there too."""
    im = Image.new("RGBA", (WIDE, HEAD))
    for y in range(HEAD):
        for x in range(WIDE):
            a = inside(x, y, WIDE, 2 * HEAD, 4)
            im.putpixel((x, y), GOLD if y == STRIP - 1 else (0, 0, 0, round(255 * a)))
    return im


def end():
    im = Image.new("RGBA", (WIDE, END))
    for y in range(END):
        for x in range(WIDE):
            im.putpixel((x, y), (0, 0, 0, round(DARK * inside(x, END + y, WIDE, 2 * END, 4))))
    return im


def ping(n):
    im = Image.new("RGBA", (9, 7))
    for i in range(5):
        for y in range(5 - i, 7):
            im.putpixel((i * 2, y), hud.rgba("9BE86A" if n > 3 else "FFD24A" if n > 1 else "FF6B5E") if i < n else (90, 92, 100, 255))
    return im


def main():
    pics = OUT / "textures/font/tab"
    pics.mkdir(parents=True, exist_ok=True)
    (OUT / "font/tab").mkdir(parents=True, exist_ok=True)

    def save(im, name):
        im.save(pics / f"{name}.png")

    for name, im in {"top": head(), "end": end(), "row0": row((255, 255, 255, 34)), "row1": row((255, 255, 255, 20)), "own": row((255, 210, 74, 60), GOLD)}.items():
        save(im.crop((0, 0, HALF, im.height)), name + "_l")
        save(im.crop((HALF, 0, WIDE, im.height)), name + "_r")
    badges = Image.new("RGBA", (16 * 7, 14))
    for i in range(7):
        badges.paste(badge(i), (16 * i, 0))
    save(badges, "badges")
    bars = Image.new("RGBA", (9 * 5, 7))
    for i in range(5):
        bars.paste(ping(i + 1), (9 * i, 0))
    save(bars, "ping")
    # Runs of 1 to 10 pixels, each on a line of its own. The first and the last line of a head are two pixels high.
    for high in (1, 2):
        runs = Image.new("RGBA", (10, 10 * high))
        for n in range(10):
            runs.paste((255, 255, 255, 255), (0, n * high, n + 1, (n + 1) * high))
        save(runs, f"run{high}")

    # ---- fonts. y is always the first line of the picture, from the top of the screen ----
    space = {"type": "space", "advances": {" ": 4, **{chr(0xF100 + b): -(1 << b) for b in range(10)}, **{chr(0xF200 + b): 1 << b for b in range(10)}}}

    def pic(file, chars, high, y):
        return {"type": "bitmap", "file": file if ":" in file else f"boomcity:font/tab/{file}.png", "height": high, "ascent": LINE - y, "chars": chars}

    def halves(name, first, high, y):
        return [pic(name + "_l", [chr(first)], high, y), pic(name + "_r", [chr(first + 1)], high, y)]

    def letters(y):
        return pic("minecraft:font/ascii.png", ["".join(chr(r * 16 + c) if 33 <= r * 16 + c <= 126 else "\0" for c in range(16)) for r in range(16)], 8, y)

    def write(name, providers):
        (OUT / f"font/tab/{name}.json").write_text(json.dumps({"providers": [space] + providers}, separators=(",", ":")) + "\n")

    small = next(p for p in json.loads(zipfile.ZipFile(sys.argv[1]).read("assets/minecraft/font/include/default.json"))["providers"] if "nonlatin" in p.get("file", ""))
    grid = ["".join(c if c in TITLE else "\0" for c in line) for line in small["chars"]]
    title = lambda y, move: pic(small["file"], ["".join(chr(0xE010 + move + TITLE.index(c)) if c != "\0" else c for c in line) for line in grid], 16, y)
    # The title, twice: also two pixels lower for its shadow. The number of players and the names of the columns are in normal letters.
    names = letters(TOP + 27)
    online = pic("minecraft:font/ascii.png", ["".join(chr(0xE100 + r * 16 + c) if 33 <= r * 16 + c <= 126 else "\0" for c in range(16)) for r in range(16)], 8, TOP + 8)
    write("top", halves("top", 0xE000, HEAD, TOP) + [title(TOP + 2, 0), title(TOP + 4, 16), names, online])
    for i in range(10):
        y = TOP + HEAD + i * ROW
        p = halves(f"row{i % 2}", 0xE000, ROW, y) + halves("own", 0xE002, ROW, y) + halves("end", 0xE004, END, y + ROW)
        p += [pic("badges", ["".join(chr(0xE010 + n) for n in range(7))], 14, y), pic("ping", ["".join(chr(0xE020 + n) for n in range(5))], 7, y + 4), letters(y + 4)]
        for n in range(8):      # a line of the head
            high = 2 if n in (0, 7) else 1
            p.append(pic(f"run{high}", [chr(0xE100 + 16 * n + k) for k in range(10)], high, y + 2 + n + (n > 0)))
        write(f"r{i}", p)


if __name__ == "__main__":
    main()
