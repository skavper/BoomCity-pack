"""Reads the models that Gennie made for the lobby: gennie/<name>/data.json (its boxes, front to the north) and texture.png beside it.
gennie/export.mjs writes both from spec.json, which is how Gennie saves its work."""
import json
from pathlib import Path
from PIL import Image

FROM = Path(__file__).resolve().parent / "gennie"
OTHER = {"north": "south", "south": "north", "east": "west", "west": "east", "up": "up", "down": "down"}


def turned(e):
    """The same box with its front to the south, like everything in the lobby."""
    a, b, faces = e["from"], e["to"], {}
    for side, f in e["faces"].items():
        u = f["uv"]
        faces[OTHER[side]] = {**f, "uv": [u[2], u[3], u[0], u[1]] if side in ("up", "down") else u}
    out = {**e, "from": [16 - b[0], a[1], 16 - b[2]], "to": [16 - a[0], b[1], 16 - a[2]], "faces": faces}
    if "rotation" in e:
        r = e["rotation"]
        x, y, z = r["origin"]
        out["rotation"] = {**r, "origin": [16 - x, y, 16 - z], "angle": r["angle"] if r["axis"] == "y" else -r["angle"]}
    return out


def boxes(name, group=None):
    """The boxes of a model. group: only those of its group with this name, "" for all without the lid."""
    out = []
    for e in json.loads((FROM / name / "data.json").read_text(encoding="utf-8")):
        g = e.pop("group", "") or ""
        if group is None or (g.lower() == "lid") == (group.lower() == "lid"):
            out.append(turned(e))
    assert out, (name, group)
    return out


def down(parts, much):
    """Lower by so many units: a lid has its own foot at 0."""
    for e in parts:
        e["from"][1] -= much
        e["to"][1] -= much
        if "rotation" in e:
            e["rotation"]["origin"][1] -= much
    return parts


def rounded(parts):
    return [{**e, "from": [round(v, 3) for v in e["from"]], "to": [round(v, 3) for v in e["to"]]} for e in parts]


def texture(name):
    return Image.open(FROM / name / "texture.png").convert("RGBA")


def grey(im):
    """The same picture without colours. Light and dark stay further apart, so the face can still be read when it is small."""
    l = im.convert("L").point(lambda v: min(235, max(24, round((v - 84) * 1.35 + 104))))
    return Image.merge("RGBA", (l, l, l.point(lambda v: min(255, v + 8)), im.getchannel("A")))
