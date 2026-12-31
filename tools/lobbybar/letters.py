"""Draws the one-colour icons of the signs in the lobby and the crown of the nametags, and makes the font for them.
python3 tools/lobbybar/letters.py      (needs Pillow), then python3 tools/build.py
It writes font/lobby/icon.json and textures/font/lobby/ in pack/assets/boomcity. Plate.java and Tags.java of BoomLobby use them, in the order of
ICONS. The box and the letters there are those of the nametags (tools/nametag/nametag.py)."""
import json
from pathlib import Path
from PIL import Image

OUT = Path(__file__).resolve().parents[2] / "pack/assets/boomcity"
HIGH, TOP = 23, 20                      # the box of the nametags
WIDE = 11                               # every icon is as wide as this, so its last column has a pixel

ICONS = {
    "play": ["##.........", "####.......", "######.....", "########...", "##########.", "###########", "##########.", "########...", "######.....", "####.......", "##........."],
    "wheel": ["...#####...", "..#..#..#..", ".#.#.#.#.#.", "#...###...#", "#..##.##..#", "#####.#####", "#..##.##..#", "#...###...#", ".#.#.#.#.#.", "..#..#..#..", "...#####..."],
    "crate": ["###########", "#.........#", "###########", "#....#....#", "#....#....#", "#..#####..#", "#....#....#", "#....#....#", "#.........#", "###########", "..........."],
    "gift": ["..##...##..", ".#..#.#..#.", "..##.#.##..", "###########", "#....#....#", "###########", ".#...#...#.", ".#...#...#.", ".#...#...#.", ".#########.", "..........."],
    "shop": ["...........", "#........#.", "###########", "###########", "##########.", "#####.#....", "####..#....", "####.##....", "####.......", "###........", "..........."],
    "quests": ["...#####...", "####...####", "#..#####..#", "#.........#", "#.#..####.#", "#.........#", "#.#..####.#", "#.........#", "#.#..####.#", "#.........#", "###########"],
    "run": ["......##...", "......##...", "..#####....", ".#..###..#.", "#...##.##..", "...###.....", "...#.##....", "..##..##...", "###....#..#", ".......####", "..........."],
    "top": [".#########.", "###########", "#.#######.#", "#.#######.#", ".#########.", "...#####...", "....###....", ".....#.....", ".....#.....", "...#####...", "..#######.."],
}
CROWN = ["#...#...#", "##.###.##", "#########", "#########", ".#######.", "........."]
SPACES = {"type": "space", "advances": {" ": 4, **{chr(0xF100 + b): -(1 << b) for b in range(10)}, **{chr(0xF200 + b): 1 << b for b in range(10)}}}


def picture(rows, wide, high, down=0):
    im = Image.new("RGBA", (wide, high), (255, 255, 255, 0))
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c == "#":
                im.putpixel((x, y + down), (255, 255, 255, 255))
    return im


def strip(cells):
    w, h = cells[0].size
    im = Image.new("RGBA", (w * len(cells), h), (255, 255, 255, 0))
    for i, c in enumerate(cells):
        im.paste(c, (i * w, 0))
    return im


def main():
    pics, fonts = OUT / "textures/font/lobby", OUT / "font/lobby"
    pics.mkdir(parents=True, exist_ok=True)
    fonts.mkdir(parents=True, exist_ok=True)
    for name, rows in ICONS.items():
        assert len(rows) == WIDE and all(len(r) == WIDE for r in rows) and any(r[-1] == "#" for r in rows), name
    strip([picture(r, WIDE, HIGH, (HIGH - WIDE) // 2) for r in ICONS.values()]).save(pics / "icons.png")
    picture(CROWN, 9, 7).save(pics / "crown.png")

    def glyphs(name, high, ascent, chars):
        return {"type": "bitmap", "file": f"boomcity:font/lobby/{name}.png", "height": high, "ascent": ascent, "chars": [chars]}
    icons = "".join(chr(0xE100 + i) for i in range(len(ICONS)))
    (fonts / "icon.json").write_text(json.dumps({"providers": [SPACES, glyphs("icons", HIGH, TOP, icons), glyphs("crown", 7, 7, "\ue120")]}, separators=(",", ":")) + "\n", newline="\n")


if __name__ == "__main__":
    main()
