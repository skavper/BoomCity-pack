"""The hotbar of the lobby: five round dark boxes like the rest of our screen, with Play in the middle. The chosen one is light, like the chosen tab in the menu.
Also the small pictures of the five things in the bag.
python3 tools/lobbybar/make.py [look.png]      (needs Pillow and numpy), then python3 tools/build.py

The clipboard, the launcher, the cup and the two builders are models, like in the menu. In the hand there is nothing, for everybody: the light box shows what is chosen.
The level stands over the boxes. That is the level bar of BoomVoxels (tools/hud/hud.py, level_high).

It writes {items,models/item,textures/item}/lobby/ and font/hud/lobby.json in pack/assets/boomcity. Lounge.java of BoomLobby puts the boxes next to each other, with the
numbers under BOX. Change both together. They are text in the action bar. The pictures are only in the folders for the games where our shader hides the normal hotbar.
Other games get empty pictures, and keep their own hotbar."""
import json, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dash"))
import art
from art import SHARP, Pen, rgb

PACK = art.ROOT / "pack"
A = PACK / "assets/boomcity"

# ---- BOX: in pixels of the interface. The same numbers are in Lounge.java ----
WIDE, HIGH = 190, 36            # all of it is as wide as the level bar over it
TILE, PLAY, GAP = 35, 42, 2     # one box, the one of Play, and the room between them
BOTTOM = 2                      # so far over the bottom of the screen
ICON = 31, 23                   # the picture in a box, at most
LINE = 72                       # the game writes the action bar this far over the bottom
THINGS = ["quests", "shop", "play", "stats", "players", "players_off"]
WORDS = {"quests": "QUESTS", "shop": "SHOP", "play": "PLAY", "stats": "STATS", "players": "HIDE", "players_off": "SHOW"}
COLOURS = {"quests": "3FA9F5", "shop": "FF9D2E", "stats": "FFC21F", "players": "B47CF0", "players_off": "B47CF0"}


# ---- models that are only here, made of cells like in tools/shop/gear.py ----

def cup():
    """A golden cup on a dark foot."""
    g = np.zeros((72, 84, 48, 4))
    x, y, z = np.meshgrid(np.arange(72) + .5 - 36, np.arange(84) + .5, np.arange(48) + .5 - 24, indexing="ij")
    r = np.hypot(x, z)

    def put(m, c):
        g[m] = rgb(c)
    put((np.abs(x) < 17) & (np.abs(z) < 17) & (y < 12), "3A3F4A")
    put((np.abs(x) < 9) & (z < -16) & (z > -19) & (y > 3) & (y < 9), "FFD24A")
    put((r < 12) & (y >= 12) & (y < 17), "D98A0B")
    put((r < 5) & (y >= 17) & (y < 30), "E8A51A")
    bowl = 9 + 12 * np.clip((y - 30) / 22, 0, 1) ** .6
    put((r < bowl) & (y >= 30) & (y < 80), "FFC52E")
    put((r < 22.5) & (y >= 74) & (y < 80), "FFE066")
    put((r < 17) & (y >= 70), "9C5A08")
    g[(r < 17) & (y >= 73)] = 0
    ring = np.hypot(np.abs(x) - 22, (y - 60) * .9)
    put((ring < 12) & (ring > 7) & (np.abs(z) < 4) & (np.abs(x) > 19), "E8A51A")
    for i, row in enumerate(("...##...", "...##...", "########", ".######.", "..####..", ".##..##.", ".#....#.")):      # a star on it
        for j, c in enumerate(row):
            if c == "#":
                put((x > -14 + j * 3.5) & (x <= -10.5 + j * 3.5) & (y < 70 - i * 3.5) & (y >= 66.5 - i * 3.5) & (z < 0) & (r > bowl - 3) & (r < bowl) & (y > 30), "FFF6C8")
    return g


def builders(hidden):
    """Two builders with their helmets, one behind the other."""
    b = []
    for x, y, z, helmet, top, low in ((34, 8, 34, "3FA9F5", "6CC4FF", "2463C9"), (0, 0, 0, "FFC21F", "FFE066", "D98A0B")):
        skin = "C98F66" if z else "E0AC82"
        b += [(x + 2, y, z + 6, 36, 14, 20, "FF7A1F" if not z else "4FB848"), (x + 2, y + 5, z + 5, 36, 3, 22, "F2F6FA"), (x + 4, y + 14, z, 32, 24, 32, skin),
              (x + 2, y + 36, z - 2, 36, 12, 36, helmet), (x + 6, y + 48, z + 2, 28, 4, 28, top), (x + 16, y + 42, z - 3, 8, 12, 38, low), (x + 1, y + 35, z - 7, 38, 3, 10, low)]
        for e in (9, 24):
            b += [(x + e, y + 24, z - 1, 7, 6, 1, "FFFFFF"), (x + e + 2, y + 24, z - 2, 3, 6, 1, "2A2622")]
        b.append((x + 13, y + 17, z - 1, 14, 3, 1, "8A4A3A"))
    c = art.gear.paint((76, 64, 76), *[(x, y, z + 8, w, h, d, c) for x, y, z, w, h, d, c in b])
    if hidden:
        m = c[..., 3] > 0
        grey = c[..., :3] @ np.array((.3, .59, .11))
        c[m, :3] = (grey[m] * .55 + 20)[:, None]
    return c


def pictures():
    """What is in the boxes, without the words."""
    out = {"quests": art.blocks(art.gear.plan(), 44, 46, (14, 152)), "shop": art.model(art.gear.THINGS["rocket"], 62, 46, (24, 212, 0), 1.25),
           "stats": art.blocks(cup(), 50, 46, (16, 155)), "players": art.blocks(builders(False), 56, 46, (14, 155)), "players_off": art.blocks(builders(True), 56, 46, (14, 155))}
    p = Pen()
    p.line([(8, 5), (8, 27)], 4, "CFD8E6").line([(8, 5), (26, 16)], 4, "FFFFFF").line([(8, 27), (26, 16)], 4, "CFD8E6").shape([(8, 5), (26, 16), (8, 27)], "CFD8E6").shape([(8, 5), (26, 16), (8, 16)], "FFFFFF")
    out["play"] = p.small()
    no = Pen()                          # hidden: a red line through them
    no.line([(5, 27), (27, 5)], 5.4, "2A1010").line([(5, 27), (27, 5)], 3.2, "FF5B4E")
    s = no.small()
    im = out["players_off"]
    im.alpha_composite(s, ((im.width - s.width) // 2, (im.height - s.height) // 2))
    return out


def card(name, pic, on):
    """One box with its picture and its word."""
    w, play = PLAY if name == "play" else TILE, name == "play"
    k = SHARP
    if play:
        edge, face, low = (rgb("FFFFFF"), rgb("54B73A"), rgb("3A8526")) if on else (rgb("5FB848"), rgb("3A8526"), rgb("285E1A"))
        im = art.rounded(w, HIGH, (16, 30, 12, 255))
        im.alpha_composite(art.rounded(w - 2, HIGH - 2, edge), (k, k))
        im.alpha_composite(art.rounded(w - 4, HIGH - 4, low), (2 * k, 2 * k))
        im.alpha_composite(art.rounded(w - 4, HIGH - 7, face), (2 * k, 2 * k))
        colour = rgb("FFFFFF")
    elif on:
        im = art.rounded(w, HIGH, (22, 24, 29, 255))
        im.alpha_composite(art.rounded(w - 2, HIGH - 2, rgb("FFFFFF")), (k, k))
        im.alpha_composite(art.rounded(w - 4, HIGH - 4, rgb("D5D9E0")), (2 * k, 2 * k))
        ImageDraw.Draw(im).rectangle([2 * k, (HIGH - 4) * k, (w - 2) * k - 1, (HIGH - 2) * k - 1], fill=rgb(COLOURS[name]))
        colour = rgb("22252B")
    else:
        im = art.rounded(w, HIGH, (0, 0, 0, art.hud.BLACK))
        colour = rgb("D9E6F2")
    # A little shadow makes it stand out of the box, like the things in the menu.
    at = ((w * k - pic.width) // 2, 3 * k + (ICON[1] * k - pic.height) // 2)
    shade = Image.new("RGBA", pic.size, (0, 0, 0, 0))
    shade.putalpha(pic.getchannel("A").point(lambda v: 70 if v else 0))
    im.alpha_composite(shade, (at[0] + 2, at[1] + 2))
    im.alpha_composite(pic, at)
    word = art.tiny(WORDS[name], colour)
    x = (w * k - word.width) // 2 // k * k
    if play:
        dark = art.tiny(WORDS[name], rgb("1D4512"))
        im.alpha_composite(dark, (x, 27 * k + k))
    im.alpha_composite(word, (x, 27 * k if on or play else 29 * k))
    return im


def models(pics):
    """The pictures in the bag."""
    for k in ("items", "models/item", "textures/item"):
        shutil.rmtree(A / k / "lobby", ignore_errors=True)
        (A / k / "lobby").mkdir(parents=True)
    for name in THINGS:
        im = pics[name]
        side = max(im.size)
        out = Image.new("RGBA", (side, side))
        out.alpha_composite(im, ((side - im.width) // 2, (side - im.height) // 2))
        out.save(A / f"textures/item/lobby/{name}.png")
        (A / f"models/item/lobby/{name}.json").write_text(json.dumps({"parent": "minecraft:item/generated", "textures": {"layer0": f"boomcity:item/lobby/{name}"}}) + "\n", newline="\n")
        (A / f"items/lobby/{name}.json").write_text(json.dumps({"model": {"type": "minecraft:select", "property": "minecraft:display_context",
            "cases": [{"when": "gui", "model": {"type": "minecraft:model", "model": f"boomcity:item/lobby/{name}"}}], "fallback": {"type": "minecraft:empty"}}}) + "\n", newline="\n")


def bar(cards):
    mcmeta = json.loads((PACK / "pack.mcmeta").read_text())
    for e in mcmeta["overlays"]["entries"]:
        if e["directory"].startswith("boomlobby_"):
            d = PACK / e["directory"] / "assets/boomcity/textures/font/hud/lobby"
            shutil.rmtree(d, ignore_errors=True)
            d.mkdir(parents=True)
            for n, im in cards.items():
                im.save(d / (n + ".png"))
    d = A / "textures/font/hud/lobby"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    for n, im in cards.items():         # nobody sees these, but they have the same size
        no = Image.new("RGBA", im.size)
        no.putpixel((im.width - 1, 0), (0, 0, 0, 1))
        no.save(d / (n + ".png"))
    normal = json.loads((A / "font/hud/sign.json").read_text())["providers"]
    providers = [normal[0]]
    for i, (n, im) in enumerate(cards.items()):
        providers.append({"type": "bitmap", "file": f"boomcity:font/hud/lobby/{n}.png", "height": HIGH, "ascent": 7 - (LINE - BOTTOM - HIGH), "chars": [chr(0xE000 + i)]})
    (A / "font/hud/lobby.json").write_text(json.dumps({"providers": providers}, separators=(",", ":")) + "\n", newline="\n")


def look(cards, held, off):
    im = Image.new("RGBA", (WIDE * SHARP, HIGH * SHARP))
    x = 0
    for i, n in enumerate(THINGS[:4] + [THINGS[4 + off]]):
        im.alpha_composite(cards[n + ("_on" if i == held else "")], (x * SHARP, 0))
        x += (PLAY if n == "play" else TILE) + GAP
    return im


if __name__ == "__main__":
    assert 4 * TILE + PLAY + 4 * GAP == WIDE
    pics = pictures()
    models(pics)
    # The order is the order of the letters, from U+E000: each thing, and after it the same one chosen.
    cards = {n + end: card(n, pics[n], bool(end)) for n in THINGS for end in ("", "_on")}
    for n, im in cards.items():         # the game measures a picture up to its last pixel, so there has to be one
        assert np.array(im)[:, -1, 3].any(), n
    bar(cards)
    if len(sys.argv) > 1:
        im = Image.new("RGBA", (WIDE * SHARP * 2 + 60, 3 * (HIGH * SHARP + 20) + 20), (98, 104, 120, 255))
        for i, (held, off) in enumerate(((2, False), (0, False), (1, False), (3, False), (4, False), (4, True))):
            im.alpha_composite(look(cards, held, off), (20 + i % 2 * (WIDE * SHARP + 20), 20 + i // 2 * (HIGH * SHARP + 20)))
        im.resize((im.width * 2, im.height * 2), 0).save(sys.argv[1])
