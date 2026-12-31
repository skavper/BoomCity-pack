"""Draws everything of the bank heist and the hidden rooms: cash, gold, deposit boxes, screens, servers, guns, lasers, the round vault door, cameras, safes.
usage: python3 tools/heist/heist.py      (needs Pillow and numpy, a few seconds)
Most of it are blocks that no building uses for anything else, so they cost no entities: the names are in HEIST in cities/assets.js of BoomCity.
Only the vault door, the cameras, the safes and a lost bag are items that Heist.java of BoomVoxels shows. Every model has one picture, with 2 pixels for a unit."""
import json, math, os, shutil, zlib
import numpy as np
from PIL import Image
PACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'pack', 'assets')
OWN = PACK + '/boomheist'
shutil.rmtree(OWN, ignore_errors=True)

def save(path, data):
    path = f'{PACK}/{path}'; os.makedirs(os.path.dirname(path), exist_ok=True)
    if isinstance(data, Image.Image): data.save(path, optimize=True)
    else: open(path, 'w').write(json.dumps(data, separators=(',', ':')))

# ---------------------------------------------------------------- paint. Every painter gives h x w x 4 for a face of so many pixels
def rgba(c): return np.array((*c, 255)[:4] if len(c) == 3 else c, float)
def flat(c, noise=.045, edge=.14):
    def paint(w, h, r):
        img = np.tile(rgba(c), (h, w, 1)); v = 1 + noise * r.standard_normal((h, w))
        if edge and w > 2 and h > 2: v[0] += edge; v[:, 0] += edge * .6; v[-1] -= edge; v[:, -1] -= edge * .7
        img[..., :3] = np.clip(img[..., :3] * v[..., None], 0, 255); return img
    return paint
def brushed(c, along=0):
    def paint(w, h, r):
        img = flat(c, .015)(w, h, r); line = r.standard_normal((h, 1) if along == 0 else (1, w)) * .05
        img[..., :3] = np.clip(img[..., :3] * (1 + line[..., None]), 0, 255); return img
    return paint
def over(base, fn):
    """Something drawn on top. fn gets put(x0, y0, x1, y1, colour), the ends belong to it."""
    def paint(w, h, r):
        img = base(w, h, r)
        def put(x0, y0, x1, y1, c, n=.03):
            p = img[max(0, y0):y1 + 1, max(0, x0):x1 + 1]
            if p.size: p[:] = rgba(c); p[..., :3] = np.clip(p[..., :3] * (1 + n * r.standard_normal(p.shape[:2]))[..., None], 0, 255)
        fn(put, w, h, r); return img
    return paint
STEEL, DARK, BLACK, IRON, BRASS = (112, 118, 126), (52, 56, 63), (24, 26, 30), (176, 181, 187), (201, 156, 62)
GOLD, GOLD2, GREEN, GREEN2, BAND = (250, 197, 52), (222, 150, 28), (96, 158, 92), (74, 130, 74), (236, 226, 196)
WOOD, WOOD2, RED, LED, AMBER = (92, 60, 36), (70, 45, 28), (206, 44, 44), (74, 232, 120), (255, 176, 40)

class Model:
    def __init__(self): self.boxes = []
    def box(self, x0, y0, z0, x1, y1, z1, paint, faces=None, glow=0, only=None, cull=True, turn=None):
        """faces: another painter for some sides, such as {'north': ...}. only: the sides that are there."""
        self.boxes.append(((x0, y0, z0), (x1, y1, z1), paint, faces or {}, glow, only, cull, turn)); return self
    def build(self, where, name, scale=1.0, item=False, px=2, more=None):
        """scale: an item model reaches 24 units each way, so big things are made smaller here and shown bigger."""
        jobs = []
        for n, (a, b, paint, faces, glow, only, cull, turn) in enumerate(self.boxes):
            for f in only or ('north', 'south', 'east', 'west', 'up', 'down'):
                dx, dy, dz = (b[i] - a[i] for i in range(3)); w, h = {'n': (dx, dy), 's': (dx, dy), 'e': (dz, dy), 'w': (dz, dy), 'u': (dx, dz), 'd': (dx, dz)}[f[0]]
                if w <= 0 or h <= 0: continue
                w, h = max(1, round(w * px)), max(1, round(h * px)); p = faces.get(f, paint)
                if p is None: continue
                jobs.append((n, f, w, h, p(w, h, np.random.default_rng(zlib.crc32(f'{name}{n}{f}'.encode())))))
        # the same picture only once, then rows of them, the highest first
        seen, spots = {}, {}
        for j in jobs: seen.setdefault(j[4].astype('u1').tobytes() + bytes([j[2] % 256, j[3] % 256]), j)
        size = 16
        while True:
            x = y = row = 0; spots.clear(); ok = True
            for k, (_, _, w, h, img) in sorted(seen.items(), key=lambda e: (-e[1][3], -e[1][2])):
                if x + w > size: x, y, row = 0, y + row, 0
                if w > size or y + h > size: ok = False; break
                spots[k] = (x, y); x += w; row = max(row, h)
            if ok: break
            size *= 2
        sheet = np.zeros((size, size, 4), 'u1')
        for k, (x, y) in spots.items(): i = seen[k][4]; sheet[y:y + i.shape[0], x:x + i.shape[1]] = i.astype('u1')
        kind = 'item' if item else 'block'; save(f'boomheist/textures/{kind}/{name}.png', Image.fromarray(sheet, 'RGBA'))
        els, u = [], 16 / size; at = lambda p: [round(8 + (v - 8) * scale, 3) for v in p]
        for n, (a, b, _, _, glow, _, cull, turn) in enumerate(self.boxes):
            e = {'from': at(a), 'to': at(b), 'faces': {}}
            if glow: e['light_emission'] = glow; e['shade'] = False
            if turn: e['rotation'] = {'origin': at(turn[0]), 'axis': turn[1], 'angle': turn[2]}
            for m, f, w, h, img in jobs:
                if m != n: continue
                x, y = spots[img.astype('u1').tobytes() + bytes([w % 256, h % 256])]; e['faces'][f] = {'uv': [round(q, 4) for q in (x * u, y * u, (x + w) * u, (y + h) * u)], 'texture': '#0'}
                edge = {'north': a[2] == 0, 'south': b[2] == 16, 'west': a[0] == 0, 'east': b[0] == 16, 'down': a[1] == 0, 'up': b[1] == 16}[f]
                if edge and cull and not item: e['faces'][f]['cullface'] = f
            els.append(e)
        main = next((j for j in jobs), None)
        d = {'textures': {'0': f'boomheist:{kind}/{name}', 'particle': f'boomheist:{kind}/{name}'}, 'elements': els, **(more or {})}
        save(f'boomheist/models/{kind}/{name}.json', d)
        if item: save(f'boomheist/items/{name}.json', {'model': {'type': 'minecraft:model', 'model': f'boomheist:item/{name}'}})
        return name

FACING = {'north': 0, 'east': 90, 'south': 180, 'west': 270}
def oriented(block, *names):
    """A glazed terracotta block with its front (the north side of the model) where the block looks."""
    look = lambda y: [{'model': f'boomheist:block/{n}', **({'y': y} if y else {})} for n in names]
    save(f'minecraft/blockstates/{block}_glazed_terracotta.json', {'variants': {f'facing={f}': look(y) if len(names) > 1 else look(y)[0] for f, y in FACING.items()}})
def same(block, name, *states):
    look = [{'model': f'boomheist:block/{name}'}] + [{'model': f'boomheist:block/{name}', 'y': y} for y in (90, 180, 270)] if not states else {'model': f'boomheist:block/{name}'}
    save(f'minecraft/blockstates/{block}.json', {'variants': {s: look for s in states or ('waterlogged=false', 'waterlogged=true')}})

# ---------------------------------------------------------------- the blocks that look one way
def shell(m, c=DARK, front=True):
    """A box that is open in front, for shelves and lockers."""
    m.box(0, 0, 14, 16, 16, 16, brushed(c)); m.box(0, 0, 0, 1, 16, 14, brushed(c)); m.box(15, 0, 0, 16, 16, 14, brushed(c)); m.box(1, 0, 0, 15, 1, 14, brushed(c)); m.box(1, 15, 0, 15, 16, 14, brushed(c)); return m

def boxes(name, seed, looted):
    r = np.random.default_rng(seed); m = Model(); m.box(0, 0, 1, 16, 16, 16, flat(DARK), {'north': flat(BLACK, .03, 0)})
    for i in range(2):
        for j in range(4):
            x, y = .4 + i * 7.8, .4 + j * 3.9
            if looted and r.random() < .75:                       # an open box: the door hangs down, papers and nothing else left
                m.box(x, y, .8, x + 7.4, y + .4, 1, flat(STEEL), cull=False)
                if r.random() < .5: m.box(x + 1, y - .6, -2.4, x + 6.5, y - .2, 1, brushed(STEEL), cull=False)
                continue
            tone = tuple(int(v * (1 + .1 * (r.random() - .5))) for v in (150, 142, 118))
            m.box(x, y, 0, x + 7.4, y + 3.5, 1, brushed(tone), {'north': over(brushed(tone), lambda put, w, h, r: (put(2, 2, 5, 4, BRASS), put(3, 3, 3, 3, BLACK), put(9, 2, 11, 4, BLACK), put(10, 3, 10, 3, IRON), put(1, 1, 1, 1, IRON), put(w - 2, h - 2, w - 2, h - 2, DARK)))}, cull=False)
    return m.build('block', name)
oriented('white', boxes('boxes_a', 1, False), boxes('boxes_b', 2, False)); oriented('blue', boxes('boxes_open', 3, True), boxes('boxes_open_b', 5, True))

def view(kind):
    """What a camera sees: rooms in green and gray, with lines like an old screen."""
    def paint(w, h, r):
        base = {'hall': (70, 92, 84), 'vault': (84, 88, 74), 'lift': (62, 78, 92), 'none': (20, 24, 30)}[kind]; img = flat(base, .05, 0)(w, h, r)
        def put(x0, y0, x1, y1, k): img[max(0, y0):y1 + 1, max(0, x0):x1 + 1, :3] = np.clip(np.array(base) * k, 0, 255)
        if kind != 'none': put(0, h * 6 // 10, w, h, 1.35); put(0, 0, w, 2, .6)
        if kind == 'hall': [put(x, 4, x + 2, h * 6 // 10 + 2, 1.9) for x in (4, 11, 18, w - 5)]; put(6, h - 8, w - 8, h - 6, .5)
        if kind == 'vault':
            for y in range(h):
                for x in range(w):
                    d = math.hypot(x - w / 2, y - h * .5)
                    if d < h * .36: img[y, x, :3] = np.array(base) * (2.1 if 5 < d < 7 or d < 2 else 1.5)
        if kind == 'lift': put(4, 5, w // 2 - 2, h - 5, 1.7); put(w // 2, 5, w - 5, h - 5, 1.6); put(w - 3, 9, w - 2, 11, 2.4)
        if kind == 'none':
            for i, k in enumerate(r.random(6)): img[3 + i * 3, 3:3 + int(k * (w - 8)) + 2, :3] = (60, 210, 130)
        img[::2, :, :3] *= .84
        if kind != 'none': img[1:3, w - 4:w - 2, :3] = (255, 50, 50)
        return img
    return paint
for k in ('hall', 'vault', 'lift', 'none'):
    m = Model(); m.box(0, 0, 1, 16, 16, 16, flat(BLACK, .03, .05)); m.box(.5, .8, .3, 15.5, 15.2, 1, flat(DARK), cull=False); m.box(1.5, 2.6, .1, 14.5, 14.2, .3, view(k), only=('north',), glow=12, cull=False)
    m.box(12.6, 1.3, .1, 13.6, 2, .3, flat(LED, 0, 0), glow=15, cull=False); m.build('block', 'screen_' + k)
oriented('black', 'screen_hall', 'screen_vault', 'screen_lift', 'screen_none')

m = Model(); m.box(0, 0, 1, 16, 16, 16, flat(BLACK, .03, .05)); m.box(0, 0, 0, 1, 16, 1, brushed(STEEL)); m.box(15, 0, 0, 16, 16, 1, brushed(STEEL))
for i in range(5):
    y = .4 + i * 3.1; m.box(1.2, y, .3, 14.8, y + 2.7, 1, over(brushed(DARK), lambda put, w, h, r: [put(x, 1, x, h - 2, BLACK) for x in range(10, w - 3, 2)]), cull=False)
    for j, c in enumerate(((LED, LED, AMBER), (LED, (70, 170, 255), LED), (AMBER, LED, RED), ((70, 170, 255), LED, LED), (LED, AMBER, (70, 170, 255)))[i]): m.box(2 + j * 1.3, y + .9, .1, 2.8 + j * 1.3, y + 1.7, .3, flat(c, 0, 0), glow=14, cull=False)
m.build('block', 'server'); oriented('lime', 'server')

m = Model(); m.box(0, 0, 1.5, 16, 16, 16, flat(DARK)); m.box(1, 1, .5, 15, 15, 1.5, brushed((140, 146, 152)), cull=False); m.box(2, 9.6, .2, 10, 13.8, .5, over(flat((14, 38, 26), .03, 0), lambda put, w, h, r: (put(2, 2, 10, 3, LED), put(2, 5, 7, 5, LED), put(12, 2, 13, 5, AMBER))), glow=11, cull=False)
for i in range(3):
    for j in range(3): m.box(2 + i * 2.7, 1.9 + j * 2.4, .1, 4 + i * 2.7, 3.7 + j * 2.4, .5, flat((214, 216, 218)), cull=False)
m.box(11.2, 9.8, .3, 14, 13.4, .5, flat((230, 180, 30)), cull=False); m.box(11.7, 10.5, -.6, 13.5, 12.6, .3, flat(RED, .02), glow=9, cull=False); m.box(11.8, 2.4, 0, 13.4, 7.6, .5, flat(BLACK), cull=False); m.box(12.1, 5, -.9, 13.1, 7, 0, flat(IRON), cull=False)
m.build('block', 'panel'); oriented('red', 'panel')

def bar(m, x, y, z, w, d, c=GOLD, h=1.9): m.box(x, y, z, x + w, y + h, z + d, flat(c, .03, .2), {'down': flat(GOLD2)}, cull=False)
def bundle(m, x, y, z, w, h, d, r, along='x'):
    """Notes with a paper band round the middle."""
    k = .93 + .14 * r.random(); green, side = tuple(int(v * k) for v in GREEN), tuple(int(v * k) for v in GREEN2)
    lines = over(flat(side, .05, .08), lambda put, w, h, r: [put(0, y, w, y, tuple(int(v * 1.18) for v in side)) for y in range(1, h, 2)])
    top = over(flat(green, .04, .16), lambda put, w, h, r: (put(2, 2, w - 3, h - 3, tuple(int(v * 1.16) for v in green)), put(w // 2 - 1, h // 2 - 1, w // 2 + 1, h // 2 + 1, (206, 226, 190))))
    m.box(x, y, z, x + w, y + h, z + d, lines, {'up': top, 'down': top}, cull=False)
    if along == 'x': m.box(x + w * .62, y - .02, z - .08, x + w * .62 + 1, y + h + .1, z + d + .08, flat(BAND, .02, .05), only=('north', 'south', 'up'), cull=False)
    else: m.box(x - .08, y - .02, z + d * .62, x + w + .08, y + h + .1, z + d * .62 + 1, flat(BAND, .02, .05), only=('east', 'west', 'up'), cull=False)

r = np.random.default_rng(7); m = shell(Model()); m.box(1, 7.6, 1, 15, 8.4, 14, brushed(STEEL), cull=False)
for y0 in (1, 8.4):
    for i in range(3): bar(m, 1.6 + i * 4.4, y0, 2, 3.8, 9)
    for i in range(2): bar(m, 3.8 + i * 4.4, y0 + 1.95, 2.4, 3.8, 8.6)
m.build('block', 'shelf_gold'); oriented('yellow', 'shelf_gold')
m = shell(Model()); m.box(1, 7.6, 1, 15, 8.4, 14, brushed(STEEL), cull=False)
for y0 in (1, 8.4):
    for i in range(3):
        for k in range(1 + (r.random() < .8) + (r.random() < .5)): bundle(m, 1.5 + i * 4.5, y0 + k * 2.05, 1.6 + r.random(), 4, 2, 8, r, 'z')
m.build('block', 'shelf_cash'); oriented('pink', 'shelf_cash')
m = shell(Model()); m.box(1, 7.6, 1, 15, 8.4, 14, brushed(STEEL), cull=False); m.box(3, 1, 3, 8, 1.2, 6, flat(BAND), cull=False); m.build('block', 'shelf_empty'); oriented('magenta', 'shelf_empty')

m = Model(); m.box(0, 0, 1, 16, 16, 16, flat(WOOD)); m.box(0, 14, 0, 16, 16, 1, flat((232, 228, 220))); m.box(0, 0, .2, 16, 2, 1, flat(BLACK, .03, .05), cull=False); m.box(1.5, 3.5, .5, 14.5, 12.5, 1, flat(WOOD2), cull=False); m.box(2.5, 4.5, .2, 13.5, 11.5, .5, flat((112, 74, 44)), cull=False); m.box(0, 13.2, .3, 16, 14, 1, flat(BRASS), cull=False); m.box(6.8, 6.8, 0, 9.2, 9.2, .2, flat(BRASS), cull=False)
m.build('block', 'teller'); oriented('orange', 'teller')

m = shell(Model(), (66, 72, 60)); m.box(1, 5, 11, 15, 6, 14, brushed(STEEL), cull=False)
for i in range(3):
    x = 3 + i * 4.2; m.box(x, 1.5, 9, x + 1.6, 5.6, 11.4, flat((38, 34, 30) if i != 1 else WOOD), cull=False); m.box(x + .2, 5.6, 9.2, x + 1.4, 9.6, 11, flat(BLACK), cull=False); m.box(x + .5, 9.6, 9.8, x + 1.1, 14.4, 10.4, flat(STEEL), cull=False); m.box(x + .3, 4, 7.4, x + 1.3, 6.6, 9.2, flat(BLACK), cull=False)
m.build('block', 'guns'); oriented('purple', 'guns')

m = Model(); m.box(0, 0, 1, 16, 16, 16, flat((40, 62, 96))); m.box(1, 1, .4, 15, 15, 1, flat((30, 34, 40)), cull=False); m.box(2.5, 7, .1, 11, 14, .4, over(flat((24, 70, 130), .02, 0), lambda put, w, h, r: (put(2, 2, w - 3, 3, (220, 235, 255)), put(2, 6, 8, 7, LED), put(2, 10, 10, 11, (140, 180, 230)))), glow=12, cull=False)
for i in range(3):
    for j in range(3): m.box(2.6 + i * 2.6, 1.6 + j * 1.7, .1, 4.6 + i * 2.6, 2.8 + j * 1.7, .4, flat(IRON), cull=False)
m.box(12, 11, 0, 14.2, 11.8, .4, flat(LED, 0, 0), glow=13, cull=False); m.box(11.6, 2, .1, 14.4, 6, .4, flat(BLACK), cull=False); m.build('block', 'atm_top'); oriented('light_blue', 'atm_top')
m = Model(); m.box(0, 0, 1, 16, 16, 16, flat((40, 62, 96))); m.box(0, 0, .5, 16, 1.5, 1, flat(BLACK), cull=False); m.box(3, 10, .2, 13, 14, 1, brushed(STEEL), cull=False); m.box(4, 11.4, 0, 12, 12.6, .2, flat(BLACK, 0, 0), cull=False); m.box(6, 11.7, -1.6, 10, 12.1, .2, flat(GREEN), cull=False); m.box(2, 3, .6, 14, 8, 1, flat((52, 80, 122)), cull=False)
m.build('block', 'atm_low'); oriented('green', 'atm_low')

# ---------------------------------------------------------------- the blocks with holes: money and gold on pallets, a table to count
def pallet(m, c=WOOD):
    for x in (0, 6.5, 13): m.box(x, 0, 0, x + 3, 1.2, 16, flat(WOOD2), cull=False)
    for z in range(5): m.box(0, 1.2, z * 3.3, 16, 2, z * 3.3 + 2.7, flat(c), cull=False)
def stacks(m, y0, layers, r, miss=0):
    for k in range(layers):
        for i in range(2):
            for j in range(3):
                if r.random() >= miss: bundle(m, .5 + i * 7.6 + r.random() * .5, y0 + k * 3.5, .4 + j * 5.2 + r.random() * .4, 7, 3.4, 4.7, r)
r = np.random.default_rng(11); m = Model(); pallet(m); stacks(m, 2, 4, r); m.build('block', 'cash'); same('waxed_copper_grate', 'cash')
m = Model(); stacks(m, 0, 2, r, .12); bundle(m, 4, 7, 5, 7, 3.4, 4.7, r); m.build('block', 'cash_top'); same('waxed_exposed_copper_grate', 'cash_top')
m = Model(); pallet(m, (60, 64, 72))
for k in range(6):
    for i in range(4 if k % 2 else 3):
        for j in range(3 if k % 2 else 4):
            if k % 2: bar(m, .5 + i * 3.9, 2 + k * 2.3, .5 + j * 5.2, 3.3, 4.7, h=2.2)
            else: bar(m, .5 + i * 5.2, 2 + k * 2.3, .5 + j * 3.9, 4.7, 3.3, h=2.2)
m.build('block', 'gold'); same('waxed_weathered_copper_grate', 'gold')
m = Model()
for i in range(3):
    for j in range(2): bar(m, 1.5 + i * 4.6, 0, 1.6 + j * 6.6, 3.9, 6, h=2.6)
for i in range(2): bar(m, 3.8 + i * 4.6, 2.65, 4.5, 3.9, 7, h=2.6)
bar(m, 4.5, 5.3, 6.2, 7, 3.9, h=2.6); m.build('block', 'gold_top'); same('waxed_oxidized_copper_grate', 'gold_top')
m = Model(); m.box(0, 11, 0, 16, 12.4, 16, flat((58, 62, 70)), cull=False); [m.box(x, 0, z, x + 1.4, 11, z + 1.4, brushed(STEEL), cull=False) for x in (.4, 14.2) for z in (.4, 14.2)]; m.box(1, 3, 1, 15, 3.8, 15, brushed(STEEL), cull=False)
m.box(1.5, 12.4, 5, 7.5, 16.5, 11.5, flat((206, 208, 212)), {'up': over(flat((206, 208, 212)), lambda put, w, h, r: put(2, 2, w - 3, 5, BLACK))}, cull=False); m.box(2, 14.6, 4.8, 5, 15.8, 5, flat(LED, 0, 0), glow=13, cull=False); m.box(2.2, 16.5, 7, 6.8, 18, 9, flat(GREEN), cull=False)
bundle(m, 9, 12.4, 2, 6, 1.9, 4, r); bundle(m, 9, 14.3, 2.3, 6, 1.9, 4, r); bundle(m, 9, 12.4, 7, 6, 1.9, 4, r); bundle(m, 9.3, 12.4, 11.6, 6, 1.9, 4, r); bundle(m, 3, 3.8, 5, 7, 3.4, 5, r); m.build('block', 'count'); same('oxidized_copper_grate', 'count')

m = Model(); m.box(0, 0, 0, 16, 16, 16, over(flat((255, 243, 214), .01, 0), lambda put, w, h, r: (put(0, 0, w, 2, DARK), put(0, h - 3, w, h, DARK), put(0, 0, 2, h, DARK), put(w - 3, 0, w, h, DARK), put(3, h // 2 - 1, w - 4, h // 2, (226, 210, 176)))), glow=15); m.build('block', 'lamp')
same('waxed_copper_bulb', 'lamp', 'lit=true,powered=false', 'lit=true,powered=true', 'lit=false,powered=false', 'lit=false,powered=true')

# ---------------------------------------------------------------- lasers: a thin bright beam in a red glow. Tripwire without anything else in this pack
m = Model()
for y in (4, 12): m.box(7.6, y - .4, 0, 8.4, y + .4, 16, flat((255, 170, 160), 0, 0), only=('east', 'west', 'up', 'down'), glow=15, cull=False); m.box(6.8, y - 1.2, 0, 9.2, y + 1.2, 16, flat((255, 30, 30, 90), 0, 0), only=('east', 'west', 'up', 'down'), glow=15, cull=False)
m.build('block', 'laser')
save('minecraft/blockstates/tripwire.json', {'multipart': [{'when': {'AND': [{'attached': 'true'}, {'OR': [{'north': 'true'}, {'south': 'true'}]}]}, 'apply': {'model': 'boomheist:block/laser'}}, {'when': {'AND': [{'attached': 'true'}, {'OR': [{'east': 'true'}, {'west': 'true'}]}]}, 'apply': {'model': 'boomheist:block/laser', 'y': 90}},
    {'when': {'attached': 'false'}, 'apply': {'model': 'minecraft:block/tripwire_ns'}}]})

# ---------------------------------------------------------------- the round door of the vault: 80 units wide, 5 blocks. In the model it is 48 wide, Heist.java shows it 1/0.6 as big
DOOR = .6
def disc(m, radius, z0, z1, paint, step=2.5, mid=8):
    """A round plate out of strips. paint(x, y) gives the picture of the whole front, from the middle."""
    y = -radius
    while y < radius - .01:
        half = math.sqrt(max(0, radius ** 2 - max(abs(y), abs(y + step)) ** 2)); half = round(half / step) * step
        if half > 0:
            def front(w, h, r, y=y, half=half, flip=1):
                xs = (np.arange(w) + .5) / w * 2 * half - half; ys = y + step - (np.arange(h) + .5) / h * step
                X, Y = np.meshgrid(xs, ys); return paint(-X * flip, Y, r)
            m.box(mid - half, mid + y, z0, mid + half, mid + y + step, z1, flat((92, 97, 104), .03, 0), {'north': front, 'south': lambda w, h, r, y=y, half=half: front(w, h, r, y, half, -1)}, cull=False)
        y += step
def face(damage):
    r = np.random.default_rng(40); cracks = []
    for k in range(damage * 6):
        a = r.random() * 6.28; p = np.array([math.cos(a), math.sin(a)]) * (8 + 20 * r.random())
        for _ in range(9 + damage * 4): q = p + np.array([math.cos(a), math.sin(a)]) * 3; cracks.append((p, q)); p = q; a += r.normal() * .7
    def paint(X, Y, r):
        R, A = np.hypot(X, Y), np.arctan2(Y, X); c = np.zeros((*X.shape, 4)); c[..., 3] = 255
        ring = lambda a, b, col: c.__setitem__(((R >= a) & (R < b)), rgba(col))
        ring(0, 99, (124, 130, 138)); ring(36.5, 99, (84, 89, 96)); ring(34.8, 36.5, (60, 64, 70)); ring(24, 25.4, (74, 79, 86)); ring(25.4, 26.6, (164, 170, 177)); ring(0, 14, (98, 104, 111)); ring(12.6, 14, (70, 74, 81)); ring(15.2, 16.2, BRASS)
        spoke = (np.abs(((A / (math.pi / 4)) + .5) % 1 - .5) * (math.pi / 4) * R < 1.5) & (R > 16.2) & (R < 24); c[spoke] = rgba((78, 83, 90))
        for k in range(20):                                         # bolts all round
            bx, by = 30.6 * math.cos(k * math.pi / 10 + .157), 30.6 * math.sin(k * math.pi / 10 + .157); d = np.hypot(X - bx, Y - by); c[d < 2.4] = rgba((66, 70, 77)); c[d < 1.9] = rgba((178, 184, 190)); c[(d < 1.9) & (X - bx + by - Y > 1)] = rgba((132, 138, 145))
        shade = 1 + .10 * np.sin(A * 2 + .8) + .05 * np.sin(A * 6) + .022 * r.standard_normal(X.shape)
        c[..., :3] = np.clip(c[..., :3] * shade[..., None], 0, 255)
        for p, q in cracks:
            v = q - p; t = np.clip(((X - p[0]) * v[0] + (Y - p[1]) * v[1]) / (v @ v), 0, 1); d = np.hypot(X - p[0] - t * v[0], Y - p[1] - t * v[1])
            c[d < .9 + .25 * damage] = rgba((32, 30, 32)); c[d < .2 + .16 * damage] = rgba((255, 140, 40) if damage > 1 else (70, 60, 58))
        return c
    return paint
def edge(m):
    for k in range(4):                                              # the thick bolts that hold it, on the sides
        for s in (-1, 1):
            y = 8 + (k - 1.5) * 9; x = 8 + s * (math.sqrt(38 ** 2 - (y - 8) ** 2) - 2); m.box(min(x, x + s * 3), y - 1.6, 3.4, max(x, x + s * 3), y + 1.6, 6.6, brushed(IRON), cull=False)
for d in range(3):
    m = Model(); disc(m, 37.5, 0, 9, face(d)); disc(m, 40, 6, 9, lambda X, Y, r: np.dstack([np.full(X.shape, v) * (1 + .03 * r.standard_normal(X.shape)) for v in (96, 101, 109)] + [np.full(X.shape, 255.)])); edge(m)
    m.box(8 - 40, 8 + 17, 2, 8 - 32, 8 + 27, 8, brushed(STEEL), cull=False); m.box(8 - 40, 8 - 27, 2, 8 - 32, 8 - 17, 8, brushed(STEEL), cull=False)
    m.build('item', f'vault_door_{d}', DOOR, True, 1.6)
m = Model(); m.box(3, 3, -5, 13, 13, 0, brushed(IRON)); m.box(5, 5, -7, 11, 11, -5, flat(BRASS))                                     # the wheel that turns
for k in range(4): m.box(8 - 1.1, 8 - 16, -4.4, 8 + 1.1, 8 + 16, -2.2, brushed((190, 195, 200), 1), turn=((8, 8, 0), 'z', (0, 45, 90, -45)[k]) if k else None)
for k in range(8): m.box(8 - 6.8, 8 + 14.6, -4.9, 8 + 6.8, 8 + 17.4, -1.7, brushed((150, 44, 40)), turn=((8, 8, 0), 'z', (k * 45 + 180) % 360 - 180))
m.build('item', 'vault_wheel', DOOR, True)

# ---------------------------------------------------------------- a camera on its arm, a safe of 2 x 2 blocks, a bag
m = Model(); m.box(6, 14.5, 6, 10, 16, 10, flat(DARK)); m.box(7.2, 10, 7.2, 8.8, 14.5, 8.8, brushed(STEEL)); m.box(5, 5, 1, 11, 10, 14, flat((226, 229, 232)), {'south': flat(DARK)}); m.box(4.6, 9.6, -1, 11.4, 10.6, 13, flat((196, 200, 205))); m.box(5.6, 5.4, -.4, 10.4, 9.6, 1, flat(BLACK)); m.box(6.6, 6, -1, 9.4, 8.8, -.4, over(flat((40, 60, 96), .02, .1), lambda put, w, h, r: put(1, 1, 2, 2, (190, 215, 255)))); m.box(9.6, 8.6, -.7, 10.2, 9.2, -.4, flat((255, 40, 40), 0, 0), glow=15)
m.build('item', 'camera', 1, True)
m = Model(); m.box(-8, -8, 1, 24, 24, 3, flat((44, 48, 54))); m.box(-6, -6, -1.5, 22, 22, 1, brushed((70, 76, 84))); m.box(-4, -4, -2.2, 20, 20, -1.5, brushed((84, 91, 100))); m.box(6, 8, -4, 12, 14, -2.2, flat(BLACK)); m.box(7.4, 9.4, -5, 10.6, 12.6, -4, flat(IRON)); m.box(8.7, 12, -5.1, 9.3, 13.6, -4, flat(RED, 0, 0))
m.box(13.5, 9, -4.4, 15, 13, -2.2, brushed(IRON)); m.box(11.8, 10.4, -5.2, 18.4, 11.6, -4.4, brushed(IRON)); m.box(-3, 16, -2.6, 5, 19, -2.2, flat(BRASS)); [m.box(21.5, y, -2, 24, y + 5, 1.5, brushed(STEEL)) for y in (-2, 13)]; m.box(-3, 4, -2.5, -1, 7, -2.2, flat(LED, 0, 0), glow=13)
m.build('item', 'safe', 1, True)
CLOTH = (58, 60, 52); m = Model(); m.box(1, 0, 4, 15, 7, 12, flat(CLOTH, .06)); m.box(2, 7, 5, 14, 9, 11, flat(CLOTH, .06)); [m.box(x, -.1, 3.7, x + 1.4, 9.2, 12.3, flat((34, 34, 32))) for x in (4, 10.6)]; m.box(5.4, 9, 7.4, 10.6, 11.4, 8.6, flat((34, 34, 32))); bundle(m, 5.4, 8.6, 5.6, 5, 2, 3, r); bundle(m, 7, 8.8, 8.6, 5, 2, 2.4, r); m.box(6, 2, 3.6, 10, 5.6, 4, over(flat(BAND, .02, 0), lambda put, w, h, r: (put(3, 1, 4, h - 2, GREEN2), put(1, 3, 6, 3, GREEN2))))
m.build('item', 'bag', 1, True)
n = sum(len(f) for _, _, f in os.walk(OWN)); print(n, 'files,', sum(os.path.getsize(os.path.join(a, x)) for a, _, f in os.walk(OWN) for x in f) // 1024, 'KB')
