"""What tools/dash and tools/lobbybar draw with: pictures of models, symbols, round dark boxes and tiny letters. Nothing here writes a file."""
import importlib.util, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "pack/assets"


def other(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


hud = other("boom_hud", "hud/hud.py")           # the same boxes, letters and darkness as at the top of the screen
gear = other("boom_gear", "shop/gear.py")       # the models of the menu
models = sys.modules["models"]
OUTLINE = (20, 16, 15, 255)
SHARP = 2                                       # real pixels in one of the interface


def rgb(h, a=255):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def crisp(im):
    """No half see-through edges, and a dark line around it."""
    a = np.array(im.convert("RGBA"))
    solid = a[..., 3] > 110
    a[~solid] = 0
    a[solid, 3] = 255
    a = np.pad(a, ((1, 1), (1, 1), (0, 0)))
    m = a[..., 3] > 0
    g = m.copy()
    g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
    a[g & ~m] = OUTLINE
    im = Image.fromarray(a)
    return im.crop(im.getbbox())


def model(what, w, h, turn, light=1.12):
    """A model of the pack in w x h real pixels, with its line around it. what: its name, or the model itself."""
    was = models.load
    models.load = lambda a, n: n if isinstance(n, dict) else was(a, n)
    try:
        im = models.render(str(ASSETS), what, h - 2, rotation=turn, ss=6, fill=1, wide=w - 2)
    finally:
        models.load = was
    a = np.array(im).astype(float)
    a[..., :3] = np.clip(a[..., :3] * light, 0, 255)
    return crisp(Image.fromarray(a.astype("uint8")))


def blocks(cells, w, h, turn):
    """The same for something that is made of cells (gear.py), with the light from the top left."""
    solid = cells[..., 3] > 0
    p = np.pad(solid, 1)
    R = models.rot("x", turn[0]) @ models.rot("y", turn[1])
    light = np.array((-.35, .8, .55)); light /= np.linalg.norm(light)
    at, colours = [], []
    for ax in range(3):
        for way in (-1, 1):
            n = np.zeros(3); n[ax] = way
            if (R @ n)[2] <= .01:
                continue
            face = solid & ~np.roll(p, -way, ax)[1:-1, 1:-1, 1:-1]
            i = np.stack(np.nonzero(face), 1)
            shade = min(1.12, .55 + .6 * max(0, (R @ n) @ light))
            for du in (-.33, 0, .33):
                for dv in (-.33, 0, .33):
                    q = i + .5 + n * .5
                    q[:, (ax + 1) % 3] += du; q[:, (ax + 2) % 3] += dv
                    at.append(q); colours.append(cells[face][:, :3] * shade)
    P = (np.concatenate(at) - np.array(solid.shape) / 2) @ R.T
    C = np.clip(np.concatenate(colours), 0, 255)
    lo, hi, k = P[:, :2].min(0), P[:, :2].max(0), 6
    W, H = (w - 2) * k, (h - 2) * k
    s = min(W / (hi[0] - lo[0]), H / (hi[1] - lo[1])) * .99
    x = ((P[:, 0] - (lo[0] + hi[0]) / 2) * s + W / 2).astype(int).clip(0, W - 1)
    y = (H / 2 - (P[:, 1] - (lo[1] + hi[1]) / 2) * s).astype(int).clip(0, H - 1)
    order = np.argsort(P[:, 2], kind="stable")
    im = np.zeros((H, W, 4))
    im[y[order], x[order], :3] = C[order]
    im[y[order], x[order], 3] = 255
    a = im[..., 3:] / 255
    c = (im[..., :3] * a).reshape(h - 2, k, w - 2, k, 3).sum((1, 3))
    a = a.reshape(h - 2, k, w - 2, k, 1).sum((1, 3))
    return crisp(Image.fromarray(np.concatenate([c / np.maximum(a, 1), np.where(a > k * k * .4, 255, 0)], -1).astype("uint8")))


class Pen:
    """A field of 32 x 32 to draw a symbol in. It is drawn large and then made small: a pixel gets the colour that most of its place has, so nothing is blurry."""
    K = 12

    def __init__(self):
        self.im = Image.new("RGBA", (32 * self.K, 32 * self.K))
        self.d = ImageDraw.Draw(self.im)

    def shape(self, pts, c):
        self.d.polygon([(x * self.K, y * self.K) for x, y in pts], fill=rgb(c))
        return self

    def box(self, x, y, w, h, c, r=0):
        k = self.K
        self.d.rounded_rectangle([x * k, y * k, (x + w) * k - 1, (y + h) * k - 1], r * k, fill=rgb(c))
        return self

    def dot(self, x, y, r, c):
        k = self.K
        self.d.ellipse([(x - r) * k, (y - r) * k, (x + r) * k - 1, (y + r) * k - 1], fill=rgb(c))
        return self

    def line(self, pts, w, c):
        self.d.line([(x * self.K, y * self.K) for x, y in pts], fill=rgb(c), width=int(w * self.K), joint="curve")
        for x, y in (pts[0], pts[-1]):
            self.dot(x, y, w / 2, c)
        return self

    def arc(self, x, y, r, a, b, w, c):
        """From angle a to b, in degrees, 0 is right and 90 down."""
        n = max(2, int(abs(b - a) / 6))
        return self.line([(x + r * math.cos(math.radians(a + (b - a) * i / n)), y + r * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)], w, c)

    def small(self):
        k = self.K
        a = np.array(self.im).astype(np.uint32)
        v = (a[..., 0] << 24 | a[..., 1] << 16 | a[..., 2] << 8 | a[..., 3]).reshape(32, k, 32, k).transpose(0, 2, 1, 3).reshape(32, 32, -1)
        out = np.zeros((32, 32, 4), np.uint8)
        for y in range(32):
            for x in range(32):
                s = v[y, x][(v[y, x] & 255) > 127]
                if len(s) * 2 >= k * k:
                    u, n = np.unique(s, return_counts=True)
                    c = int(u[n.argmax()])
                    out[y, x] = c >> 24, c >> 16 & 255, c >> 8 & 255, 255
        return crisp(Image.fromarray(out))


def tiny(text, colour, k=SHARP):
    """Tiny capital letters, 5 high, in real pixels."""
    grids = [hud.TINY[c] if c != " " else ["."] * 5 for c in text]
    im = Image.new("RGBA", (max(1, sum(len(g[0]) + 1 for g in grids) - 1), 5))
    x = 0
    for g in grids:
        for y, line in enumerate(g):
            for i, c in enumerate(line):
                if c == "w":
                    im.putpixel((x + i, y), colour)
        x += len(g[0]) + 1
    return im.resize((im.width * k, 5 * k), Image.Resampling.NEAREST)


def rounded(w, h, colour, k=SHARP):
    """A box with the round corners of the HUD, w x h in pixels of the interface."""
    im = Image.new("RGBA", (w, h), colour)
    for x, y, a in ((0, 0, 0), (1, 0, .55), (0, 1, .55)):
        for xx in (x, w - 1 - x):
            for yy in (y, h - 1 - y):
                im.putpixel((xx, yy), colour[:3] + (round(colour[3] * a),))
    return im.resize((w * k, h * k), Image.Resampling.NEAREST)
