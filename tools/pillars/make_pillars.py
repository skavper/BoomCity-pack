"""Draws the support pillars of the city as one massive steel bar.   usage: python3 tools/pillars/make_pillars.py
A pillar is made of glazed terracotta blocks, which no city uses for anything else. Each kind knows which of its sides are outside:
light_gray = corner of a thick bar, gray = side of a 3 x 3 bar, brown = end of a 1 x 2 bar, cyan = a bar of one block.
The block stays a full block. Only the steel angles, the seams and the bolts stand out of it."""
import json, math, os
import numpy as np
from PIL import Image
PACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'pack', 'assets')
S = 32                                                          # pixels along a block
KINDS = {'light_gray': ('corner', 'nw'), 'gray': ('side', 'n'), 'brown': ('end', 'nwe'), 'cyan': ('single', 'nesw')}
LOOKS = {'plain': 6, 'worn': 2, 'rusty': 1, 'drip': 1}                   # how often each look comes up

def put(path, data):
    path = os.path.join(PACK, path); os.makedirs(os.path.dirname(path), exist_ok=True)
    if isinstance(data, Image.Image): data.save(path, optimize=True)
    else: json.dump(data, open(path, 'w'), separators=(',', ':'))

def smooth(r, h, w, sy, sx):
    """Soft noise that fits to itself on all sides, so the blocks have no seams."""
    n = np.fft.fft2(r.standard_normal((h, w))); y, x = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None]
    v = np.fft.ifft2(n * np.exp(-2 * np.pi ** 2 * ((y * sy) ** 2 + (x * sx) ** 2))).real
    return (v - v.mean()) / v.std()

def steel(seed, base, rust=0.0, scale=1.0, of=0):
    """The same steel for the same seed. Only the rust (its number is of) differs, so blocks above each other have no line between them."""
    r = np.random.default_rng(seed)
    v = 1 + scale * (.050 * smooth(r, S, S, 9, .7) + .035 * smooth(r, S, S, 4, 4) + .018 * r.standard_normal((S, S)))
    img = np.array(base, float) * v[..., None]
    if rust:
        r = np.random.default_rng(100 + of); e = np.minimum(np.arange(S), np.arange(S)[::-1]) + .5
        fade = np.clip(e / 9, 0, 1)[:, None] * np.clip(e / 4, 0, 1)[None]             # no rust at the rim of a block
        m = np.clip((smooth(r, S, S, 6, 2) + .35 * r.standard_normal((S, S)) - (1.6 - 1.5 * rust)) * .9, 0, 1)
        m = (m * fade)[..., None]
        brown = np.array([124, 70, 41.]) * (1 + .13 * smooth(r, S, S, 1, 1))[..., None]
        img = img * (1 - m * .8) + brown * m * .8
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))

PLATE, ANGLE, BOLT = (138, 143, 149), (170, 175, 181), (196, 200, 204)
for i, (look, rust) in enumerate((('plain', 0), ('worn', .5), ('rusty', .95), ('drip', .75))):
    put(f'boomcity/textures/block/pillar_plate_{look}.png', steel(10, PLATE, rust, of=i))
    put(f'boomcity/textures/block/pillar_angle_{look}.png', steel(20, ANGLE, rust * .8, of=10 + i))
put('boomcity/textures/block/pillar_bolt.png', steel(30, BOLT))
# The plain steel for the broken pieces, 16 x 16 like all the others.
put('boomcity/textures/block/iron_pillar.png', steel(10, tuple(c * 1.08 for c in PLATE)).resize((16, 16), Image.BOX))

OUT, WIDE, SLOPE = 1.5, 5, 1.8                                              # how far the angles stand out, and how wide they are
def box(lo, hi, tex, skip=(), cull=()):
    """One piece of steel. Its picture is taken from where it stands, so pieces above each other fit together."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi; f = {}
    def span(a, b):
        n = b - a; a = a % 16
        if a + n > 16: a = 16 - n
        return a, a + n
    for name, (a0, a1) in {'north': (x0, x1), 'south': (x0, x1), 'east': (z0, z1), 'west': (z0, z1), 'up': (x0, x1), 'down': (x0, x1)}.items():
        if name in skip: continue
        u = span(a0, a1); v = span(z0, z1) if name in ('up', 'down') else (16 - y1, 16 - y0)
        f[name] = {'uv': [round(k, 3) for k in (u[0], v[0], u[1], v[1])], 'texture': '#' + tex}
        if name in cull: f[name]['cullface'] = name
    return {'from': list(lo), 'to': list(hi), 'faces': f}

def onside(side, a0, a1, y0, y1, d0, d1):
    """A box on a side of the block: a from left to right, d is how far it stands out."""
    return {'n': ((a0, y0, -d1), (a1, y1, -d0)), 's': ((16 - a1, y0, 16 + d0), (16 - a0, y1, 16 + d1)),
            'w': ((-d1, y0, 16 - a1), (-d0, y1, 16 - a0)), 'e': ((16 + d0, y0, a0), (16 + d1, y1, a1))}[side]

NAMES = {'n': 'north', 'e': 'east', 's': 'south', 'w': 'west'}
BACK = {'n': 'south', 's': 'north', 'w': 'east', 'e': 'west'}
# Seen from above in the order of a = left to right on each side: which side comes at a = 0 and which at a = 16.
ENDS = {'n': ('w', 'e'), 'e': ('n', 's'), 's': ('e', 'w'), 'w': ('s', 'n')}
def shape(out):
    el = [box((0, 0, 0), (16, 16, 16), 'plate', cull=('north', 'south', 'east', 'west', 'up', 'down'))]
    for s in out:
        for at, other in enumerate(ENDS[s]):
            if other not in out: continue
            # The angle runs around the corner. North and south take the corner itself.
            more = OUT if s in 'ns' else 0
            lo, hi = (-more, WIDE) if at == 0 else (16 - WIDE, 16 + more)
            inner = NAMES[ENDS[s][1 - at]]                  # the way to the middle of the bar
            el.append(box(*onside(s, lo, hi, 0, 16, 0, OUT), 'angle', skip=(BACK[s], inner), cull=('up', 'down')))
            # Its edge slopes down to the plate. A straight edge would look into the next pillar block, and the game would draw it black.
            long = math.hypot(OUT, SLOPE); a = (WIDE, WIDE + long) if at == 0 else (16 - WIDE - long, 16 - WIDE)
            e = box(*onside(s, *a, 0, 16, OUT, OUT), 'angle', skip=[n for n in NAMES.values() if n != NAMES[s]] + ['up', 'down'])
            pivot = WIDE if at == 0 else 16 - WIDE; x, _, z = onside(s, pivot, pivot, 0, 0, OUT, OUT)[0]
            turn = math.degrees(math.atan2(OUT, SLOPE)) * (-1 if at == 0 else 1)
            e['rotation'] = {'origin': [x, 8, z], 'axis': 'y', 'angle': round(turn, 3)}
            el.append(e)
            c = 2.4 if at == 0 else 13.6
            for y in (4, 12): el.append(box(*onside(s, c - 1, c + 1, y - 1, y + 1, OUT, OUT + .8), 'bolt', skip=(BACK[s], inner) if len(out) < 4 else (BACK[s],)))
        # The weld seam where two blocks of the bar meet, and a rib in the middle of a flat side.
        for at, other in enumerate(ENDS[s]):
            if other in out: continue
            lo, hi = (0, 1) if at == 0 else (15, 16)
            el.append(box(*onside(s, lo, hi, 0, 16, 0, .6), 'angle', skip=(BACK[s], NAMES[ENDS[s][at]], NAMES[ENDS[s][1 - at]]), cull=('up', 'down')))
    return el

for colour, (kind, out) in KINDS.items():
    put(f'boomcity/models/block/pillar_{kind}.json', {'ambientocclusion': True, 'textures': {'particle': '#plate'}, 'elements': shape(out),
        'display': {'gui': {'rotation': [30, 225, 0], 'scale': [.58] * 3}, 'fixed': {'scale': [.5] * 3}}})
    for look in LOOKS:
        put(f'boomcity/models/block/pillar_{kind}_{look}.json', {'parent': f'boomcity:block/pillar_{kind}', 'textures': {
            'plate': f'boomcity:block/pillar_plate_{look}', 'angle': f'boomcity:block/pillar_angle_{look}', 'bolt': 'boomcity:block/pillar_bolt', 'particle': f'boomcity:block/pillar_plate_{look}'}})
    put(f'minecraft/blockstates/{colour}_glazed_terracotta.json', {'variants': {f'facing={f}': [
        {'model': f'boomcity:block/pillar_{kind}_{look}', 'weight': n, **({'y': y} if y else {})} for look, n in LOOKS.items()]
        for f, y in (('north', 0), ('east', 90), ('south', 180), ('west', 270))}})
