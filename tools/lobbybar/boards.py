"""Draws the boards of the lobby for props.py: a dark screen with a strip for the title and a stripe behind every second line, in a
heavy frame on two posts. Board.java of BoomLobby puts the text on it. The front is the side to +z."""
from PIL import Image, ImageDraw

# blocks: wide, high, foot, how many lines, how high a line is. Board.java has the same numbers.
BOARDS = {"board": (6.4, 3.1, 1.4, 8, .325), "board_top": (7, 5.7, 5.1, 13, .4)}
ACCENTS = {"board": (201, 149, 63), "board_top": (245, 188, 52)}
PIXELS = 48                                     # for a block
EDGE = .22


def units(name):
    """How many units of the model are one block, so that all of it is within 48."""
    wide, high, foot, _, _ = BOARDS[name]
    return 46 / max(wide + 2 * EDGE, high + foot + EDGE * 2 if foot < 2 else high + 2 * EDGE)


def screen(name):
    wide, high, _, lines, line = BOARDS[name]
    w, h = round(wide * PIXELS), round(high * PIXELS)
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip((38, 42, 54), (20, 22, 30))))
    edge = (h - lines * line * PIXELS) / 2
    a = ACCENTS[name]
    head = edge + line * PIXELS * 1.28
    for y in range(round(head)):                # the strip for the title
        t = y / head
        d.line([(0, y), (w, y)], fill=tuple(round(c * (.42 - .2 * t) + 14) for c in a))
    for x in range(-h, w, 26):                  # with faint warning stripes at both ends
        for side in (0, 1):
            x0, x1 = (0, 58) if side == 0 else (w - 58, w)
            if x0 - head <= x <= x1:
                d.polygon([(max(x0, min(x1, x + q)), y) for q, y in ((0, head - 1), (13, head - 1), (13 + head, 0), (head, 0))], fill=tuple(round(c * .5 + 10) for c in a))
    d.rectangle([0, head, w, head + 2], fill=a)
    d.rectangle([0, head + 3, w, head + 6], fill=(10, 11, 16))
    for i in range(2, lines):
        if i % 2 == 0:
            y = edge + i * line * PIXELS
            d.rectangle([10, y - 1, w - 11, y + line * PIXELS - 2], fill=(46, 51, 65))
            d.rectangle([10, y - 1, 12, y + line * PIXELS - 2], fill=tuple(round(c * .75) for c in a))
    for k, c in ((0, (8, 9, 13)), (1, (8, 9, 13)), (2, (62, 68, 84))):
        d.rectangle([k, k, w - 1 - k, h - 1 - k], outline=c)
    return im.convert("RGBA")


def boxes(name):
    """The frame, the posts and the lamps, and the box of the screen itself."""
    wide, high, foot, _, _ = BOARDS[name]
    u, big = units(name), name == "board_top"
    base = foot - EDGE if big else 0            # the big one hangs behind the podium, so its posts are long blocks of their own
    X = lambda x: 8 + x * u
    Y = lambda y: (y - base) * u - 14
    Z = lambda z: 8 + z * u
    out = []

    def box(x0, y0, z0, x1, y1, z1, c):
        out.append(((X(x0), Y(y0), Z(z0)), (X(x1), Y(y1), Z(z1)), c))
    w, top = wide / 2, foot + high
    main, dark, light = ("gold", "honey", "sun") if big else ("yellow", "honey", "sun")
    box(-w - EDGE, foot - EDGE, -.3, w + EDGE, foot, .1, "coal"), box(-w - EDGE, top, -.3, w + EDGE, top + EDGE, .1, "coal")
    for s in (-1, 1):
        a, b = sorted((s * w, s * (w + EDGE)))
        box(a, foot, -.3, b, top, .1, "coal")
        # brass corners that lie over the frame
        for y in (foot - EDGE, top + EDGE - .62):
            p, q = sorted((s * (w - .28), s * (w + EDGE + .04)))
            box(p, y - .04 if y < top - 1 else y + .04 + .3, .06, q, y + .28 if y < top - 1 else y + .66, .17, main)
            p, q = sorted((s * (w + .02), s * (w + EDGE + .04)))
            box(p, y - .04 if y < top - 1 else y, .065, q, y + .62 if y < top - 1 else y + .655, .165, dark)
        if not big:
            p, q = sorted((s * (w - .62), s * (w - .28)))
            box(p, 0, -.36, q, foot + .6, -.06, "steel"), box(p - .12, 0, -.48, q + .12, .16, .06, "night"), box(p - .05, .16, -.42, q + .05, .3, 0, dark)
            box(p - .04, foot - .5, -.4, q + .04, foot - .38, -.02, main)
    # bolts along the frame
    for i in range(1, 8):
        x = -w + i * wide / 8
        for y in (foot - EDGE / 2, top + EDGE / 2):
            box(x - .05, y - .05, .1, x + .05, y + .05, .14, "steel")
    # lamps on arms that shine on it
    for x in (-w * .62, 0, w * .62):
        box(x - .05, top + EDGE, -.12, x + .05, top + EDGE + .16, 0, "steel"), box(x - .05, top + EDGE + .1, -.02, x + .05, top + EDGE + .18, .42, "steel")
        box(x - .3, top + EDGE + .02, .34, x + .3, top + EDGE + .2, .54, "coal"), box(x - .25, top + EDGE - .03, .37, x + .25, top + EDGE + .02, .51, "lit")
    return out, ((X(-w), Y(foot), Z(-.28)), (X(w), Y(top), Z(0)))
