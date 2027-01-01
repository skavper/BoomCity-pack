"""The hotbar of the lobby: the control box of a bomb, with the big green button for Play in the middle, a lit screen for each of the other
things, and the level and the XP as numbers and lamps at the top. Also the small pictures of the five things in the bag.
python3 tools/lobbybar/make.py [look.png]      (needs Pillow and numpy), then python3 tools/build.py

The symbols are drawn here, large, and then made small: a pixel gets the colour that most of its place has, so nothing gets blurry. In the
hand there is nothing, for everybody: the lit place in the box shows what is chosen.

It writes {items,models/item,textures/item}/lobby/ and font/hud/lobby.json in pack/assets/boomcity. Lounge.java of BoomLobby puts the box
together, with the numbers under BOX. Change both together. The box is text in the action bar. The pictures of it are only in the folders for
the games where our shader hides the normal hotbar. Other games get empty pictures, and keep their own hotbar.

The box is one dark picture in two halves, because a letter can not be wider than 256 pixels. What is lit comes over it as pictures of its own."""
import json, math, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

HERE = Path(__file__).resolve().parent
PACK = HERE.parents[1] / "pack"
A = PACK / "assets/boomcity"

# ---- BOX: in pixels of the interface. The same numbers are in Lounge.java ----
SHARP = 2                       # real pixels in one of those. All numbers under it are even then, so a picture never starts on half a pixel
WIDE, HIGH = 252, 66            # the whole box. What is solid has to stay under the line over it
SCREEN, SCREEN_HIGH = 39, 38    # one screen
SCREENS = [15, 55, 158, 198]    # where the screens of quests, shop, stats and players start
SCREEN_TOP = 25
GLOW = 6                        # so far the light of a chosen screen goes around it
PLAY, PLAY_HIGH = 64, 64        # the picture of the chosen button, in the middle
DIGIT, DIGITS = 8, 47           # from one number of the level to the next, and where the first of the three is
LAMP, LAMPS, FIRST_LAMP = 6, 12, 161
TOP_ROW = 11                    # how far the numbers and the lamps are under the top of the box
LINE = 72                       # the game writes the action bar this far over the bottom
THINGS = ["quests", "shop", "play", "stats", "players", "players_off"]
COLOURS = {"play": "#5dff7a", "shop": "#ffae3d", "quests": "#5cc8ff", "stats": "#ffe14d", "players": "#d08bff"}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def mix(a, b, t):
    return tuple(round(p + (q - p) * t) for p, q in zip(a[:3], b[:3])) + (255,)


DARK, WHITE, RED, YELLOW = rgb("#16141e"), rgb("#ffffff"), rgb("#ff4a35"), rgb("#ffc628")


# ---- drawing ----

def down(im, k):
    """k x k pixels become one, in the colour that most of them have. At least half of them have to be solid."""
    a = np.array(im.convert("RGBA")).astype(np.uint32)
    h, w = a.shape[0] // k, a.shape[1] // k
    v = (a[..., 0] << 24 | a[..., 1] << 16 | a[..., 2] << 8 | a[..., 3]).reshape(h, k, w, k).transpose(0, 2, 1, 3).reshape(h, w, -1)
    out = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            s = v[y, x][(v[y, x] & 255) > 127]
            if len(s) * 2 >= k * k:
                u, n = np.unique(s, return_counts=True)
                c = int(u[n.argmax()])
                out[y, x] = c >> 24, c >> 16 & 255, c >> 8 & 255, 255
    return Image.fromarray(out)


def outline(im, colour):
    a = np.array(ImageOps.expand(im, 1))
    m = a[..., 3] > 0
    g = m.copy()
    g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
    a[g & ~m] = colour
    return Image.fromarray(a)


def glow(im, colour, far, strong, size, at):
    """Soft light around im, on an empty picture."""
    m = Image.new("L", size)
    m.paste(im.getchannel("A"), at)
    m = m.filter(ImageFilter.GaussianBlur(far)).point(lambda v: min(255, int(v * strong)))
    out = Image.new("RGBA", size, colour[:3] + (0,))
    out.putalpha(m)
    return out


def rounded(w, h, r, colour):
    im = Image.new("RGBA", (w * 8, h * 8))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * 8 - 1, h * 8 - 1], r * 8, fill=colour)
    return down(im, 8)


class Pen:
    """A field of 32 x 32 to draw a symbol in."""
    K = 16

    def __init__(self):
        self.im = Image.new("RGBA", (32 * self.K, 32 * self.K))
        self.d = ImageDraw.Draw(self.im)

    def shape(self, pts, c):
        self.d.polygon([(x * self.K, y * self.K) for x, y in pts], fill=c)
        return self

    def box(self, x, y, w, h, c, r=0):
        k = self.K
        self.d.rounded_rectangle([x * k, y * k, (x + w) * k - 1, (y + h) * k - 1], r * k, fill=c)
        return self

    def dot(self, x, y, r, c):
        k = self.K
        self.d.ellipse([(x - r) * k, (y - r) * k, (x + r) * k - 1, (y + r) * k - 1], fill=c)
        return self

    def line(self, pts, w, c):
        self.d.line([(x * self.K, y * self.K) for x, y in pts], fill=c, width=int(w * self.K), joint="curve")
        for x, y in (pts[0], pts[-1]):
            self.dot(x, y, w / 2, c)
        return self

    def small(self, pixels):
        return down(self.im, 32 * self.K // pixels)


def symbol(name, a, b, back):
    """a = the light colour, b = the darker one, back = what is cut out of it."""
    p = Pen()
    if name == "play":
        edge = [(9, 6), (9, 26), (26, 16), (9, 6)]
        p.line(edge, 5, b).shape(edge, b)
        q = Pen().line(edge, 5, a).shape(edge, a)
        half = np.array(q.im)
        half[16 * p.K:] = 0
        p.im.alpha_composite(Image.fromarray(half))
    elif name == "shop":
        p.line([(2.5, 7), (6.5, 7), (10, 21), (26, 21)], 2.6, b).shape([(7.5, 10.5), (29.5, 10.5), (26.5, 20), (10, 20)], a)
        for x in (13.2, 17.6, 22):
            p.box(x, 12.4, 1.6, 5.6, b)
        p.box(8.6, 14.4, 19, 1.5, b)
        for x in (12.5, 24):
            p.dot(x, 26.5, 2.7, a).dot(x, 26.5, 1, b)
    elif name == "quests":
        p.box(5, 4, 22, 26, b, 2).box(5, 4, 22, 25, a, 2).box(11, 1.5, 10, 5.4, b, 1.5)
        for y in (10, 16.5):
            p.line([(8.6, y + 2), (10.6, y + 4), (14, y - .2)], 2, back).box(16.5, y + .6, 7.5, 2.4, b)
        p.box(8, 23, 5, 4, b).box(9, 24, 3, 2, a).box(16.5, 24, 7.5, 2.4, b)
    elif name == "stats":
        p.box(2, 18, 9, 12, b, 1).box(21, 21.5, 9, 8.5, b, 1).box(11, 13, 10, 17, a, 1)
        star = [(5.9 if i % 2 == 0 else 2.5, -math.pi / 2 + i * math.pi / 5) for i in range(10)]
        p.shape([(16 + r * math.cos(t), 6.4 + r * math.sin(t)) for r, t in star], a).box(15, 17, 2, 8, back).box(14, 18, 2, 2, back)
    else:
        p.dot(23, 8.4, 4.4, b).box(16.5, 14, 14.5, 12, b, 4).dot(12, 8, 6.6, back).box(1, 13.6, 22, 16, back, 6)
        p.dot(12, 8, 5.4, a).box(2.2, 14.8, 19.6, 13.5, a, 5)
        for w, h, c in ((12, 8.4, back), (10, 6.4, a)):                 # an eye: you see the others
            turn = [i * math.pi / 16 for i in range(32)]
            p.shape([(20 + w * math.cos(t), 23.4 + h * math.copysign(abs(math.sin(t)) ** 1.25, math.sin(t))) for t in turn], c)
        p.dot(20, 23.4, 4.3, b).dot(20, 23.4, 2, back).dot(21.5, 21.9, 1, a)
        if name.endswith("_off"):
            p.line([(11.5, 30), (28.5, 16.8)], 4.6, back).line([(11.5, 30), (28.5, 16.8)], 2.4, RED)
    return p


def thing(name):
    return name.removesuffix("_off")


# ---- the pictures of the box, in real pixels ----

SEGMENTS = {"a": (2, 0, 7, 1), "b": (8, 2, 9, 6), "c": (8, 9, 9, 13), "d": (2, 14, 7, 15), "e": (0, 9, 1, 13), "f": (0, 2, 1, 6), "g": (2, 7, 7, 8)}
NUMBERS = ["abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgedc", "abc", "abcdefg", "abcdfg"]


def number(lit, colour):
    im = Image.new("RGBA", (10, 16))
    for s in lit:
        ImageDraw.Draw(im).rectangle(SEGMENTS[s], fill=colour)
    return im


def lamp(on):
    im = Image.new("RGBA", (LAMP * SHARP - 2, 14), YELLOW if on else rgb("#3a3220"))
    ImageDraw.Draw(im).rectangle([0, 0, im.width, 2], fill=rgb("#ffeaa0") if on else rgb("#4a4230"))
    return im


def screen(name, hot):
    """One screen. A chosen one has its light around it, GLOW on every side."""
    w, h, colour = SCREEN * SHARP, SCREEN_HIGH * SHARP, rgb(COLOURS[thing(name)])
    im = rounded(w, h, 6, DARK)
    glass = mix(rgb("#0b1210"), colour, .34 if hot else .1)
    im.alpha_composite(rounded(w - 4, h - 4, 5, colour if hot else rgb("#6d7684")), (2, 2))
    im.alpha_composite(rounded(w - 10, h - 10, 4, glass), (5, 5))
    dull = 1 if hot else .82
    sign = symbol(name, mix(DARK, colour, dull), mix(DARK, colour, .5 * dull), glass).small(64)
    sign = sign.crop(sign.getbbox())
    at = ((w - sign.width) // 2, (h - sign.height) // 2)
    im.alpha_composite(glow(sign, colour, 5, .75 if hot else .35, im.size, at).crop((5, 5, w - 5, h - 5)), (5, 5))
    im.alpha_composite(sign, at)
    a = np.array(im)
    a[5:h - 5:4, 5:w - 5, :3] = a[5:h - 5:4, 5:w - 5, :3] * .88         # the lines of an old screen
    im = Image.fromarray(a)
    if not hot:
        return im
    g = GLOW * SHARP
    out = glow(im, colour, 6, .6, (w + 2 * g, h + 2 * g), (g, g))
    out.alpha_composite(im, (g, g))
    return out


def button(hot):
    """The round button for Play. The chosen one stands out and has light around it."""
    w, h, k = PLAY * SHARP, PLAY_HIGH * SHARP, 4
    cx, cy, up = w // 2, h // 2, 10 if hot else 4
    im = Image.new("RGBA", (w * k, h * k))
    d = ImageDraw.Draw(im)
    green = rgb("#35d452") if hot else rgb("#27a53f")

    def ring(r, c, y=0, rh=None):
        rh = rh or r
        d.ellipse([(cx - r) * k, (cy + y - rh) * k, (cx + r) * k - 1, (cy + y + rh) * k - 1], fill=c)
    ring(58, DARK)
    ring(56, YELLOW)
    for i in range(12):
        d.pieslice([(cx - 56) * k, (cy - 56) * k, (cx + 56) * k, (cy + 56) * k], i * 30 + 7, i * 30 + 22, fill=rgb("#1b1d23"))
    for r, c in ((48, DARK), (46, rgb("#6a7381")), (43, rgb("#2a2e37"))):
        ring(r, c)
    ring(39, mix(green, DARK, .55), 3)
    ring(39, mix(green, WHITE, .35), 1 - up)
    ring(36, green, 2 - up)
    im = down(im, k)
    if hot:                                                            # the light lies on the ring, not on the button
        light = Image.new("RGBA", (w, h))
        ImageDraw.Draw(light).ellipse([cx - 41, cy - up - 39, cx + 41, cy + 43], fill=WHITE)
        cut = np.array(light)[..., 3] > 0
        a = np.array(glow(light, rgb("#5dff7a"), 9, .6, (w, h), (0, 0)))
        a[cut] = 0
        im.alpha_composite(Image.fromarray(a))
    sign = symbol("play", WHITE, rgb("#cfd8e6"), DARK).small(64)
    sign = outline(sign.crop(sign.getbbox()), mix(green, DARK, .7))
    sign = sign.resize((round(sign.width * .94) // 2 * 2, round(sign.height * .94) // 2 * 2), Image.Resampling.NEAREST) if sign.height > 56 else sign
    im.alpha_composite(sign, (cx - sign.width // 2 + 4, cy - up - sign.height // 2 + 2))
    return im


def plate():
    """The whole box with nothing chosen and no lamp on."""
    w, h, top = WIDE * SHARP, HIGH * SHARP, 12
    im = Image.new("RGBA", (w, h))
    tall = h - top - 2
    for inset, low, r, c in ((0, 0, 12, DARK), (3, 6, 10, rgb("#23272f")), (3, 12, 10, rgb("#4b525e")), (5, 18, 8, rgb("#3b414c"))):
        im.alpha_composite(rounded(w - 2 * inset, tall - low, r, c), (inset, top + (7 if inset == 5 else inset)))
    for x0 in (8, w - 24):                                             # yellow and black tape on both ends
        for y in range(top + 24, h - 26):
            for x in range(16):
                im.putpixel((x0 + x, y), YELLOW if (x // 2 + y // 2) % 12 < 6 else rgb("#1b1d23"))
    d = ImageDraw.Draw(im)
    for x in (10, w - 20):
        for y in (top + 9, h - 20):
            d.ellipse([x, y, x + 9, y + 9], fill=rgb("#8b95a5"), outline=DARK)
            d.line([x + 2, y + 7, x + 7, y + 2], fill=rgb("#3b414c"), width=2)
    y = TOP_ROW * SHARP
    d.rectangle([SCREENS[0] * SHARP, y - 3, (SCREENS[1] + SCREEN) * SHARP - 1, y + 18], fill=DARK)
    d.rectangle([SCREENS[0] * SHARP + 2, y - 1, (SCREENS[1] + SCREEN) * SHARP - 3, y + 16], fill=rgb("#1d0d0c"))
    for i, grid in enumerate((("X...", "X...", "X...", "X...", "XXXX"), ("X...X", "X...X", "X...X", ".X.X.", "..X.."))):      # LV
        for gy, line in enumerate(grid):
            for gx, c in enumerate(line):
                if c == "X":
                    at = SCREENS[0] * SHARP + 34 + i * 12 + gx * 2, y + 3 + gy * 2
                    d.rectangle([at[0], at[1], at[0] + 1, at[1] + 1], fill=rgb("#ff8a5c"))
    for i in range(3):
        im.alpha_composite(number("abcdefg", rgb("#3a1512")), ((DIGITS + i * DIGIT) * SHARP, y))
    d.rectangle([SCREENS[2] * SHARP, y - 3, (SCREENS[3] + SCREEN) * SHARP - 1, y + 18], fill=DARK)
    for i in range(LAMPS):
        im.alpha_composite(lamp(False), ((FIRST_LAMP + i * LAMP) * SHARP + 2, y + 1))
    for name, x in zip(("quests", "shop", "stats", "players"), SCREENS):
        im.alpha_composite(screen(name, False), (x * SHARP, SCREEN_TOP * SHARP))
    im.alpha_composite(button(False), ((WIDE - PLAY) // 2 * SHARP, (HIGH - PLAY_HIGH) * SHARP // 2))
    return im


def pictures():
    """Every picture, and how far its top is under the top of the box. The order is the order of the letters, from U+E000."""
    whole, half = plate(), WIDE // 2 * SHARP
    row = TOP_ROW
    out = {"left": (whole.crop((0, 0, half, whole.height)), 0), "right": (whole.crop((half, 0, whole.width, whole.height)), 0)}
    for t in THINGS:
        out["on_" + t] = (button(True), (HIGH - PLAY_HIGH) // 2) if t == "play" else (screen(t, True), SCREEN_TOP - GLOW)
    out["players_off"] = screen("players_off", False), SCREEN_TOP
    strip = Image.new("RGBA", (LAMP * SHARP, 16))
    strip.alpha_composite(lamp(True), (2, 1))
    out["lamp"] = strip, row
    for i, n in enumerate(NUMBERS):
        im = Image.new("RGBA", (DIGIT * SHARP, 16))
        im.alpha_composite(number(n, RED))
        out[f"number_{i}"] = im, row
    for im, _ in out.values():          # the game measures a picture up to its last pixel, so there has to be one
        if not np.array(im)[:, -1, 3].any():
            im.putpixel((im.width - 1, 0), (0, 0, 0, 1))
    return out


# ---- the files ----

def models():
    """The pictures in the bag."""
    for k in ("items", "models/item", "textures/item"):
        shutil.rmtree(A / k / "lobby", ignore_errors=True)
        (A / k / "lobby").mkdir(parents=True)
    for name in THINGS:
        colour = rgb(COLOURS[thing(name)])
        pic = outline(symbol(name, mix(colour, WHITE, .25), mix(colour, DARK, .35), DARK).small(32), DARK)
        pic.save(A / f"textures/item/lobby/{name}.png")
        (A / f"models/item/lobby/{name}.json").write_text(json.dumps({"parent": "minecraft:item/generated", "textures": {"layer0": f"boomcity:item/lobby/{name}"}}) + "\n", newline="\n")
        (A / f"items/lobby/{name}.json").write_text(json.dumps({"model": {"type": "minecraft:select", "property": "minecraft:display_context",
            "cases": [{"when": "gui", "model": {"type": "minecraft:model", "model": f"boomcity:item/lobby/{name}"}}], "fallback": {"type": "minecraft:empty"}}}) + "\n", newline="\n")


def bar():
    pics = pictures()
    mcmeta = json.loads((PACK / "pack.mcmeta").read_text())
    for e in mcmeta["overlays"]["entries"]:
        if e["directory"].startswith("boomlobby_"):
            d = PACK / e["directory"] / "assets/boomcity/textures/font/hud/lobby"
            shutil.rmtree(d, ignore_errors=True)
            d.mkdir(parents=True)
            for n, (im, _) in pics.items():
                im.save(d / (n + ".png"))
    d = A / "textures/font/hud/lobby"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    for n, (im, _) in pics.items():     # nobody sees these, but they have the same size
        no = Image.new("RGBA", im.size)
        no.putpixel((im.width - 1, 0), (0, 0, 0, 1))
        no.save(d / (n + ".png"))

    def up(over):                       # over = how far the top of the picture is over the bottom of the screen
        return 7 - (LINE - over)

    normal = json.loads((A / "font/hud/sign.json").read_text())["providers"]
    providers = [normal[0]]
    for i, (n, (im, low)) in enumerate(pics.items()):
        assert im.width <= 256 and im.height <= 256 and im.width % SHARP == im.height % SHARP == 0, n
        providers.append({"type": "bitmap", "file": f"boomcity:font/hud/lobby/{n}.png", "height": im.height // SHARP, "ascent": up(HIGH - low), "chars": [chr(0xE000 + i)]})
    letters = dict(normal[-1])
    letters["ascent"] = letters["height"]           # the name of the chosen thing, as high as the game allows
    providers.append(letters)
    # One picture that starts higher than it is high, and the game throws away the whole font: everybody sees empty boxes.
    assert all(p["ascent"] <= p["height"] for p in providers[1:])
    solid = min(low + np.argwhere(np.array(im)[..., 3] > 127)[:, 0].min() // SHARP for im, low in pics.values())
    assert HIGH - solid <= LINE - 8, "the box is so high that it touches the line over it"
    (A / "font/hud/lobby.json").write_text(json.dumps({"providers": providers}, separators=(",", ":")) + "\n", newline="\n")
    return pics


def look(pics, held, off, level, part):
    """What Lounge.java makes of it."""
    im = Image.new("RGBA", (WIDE * SHARP, HIGH * SHARP))
    put = lambda n, x: im.alpha_composite(pics[n][0], (x * SHARP, pics[n][1] * SHARP))
    put("left", 0)
    put("right", WIDE // 2)
    for i, c in enumerate(f"{level:02d}".rjust(3)):
        if c != " ":
            put("number_" + c, DIGITS + i * DIGIT)
    for i in range(int(part * LAMPS)):
        put("lamp", FIRST_LAMP + i * LAMP)
    if off:
        put("players_off", SCREENS[3])
    t = THINGS[held] + ("_off" if off and held == 4 else "")
    put("on_" + t, (WIDE - PLAY) // 2 if held == 2 else (SCREENS[held - (held > 2)] - GLOW))
    return im


if __name__ == "__main__":
    models()
    pics = bar()
    if len(sys.argv) > 1:               # a picture to look at
        ims = [look(pics, *a) for a in ((2, False, 8, .75), (1, False, 23, .3), (4, False, 100, 1), (4, True, 8, 0), (0, True, 8, .5), (3, False, 9, .99))]
        im = Image.new("RGBA", (WIDE * SHARP * 2 + 60, (HIGH * SHARP + 20) * 3 + 20), (88, 86, 120, 255))
        for i, p in enumerate(ims):
            im.alpha_composite(p, (20 + i % 2 * (p.width + 20), 20 + i // 2 * (p.height + 20)))
        im.save(sys.argv[1])
