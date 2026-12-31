"""Two leaderboards to pick from, "crane" and "wall": python3 tools/lobbybar/boards.py, then tools/build.py
Simple like simple.py: a few large parts, flat colours with light edges, 16 pixels for a block. Here one unit is one pixel, x goes to the
right for who looks at the front, y up from the floor and z to the front. BoomLobby (Leaders.java) shows a model SHRINK times larger and
puts the text on it, so the numbers of the places are in both."""
import math
from simple import BLACK, DARK, YELLOW, model

SHRINK = 5
GOLD, STEEL, COPPER, IRON = "FFD24F", "EEF2F8", "F79A58", "3A3E49"
BRICK, ROPE, RED = "brick", "4A4F5C", "C8322B"


def box(x, y, z, w, h, d, colour, edge=True):
    return ((x, y, z), (x + w, y + h, z + d), colour, edge)


def ball(x, y, z, r, colour):
    """Round in steps of 3."""
    out, n = [], 5
    for i in range(-n, n + 1):
        half = math.sqrt(max(0, 1 - (max(0, abs(i) - .5) / (n + .5)) ** 2)) * r
        step = r / (n + .5)
        for k in (1, .8, .5):
            a, b = round(half * k), round(math.sqrt(max(0, half * half - (half * k) ** 2)) + r * .28 * (k == 1))
            if a > 0 and b > 0:
                out.append(((x - a, y + (i - .5) * step, z - b), (x + a, y + (i + .5) * step, z + b), colour, False))
    return out


def chain(x, z, low, high):
    """Large links, every second one turned."""
    out, y, n = [], low, 0
    while y < high:
        wide = (5, 2) if n % 2 else (2, 5)
        out.append(box(x - wide[0] / 2, y, z - wide[1] / 2, wide[0], min(6, high - y), wide[1], ROPE))
        y += 5
        n += 1
    return out


def pieces(at, long, make):
    """The even yellow and black pieces of the BOOM CITY sign along an edge."""
    n = max(1, round(long / 12))
    return [make(at + i * long / n, long / n, BLACK if i % 2 else YELLOW) for i in range(n)]


# ---- the places, in units: the bottom of the sign, half its width and its height. Leaders.java has the places of the text that go with them ----
CRANE = dict(low=70, half=68, high=88, z=6)
WALL = dict(half=70, z=0)
ROWS = (8.25, 6.25)          # the height of a row for places 1 to 3, and for the others


def plates(half, top, z):
    out = []
    for i, c in enumerate((GOLD, STEEL, COPPER)):
        out.append(box(-half, top - (i + 1) * ROWS[0] + .75, z, half * 2, ROWS[0] - 1.5, 1.5, c))
    return out


def crane():
    """A thick dark sign on two chains from a yellow crane arm. The big wrecking ball beside it has knocked off a corner."""
    low, half, high, z = (CRANE[k] for k in ("low", "half", "high", "z"))
    top, out = low + high, []
    # the sign, without its upper right corner in three steps
    out += [box(-half, low, z - 5, half * 2, high - 22, 10, DARK, False), box(-half, top - 22, z - 5, half * 2 - 10, 12, 10, DARK, False),
            box(-half, top - 10, z - 5, half * 2 - 24, 10, 10, DARK, False)]
    b = 5                       # the border stands out in front
    out += pieces(-half - b, half * 2 + b * 2, lambda x, w, c: box(x, low - b, z - 6.5, w, b, 13, c))
    out += pieces(-half, half * 2 - 24, lambda x, w, c: box(x, top, z - 6.5, w, b, 13, c))
    out += pieces(low, high + b, lambda y, h, c: box(-half - b, y, z - 6.5, b, h, 13, c))
    out += pieces(low, high - 22, lambda y, h, c: box(half, y, z - 6.5, b, h, 13, c))
    # the crane: a mast of four posts at the left, and its arm
    m, arm = -half - 22, top + 19
    for x in (m, m + 11):
        for d in (z - 7, z + 4):
            out.append(box(x, 0, d, 3, arm, 3, YELLOW))
    for y in range(12, int(arm) - 6, 24):
        out += [box(m + 3, y, z - 6.5, 8, 3, 2, YELLOW), box(m + 3, y, z + 4.5, 8, 3, 2, YELLOW), box(m + .5, y, z - 4, 2, 3, 8, YELLOW), box(m + 11.5, y, z - 4, 2, 3, 8, YELLOW)]
    out.append(box(m - 4, 0, z - 11, 22, 4, 22, BLACK))
    end = half + 28
    for d in (z - 7, z + 4):
        out += [box(m - 6, arm, d, end - m + 10, 3, 3, YELLOW), box(m - 6, arm + 9, d, end - m + 10, 3, 3, YELLOW)]
        out += [box(x, arm + 3, d + .5, 3, 6, 2, YELLOW) for x in range(int(m) - 6, int(end), 16)]
    # both chains, and the ball with its own
    for x in (-half + 22, half - 42):
        out += [box(x - 4, arm - 3, z - 7.5, 8, 3, 15, BLACK)] + chain(x, z, top + b, arm - 3)
    out += [box(end - 10, arm - 3, z - 7.5, 8, 3, 15, BLACK)] + chain(end - 6, z, low + 70, arm - 3)
    out.append(box(end - 10, low + 65, z - 4, 8, 6, 8, BLACK))
    out += ball(end - 6, low + 51, z, 15, IRON)
    out += plates(half - 12, top - 17, z + 5)
    return out


def wall():
    """The last piece of a brick house: a stepped top, two bent bars, bricks at its foot and a bundle of dynamite."""
    half, z, out = WALL["half"], WALL["z"], []
    # Columns of bricks with another height each. Steps of 8, the height of two rows of bricks.
    for x, w, h in ((-70, 18, 132), (-52, 16, 168), (-36, 60, 184), (24, 28, 172), (52, 18, 120)):
        out.append(box(x, 0, z - 6, w, h, 12, BRICK, False))
    out.append(box(-half - 3, 0, z - 8, half * 2 + 6, 8, 16, "8A8D94"))
    for x, h, side in ((-60, 132, -1), (44, 172, 1)):
        out += [box(x - 1.5, h, z - 1.5, 3, 12, 3, ROPE, False), box(x - 1.5 + 4 * side, h + 9, z - 1.5, 3 + 4, 3, 3, ROPE, False) if side > 0 else box(x - 9.5, h + 9, z - 1.5, 8, 3, 3, ROPE, False)]
    # whole bricks that fell down
    for x, y, d, w, h, t in ((74, 0, 4, 16, 8, 8), (82, 8, 5, 12, 7, 6), (78, 0, 14, 12, 8, 8), (-90, 0, 6, 16, 8, 8), (-84, 0, 16, 8, 8, 12)):
        out.append(box(x, y, d, w, h, t, "A8432F"))
    # dynamite, at the right where the wall is low
    for i in range(3):
        x = 55.5 + i * 5
        out += [box(x, 36, z + 6, 4.5, 30, 5, RED), box(x + 1.25, 66, z + 7.5, 2, 5, 2, "E8D9B0", False)]
    out += [box(54.5, 42, z + 5.5, 16.5, 4, 6.5, BLACK), box(54.5, 56, z + 5.5, 16.5, 4, 6.5, BLACK)]
    out += plates(50, 148, z + 5.5)
    return out


def main():
    for name, parts in (("crane", crane()), ("wall", wall())):
        model("leaders_" + name, parts, SHRINK)
        print(name, len(parts), "parts")


if __name__ == "__main__":
    main()
