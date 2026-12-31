"""Makes the moving flames of the three planes: python3 tools/flames/make_flames.py, then python3 tools/build.py   (needs numpy and Pillow)
Run it again after make_bomber.py here, or make_jet.py and nukejet/make_pack.py in BoomCity, because those still make the old flames.

Every nozzle has four long sheets through its middle, for the view from the side, and a row of discs, for the view from behind.
All of them are partly see-through, and one picture has them all in FRAMES steps, one for each tick."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

ASSETS = Path(__file__).resolve().parents[2] / "pack/assets"
SHEET, FRAMES = 128, 16
WIDE, LONG, DISC = 32, 80, 24                   # pixels of a long sheet and of a disc
SHEETS = 2                                      # different long sheets
DISCS = [0, .08, .2, .32, .44, .57, .7, .84]    # places of the discs, 0 = the nozzle, 1 = the end
DIAMONDS = [.13, .29, .45, .61]                 # the bright knots of a real jet flame
FIRE = ["8a1c0c", "c9330f", "ee5a14", "ff8a22", "ffb63c", "ffdb70", "fff3c0", "ffffff"]
VIOLET = ["2b2a8c", "3a4fd0", "4a83f2", "6fb6ff", "a4d8ff", "d3eeff", "f2fbff", "ffffff"]

# nozzles: right and up in the model (8 = the middle); start, end: from the front to the back; radius: of the nozzle
PLANES = {
    "jet": dict(model="warjet/models/item/jet", nozzles=[(9.962, 7.822), (6.038, 7.822)], start=21.6, end=31.9, radius=1.15, colours=FIRE, rim=VIOLET),
    "nuke": dict(model="warjet/models/item/nuke", nozzles=[(11.3, 7.203), (13.918, 7.203), (4.7, 7.203), (2.082, 7.203)], start=24.4, end=31.95, radius=.86, colours=FIRE, rim=VIOLET),
    "bomber": dict(model="boomcity/models/item/bomber", nozzles=[(13.038, 8.19), (2.962, 8.19)], start=12.2, end=18.2, radius=.62, colours=FIRE, rim=VIOLET),
}


def ramp(colours):
    return np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in colours], float)


class Noise:
    """Smooth noise from 0 to 1 that repeats after LONG pixels along the flame and after FRAMES ticks."""

    def __init__(self, dice, across, along, ticks):
        self.grid = dice.random((ticks, along, across + 2))

    def __call__(self, tick, y, x):             # x from 0 to 1, y in flame lengths
        t, a, c = self.grid.shape
        out = 0
        ps = [np.broadcast_to(v, np.broadcast(y, x).shape) for v in (tick / FRAMES * t, y * a, x * (c - 2))]
        base = [np.floor(p).astype(int) for p in ps]
        part = [(p - b) ** 2 * (3 - 2 * (p - b)) for p, b in zip(ps, base)]
        for i in range(8):
            bits = [i >> k & 1 for k in range(3)]
            weight = np.prod([f if b else 1 - f for f, b in zip(part, bits)], axis=0)
            out = out + weight * self.grid[(base[0] + bits[0]) % t, (base[1] + bits[1]) % a, np.clip(base[2] + bits[2], 0, c - 1)]
        return out


def width(t):
    """How wide the flame is: it swells a little behind the nozzle and ends in a point. 1 = the nozzle."""
    return (.8 + .35 * np.sin(np.clip(t / .35, 0, 1) * np.pi / 2)) * np.clip(1 - t, 0, 1) ** .7


def paint(heat, alpha, rim, colours, rims):
    """Heat 0 to 1 becomes a colour in clear steps, like everything else in the game."""
    step = np.clip((heat * len(colours)).astype(int), 0, len(colours) - 1)
    rgb = ramp(colours)[step] * (1 - rim[..., None]) + ramp(rims)[step] * rim[..., None]
    a = np.round(np.clip(alpha, 0, 1) * 10) / 10
    return np.dstack([rgb, a * 255]).round().astype(np.uint8)


def knots(t, tick, sharp):
    """The bright knots. They shiver a little."""
    move = .012 * np.sin(2 * np.pi * 3 * tick / FRAMES)
    return sum((1 - .18 * i) * np.exp(-((t - d - move) / sharp) ** 2) for i, d in enumerate(DIAMONDS))


def sheet(noises, tick, plane):
    y, x = np.mgrid[0:LONG, 0:WIDE]
    t, side = (y + .5) / LONG, (x + .5) / WIDE * 2 - 1
    big, small = (n(tick, t - s * tick / FRAMES, (side + 1) / 2) for n, s in zip(noises, (2, 3)))
    torn = .6 * big + .4 * small
    edge = width(t) * (1 - (.12 + .75 * t) * torn) / 1.15
    r = np.abs(side) / np.maximum(edge, 1e-3)
    knot = knots(t, tick, .045) * np.exp(-(side / .3) ** 2)
    heat = .92 - .62 * t - .5 * r ** 1.5 * (.7 + t) + .45 * (torn - .5) + .5 * knot
    alpha = np.where(r < 1, (1 - r ** 3) * (.95 - .35 * t) + .35 * knot, 0)
    alpha = np.where((alpha > 0) & (alpha < .2), .2, alpha)
    rim = np.clip(1 - t / .16, 0, 1) * np.clip(r * 1.4 - .4, 0, 1)
    return paint(heat, alpha, rim, plane["colours"], plane["rim"])


def disc(noise, tick, t, plane):
    y, x = (np.mgrid[0:DISC, 0:DISC] + .5) / DISC * 2 - 1
    r, turn = np.hypot(x, y), np.arctan2(y, x)
    torn = noise(tick, t - 2 * tick / FRAMES + .5 * np.sin(turn) * .2, (np.cos(turn) + 1) / 2)
    r = r / (1 - (.1 + .45 * t) * torn)
    heat = 1.0 - .7 * t - .55 * r ** 1.6 + .3 * (torn - .5) + .5 * knots(np.array(t), tick, .06) * np.exp(-(r / .45) ** 2)
    alpha = np.where(r < 1, (.5 - .28 * t) * (1 - r ** 2) + .1, 0)
    return paint(heat, alpha, np.clip(1 - t / .16, 0, 1) * np.clip(r * 1.6 - .5, 0, 1), plane["colours"], plane["rim"])


def places():
    spots = [(i * (WIDE + 2), 0, WIDE, LONG) for i in range(SHEETS)]
    left = SHEETS * (WIDE + 2)
    return spots + [(left + i % 2 * (DISC + 2), i // 2 * (DISC + 2), DISC, DISC) for i in range(len(DISCS))]


def picture(plane):
    dice, spots = np.random.default_rng(7), places()
    noises = [(Noise(dice, 5, 5, 4), Noise(dice, 12, 14, 8)) for _ in range(SHEETS)]
    round_noise = Noise(dice, 5, 8, 4)
    out = np.zeros((SHEET * FRAMES, SHEET, 4), np.uint8)
    for tick in range(FRAMES):
        pics = [sheet(n, tick, plane) for n in noises] + [disc(round_noise, tick, t, plane) for t in DISCS]
        for (x, y, w, h), pic in zip(spots, pics):
            out[tick * SHEET + y:tick * SHEET + y + h, x:x + w] = pic
    return Image.fromarray(out)


def box(lo, hi, faces, turn=None):
    e = {"from": [round(v, 4) for v in lo], "to": [round(v, 4) for v in hi],
         "faces": {f: {"uv": [v * 16 / SHEET for v in uv], "texture": "#skin"} for f, uv in faces.items()}}
    if turn:
        e["rotation"] = {"origin": [round((a + b) / 2, 4) for a, b in zip(lo, hi)], "x": 0, "y": 0, "z": turn}
    return e | {"light_emission": 15, "shade_direction_override": "up"}


def model(plane, texture):
    spots, out, thin = places(), [], .002
    start, long, wide = plane["start"], plane["end"] - plane["start"], plane["radius"] * 1.15
    for n, (cx, cy) in enumerate(plane["nozzles"]):
        for i, turn in enumerate((0, 45, 90, 135)):
            x, y, w, h = spots[(i + n) % SHEETS]
            out.append(box((cx - wide, cy - thin, start), (cx + wide, cy + thin, start + long),
                           {"up": (x, y, x + w, y + h), "down": (x, y + h, x + w, y)}, turn))
        for i, t in enumerate(DISCS):
            x, y, w, h = spots[SHEETS + i]
            r, z = plane["radius"] * float(width(t)) * .82, start + long * t + .01
            out.append(box((cx - r, cy - r, z - thin), (cx + r, cy + r, z + thin), {f: (x, y, x + w, y + h) for f in ("south", "north")}))
    return {"textures": {"particle": texture, "skin": texture}, "elements": out}


def main():
    folder = ASSETS / "boomcity/textures/item/flames"
    folder.mkdir(parents=True, exist_ok=True)
    for name, plane in PLANES.items():
        picture(plane).save(folder / f"{name}.png", optimize=True)
        (folder / f"{name}.png.mcmeta").write_text('{"animation": {"frametime": 1, "interpolate": false}}\n', newline="\n")
        made = model(plane, f"boomcity:item/flames/{name}")
        (ASSETS / plane["model"] / "flames.json").write_text(json.dumps(made, separators=(",", ":")), newline="\n")
        print(name, len(made["elements"]), "sheets and discs")


if __name__ == "__main__":
    main()
