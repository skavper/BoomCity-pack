"""Paints the plain boxes of props.py: every side gets worn metal, marble, cloth or paint with lit edges, scratches and rivets.
One pixel is one unit, 16 for a block, like in the models of Gennie. The same box always gets the same picture."""
import math, random
from PIL import Image

METAL = {"yellow", "amber", "gold", "honey", "sun", "steel", "light", "silver", "chrome", "frost", "bronze", "copper", "peach"}
IRON = {"black", "coal", "night", "soot"}
STONE = {"marble", "shade"}
CLOTH = {"carpet", "wine"}
SIDES = ("north", "south", "east", "west", "up", "down")


def size(a, b, side):
    x, y, z = (q - p for p, q in zip(a, b))
    return {"north": (x, y), "south": (x, y), "east": (z, y), "west": (z, y), "up": (x, z), "down": (x, z)}[side]


def mixed(rgb, k):
    """Lighter over 1, towards a warm white, or a cold one for dark things. Darker under 1, towards a cold black."""
    to, part = ((255, 248, 226) if sum(rgb) > 240 else (150, 164, 190), min(1, (k - 1) * .8)) if k > 1 else ((12, 14, 26), min(1, (1 - k) * .95))
    return tuple(round(c + (t - c) * part) for c, t in zip(rgb, to))


def paint(rgb, color, side, w, h, kind):
    """One side as a picture. kind: which of the variants, so that equal boxes beside each other differ."""
    rnd = random.Random(f"{color} {side} {w} {h} {kind}")
    metal, iron, stone, cloth = color in METAL, color in IRON, color in STONE, color in CLOTH
    k = [[1.0] * w for _ in range(h)]
    flat = side in ("up", "down")
    for y in range(h):
        for x in range(w):
            v = rnd.choice((-.05, 0, 0, .04)) * (.4 if stone else 1) if not cloth else (-.09 if (x + y) % 2 else .03) + rnd.uniform(-.03, .03)
            if not flat and h > 3:
                v += .1 - .24 * y / (h - 1)         # the light comes from above
            if metal and w > 5 and h > 5 and (x + y + kind * 5) % 23 in (0, 1, 2, 5):
                v += .13                            # a shine that runs over it
            k[y][x] += v

    def spots(many, by, far):
        for _ in range(many):
            x, y = rnd.randrange(w), rnd.randrange(h)
            for _ in range(far):
                k[y][x] += by
                x, y = min(w - 1, max(0, x + rnd.choice((-1, 0, 1)))), min(h - 1, max(0, y + rnd.choice((-1, 0, 1))))
    area = w * h
    if stone:                                       # veins
        for _ in range(max(1, area // 220)):
            x, y = rnd.randrange(w), 0
            way = rnd.choice((-1, 1))
            while 0 <= x < w and y < h:
                k[y][x] -= .13
                if rnd.random() < .3 and x + way < w and x + way >= 0:
                    k[y][x + way] -= .06
                x += rnd.choice((0, way, way))
                y += rnd.choice((0, 1, 1))
        spots(area // 90, -.035, 14)
    elif not cloth and w > 3 and h > 3:
        spots(area // 70, -.12 if metal else .09, 5)
        for _ in range(area // 110):                # scratches, with a light side
            x, y, d = rnd.randrange(w), rnd.randrange(h), rnd.choice((-1, 1))
            for i in range(rnd.randint(2, 5)):
                if 0 <= x + i * d < w and y + i < h:
                    k[y + i][x + i * d] -= .2
                    if x + i * d + 1 < w:
                        k[y + i][x + i * d + 1] += .16
    if w > 2 and h > 2:                             # the edges
        for x in range(w):
            k[0][x] += .26 if not iron else .3
            k[h - 1][x] -= .26
        for y in range(1, h - 1):
            k[y][0] += .13
            k[y][w - 1] -= .16
        if (metal or iron) and area > 60:           # worn where people touch it
            for _ in range((w + h) // 5):
                k[0][rnd.randrange(w)] += .3
    if (metal or iron) and w > 11 and h > 7 and kind % 3 != 2:
        for x, y in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3)):
            k[y][x], k[y + 1][x], k[y][x + 1] = 1.55, .55, .8
    if cloth and w > 8 and h > 8:                   # a seam
        for x in range(1, w - 1):
            k[1][x] += .18 if x % 3 else -.1
            k[h - 2][x] += .18 if x % 3 else -.1
    im = Image.new("RGBA", (w, h))
    im.putdata([mixed(rgb, round(min(1.9, max(.35, v)) * 14) / 14) + (255,) for row in k for v in row])
    return im


def balls(look, x, y, z, r):
    """The colour of a point on a ball, seen from its middle. It is painted through and through, so the boxes of a ball fit together."""
    rnd = random.Random(f"{look} {x:.1f} {y:.1f} {z:.1f}")
    far = math.sqrt(x * x + y * y + z * z) or 1
    around = math.atan2(x, z)
    glint = max(0, (-.42 * x + .72 * y + .55 * z) / far) ** 14
    k = 1 + .16 * y / r + .75 * glint + rnd.choice((-.05, 0, 0, .04))
    band = abs(y) / r
    if look == "ball":
        color, seam = (42, 45, 54), (.40, .52)
        if band < .27:                              # warning stripes all around
            color = (242, 185, 53) if (around * r + y * 1.0) % (math.pi * r / 4) < math.pi * r / 8 else (32, 34, 42)
        elif band < .40:
            color = (140, 151, 168)
            k += .3 if round(around * r) % 4 == 0 and .29 < band < .4 else -.08
    else:
        color, seam = (242, 185, 53), (.30, .42)
        if band < .30:                              # a darker belt with rivets
            color = (201, 138, 28)
            k += .5 if round(around * r) % 5 == 0 and band < .09 else 0
    if seam[0] <= band < seam[1]:
        k -= .22
    elif band >= seam[1] and min(abs(math.sin(around * 1.5)) * math.hypot(x, z), 9) < .55:
        k -= .2                                     # the plates that it is made of
    if rnd.random() < .035:
        k += rnd.choice((-.2, .22))
    return mixed(color, round(min(1.9, max(.35, k)) * 14) / 14) + (255,)


def round_side(look, side, a, b):
    """One side of a box of a ball: every pixel is where it is in the ball. The middle of all balls is 8, 8, 8 here."""
    w, h = (round(v) for v in size(a, b, side))
    im = Image.new("RGBA", (w, h))
    for v in range(h):
        for u in range(w):
            x, z, y = a[0] + u + .5, a[2] + u + .5, b[1] - v - .5
            at = {"north": (b[0] - u - .5, y, a[2]), "south": (x, y, b[2]), "west": (a[0], y, z), "east": (b[0], y, b[2] - u - .5),
                  "up": (x, b[1], a[2] + v + .5), "down": (x, a[1], b[2] - v - .5)}[side]
            im.putpixel((u, v), balls(look, *(q - 8 for q in at), 8))
    return im


class Atlas:
    """All sides on one picture. Equal ones are there once, and each has a border of its own colour against bleeding."""

    def __init__(self, colors):
        self.colors, self.faces, self.at = colors, {}, {}

    def side(self, color, a, b, side, dense, n):
        if color not in self.colors:
            key = (color, side, *(round(v) for v in size(a, b, side)), (a, b))
            self.faces[key] = None
            return key
        w, h = (max(1, min(120, round(v * dense))) for v in size(a, b, side))
        key = (color, side if side in ("up", "down") else "wall", w, h, n % 4 if w * h > 40 else 0)
        self.faces.setdefault(key, None)
        return key

    def pack(self):
        for key in self.faces:
            color, side, w, h, kind = key
            self.faces[key] = paint(self.colors[color], color, side, w, h, kind) if color in self.colors else round_side(color, side, *kind)
        order = sorted(self.faces, key=lambda q: (-q[3], -q[2], str(q)))
        self.size = 64
        while not self.place(order):
            self.size *= 2
        im = Image.new("RGBA", (self.size, self.size))
        for key in order:
            (x, y), pic = self.at[key], self.faces[key]
            w, h = pic.size
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                im.paste(pic, (x + dx, y + dy))
            im.paste(pic, (x, y))
        return im

    def place(self, order):
        x = y = high = 0
        for key in order:
            w, h = key[2] + 2, key[3] + 2
            if x + w > self.size:
                x, y, high = 0, y + high, 0
            if y + h > self.size or w > self.size:
                return False
            self.at[key] = (x + 1, y + 1)
            x, high = x + w, max(high, h)
        return True

    def uv(self, key):
        (x, y), s = self.at[key], 16 / self.size
        return [round(v * s, 5) for v in (x, y, x + key[2], y + key[3])]
