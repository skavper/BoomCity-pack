"""Draws the plates of the lobby: the tags over the players and the signs over everything that somebody can use.
python3 tools/lobbybar/plates.py ../boomcity      (needs Pillow), then python3 tools/build.py
It writes font/plate/ and textures/font/plate/ in pack/assets/boomcity, and plate.txt in the plugin BoomLobby: how wide the letters are.
Plate.java there puts a plate together. Change both together.

A plate is a cap with an emblem, pieces of 32, 8 and 1 that make it as long as the text, and an end. It is HIGH units high, and a unit is
DENSE pixels, so it stays sharp close up. Fonts: plate/back (the plates), plate/one and plate/two (the letters of the upper and the lower
line), plate/small (the emblems for the chat and the player list), plate/board (the letters of the boards)."""
import json, math, sys
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "pack/assets/boomcity"
OSWALD = ROOT / "tools/menus/font/Oswald.ttf"
DENSE, FINE = 3, 4                          # pixels in a unit, and how much finer it is drawn
HIGH, CAP, END, PIECES = 26, 30, 5, (32, 8, 1)
TOP, FOOT = 3, 23                           # the bar behind the text, in a cap of 26
UP = 15                                     # how far the top of a plate is over the line that letters stand on
K = DENSE * FINE

# name: main, dark, light. The first seven are the ranks from low to high, then the three best players, then the places of the lobby.
RANKS = {"rookie": ("9AA3B2", "4A5160", "DDE3EC"), "breaker": ("7CC24E", "2F5A24", "CDF7A4"), "wrecker": ("5FB4E8", "1F4E78", "C9EEFF"), "demolisher": ("F2943A", "7E3D12", "FFD9A0"),
         "destroyer": ("E5483C", "701A1C", "FFB09A"), "titan": ("A766F0", "46207E", "E6CBFF"), "legend": ("F5BC34", "8A5210", "FFF0A8")}
BEST = {"first": ("F5BC34", "8A5210", "FFF3B8"), "second": ("C4CEDB", "5B6675", "FFFFFF"), "third": ("D2824A", "6B3718", "FFD2A8")}
PLACES = {"play": ("F2B92E", "7E5310", "FFEFA6"), "wheel": ("E5483C", "701A1C", "FFB09A"), "crate": ("93A04E", "3C4523", "DDE8A2"), "gift": ("D8437E", "661A3C", "FFB4D2"), "shop": ("F2943A", "7E3D12", "FFD9A0"),
          "quests": ("5FB4E8", "1F4E78", "C9EEFF"), "run": ("5CC476", "1E5A34", "BFF7CB"), "top": ("F5BC34", "8A5210", "FFF3B8")}


def rgb(h, a=255):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def mix(a, b, t):
    return tuple(round(p + (q - p) * t) for p, q in zip(a, b))


def shade(size, top, foot):
    w, h = size
    im = Image.new("RGBA", (1, h))
    im.putdata([mix(top, foot, y / max(1, h - 1)) for y in range(h)])
    return im.resize(size)


def shape(size, draw):
    m = Image.new("L", size)
    draw(ImageDraw.Draw(m))
    return m


def fill(im, mask, top, foot):
    """Fills a shape from its own top to its foot."""
    b = mask.getbbox()
    if b:
        im.paste(shade((b[2] - b[0], b[3] - b[1]), top, foot), b[:2], mask.crop(b))


def grow(mask, by):
    return mask.filter(ImageFilter.MaxFilter(2 * by + 1)) if by > 0 else mask.filter(ImageFilter.MinFilter(-2 * by + 1))


def poly(points, size, at=(0, 0), k=K):
    return shape(size, lambda d: d.polygon([((x + at[0]) * k, (y + at[1]) * k) for x, y in points], fill=255))


def rod(d, a, b, w, k=K):
    (x0, y0), (x1, y1) = a, b
    far = math.hypot(x1 - x0, y1 - y0)
    nx, ny = (y1 - y0) / far * w / 2, (x0 - x1) / far * w / 2
    d.polygon([(p * k, q * k) for p, q in ((x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny))], fill=255)


def disc(d, x, y, r, k=K, color=255):
    d.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], fill=color)


def star(x, y, r, inner=.45, n=5):
    return [(x + math.sin(math.pi * i / n) * (r if i % 2 == 0 else r * inner), y - math.cos(math.pi * i / n) * (r if i % 2 == 0 else r * inner)) for i in range(2 * n)]


def mark(name, d):
    """The picture on an emblem, around 0, 0 and about 12 wide. It is one shape; holes are drawn with 0."""
    s = lambda pts, c=255: d.polygon([((x + 13) * K, (y + 13) * K) for x, y in pts], fill=c)
    o = lambda x, y, r, c=255: disc(d, x + 13, y + 13, r, color=c)
    line = lambda a, b, w: rod(d, (a[0] + 13, a[1] + 13), (b[0] + 13, b[1] + 13), w)
    box = lambda x0, y0, x1, y1, c=255: d.rectangle([(x0 + 13) * K, (y0 + 13) * K, (x1 + 13) * K, (y1 + 13) * K], fill=c)
    if name == "rookie":
        for y in (-3.6, 1):
            s([(-5, y + 3), (0, y - 1), (5, y + 3), (5, y + 5.6), (0, y + 1.6), (-5, y + 5.6)])
    elif name == "breaker":
        line((-4.6, 5), (2, -1.6), 2.5)
        s([(-2.6, -3), (.6, -6.2), (5.8, -1), (2.6, 2.2)]), s([(4.2, -2.6), (6.4, -.4), (5.4, .8), (3, -1.4)])
    elif name == "wrecker":
        line((-5.6, -5.6), (5, -5.6), 1.7), line((1.4, -5.6), (1.4, -1), 1.3), line((-4.4, -5.6), (-4.4, 6), 1.9), line((-4.4, -1), (0, -5.6), 1.1)
        o(1.4, 2.4, 3.9)
    elif name == "demolisher":
        o(-.8, 1.4, 4.7), s([(1, -4), (3.6, -1.4), (2.4, -.2), (-.2, -2.8)]), line((2.5, -2.9), (4.6, -5), 1.3), s(star(5, -5.2, 2.6, .4, 4))
    elif name == "destroyer":
        s(star(0, 0, 7.2, .52, 8)), s(star(0, 0, 3.1, .5, 8), 0)
    elif name == "titan":
        s([(-3.4, -5.4), (3.4, -5.4), (6.4, -1.6), (0, 6.4), (-6.4, -1.6)])
        for a, b in (((-6.4, -1.6), (6.4, -1.6)), ((-2.2, -1.6), (0, 6.4)), ((2.2, -1.6), (0, 6.4)), ((-2.2, -1.6), (0, -5.4)), ((2.2, -1.6), (0, -5.4))):
            d.line([((x + 13) * K, (y + 13) * K) for x, y in (a, b)], fill=0, width=round(.55 * K))
    elif name == "legend":
        s([(-6.2, -3.2), (-3, -.2), (0, -5.6), (3, -.2), (6.2, -3.2), (4.9, 3), (-4.9, 3)]), box(-4.9, 3.9, 4.9, 5.5)
        for x, y in ((-6.2, -3.8), (0, -6.2), (6.2, -3.8)):
            o(x, y, 1.1)
    elif name == "play":
        for x, r in ((-3.2, 0), (3.2, 0), (0, 1)):
            o(x, -2.8 + r, 2.2), s([(x - 3, 5 + r), (x - 2.4, 1 + r), (x, .1 + r), (x + 2.4, 1 + r), (x + 3, 5 + r)])
    elif name == "wheel":
        o(0, 0, 6.4), o(0, 0, 5, 0)
        for i in range(8):
            a = math.pi * i / 4
            line((0, 0), (math.sin(a) * 5.6, math.cos(a) * 5.6), 1)
        o(0, 0, 2.1)
    elif name == "crate":
        box(-5.6, -4.6, 5.6, 5), box(-4.2, -3.2, 4.2, 3.6, 0), line((-4.6, 4), (4.6, -3.6), 1.7), box(-6.2, -5.4, 6.2, -3.6)
    elif name == "gift":
        box(-5, .1, 5, 6), box(-6, -3, 6, -.8), box(-.55, -3, .55, 6, 0)
        o(-2.5, -4.6, 2.1), o(2.5, -4.6, 2.1), o(-2.5, -4.6, .9, 0), o(2.5, -4.6, .9, 0)
    elif name == "shop":
        s([(-6.2, -4.2), (4.4, -4.2), (4.4, -2.9), (6.4, -2.9), (6.4, -.9), (4.4, -.9), (1.6, -.3), (1.2, 1.6), (-1.6, 1.6), (-2.4, 5.4), (-5.6, 5.4), (-4.6, -.6), (-6.2, -1.2)])
    elif name == "quests":
        box(-4.6, -5, 4.6, 6), box(-2, -6.2, 2, -3.8), box(-3.4, -3.4, 3.4, 4.8, 0), rod(d, (10.6, 14), (12.4, 15.8), 1.5), rod(d, (12, 15.8), (15.8, 11.4), 1.5)
    elif name == "run":
        o(2, -5.2, 1.6), line((1, -3), (-1, 1), 2.4), line((-1, 1), (2, 3), 1.7), line((2, 3), (1, 6), 1.6), line((-1.2, 1), (-2.8, 3.6), 1.7), line((-2.8, 3.6), (-6, 3.6), 1.5), line((.6, -2.8), (-3, -2.6), 1.4), line((1, -2.6), (4.8, -.4), 1.4)
    elif name == "top":
        s([(-3.8, -5.6), (3.8, -5.6), (3.2, -.4), (1.2, 1.6), (-1.2, 1.6), (-3.2, -.4)]), box(-.8, 1, .8, 4), box(-3, 3.8, 3, 5.6)
        for q in (-1, 1):
            o(q * 4.1, -3.4, 2), o(q * 4.1, -3.4, 1, 0)
        s([(-3.8, -5.6), (3.8, -5.6), (3.2, -.4), (-3.2, -.4)])


def outline(level):
    """The shape of an emblem: a hexagon that gets more points for the higher ranks."""
    hexa = [(0, -12), (10.6, -6.2), (10.6, 6.2), (0, 12), (-10.6, 6.2), (-10.6, -6.2)]
    if level < 3:
        return hexa
    if level < 5:                           # spikes at the sides
        return [(0, -12.4), (4.6, -9), (10, -9.4), (10.2, -3.8), (12.6, 0), (10.2, 3.8), (10, 9.4), (4.6, 9), (0, 12.4), (-4.6, 9), (-10, 9.4), (-10.2, 3.8), (-12.6, 0), (-10.2, -3.8), (-10, -9.4), (-4.6, -9)]
    return star(0, 0, 12.8, .84, 12)


def emblem(name, colors, level):
    """26 x 26 units."""
    main, dark, light = (rgb(c) for c in colors)
    size = (26 * K, 26 * K)
    im = Image.new("RGBA", size)
    whole = poly(outline(level), size, (13, 13))
    fill(im, whole, rgb("0B0D12"), rgb("050608"))
    rim = grow(whole, -K * 3 // 4)
    fill(im, rim, mix(light, main, .15), dark)
    fill(im, grow(rim, -K // 2), mix(main, light, .25), mix(main, dark, .55))
    inner = grow(rim, -K * 7 // 4)
    fill(im, inner, mix(dark, rgb("0B0D12"), .7), mix(dark, rgb("0B0D12"), .25))
    fill(im, ImageChops.subtract(inner, ImageChops.offset(inner, 0, K // 2)), rgb("050608"), rgb("050608"))
    if level >= 5:                          # the inside of the best ones glows
        glow = shape(size, lambda d: disc(d, 13, 13, 7)).filter(ImageFilter.GaussianBlur(3 * K))
        im.paste(Image.new("RGBA", size, main), (0, 0), ImageChops.multiply(ImageChops.multiply(glow, inner), Image.new("L", size, 170)))
    pic = shape(size, lambda d: mark(name, d))
    small = ImageChops.multiply(pic, inner)
    fill(im, ImageChops.multiply(ImageChops.offset(grow(small, K // 3), 0, K // 2), inner), rgb("050608"), rgb("050608"))
    fill(im, small, mix(light, rgb("FFFFFF"), .45), mix(main, light, .2))
    # rivets on the rim
    d = ImageDraw.Draw(im)
    for i in range(6):
        a = math.pi * i / 3 + math.pi / 6
        x, y = 13 + math.sin(a) * 9.5, 13 + math.cos(a) * 9.5
        disc(d, x, y + .15, .75, color=dark)
        disc(d, x, y - .1, .5, color=mix(light, rgb("FFFFFF"), .4))
    return im


def bar(w, colors, best, end):
    """A bar behind the text, w units long. With an end it is cut off at the right."""
    main, dark, light = (rgb(c) for c in colors)
    size = (w * K, HIGH * K)

    def cut(by):
        y0, y1 = TOP + by, FOOT - by
        if not end:
            return shape(size, lambda d: d.rectangle([0, y0 * K, w * K, y1 * K - 1], fill=255))
        x = w - by
        return shape(size, lambda d: d.polygon([(p * K, q * K) for p, q in ((-1, y0), (x - 3, y0), (x, y0 + 3), (x, y1 - 3), (x - 3, y1), (-1, y1))], fill=255))
    im = Image.new("RGBA", size)
    fill(im, cut(0), rgb("0B0D12"), rgb("050608"))
    metal = (mix(light, main, .2), mix(main, dark, .7)) if best else (rgb("8B949C"), rgb("323543"))
    fill(im, cut(.75), *metal)
    if best:
        fill(im, cut(1.4), main, dark)
    fill(im, cut(2 if best else 1.6), rgb("0B0D12"), rgb("0B0D12"))
    inner = cut(2.4 if best else 2)
    fill(im, inner, rgb("343A48"), rgb("171A22"))
    lit = ImageChops.multiply(inner, shape(size, lambda d: d.rectangle([0, 0, w * K, (TOP + 3) * K], fill=255)))
    fill(im, lit, rgb("4C5566"), rgb("394050"))
    # the lower line stands on a darker strip in the colour of the plate
    low = ImageChops.multiply(inner, shape(size, lambda d: d.rectangle([0, 14.6 * K, w * K, HIGH * K], fill=255)))
    fill(im, low, mix(dark, rgb("0B0D12"), .45), mix(dark, rgb("0B0D12"), .72))
    fill(im, ImageChops.multiply(inner, shape(size, lambda d: d.rectangle([0, 14.2 * K, w * K, 14.6 * K], fill=255))), main, main)
    return im


def smaller(im):
    w, h = im.size
    im = im.resize((w // FINE, h // FINE), Image.Resampling.LANCZOS)
    im.putalpha(im.getchannel("A").point(lambda a: 0 if a < 40 else min(255, round((a - 40) * 1.25))))
    return im


def cap(name, colors, level, best=None):
    """The emblem on the start of the bar. The three best have a frame of their metal and a medal with their number."""
    im = Image.new("RGBA", (CAP * K, HIGH * K))
    im.alpha_composite(bar(CAP - 13, best or colors, bool(best), False), (13 * K, 0))
    im.alpha_composite(emblem(name, colors, level))
    return im


def medal(im, colors, n):
    main, dark, light = (rgb(c) for c in colors)
    d = ImageDraw.Draw(im)
    x, y = 21, 20.4
    for r, c in ((5.2, rgb("050608")), (4.6, light), (4, main), (3.1, dark)):
        disc(d, x, y, r, color=c)
    f = ImageFont.truetype(str(OSWALD), round(6.2 * K))
    f.set_variation_by_axes([700])
    d.text((x * K, y * K), str(n), font=f, fill=mix(light, rgb("FFFFFF"), .5), anchor="mm")
    return im


def letters(weight, cap_high, cell, stretch):
    """All letters in cells of the same height. stretch: how many times as wide as the font has them. Returns the picture and the width of each letter in units."""
    unit = DENSE * FINE
    f = ImageFont.truetype(str(OSWALD), 100)
    f.set_variation_by_axes([weight])
    b = f.getbbox("H", anchor="ls")
    f = ImageFont.truetype(str(OSWALD), round(100 * cap_high * unit / -b[1]))
    f.set_variation_by_axes([weight])
    chars = [chr(c) for c in range(33, 127)]
    wide = math.ceil(max(f.getlength(c) for c in chars) * stretch / unit) + 2
    im = Image.new("RGBA", (16 * wide * DENSE, 6 * cell * DENSE), (255, 255, 255, 0))
    widths = []
    for i, c in enumerate(chars):
        g = Image.new("L", (wide * unit, cell * unit))
        b = f.getbbox(c, anchor="ls")
        ImageDraw.Draw(g).text((-b[0], (cell - 2.4) * unit), c, font=f, fill=255, anchor="ls")
        g = g.crop((0, 0, round(g.width / stretch), g.height)).resize((wide * DENSE, cell * DENSE), Image.Resampling.LANCZOS).point(lambda a: 0 if a < 50 else min(255, round((a - 50) * 1.3)))
        im.paste(Image.merge("RGBA", (*[Image.new("L", g.size, 255)] * 3, g)), (i % 16 * wide * DENSE, i // 16 * cell * DENSE))
        widths.append(int(.5 + g.getbbox()[2] / DENSE) + 1)
    return im, widths


def arrow(size):
    return shape(size, lambda d: [d.polygon([((x + 13) * K, (y + 13) * K) for x, y in ((q, -6), (q + 3, -6), (q + 8, 0), (q + 3, 6), (q, 6), (q + 5, 0))], fill=255) for q in (-7.4, -.6)])


def small_icons(high):
    """White pictures for the lower line, which takes their colour: a cup, people, an arrow to the right, one to the left and a coin."""
    size = (26 * K, 26 * K)
    right = arrow(size)
    coin = shape(size, lambda d: (disc(d, 13, 13, 6), disc(d, 13, 13, 4.7, color=0), disc(d, 13, 13, 3.7), rod(d, (13, 10.6), (13, 15.4), 1.3)))
    hole = shape(size, lambda d: rod(d, (13, 10.8), (13, 15.2), 1.2))
    coin = ImageChops.subtract(coin, hole)
    out = []
    for m in (shape(size, lambda d: mark("top", d)), shape(size, lambda d: mark("play", d)), right, right.transpose(Image.Transpose.FLIP_LEFT_RIGHT), coin):
        m = m.crop(m.getbbox())
        m = m.resize((round(m.width * high * DENSE / m.height), high * DENSE), Image.Resampling.LANCZOS).point(lambda a: 0 if a < 50 else min(255, round((a - 50) * 1.3)))
        cell = Image.new("RGBA", (8 * DENSE, high * DENSE), (255, 255, 255, 0))
        cell.paste(Image.merge("RGBA", (*[Image.new("L", m.size, 255)] * 3, m)))
        out.append(cell)
    return out


def main():
    pics, fonts = OUT / "textures/font/plate", OUT / "font/plate"
    pics.mkdir(parents=True, exist_ok=True)
    fonts.mkdir(parents=True, exist_ok=True)
    space = {"type": "space", "advances": {" ": 3, **{chr(0xF100 + b): -(1 << b) for b in range(10)}, **{chr(0xF200 + b): 1 << b for b in range(10)}}}

    def font(name, providers):
        (fonts / f"{name}.json").write_text(json.dumps({"providers": [space] + providers}, separators=(",", ":")) + "\n", newline="\n")

    def grid(name, cells, columns, w, h, first, high, ascent):
        """Pictures in one file, one letter for each from `first` on. The game cuts off what is empty at the right."""
        rows = math.ceil(len(cells) / columns)
        im = Image.new("RGBA", (columns * w * DENSE, rows * h * DENSE))
        for i, c in enumerate(cells):
            im.paste(c, (i % columns * w * DENSE, i // columns * h * DENSE))
        im.save(pics / f"{name}.png")
        return {"type": "bitmap", "file": f"boomcity:font/plate/{name}.png", "height": high, "ascent": ascent,
                "chars": ["".join(chr(first + r * columns + c) if r * columns + c < len(cells) else "\0" for c in range(columns)) for r in range(rows)]}

    looks = {**RANKS, **BEST, **PLACES}
    caps = [smaller(cap(n, c, i)) for i, (n, c) in enumerate(RANKS.items())]
    for m, c in enumerate(BEST.values()):
        caps += [smaller(medal(cap(n, r, i, c), c, m + 1)) for i, (n, r) in enumerate(RANKS.items())]
    signs = [smaller(cap(n, c, 1)) for n, c in PLACES.items()]
    bars = [smaller(bar(w, c, n in BEST, w == END)) for n, c in looks.items() for w in (*PIECES, END)]
    font("back", [grid("caps", caps, 7, CAP, HIGH, 0xE100, HIGH, UP), grid("signs", signs, 8, CAP, HIGH, 0xE140, HIGH, UP), grid("bars", bars, 4, 32, HIGH, 0xE180, HIGH, UP)])
    small = [smaller(emblem(n, c, i)) for i, (n, c) in enumerate(RANKS.items())]
    font("small", [grid("small", small, 7, 26, 26, 0xE100, 11, 9)])
    table = []
    icons = small_icons(6)
    # how much of something is done, on the line between the two texts
    done = [Image.new("RGBA", (w * DENSE, DENSE), (255, 255, 255, 255)) for w in PIECES]
    more = {"two": [grid("icons", icons, 5, 8, 6, 0xE100, 6, 0), grid("done", done, 3, 32, 1, 0xE110, 1, 1)], "board": [{"type": "reference", "id": "boomcity:hud/sign"}]}
    for name, weight, high, cell, ascent, stretch in (("one", 600, 7, 12, 11, 1), ("two", 600, 5, 8, -1, 1.15), ("board", 500, 6.6, 12, 10, 1.05)):
        im, widths = letters(weight, high, cell, stretch)
        im.save(pics / f"{name}.png")
        chars = [chr(c) for c in range(33, 127)] + ["\0", "\0"]
        font(name, [{"type": "bitmap", "file": f"boomcity:font/plate/{name}.png", "height": cell, "ascent": ascent, "chars": ["".join(chars[r * 16:r * 16 + 16]) for r in range(6)]}] + more.get(name, []))
        table.append(f"{name} " + " ".join(map(str, widths)))
        if name == "two":                       # the level, beside the name
            font("level", [{"type": "bitmap", "file": "boomcity:font/plate/two.png", "height": cell, "ascent": 7, "chars": ["".join(chars[r * 16:r * 16 + 16]) for r in range(6)]}])
    table.append("icons " + " ".join(str(int(.5 + i.getbbox()[2] / DENSE) + 1) for i in icons))
    if len(sys.argv) > 1:
        (Path(sys.argv[1]) / "lobby/src/main/resources/plate.txt").write_text("\n".join(table) + "\n", newline="\n")
    print("\n".join(table))


if __name__ == "__main__":
    main()
