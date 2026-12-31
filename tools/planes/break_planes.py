"""Cuts the planes into the bits that can break off.   usage: python tools/planes/break_planes.py

First it closes the slits beside the moving parts of the jet, in their models and in far. That changes nothing the second time.
Then it only reads the models of the jet and the bomber. For each plane it writes into pack/assets/boomcity/*/planes/<plane>/:
the body without its bits (core) and the six bits, and whole_<name>: the same with the moving parts that are on it.
Run it again after a change of one of the two models.
"""
import itertools, json, math, pathlib, shutil

ASSETS = pathlib.Path(__file__).resolve().parents[2] / "pack/assets"
OUT = "planes"
SCALE = 0.17835                 # the scale of both planes. 16 units are 1 block, seen from the middle of the plane
KINDS = ("tip", "wing", "tail")
# Every box goes to the bit in which its middle lies, so a break is ragged. The first bit that fits wins: least x, most x, least z.
PLANES = {
    "jet": {
        "from": "warjet:item/jet",
        "bits": {"tail": (21, 999, 58), "tip": (62, 999, -999), "wing": (30, 62, -999)},
        "on": {"wing": ["aileron_", "flap_", "missile_@1", "missile_@2"], "tail": ["stab_", "rudder_"], "core": ["airbrake"]},
    },
    "bomber": {
        "from": "boomcity:item/bomber",
        "bits": {"tail": (26, 64, 13), "tip": (84, 999, -999), "wing": (50, 84, -999)},
        "on": {"tip": ["aileron_", "rudder_"], "wing": ["flap_"], "tail": ["stab_"], "core": ["airbrake", "door_r", "door_l", "bomb_r", "bomb_l"]},
    },
}

# The jet of Gennie has slits of about half a unit beside its moving parts, and the sky shows through them. Here is how far those boxes
# reach instead, a bit into what is beside them: part -> number of the box -> side -> place, in units from the middle, for the right wing.
CLOSE = {
    "flap": {0: {"x0": 30.05, "x1": 47.25}, 1: {"x0": 30.05, "x1": 47.25}},
    "aileron": {0: {"x0": 47.15, "x1": 67.75}, 1: {"x0": 47.15, "x1": 67.75}},
    "rudder": {0: {"y1": 33.15, "z0": 79.5}, 1: {"y1": 33.15}},
}


def close():
    folder = ASSETS / "warjet/models/item/jet"
    far = json.loads((folder / "far.json").read_text(encoding="utf-8"))
    for part, boxes in CLOSE.items():
        for side in "rl":
            path = folder / f"{part}_{side}.json"
            model = json.loads(path.read_text(encoding="utf-8"))
            for number, sides in boxes.items():
                e = model["elements"][number]
                same = [f for f in far["elements"] if f == e]
                if len(same) != 1:
                    raise SystemExit(f"far has {len(same)} of box {number} of {part}_{side}")
                for where, v in sides.items():
                    axis, end = "xyz".index(where[0]), where[1] == "1"
                    if axis == 0 and side == "l":
                        v, end = -v, not end
                    for box in (e, same[0]):
                        box["to" if end else "from"][axis] = round(v * SCALE + 8, 4)
            write(path, model)
    write(folder / "far.json", far)


def middle(e):
    """The middle of a box, in units from the middle of the plane."""
    p = [(a + b) / 2 for a, b in zip(e["from"], e["to"])]
    r = e.get("rotation")
    if r:
        x, y, z = (v - o for v, o in zip(p, r["origin"]))
        for axis in "xyz":
            c, s = math.cos(math.radians(r.get(axis, 0))), math.sin(math.radians(r.get(axis, 0)))
            if axis == "x":
                y, z = c * y - s * z, s * y + c * z
            elif axis == "y":
                x, z = c * x + s * z, c * z - s * x
            else:
                x, y = c * x - s * y, s * x + c * y
        p = [v + o for v, o in zip((x, y, z), r["origin"])]
    return [(v - 8) / SCALE for v in p]


def bit(e, bits):
    x, _, z = middle(e)
    for name, (least, most, back) in bits.items():
        if least < abs(x) <= most and z > back:
            return f"{name}_{'r' if x > 0 else 'l'}"
    return "core"


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8", newline="\n")


def main():
    close()
    for kind in ("models/item", "items"):
        shutil.rmtree(ASSETS / "boomcity" / kind / OUT, ignore_errors=True)
    for plane, p in PLANES.items():
        space, folder = p["from"].split(":")
        body = json.loads((ASSETS / space / "models" / folder / "body.json").read_text(encoding="utf-8"))
        parts = {n: [] for n in ["core"] + [f"{k}_{s}" for k in KINDS for s in "rl"]}
        for e in body["elements"]:
            parts[bit(e, p["bits"])].append(e)
        for name, elements in parts.items():
            if not elements:
                raise SystemExit(f"{plane} {name} is empty")
            own = f"boomcity:item/{OUT}/{plane}/{name}"
            write(ASSETS / f"boomcity/models/item/{OUT}/{plane}/{name}.json", {"textures": body["textures"], "elements": elements})
            kind, _, side = name.partition("_")
            more = [m.replace("@", side) if "@" in m else m + side if m.endswith("_") else m for m in p["on"].get(kind, [])]
            models = [{"type": "minecraft:model", "model": m} for m in [own] + [f"{p['from']}/{m}" for m in more]]
            for m in more:
                if not (ASSETS / space / "models" / folder / f"{m}.json").is_file():
                    raise SystemExit(f"{plane} has no {m}")
            write(ASSETS / f"boomcity/items/{OUT}/{plane}/{name}.json", {"model": models[0]})
            write(ASSETS / f"boomcity/items/{OUT}/{plane}/whole_{name}.json", {"model": {"type": "minecraft:composite", "models": models}})
            xs = list(zip(*map(middle, elements)))
            print(f"{plane:7} {name:7} {len(elements):4} boxes, middle " + " ".join(f"{sum(v) / len(v) / 16:.2f}" for v in xs))


if __name__ == "__main__":
    main()
