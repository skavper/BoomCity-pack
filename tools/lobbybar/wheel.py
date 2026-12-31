"""Draws the lucky wheel for props.py, in layers that lie in front of each other: the slices, the raised rim with its dividers, the hub,
the ring around it that stands still, and the light on the slice that wins. Wheel.java of BoomLobby puts them together and turns them."""
import math
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OSWALD = Path(__file__).resolve().parents[1] / "menus/font/Oswald.ttf"
# Slice 0 is at the top, the others follow like a clock. Wheel.java has the same list.
SLICES = [("250", "C8342C"), ("750", "E9E0CB"), ("1500", "2B62B4"), ("500", "EDB02B"), ("5000", "7B3FD0"), ("250", "E9E0CB"), ("2500", "2F8E4C"), ("1000", "EDB02B"), ("500", "C8342C"), ("10000", "1D2029")]
FINE = 3
DARK, IRON, STEEL, SHINE = (14, 16, 22), (50, 53, 67), (107, 115, 126), (170, 180, 192)
BRASS, GOLD, SUN = (115, 78, 47), (226, 185, 96), (255, 233, 160)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(p + (q - p) * max(0, min(1, t))) for p, q in zip(a, b))


def mask(n, draw):
    m = Image.new("L", (n, n))
    draw(ImageDraw.Draw(m))
    return m


def circle(d, n, r, fill, x=.5, y=.5):
    d.ellipse([(x - r) * n, (y - r) * n, (x + r) * n, (y + r) * n], fill=fill)


def ring(n, out, inner):
    return mask(n, lambda d: (circle(d, n, out, 255), circle(d, n, inner, 0)))


def metal(n, a, b):
    """Light from the upper left."""
    small = Image.new("RGB", (64, 64))
    small.putdata([mix(a, b, .5 + ((x - 32) + (y - 32) * 1.5) / 90) for y in range(64) for x in range(64)])
    return small.resize((n, n), Image.Resampling.BICUBIC).convert("RGBA")


def around(many, r, turn=0):
    for i in range(many):
        a = 2 * math.pi * (i + turn) / many
        yield .5 + math.sin(a) * r, .5 - math.cos(a) * r, a


def bolt(d, n, x, y, r, a=STEEL, b=SHINE):
    circle(d, n, r * 1.35, DARK + (255,), x, y)
    circle(d, n, r, mix(a, DARK, .3) + (255,), x, y)
    circle(d, n, r * .8, b + (255,), x - r * .12, y - r * .15)
    d.line([((x - r * .5) * n, (y + r * .3) * n), ((x + r * .4) * n, (y - r * .5) * n)], fill=DARK + (255,), width=max(1, round(r * .35 * n)))


def done(im, size, hard=True):
    im = im.resize((size, size), Image.Resampling.LANCZOS)
    if hard:
        im.putalpha(im.getchannel("A").point(lambda v: 255 if v > 127 else 0))
    return im


def slices(size=512):
    n, wide = size * FINE, 360 / len(SLICES)
    im = Image.new("RGBA", (n, n))
    d = ImageDraw.Draw(im)
    circle(d, n, .499, DARK + (255,))
    for i, (_, c) in enumerate(SLICES):
        a, c = wide * (i - .5) - 90, rgb(c)
        for k in range(36):                         # darker towards the middle and at the rim, like a bowl
            r = .47 - k * .0105
            box = [(.5 - r) * n, (.5 - r) * n, (.5 + r) * n, (.5 + r) * n]
            t = 1 - k / 36
            far = mix(c, (255, 255, 255), .16 * t) if t < .9 else mix(c, DARK, (t - .9) * 5)
            d.pieslice(box, a, a + wide, fill=mix(mix(c, DARK, .42), far, t * 1.25) + (255,))
        # one half of every slice catches the light
        lit = Image.new("RGBA", (n, n))
        ImageDraw.Draw(lit).pieslice([.035 * n, .035 * n, .965 * n, .965 * n], a, a + wide / 2, fill=(255, 255, 255, 20))
        im.alpha_composite(lit)
    f = ImageFont.truetype(str(OSWALD), round(.082 * n))
    f.set_variation_by_axes([700])
    small = ImageFont.truetype(str(OSWALD), round(.045 * n))
    small.set_variation_by_axes([700])
    for i, (t, c) in enumerate(SLICES):
        light = sum(rgb(c)) > 480
        ink, edge = ((24, 26, 34), (255, 246, 214)) if light else (((255, 214, 90) if t == "10000" else (255, 255, 255)), (12, 13, 18))
        part = Image.new("RGBA", (n, n))
        p = ImageDraw.Draw(part)
        text = t if len(t) < 5 else "10K"
        if not light:
            p.text((.074 * n, .506 * n), text, anchor="lm", font=f, fill=edge + (255,), stroke_width=round(.009 * n), stroke_fill=edge + (255,))
        p.text((.074 * n, .5 * n), text, anchor="lm", font=f, fill=ink + (255,))
        p.text((.074 * n + f.getlength(text) + .008 * n, .512 * n), "XP", anchor="lm", font=small, fill=ink + (255,))
        if t in ("10000", "5000"):                  # stars on the two best ones
            for q in (.335, .375):
                p.polygon([((q + math.cos(math.pi * k / 5) * r) * n, (.5 + math.sin(math.pi * k / 5) * r) * n) for k in range(10) for r in ((.017 if k % 2 else .007),)], fill=(255, 214, 90, 255))
        im.alpha_composite(part.rotate(-90 - wide * i, Image.Resampling.BICUBIC))
    return done(im, size)


def rim(size=256):
    """The raised parts that turn with it: a brass rim with bolts, and a bar between every two slices with a peg at its end."""
    n, k = size * FINE, len(SLICES)
    im = Image.new("RGBA", (n, n))
    im.paste(metal(n, SUN, BRASS), (0, 0), ring(n, .499, .452))
    im.paste(metal(n, BRASS, GOLD), (0, 0), ring(n, .489, .466))
    im.paste(Image.new("RGBA", (n, n), DARK + (255,)), (0, 0), ring(n, .455, .449))
    d = ImageDraw.Draw(im)
    for x, y, a in around(k, .5, .5):
        s, c = math.sin(a), -math.cos(a)
        for w, color in ((.0115, DARK), (.0075, GOLD), (.0025, SUN)):
            d.polygon([((.5 + s * r + c * q) * n, (.5 + c * r - s * q) * n) for r, q in ((.1, -w), (.455, -w), (.455, w), (.1, w))], fill=color + (255,))
        bolt(d, n, .5 + s * .474, .5 + c * .474, .017, BRASS, SUN)
    for x, y, _ in around(k, .4775):
        bolt(d, n, x, y, .009)
    return done(im, size)


def hub(size=128):
    n = size * FINE
    im = Image.new("RGBA", (n, n))
    for r, a, b in ((.498, DARK, DARK), (.475, SUN, BRASS), (.41, BRASS, GOLD), (.37, DARK, DARK), (.35, SHINE, IRON), (.3, IRON, STEEL)):
        im.paste(metal(n, a, b), (0, 0), mask(n, lambda d: circle(d, n, r, 255)))
    star = mask(n, lambda d: d.polygon([((.5 + math.sin(math.pi * i / 5) * r) * n, (.5 - math.cos(math.pi * i / 5) * r) * n) for i in range(10) for r in ((.27 if i % 2 == 0 else .115),)], fill=255))
    im.paste(Image.new("RGBA", (n, n), DARK + (255,)), (0, 0), ImageChops.offset(star.filter(ImageFilter.MaxFilter(9)), 0, n // 90))
    im.paste(metal(n, SUN, GOLD), (0, 0), star)
    d = ImageDraw.Draw(im)
    for x, y, _ in around(8, .442, .5):
        bolt(d, n, x, y, .027)
    return done(im, size)


def frame(size=256):
    """The heavy ring around the wheel, which stands still. The lamps sit on it."""
    n = size * FINE
    im = Image.new("RGBA", (n, n))
    im.paste(metal(n, SHINE, IRON), (0, 0), ring(n, .499, .42))
    im.paste(metal(n, IRON, DARK), (0, 0), ring(n, .488, .43))
    d = ImageDraw.Draw(im)
    band = ring(n, .43, .42)
    im.paste(metal(n, SUN, BRASS), (0, 0), band)
    for x, y, _ in around(24, .459, .5):
        bolt(d, n, x, y, .008)
    # joints of the plates that it is made of
    for x, y, a in around(8, .5, .5):
        s, c = math.sin(a), -math.cos(a)
        for off, color in ((0, DARK), (.004, STEEL)):
            d.line([((.5 + s * r + c * (.02 + off)) * n, (.5 + c * r - s * (.02 + off)) * n) for r in (.43, .498)], fill=color + (255,), width=round(.004 * n))
    return done(im, size)


def glow(size=128):
    """Lies over the slice at the top."""
    n, half = size * FINE, 180 / len(SLICES)
    w = mask(n, lambda d: (d.pieslice([.05 * n, .05 * n, .95 * n, .95 * n], -90 - half, -90 + half, fill=255), circle(d, n, .1, 0)))
    edge = ImageChops.subtract(w, w.filter(ImageFilter.GaussianBlur(n / 45)).point(lambda v: max(0, (v - 128) * 2)))
    im = Image.new("RGBA", (n, n), (255, 240, 150, 0))
    im.putalpha(ImageChops.add(w.point(lambda v: 70 if v else 0), edge.point(lambda v: v * 170 // 255)))
    return done(im, size, False)


PICTURES = {"wheel": slices, "wheel_rim": rim, "wheel_hub": hub, "wheel_frame": frame, "wheel_glow": glow}


def lamps(on):
    """Every third lamp of 24, on the ring. The same one turned a little is the next."""
    out = []
    for x, y, _ in around(8, .459):
        x, y = x * 16, 16 - y * 16
        out += [((x - .42, y - .42, 8), (x + .42, y + .42, 8.75), "honey"), ((x - .3, y - .3, 8.75), (x + .3, y + .3, 9.2), "lit" if on else "unlit"),
                ((x - .17, y - .17, 9.2), (x + .17, y + .17, 9.35), "white" if on else "copper")]
    return out
