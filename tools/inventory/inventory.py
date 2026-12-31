"""The own bag of a player: the normal one of the game, in the dark look of the menus. Nothing in it can be moved on BoomCity. Needs Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw

S = 4                                   # pixels of the picture for one of the game
OUT = Path(__file__).resolve().parents[2] / 'pack/assets/minecraft/textures/gui/container/inventory.png'
PANEL, EDGE, DARK, LIGHT, SLOT = (30, 31, 37, 250), (74, 77, 88, 255), (16, 17, 21, 255), (66, 69, 80, 255), (43, 45, 53, 255)

im = Image.new('RGBA', (256 * S, 256 * S))
d = ImageDraw.Draw(im)


def box(x, y, w, h, colour):
    d.rectangle((x * S, y * S, (x + w) * S - 1, (y + h) * S - 1), colour)


def slot(x, y, w=18, h=18, inside=SLOT):
    """Pressed into the panel, as in the game: dark at the top and the left, light at the other two sides."""
    box(x, y, w, h, LIGHT)
    box(x, y, w - 1, h - 1, DARK)
    box(x + 1, y + 1, w - 2, h - 2, inside)


# The panel has a step in its corners, like the panels of the game.
for a, colour in ((0, EDGE), (1, PANEL)):
    box(2 + a, a, 172 - 2 * a, 166 - 2 * a, (0, 0, 0, 0))
    box(2 + a, a, 172 - 2 * a, 166 - 2 * a, colour)
    box(a, 2 + a, 176 - 2 * a, 162 - 2 * a, colour)
    box(1 + a, 1 + a, 174 - 2 * a, 164 - 2 * a, colour)

# All places are where the game has them.
slot(25, 7, 51, 72, (14, 15, 18, 255))  # the player
for i in range(4):
    slot(7, 7 + 18 * i)                 # what somebody wears
slot(76, 61)                            # the other hand
for i in range(4):
    slot(97 + 18 * (i % 2), 17 + 18 * (i // 2))
slot(153, 27)
for i in range(5):                      # the arrow
    box(143 + i, 31 + i, 1, 10 - 2 * i, EDGE)
box(135, 34, 8, 4, EDGE)
for i in range(27):
    slot(7 + 18 * (i % 9), 83 + 18 * (i // 9))
for i in range(9):
    slot(7 + 18 * i, 141)
OUT.parent.mkdir(parents=True, exist_ok=True)
im.save(OUT, optimize=True)
