"""Finds faces of a model that flicker: python3 tools/lobbybar/clipping.py [model.json ...] (default: all of the lobby)

Two faces flicker when they lie in the same plane, look the same way, overlap, and neither is hidden inside another part. This prints those
pairs, with where and how much. Turned parts are compared with parts that are turned the same way. It only looks inside one model: what
several displays do together has to be looked at in the game. props.py and make.py call settle(), which fixes what it finds."""
import json, sys
from pathlib import Path

ITEMS = Path(__file__).resolve().parents[2] / "pack/assets/boomcity/models/item"
SIDES = {"west": (0, 0), "east": (0, 1), "down": (1, 0), "up": (1, 1), "north": (2, 0), "south": (2, 1)}
NEAR, LEAST, STEP = 0.015, 0.02, 0.05     # planes closer than NEAR flicker, in 1/16 block; overlaps smaller than LEAST nobody sees


def rest(rect, cut):
    """What is left of a rectangle (x0, y0, x1, y1) without another one."""
    x0, y0, x1, y1 = rect
    a, b, c, d = max(x0, cut[0]), max(y0, cut[1]), min(x1, cut[2]), min(y1, cut[3])
    if a >= c or b >= d:
        return [rect]
    return [r for r in ((x0, y0, a, y1), (c, y0, x1, y1), (a, y0, c, b), (a, d, c, y1)) if r[2] - r[0] > 1e-6 and r[3] - r[1] > 1e-6]


def check(elements):
    """The pairs, the biggest first: size, side, the two parts and where their faces are."""
    groups = {}
    for n, e in enumerate(elements):
        r = e.get("rotation") or {}
        turned = json.dumps(r, sort_keys=True) if any(r.get(k) for k in ("angle", "x", "y", "z")) else ""
        groups.setdefault(turned, []).append((n, [min(p) for p in zip(e["from"], e["to"])], [max(p) for p in zip(e["from"], e["to"])], e["faces"]))
    found = []
    for parts in groups.values():
        for side, (axis, far) in SIDES.items():
            u, v = [k for k in range(3) if k != axis]
            faces = [(p[2 if far else 1][axis], p) for p in parts if side in p[3] and p[2][u] > p[1][u] and p[2][v] > p[1][v]]
            faces.sort(key=lambda f: f[0])
            for i, (at, p) in enumerate(faces):
                for bt, q in faces[i + 1:]:
                    if bt - at > NEAR:
                        break
                    both = (max(p[1][u], q[1][u]), max(p[1][v], q[1][v]), min(p[2][u], q[2][u]), min(p[2][v], q[2][v]))
                    if both[0] >= both[2] or both[1] >= both[3]:
                        continue
                    left = [both]
                    out = max(at, bt) + NEAR if far else min(at, bt) - NEAR
                    for o in parts:       # hidden behind another part
                        if o[1][axis] < out < o[2][axis]:
                            left = [x for l in left for x in rest(l, (o[1][u], o[1][v], o[2][u], o[2][v]))]
                    size = sum((l[2] - l[0]) * (l[3] - l[1]) for l in left)
                    if size > LEAST:
                        found.append((size, side, p[0], q[0], at, bt))
    return sorted(found, reverse=True)


def settle(elements):
    """Moves one face of every pair a hair: the smaller one out, so a detail stays in front of what it sits on, or the bigger one in at the edge of what a model may be."""
    for _ in range(40):
        found = check(elements)
        if not found:
            return elements
        done = set()
        for _, side, a, b, _, _ in found:
            if (a, side) in done or (b, side) in done:
                continue
            axis, far = SIDES[side]
            u, v = [k for k in range(3) if k != axis]
            small, big = sorted((a, b), key=lambda n: (abs((elements[n]["to"][u] - elements[n]["from"][u]) * (elements[n]["to"][v] - elements[n]["from"][v])), n))
            way = 1 if far else -1
            end = lambda n: "to" if (elements[n]["to"][axis] >= elements[n]["from"][axis]) == bool(far) else "from"
            at = elements[small][end(small)][axis] + way * STEP
            if -16 <= at <= 32:
                elements[small][end(small)][axis] = round(at, 3)
            else:
                elements[big][end(big)][axis] = round(elements[big][end(big)][axis] - way * STEP, 3)
            done |= {(a, side), (b, side)}
    raise SystemExit(f"Some faces still flicker: {check(elements)[:3]}")


def main():
    paths = sys.argv[1:] or sorted([*ITEMS.glob("plaza/*.json"), *ITEMS.glob("lobby/*.json")])
    bad = 0
    for p in paths:
        found = check(json.loads(Path(p).read_text()).get("elements", []))
        bad += len(found)
        print(f"{Path(p).stem}: {'fine' if not found else str(len(found)) + ' pairs flicker'}")
        for size, side, a, b, at, bt in found[:6]:
            print(f"   {side}: parts {a} and {b} at {at:g} and {bt:g}, {size:.2f} of 256 to a block face")
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
