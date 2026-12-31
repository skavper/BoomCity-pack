"""Models with one clear shape, a few large parts and flat colours, like the blocks of the game: python3 tools/lobbybar/simple.py, then tools/build.py
One pixel is one unit, 16 for a block. No speckle, rust or small parts: Josh wants them simple. Every side is one colour with a lighter edge on top
and at the left, and a darker one at the bottom and the right. props.py calls this at the end, so it wins over the older models of the same name."""
import json
from pathlib import Path
from PIL import Image
import clipping

A = Path(__file__).resolve().parents[2] / "pack/assets/boomcity"
YELLOW, BLACK, DARK, PLATE, CYAN, GREY = "F2B01E", "15161B", "2B2E37", "353944", "4FD0EE", "6B717F"
SIDES = ("north", "south", "east", "west", "up", "down")


def shade(h, k):
    return tuple(max(0, min(255, round(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4)) + (255,)


def bricks(w, h):
    """Rows of bricks, 8 by 4 with a line of mortar, in three even reds."""
    im = Image.new("RGBA", (w, h), shade("8C8178", 1))
    for y in range(h):
        row = (h - 1 - y) // 4
        for x in range(w):
            at = x + row % 2 * 4
            if (h - 1 - y) % 4 != 3 and at % 8 != 7:
                im.putpixel((x, y), shade("A8432F", (1, .93, 1.06)[(at // 8 * 5 + row * 3) % 7 % 3] * (1.07 if (h - 1 - y) % 4 == 2 else 1)))
    return im


def side(colour, w, h, edge=True):
    if colour == "brick":
        return bricks(w, h)
    im = Image.new("RGBA", (w, h), shade(colour, 1))
    if edge and w > 4 and h > 4:
        for x in range(w):
            im.putpixel((x, h - 1), shade(colour, .86))
        for y in range(h):
            im.putpixel((w - 1, y), shade(colour, .86))
        for x in range(w):
            im.putpixel((x, 0), shade(colour, 1.12))
        for y in range(h):
            im.putpixel((0, y), shade(colour, 1.12))
    return im


def model(name, parts, shrink=0):
    """parts: from, to, colour, and if the sides get an edge. shrink: for a thing larger than a model may be. It is made so many times
    smaller, with its foot at -16, the lowest a model may go, and the plugin shows it so many times larger."""
    pics, elements = {}, []
    for a, b, colour, edge in parts:
        x, y, z = (max(1, round(q - p)) for p, q in zip(a, b))
        faces = {}
        for s in SIDES:
            size = {"north": (x, y), "south": (x, y), "east": (z, y), "west": (z, y)}.get(s, (x, z))
            faces[s] = (colour, *size, edge)
            pics.setdefault(faces[s], side(*faces[s]))
        elements.append((a, b, faces))
    wide = 64
    while True:
        places, at, row = {}, [0, 0], 0
        for k, p in sorted(pics.items(), key=lambda i: -i[1].height):
            if at[0] + p.width > wide:
                at, row = [0, at[1] + row], 0
            places[k] = tuple(at)
            at[0] += p.width
            row = max(row, p.height)
        if at[1] + row <= wide and all(p.width <= wide for p in pics.values()):
            break
        wide *= 2
    high = next(n for n in (16, 32, 64, 128, 256, 512) if n >= at[1] + row)
    sheet = Image.new("RGBA", (wide, high))
    for k, p in pics.items():
        sheet.paste(p, places[k])
    sheet.save(A / f"textures/item/plaza/{name}.png")
    uv = lambda k: [round(v, 4) for v in (places[k][0] * 16 / wide, places[k][1] * 16 / high, (places[k][0] + k[1]) * 16 / wide, (places[k][1] + k[2]) * 16 / high)]
    if shrink:
        fit = lambda p: [round(v / shrink + o, 4) for v, o in zip(p, (8, -16, 8))]
        elements = [(fit(a), fit(b), f) for a, b, f in elements]
    out = [{"from": list(a), "to": list(b), "faces": {s: {"uv": uv(k), "texture": "#0"} for s, k in f.items()}} for a, b, f in elements]
    (A / f"models/item/plaza/{name}.json").write_text(json.dumps({"textures": {"0": f"boomcity:item/plaza/{name}", "particle": f"boomcity:item/plaza/{name}"},
        "elements": clipping.settle(out)}, separators=(",", ":")) + "\n", newline="\n")


def pad():
    """The launch pad: a dark plate in a yellow and black frame with one big arrow."""
    parts = [((-8, 0, -8), (24, 2, 24), DARK, False), ((-4, 2, -4), (20, 3, 20), PLATE, True)]
    # The frame has the even yellow and black pieces of the BOOM CITY sign.
    for z in (-7, 20):
        parts += [((x, 2, z), (x + 6, 4, z + 3), BLACK if n % 2 else YELLOW, True) for n, x in enumerate(range(-7, 23, 6))]
    for x in (-7, 20):
        at = -4
        for n, long in enumerate((5, 5, 4, 5, 5)):
            parts.append(((x, 2, at), (x + 3, 4, at + long), YELLOW if n % 2 else BLACK, True))
            at += long
    # The arrow points to the front (+z).
    parts += [((5, 3, -1), (11, 4, 7), CYAN, False)]
    parts += [((8 - w, 3, 7 + 2 * n), (8 + w, 4, 9 + 2 * n), CYAN, False) for n, w in enumerate((9, 7, 5, 3, 1))]
    return parts


MADE = {"pad": pad}


def main():
    for name, make in MADE.items():
        model(name, make())


if __name__ == "__main__":
    main()
