"""The list of broken blocks over the weapon box: a round box for each kind of block, such as "6x Blue Concrete".
python3 tools/feed/feed.py ../boomcity client.jar [another client.jar ...]      (needs Pillow), then python3 tools/build.py
It writes font/feed/ and textures/font/feed/ in pack/assets/boomcity, and feed.txt in the plugin BoomVoxels: the picture of every
block, and how wide the parts of a box are. Feed.java there puts it all together. Change both together.

The jars are only read, to know which pictures blocks have. Nothing of Minecraft is copied: the font uses the pictures that every
player has already. A picture has to be in all of the jars, because one that is missing could break the whole font.

Fonts   feed/pill       the box, Minecraft's letters, and the number in the sizes 9 to 12 for the moment when it jumps
        feed/block      the pictures of the blocks. They lie in a hole of the box, because two fonts on top of each other can flicker
Everything is LOW too low. text.vsh (BoomCity, weapons/tools) brings it to its place and moves it. In a game without that shader
the list is not there."""
import io, json, re, sys, zipfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "pack/assets/boomcity"
LOW = -60000 - 65               # side 6 in text.vsh, and the line of the action bar is 65 over the bottom of the screen
HIGH, BLACK, EDGE = 14, 122, (20, 16, 15, 255)
CAP, END = 17, 5                # the left end with the hole for the block, and the right end
ART = 10                        # how big a block is
PIECES = [1, 2, 4, 8, 16, 32, 64, 128]
SIZES = [9, 10, 11, 12]
GROUND = {"glass": ("BFE6F2", "E8FAFF", "8FC4D6"), "leaves": ("4E8F3A", "6DB352", "35682A"), "other": ("8E949C", "B4BAC2", "676D76")}


def corner(x, y, r):
    """How much of this pixel is inside a round corner."""
    return max(0.0, min(1.0, r + .4 - ((r - x - .5) ** 2 + (r - y - .5) ** 2) ** .5)) if x < r and y < r else 1.0


def pill(w):
    im = Image.new("RGBA", (w, HIGH))
    for y in range(HIGH):
        for x in range(w):
            im.putpixel((x, y), (0, 0, 0, round(BLACK * corner(x, min(y, HIGH - 1 - y), 5))))
    return im


def cap():
    im = pill(CAP)
    x0, y0 = 4, 2
    for y in range(-1, ART + 1):
        for x in range(-1, ART + 1):
            a, b = min(x, ART - 1 - x), min(y, ART - 1 - y)
            if a >= 0 and b >= 0 and a + b > 0:
                im.putpixel((x0 + x, y0 + y), (0, 0, 0, 0))     # the hole
            elif a + b >= -1 and not (a == b == -1):
                im.putpixel((x0 + x, y0 + y), EDGE)             # a dark line, with round corners
    return im


def own(colours):
    """A plain block, for everything that has no good picture."""
    mid, light, dark = (tuple(bytes.fromhex(c)) + (255,) for c in colours)
    im = Image.new("RGBA", (ART, ART), mid)
    for i in range(ART):
        im.putpixel((i, 0), light), im.putpixel((0, i), light), im.putpixel((i, ART - 1), dark), im.putpixel((ART - 1, i), dark)
    for x, y, c in ((3, 6, light), (4, 5, light), (5, 4, light), (6, 3, light), (6, 7, dark), (7, 6, dark), (3, 3, light), (2, 7, dark)):
        im.putpixel((x, y), c)
    return im


class Jar:
    def __init__(self, path):
        self.zip = zipfile.ZipFile(path)
        self.names = set(self.zip.namelist())

    def read(self, path):
        return self.zip.read("assets/minecraft/" + path)

    def has(self, path):
        return "assets/minecraft/" + path in self.names

    def blocks(self):
        at = "assets/minecraft/blockstates/"
        return sorted(n[len(at):-5] for n in self.names if n.startswith(at) and n.endswith(".json"))

    def textures(self, model):
        path = f"models/{model.removeprefix('minecraft:')}.json"
        if not self.has(path):
            return {}
        d = json.loads(self.read(path))
        t = self.textures(d["parent"]) if "parent" in d else {}
        t.update({k: v if isinstance(v, str) else v.get("sprite", "") for k, v in d.get("textures", {}).items()})
        return t

    def picture(self, block):
        """The side that people know the block by."""
        first = re.search(r'"model": ?"([^"]+)"', json.dumps(json.loads(self.read(f"blockstates/{block}.json"))))
        t = self.textures(first.group(1)) if first else {}
        for k in ("all", "front", "side", "wall", "texture", "particle", "end", "top"):
            v = t.get(k)
            while v and v[0] == "#":
                v = t.get(v[1:])
            if v:
                return v.removeprefix("minecraft:")
        return None


def main():
    plugin, jars = Path(sys.argv[1]) / "voxels/src/main/resources/feed.txt", [Jar(p) for p in sys.argv[2:]]
    pics = OUT / "textures/font/feed"
    pics.mkdir(parents=True, exist_ok=True)
    (OUT / "font/feed").mkdir(parents=True, exist_ok=True)
    tex = "boomcity:font/feed/"
    space = {"type": "space", "advances": {" ": 4, **{chr(0xF100 + b): -(1 << b) for b in range(19)}, **{chr(0xF200 + b): 1 << b for b in range(19)}}}

    def pic(file, ch, high, down):
        return {"type": "bitmap", "file": file, "height": high, "ascent": LOW - down, "chars": ch}

    parts = {"cap": cap(), "end": pill(END).transpose(Image.Transpose.FLIP_LEFT_RIGHT)}
    for n, im in {**parts, **{n: own(c) for n, c in GROUND.items()}}.items():
        im.save(pics / f"{n}.png")
    box = [pic(tex + "cap.png", ["\ue000"], HIGH, 0), pic(tex + "end.png", ["\ue001"], HIGH, 0)]
    box += [pic(f"boomcity:font/hud/v2/line_mid{w}.png", [chr(0xE002 + i)], HIGH, 0) for i, w in enumerate(PIECES)]
    rows = lambda pick: ["".join(pick(r * 16 + c) for c in range(16)) for r in range(16)]
    letters = [pic("minecraft:font/ascii.png", rows(lambda c: chr(c) if 33 <= c <= 126 else "\0"), 8, 3)]
    for i, s in enumerate(SIZES):       # digits and x: \ue100 + 0x100 * size number + the letter. The middle stays where it is
        letters.append(pic("minecraft:font/ascii.png", rows(lambda c: chr(0xE100 + 0x100 * i + c) if chr(c) in "0123456789x" else "\0"), s, 3 - (s - 7) // 2))

    found, first = {}, jars[0]
    for b in first.blocks():
        p = first.picture(b)
        if not p or not all(j.has(f"textures/{p}.png") for j in jars):
            continue
        im = Image.open(io.BytesIO(first.read(f"textures/{p}.png"))).convert("RGBA")
        whole = im.getchannel("A").crop((0, 0, 16, 16)).getextrema()[0] == 255 or b.endswith("_stained_glass") or b.endswith("_stained_glass_pane")
        if im.width == 16 and im.height % 16 == 0 and whole and "leaves" not in b:
            found[b] = (p, im.height // 16)
    blocks = [pic(f"{tex}{n}.png", [chr(0xE000 + i)], ART, 2) for i, n in enumerate(GROUND)]
    order = {}
    for p, n in sorted(set(found.values())):
        order[p] = len(blocks)
        blocks.append(pic(f"minecraft:{p}.png", [chr(0xE000 + len(blocks))] + ["\0"] * (n - 1), ART, 2))
    for name, providers in (("pill", [space] + box + letters), ("block", [space] + blocks)):
        (OUT / f"font/feed/{name}.json").write_text(json.dumps({"providers": providers}, separators=(",", ":")) + "\n")

    table = [f"block {b} {order[p]}" for b, (p, _) in sorted(found.items())]
    plugin.write_text("\n".join(table) + "\n")
    print(len(table), "blocks,", len(blocks), "pictures")


if __name__ == "__main__":
    main()
