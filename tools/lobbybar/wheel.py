"""Draws the lucky wheel for props.py, in layers that lie in front of each other: the slices, the rim with a peg between every two of them, the hub,
the ring around it that stands still, and the light on the slice that wins. Wheel.java of BoomLobby puts them together and turns them.
Flat colours with one lighter and one darker edge, and pixels of half a block pixel. No bolts, shine or gradients: Josh wants it simple."""
import math
from PIL import Image, ImageDraw

# Slice 0 is at the top, the others follow like a clock. Wheel.java has the same list.
SLICES = [("250", "D8362E"), ("750", "F1E8D2"), ("1500", "2F6BD0"), ("500", "F2B01E"), ("5000", "8443DC"), ("250", "F1E8D2"), ("2500", "2F9E4F"), ("1000", "F2B01E"), ("500", "D8362E"), ("10000", "1D2029")]
DARK, IRON, STEEL = (21, 22, 27), (43, 46, 55), (72, 77, 90)
BRASS, GOLD, SUN = (176, 116, 24), (242, 176, 30), (255, 217, 102)
WHEEL, FRAME, HUB, FINE = 160, 190, 40, 3          # pixels of each layer. The numbers are drawn FINE times as fine, because they are turned
GLYPHS = {"0": "01110 10001 10001 10001 10001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110", "2": "01110 10001 00001 00110 01000 10000 11111",
          "5": "11111 10000 11110 00001 00001 10001 01110", "7": "11111 00001 00010 00100 00100 01000 01000", "K": "10001 10010 10100 11000 10100 10010 10001",
          "X": "10001 01010 00100 00100 00100 01010 10001", "P": "11110 10001 10001 11110 10000 10000 10000"}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def light(c, k):
    return tuple(max(0, min(255, round(v * k))) for v in c)


def paint(size, colour):
    """Asks for the colour of every pixel: how far it is from the middle (.5 is the edge) and at which angle, like a clock."""
    im = Image.new("RGBA", (size, size))
    for y in range(size):
        for x in range(size):
            u, v = (x + .5) / size - .5, (y + .5) / size - .5
            c = colour(math.hypot(u, v), math.degrees(math.atan2(u, -v)) % 360, u, v)
            if c:
                im.putpixel((x, y), (*c, 255))
    return im


def bevel(u, v, r, middle, half, colour):
    """A ring with a light and a dark edge, light from the upper left."""
    if abs(r - middle) < half * .55:
        return colour
    return light(colour, 1.2 if ((r > middle) == (u + v < 0)) else .74)


def around(many, r, turn=0):
    for i in range(many):
        a = 2 * math.pi * (i + turn) / many
        yield .5 + math.sin(a) * r, .5 - math.cos(a) * r


def write(im, text, turn, start, px, ink, edge):
    """Blocky letters along a slice, from the rim to the middle. start: how far from the middle they begin. px: the size of one of their pixels."""
    n, a = im.width * 4, math.radians(turn)         # drawn larger first, so slanted edges come out even
    out, down = (math.sin(a), -math.cos(a)), (math.cos(a), math.sin(a))
    cells = [(i * 6 + c, r) for i, t in enumerate(text) for r, row in enumerate(GLYPHS[t].split()) for c, v in enumerate(row) if v == "1"]
    for grow, colour in ((.85, edge), (.07, ink)):
        shape = Image.new("L", (n, n))
        d = ImageDraw.Draw(shape)
        for c, r in cells:
            corners = [(start - (c + p) * px, (r - 3.5 + q) * px) for p, q in ((-grow, -grow), (1 + grow, -grow), (1 + grow, 1 + grow), (-grow, 1 + grow))]
            d.polygon([((.5 + out[0] * f - down[0] * s) * n, (.5 + out[1] * f - down[1] * s) * n) for f, s in corners], fill=255)
        im.paste((*colour, 255), (0, 0), shape.resize(im.size, Image.Resampling.BOX).point(lambda v: 255 if v > 127 else 0))
    return start - len(text) * 6 * px


def slices():
    wide = 360 / len(SLICES)

    def colour(r, a, u, v):
        if r > .5:
            return None
        c, off = rgb(SLICES[int((a + wide / 2) // wide) % len(SLICES)][1]), abs((a + wide / 2) % wide)
        near = math.radians(min(off, wide - off)) * r
        return DARK if near < .0045 else light(c, .8) if r < .2 else light(c, 1.12) if r > .425 else c

    im = paint(WHEEL, colour).resize((WHEEL * FINE,) * 2, Image.Resampling.NEAREST)
    for i, (t, c) in enumerate(SLICES):
        bright = sum(rgb(c)) > 600
        ink, edge = (DARK, rgb(c)) if bright else (SUN if t == "10000" else (255, 255, 255), DARK)
        end = write(im, t if len(t) < 5 else "10K", wide * i, .425, .0098, ink, edge)
        write(im, "XP", wide * i, end - .004, .0052, ink, edge)
    return im


def rim():
    """The raised parts that turn with it: a gold rim, and a peg between every two slices."""
    im = paint(WHEEL, lambda r, a, u, v: bevel(u, v, r, .475, .025, GOLD) if .45 < r <= .5 else None)
    d = ImageDraw.Draw(im)
    for x, y in around(len(SLICES), .472, .5):
        x, y = round(x * WHEEL), round(y * WHEEL)
        d.rectangle([x - 4, y - 4, x + 3, y + 3], fill=(*DARK, 255))
        d.rectangle([x - 3, y - 3, x + 2, y + 2], fill=(*SUN, 255))
    return im


def hub():
    star = Image.new("L", (HUB, HUB))
    ImageDraw.Draw(star).polygon([(HUB * (.5 + math.sin(math.pi * i / 5) * r), HUB * (.51 - math.cos(math.pi * i / 5) * r)) for i in range(10) for r in ((.31 if i % 2 == 0 else .145),)], fill=255)

    def colour(r, a, u, v):
        if r > .5:
            return None
        if star.getpixel((int((u + .5) * HUB), int((v + .5) * HUB))):
            return SUN
        return IRON if r < .37 else bevel(u, v, r, .435, .065, GOLD)
    return paint(HUB, colour)


def frame():
    """The heavy ring around the wheel, which stands still. The lamps sit on it."""
    return paint(FRAME, lambda r, a, u, v: bevel(u, v, r, .46, .04, IRON) if .42 < r <= .5 else None)


def glow():
    """Lies over the slice at the top."""
    half = 180 / len(SLICES)
    im = paint(WHEEL, lambda r, a, u, v: (255, 240, 150) if .1 < r < .45 and min(a, 360 - a) < half else None)
    im.putalpha(im.getchannel("A").point(lambda v: 105 if v else 0))
    return im


PICTURES = {"wheel": slices, "wheel_rim": rim, "wheel_hub": hub, "wheel_frame": frame, "wheel_glow": glow}


def lamps(on):
    """Every third lamp of 24, on the ring. The same one turned a little is the next."""
    return [((x * 16 - .28, 16 - y * 16 - .28, 8), (x * 16 + .28, 16 - y * 16 + .28, 8.8), "lit" if on else "unlit") for x, y in around(8, .459)]
