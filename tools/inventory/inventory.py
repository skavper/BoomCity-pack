"""The own bag of a player, in the look of the menus. Nobody can use it on BoomCity, and a click in it opens the menu. Needs Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

S = 4                                   # pixels of the picture for one of the game
ROOT = Path(__file__).resolve().parents[2]
FONT = ROOT / 'tools/menus/font/Oswald.ttf'
OUT = ROOT / 'pack/assets/minecraft/textures/gui/container/inventory.png'
GOLD, WHITE, GREY = (255, 216, 58, 255), (255, 255, 255, 255), (155, 158, 168, 255)

im = Image.new('RGBA', (256 * S, 256 * S))
d = ImageDraw.Draw(im)
box = lambda x, y, w, h, r, fill, line=None: d.rounded_rectangle((x * S, y * S, (x + w) * S - 1, (y + h) * S - 1), r * S, fill, line, S // 2 if line else 0)


def text(x, y, s, size, colour):
    f = ImageFont.truetype(str(FONT), size * S)
    f.set_variation_by_axes([600])
    d.text((x * S, y * S), s, colour, f, 'mm')


box(0, 0, 176, 166, 5, (13, 14, 17, 235), (60, 62, 70, 255))
box(25, 7, 51, 72, 2, (0, 0, 0, 255))   # where the game draws the player
# The places of the items in the hotbar. Those above it are always empty.
for i in range(9):
    box(7 + 18 * i, 141, 18, 18, 2, (32, 34, 40, 255), (60, 62, 70, 255))
text(126, 32, 'BOOM CITY', 17, GOLD)
text(88, 103, 'NOTHING TO DO IN HERE', 12, WHITE)
text(88, 121, 'Click to open the menu', 9, GREY)
OUT.parent.mkdir(parents=True, exist_ok=True)
im.save(OUT, optimize=True)
