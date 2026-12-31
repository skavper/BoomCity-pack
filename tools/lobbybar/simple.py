"""Models with one clear shape, a few large parts and flat colours, like the blocks of the game: python3 tools/lobbybar/simple.py, then tools/build.py
One pixel is one unit, 16 for a block. No speckle, rust or small parts: Josh wants them simple. Every side is one colour with a lighter edge on top
and at the left, and a darker one at the bottom and the right. props.py calls this at the end, so it wins over the older models of the same name."""
import json
from pathlib import Path
from PIL import Image
import clipping

A = Path(__file__).resolve().parents[2] / "pack/assets/boomcity"
YELLOW, BLACK, DARK, PLATE, CYAN, GREY = "F2B01E", "15161B", "2B2E37", "353944", "4FD0EE", "6B717F"
RED, EMBER = "D8362E", "FF8A1E"
SIDES = ("north", "south", "east", "west", "up", "down")


def shade(h, k):
    return tuple(max(0, min(255, round(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4)) + (255,)


def side(colour, w, h, edge=True):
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


def model(name, parts):
    """parts: from, to, colour, and if the sides get an edge."""
    pics, elements = {}, []
    for a, b, colour, edge in parts:
        x, y, z = (max(1, round(q - p)) for p, q in zip(a, b))
        faces = {}
        for s in SIDES:
            size = {"north": (x, y), "south": (x, y), "east": (z, y), "west": (z, y)}.get(s, (x, z))
            faces[s] = (colour, *size, edge)
            pics.setdefault(faces[s], side(*faces[s]))
        elements.append((a, b, faces))
    wide, places, at, row = 64, {}, [0, 0], 0
    for k, p in sorted(pics.items(), key=lambda i: -i[1].height):
        if at[0] + p.width > wide:
            at, row = [0, at[1] + row], 0
        places[k] = tuple(at)
        at[0] += p.width
        row = max(row, p.height)
    high = next(n for n in (16, 32, 64, 128, 256) if n >= at[1] + row)
    sheet = Image.new("RGBA", (wide, high))
    for k, p in pics.items():
        sheet.paste(p, places[k])
    sheet.save(A / f"textures/item/plaza/{name}.png")
    uv = lambda k: [round(v, 4) for v in (places[k][0] * 16 / wide, places[k][1] * 16 / high, (places[k][0] + k[1]) * 16 / wide, (places[k][1] + k[2]) * 16 / high)]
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


def border(x0, x1, y0, y1, z0, z1, many):
    """The even yellow and black pieces of the BOOM CITY sign, next to each other along x."""
    wide = (x1 - x0) / many
    return [((x0 + n * wide, y0, z0), (x0 + (n + 1) * wide, y1, z1), BLACK if n % 2 else YELLOW, True) for n in range(many)]


def stage():
    """The floor under the three steps of the podium. It is 2.6 times as big in the game."""
    return [((-15, 0, -1), (31, 1.5, 16), DARK, False)] + border(-15, 31, 0, 1.6, 16, 17, 23)


def fire():
    """A bowl on a pillar beside the podium. The plugin makes the fire."""
    parts = [((3, 0, 3), (13, 3, 13), DARK, True), ((5, 3, 5), (11, 18, 11), PLATE, True), ((3, 18, 3), (13, 20, 13), DARK, True), ((3, 20, 3), (13, 22, 13), EMBER, False)]
    parts += [((1, 20, z), (15, 24, z + 2), YELLOW, True) for z in (1, 13)] + [((x, 20, 3), (x + 2, 24, 13), YELLOW, True) for x in (1, 13)]
    return parts


def pointer():
    """The arrow at the top of the wheel. It points down."""
    return [((1, 7, 5), (15, 10, 11), YELLOW, True)] + [((8 - w, 7 - 1.4 * (n + 1), 6), (8 + w, 7 - 1.4 * n, 10), RED, False) for n, w in enumerate((6, 5, 4, 2.5, 1))]


MADE = {"pad": pad, "stage": stage, "fire": fire, "pointer": pointer}


def main():
    for name, make in MADE.items():
        model(name, make())


if __name__ == "__main__":
    main()
