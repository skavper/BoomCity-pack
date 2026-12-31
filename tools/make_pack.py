"""Makes the voxel shapes, the resource pack and the lists the plugin needs.
usage: make_pack.py ASSETS_DIR OUT_PACK_DIR RESOURCES_DIR   (ASSETS_DIR holds blockstates, models and textures)"""
import json, os, sys, glob, shutil
import numpy as np
from PIL import Image
A, OUT, RES = sys.argv[1:4]
G = 4                                   # voxels along one side of a block, so 64 in every block
rng = np.random.default_rng(20261230)
N, S, W, E, U, D = (0,0,-1), (0,0,1), (-1,0,0), (1,0,0), (0,1,0), (0,-1,0)
def add(*a): return tuple(sum(v) for v in zip(*a))
def hull(*dirs):
    """The gone sides and the edges and corners between them."""
    out = set(dirs)
    for a in dirs:
        for b in dirs:
            c = add(a, b)
            if max(map(abs, c)) == 1: out.add(c)
            for d in dirs:
                c = add(a, b, d)
                if max(map(abs, c)) == 1 and c != (0,0,0): out.add(c)
    return out
c = (np.arange(G) + .5) / G
X, Y, Z = np.meshgrid(c, c, c, indexing='ij')
def lattice(per, random):
    """Smooth lumps between 0 and 1. It goes on without a seam at the block border."""
    k = random.random((per,)*3); t = c * per; i = t.astype(int); f = t - i; f = f * f * (3 - 2 * f); r = k
    for ax in range(3):
        s = [1, 1, 1]; s[ax] = G; r = np.take(r, i, axis=ax) * (1 - f.reshape(s)) + np.take(r, (i + 1) % per, axis=ax) * f.reshape(s)
    return r
def level(v):
    """Spreads the values evenly over -1 to 1."""
    return (v.ravel().argsort(kind='stable').argsort(kind='stable').reshape(v.shape) / (v.size - 1)) * 2 - 1
def turns(v):
    """The same from all four sides and in a mirror, so two blocks fit together however they are turned."""
    v = v + v[::-1]; v = v + v[:, :, ::-1]; return v + v.transpose(2, 1, 0)
# Near the border of a block every shape has the same lumps, so the broken edge runs on from one block to the next.
SEAM = level(turns(lattice(4, rng) + rng.random((G,)*3) * .06))
INSIDE = (np.minimum(np.minimum(np.minimum(X, 1 - X), np.minimum(Y, 1 - Y)), np.minimum(Z, 1 - Z)) - .5 / G) * G
def noise():
    return SEAM * (1 - INSIDE) + level(lattice(3, rng) + rng.random((G,)*3) * .04) * INSIDE
def biggest(m):
    left, best = m.copy(), None
    while left.any():
        part = np.zeros_like(m); part[tuple(np.argwhere(left)[0])] = True
        while True:
            g = part.copy()
            for ax in range(3):
                g |= np.roll(part, 1, ax) & (np.arange(G) > 0).reshape([G if a == ax else 1 for a in range(3)])
                g |= np.roll(part, -1, ax) & (np.arange(G) < G - 1).reshape([G if a == ax else 1 for a in range(3)])
            g &= left
            if (g == part).all(): break
            part = g
        if best is None or part.sum() > best.sum(): best = part
        left &= ~part
    return best
shapes, keys = [], []
# A shape follows from which of the 8 corners of the block touch a hole. Bit = x + 2 z + 4 y. A quarter turn gives the other ones.
LEFT, ROUGH = .62, .34
def turned(key): return sum(1 << (z + 2 * (1 - x) + 4 * y) for x in (0,1) for y in (0,1) for z in (0,1) if key >> (x + 2 * z + 4 * y) & 1)
def cut(key):
    f = sum((X if x else 1 - X) * (Y if y else 1 - Y) * (Z if z else 1 - Z) for x in (0,1) for y in (0,1) for z in (0,1) if key >> (x + 2 * z + 4 * y) & 1)
    return smooth(biggest(f + noise() * ROUGH < LEFT))
def around(m):
    q = np.pad(m, 1, mode='edge').astype(int)
    return q[2:,1:-1,1:-1] + q[:-2,1:-1,1:-1] + q[1:-1,2:,1:-1] + q[1:-1,:-2,1:-1] + q[1:-1,1:-1,2:] + q[1:-1,1:-1,:-2]
def smooth(m):
    """Fills single holes and takes away voxels that hang on by a thread. Single steps in the edge stay, they show the size of a voxel."""
    n = around(m); m = (m & (n > 1)) | (n > 5)
    return biggest(m)
OFTEN = {0b00110011: 4, 0b01010101: 4, 0b11110000: 4}    # a hole on one side, above or below
for key in range(1, 255):
    same = {key, turned(key), turned(turned(key)), turned(turned(turned(key)))}
    if key != min(same) or key.bit_count() == 1: continue
    for _ in range(max(OFTEN.get(k, 1) for k in same)):
        m = cut(key); assert m.sum() > 1, key
        shapes.append(m); keys.append(key)
CORNERS = len(shapes)
# All corners touch a hole, but the block still stands. What is left reaches to the sides that still have a block.
def core(kept):
    d = np.full((G,)*3, 9.)
    for q in [(0,0,0)] + list(kept):
        t = np.linspace(0, .5, 9)
        for v in t: d = np.minimum(d, np.maximum(np.maximum(abs(X - .5 - q[0]*v), abs(Y - .5 - q[1]*v)), abs(Z - .5 - q[2]*v)))
    return biggest(d + noise() * .26 < .36)
for kept in ([U,D], [U,D], [N,S], [N,S], [D], [U], [N], [N,W], [N,D], [N,U], [N,W,D], [N,S,U,D], [N,S,D], [U,D,N], [N,S,W,E], [N,S,W,E,U,D]):
    shapes.append(core(kept)); keys.append(sum(1 << 'NSWEUD'.index(n) for n, v in zip('NSWEUD', (N,S,W,E,U,D)) if v in kept))
CORES = len(shapes)
# What a hammer leaves in one side of a block: first a small pit, then a deep one. Key = side (north, up, down) + 3 for the deep pit.
for deep in (0, 1):
    for side in range(3):
        for _ in range(2):
            d = (Z, 1 - Y, Y)[side]; a, b = ((X, Y), (X, Z), (X, Z))[side]
            wide = np.maximum(abs(a - .5), abs(b - .5)) + noise() * .3
            pit = (d < .25) & (wide < (.3, .45)[deep]) | (d < .5) & (wide < (0, .3)[deep]) | (d < .75) & (wide < (0, .1)[deep])
            shapes.append(biggest(~pit)); keys.append(side + 3 * deep)
SOLID = len(shapes)
# Loose pieces that fly. Every one is a single voxel, so everything that breaks has the same small size. They differ in their shade.
for i in range(6):
    m = np.zeros((G,)*3, bool); m[0, 0, 0] = True; shapes.append(m)
LOOSE = len(shapes)
# A whole block breaks into every second one of its 64 voxels, 32 in all. They keep the look of the block on their outer sides.
PARTS = [(x, y, z) for y in range(G) for z in range(G) for x in range(G) if (x + y + z) % 2 == 0]
for at in PARTS:
    m = np.zeros((G,)*3, bool); m[at] = True; shapes.append(m)
def faces(m):
    """Exposed voxel sides, joined into as few rectangles as possible. A rectangle may run on behind other voxels, nobody sees that part."""
    out = []
    for ax, sign, name in ((0,1,'east'),(0,-1,'west'),(1,1,'up'),(1,-1,'down'),(2,1,'south'),(2,-1,'north')):
        for k in range(G):
            layer = np.take(m, k, ax); nk = k + sign; edge = not 0 <= nk < G
            left = layer.copy() if edge else layer & ~np.take(m, nk, ax)
            while left.any():
                best = (0,)
                for i in range(G):
                    ok = np.ones(G, bool)
                    for h in range(1, G - i + 1):
                        ok &= layer[i + h - 1]; j = 0
                        while j < G:
                            if not ok[j]: j += 1; continue
                            w = 1
                            while j + w < G and ok[j + w]: w += 1
                            hit = np.argwhere(left[i:i + h, j:j + w])
                            if len(hit) > best[0]: best = (len(hit), i + hit[:, 0].min(), i + hit[:, 0].max() + 1, j + hit[:, 1].min(), j + hit[:, 1].max() + 1)
                            j += w
                _, i0, i1, j0, j1 = best
                left[i0:i1, j0:j1] = False
                lo, hi = [0]*3, [0]*3; o = [a for a in range(3) if a != ax]
                lo[ax] = hi[ax] = k + (sign > 0)
                lo[o[0]], hi[o[0]], lo[o[1]], hi[o[1]] = map(int, (i0, i1, j0, j1))
                out.append((lo, hi, name, edge))
    return out
q = 16 // G
shutil.rmtree(os.path.join(OUT, 'assets', 'boom'), ignore_errors=True)   # only our own folder, the others belong to other people
def put(path, data):
    path = os.path.join(OUT, path); os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(data, open(path, 'w'), separators=(',', ':'))
quads = []
def open_side(i, name):
    """The block next to this side broke too, so the side shows the voxels inside and not a big smooth piece of the outside."""
    if i >= CORNERS: return i < CORES
    dirs = {'east': (0, 1), 'west': (0, 0), 'south': (1, 1), 'north': (1, 0), 'up': (2, 1), 'down': (2, 0)}
    axis, high = dirs[name]
    return all(keys[i] >> c & 1 for c in range(8) if (c >> axis & 1) == high)
boxes = {}
for i, m in enumerate(shapes):
    f = [(lo, hi, n, edge and not open_side(i, n)) for lo, hi, n, edge in faces(m)]; quads.append(len(f))
    if SOLID <= i < LOOSE:                      # move the piece to the middle of the model, so that it turns around its own middle
        size = [int(np.argwhere(m)[:, a].max()) + 1 for a in range(3)]; boxes[i] = size
        f = [([v + (G - n) / 2 for v, n in zip(lo, size)], [v + (G - n) / 2 for v, n in zip(hi, size)], n, False) for lo, hi, n, _ in f]
    def side(n, edge, k):
        out = {'texture': '#' + n if edge else '#in', 'tintindex': 0}
        if SOLID <= i < LOOSE:                  # each side takes one voxel of the inner picture
            u, v = ((i - SOLID) * 5 + k * 3) % G * q, ((i - SOLID) * 3 + k) % G * q; out['uv'] = [u, v, u + q, v + q]
        return {n: out}
    put(f'assets/boom/models/s/{i}.json', {'gui_light': 'side', 'elements': [
        {'from': [v*q for v in lo], 'to': [v*q for v in hi], 'faces': side(n, edge, k)} for k, (lo, hi, n, edge) in enumerate(f)]})
print(CORNERS, 'corner cuts,', SOLID, 'cuts,', len(shapes) - SOLID, 'loose; filled', [round(float(m.mean()), 2) for m in shapes], 'quads', quads, 'mean', sum(quads) / len(quads))
# ---- materials ----
# The plugin darkens burnt blocks with the first colour of the item. Without one nothing changes.
TINT = [{'type': 'custom_model_data', 'index': 0, 'default': -1}]
def model(n): return json.load(open(f"{A}/models/{n.replace('minecraft:', '')}.json"))
def textures(name):
    d = json.load(open(f'{A}/blockstates/{name}.json')).get('variants')
    if not d: return None
    keys = sorted(d, key=lambda k: (k != '' and 'axis=y' not in k and 'snowy=false' not in k and 'north' not in k, k))
    v = d[keys[0]]; v = v[0] if isinstance(v, list) else v
    m, t, cube = v['model'], {}, False
    while True:
        cube |= m.replace('minecraft:', '') == 'block/cube'
        j = model(m)
        for k, x in j.get('textures', {}).items(): t.setdefault(k, x if isinstance(x, str) else x['sprite'])
        if name == 'grass_block': cube = True
        if 'parent' not in j: break
        m = j['parent']
    if not cube: return None
    if name == 'grass_block': t = {'down': 'block/dirt', 'up': 'block/dirt', **{s: 'block/grass_block_side' for s in ('north','south','east','west')}}
    if not all(k in t for k in ('down', 'up', 'north', 'south', 'east', 'west')): return None
    def look(k):
        x = t[k]
        while x.startswith('#'): x = t[x[1:]]
        return x if ':' in x else 'minecraft:' + x
    return {k: look(k) for k in ('down', 'up', 'north', 'south', 'east', 'west')}
SKIP = ('glass', 'leaves', 'glazed', 'infested', 'coral', 'waxed', 'spawner', 'structure', 'test_', 'grate', 'suspicious', 'jigsaw', 'command',
        'raw_', 'budding', 'frosted', 'ice', 'sponge', 'nylium', 'sculk', 'copper_bulb', 'chiseled_copper', 'wart', 'honey', 'vault', 'crafter', 'bee',
        '_ore', 'debris', 'reinforced', 'bedrock', 'barrier', 'anchor', 'muddy', 'carved', 'jack_o', 'melon', 'pumpkin', 'crying', 'froglight', 'resin', 'glowstone',
        # Close enough to another one. Fewer materials keep the memory of the players' games low.
        'concrete_powder', 'cracked_', 'chiseled_', 'exposed_', 'weathered_', 'cut_red', 'smooth_red', 'red_sand', 'cinnabar', 'sulfur', 'soulshale',
        'furnace', 'smoker', 'table', 'loom', 'dispenser', 'dropper', 'jukebox', 'note_block', 'lodestone', 'target', 'lapis', 'emerald', 'diamond',
        'gilded', 'dried', 'podzol', 'mycelium', 'pale_moss', 'purpur', 'crimson', 'warped', 'amethyst', 'prismarine', 'end_stone', 'gold_block', 'mosaic', 'nether_brick',
        'magma', 'shroomlight', 'sea_lantern', 'redstone_', 'bone', 'creaking', 'soul_', 'netherite', 'tuff_', 'polished_tuff', 'polished_granite', 'polished_diorite',
        'cherry', 'mangrove', 'bamboo', 'acacia', 'poplar', 'jungle', 'rooted', 'coarse', 'dripstone', 'snow_bricks', 'ice_bricks', 'calcite_bricks', 'polished_calcite')
KEEP = {'packed_ice'}
every = sorted(os.path.basename(f)[:-5] for f in glob.glob(f'{A}/blockstates/*.json'))
tex = {b: t for b in every if (t := textures(b))}
def colour(t):
    p = np.asarray(Image.open(f"{A}/textures/{t['north'].replace('minecraft:', '')}.png").convert('RGBA'), float)[:16, :16]
    w = p[..., 3:]; return (p[..., :3] * w).sum((0, 1)) / max(w.sum(), 1)
# The support pillars have a model and a picture of their own (pack/assets/boomcity). All of them break into the same steel.
PILLAR, PILLARS = 'iron_pillar', ('light_gray_glazed_terracotta', 'gray_glazed_terracotta', 'cyan_glazed_terracotta', 'brown_glazed_terracotta', 'chiseled_tuff_bricks')
own = [b for b in tex if b in KEEP or not any(s in b for s in SKIP) and not (b.endswith('_wood') or b.endswith('_hyphae'))]
col = {b: colour(t) for b, t in tex.items()}
lines = []
for b in tex:
    if 'glass' in b or 'leaves' in b or b in ('spawner', 'barrier', 'bedrock') or 'command' in b or 'structure' in b: continue
    m = b if b in own else next((x for x in (b.replace('waxed_', ''), b.replace('infested_', ''), b.replace('_wood', '_log'), b.replace('_hyphae', '_stem')) if x in own and x != b), None)
    for end in ('_concrete_powder', '_glazed_terracotta'):
        if not m and b.endswith(end): m = b.replace(end, '_concrete')
    if b.endswith('_planks') and not m: m = min((o for o in own if o.endswith('_planks')), key=lambda o: ((col[o] - col[b]) ** 2).sum())
    m = m or min((o for o in own if not o.endswith('_log')), key=lambda o: ((col[o] - col[b]) ** 2).sum())
    if b not in PILLARS: lines.append(f'{b} {m}')
lines += [f'{b} {PILLAR}' for b in PILLARS]
def picture(of):
    space, path = of.split(':') if ':' in of else ('minecraft', of)
    return f'{A}/textures/{path}.png' if space == 'minecraft' else f'{OUT}/assets/{space}/textures/{path}.png'
def inside(name, of):
    """Every voxel inside has one plain colour close to the middle colour of the block. These are own drawings, not Minecraft textures."""
    p = np.asarray(Image.open(picture(of)).convert('RGBA'), float)[:16, :16]
    p = p[p[..., 3] > 0][:, :3]; r = np.random.default_rng(sum(name.encode()))
    rough = np.clip(p.mean(1).std() / 128, .035, .1)
    v = 1.04 + rough * (r.standard_normal((G, G)).clip(-1.6, 1.6) * .8 + (r.random((G, G)) < .12) * -1.2)
    # A thin dark line around each voxel, so that a big flat side still shows its small voxels.
    line = np.ones((16 // G,)*2); line[-1] = line[:, -1] = .84; line[0, :-1] = line[1:-1, 0] = 1.05
    img = np.clip(np.kron(p.mean(0) * v[..., None], np.ones((16 // G, 16 // G, 1))) * np.tile(line, (G, G))[..., None], 0, 255).astype(np.uint8)
    path = f'{OUT}/assets/boom/textures/block/{name}.png'; os.makedirs(os.path.dirname(path), exist_ok=True); Image.fromarray(img).save(path)
    return f'boom:block/{name}'
tex[PILLAR] = dict.fromkeys(('down', 'up', 'north', 'south', 'east', 'west'), 'boomcity:block/iron_pillar'); own.append(PILLAR)
for b in own:
    t = dict(tex[b]); t['in'] = t['down'] if tex[b]['down'] != tex[b]['up'] or b.endswith('_log') or b.endswith('_stem') else t['north']; t['in'] = inside(b, t['in']); t['particle'] = t['north']
    for i in range(len(shapes)): put(f'assets/boom/models/{b}/{i}.json', {'parent': f'boom:s/{i}', 'textures': t})
    put(f'assets/boom/items/{b}.json', {'model': {'type': 'range_dispatch', 'property': 'custom_model_data', 'index': 0,
        'entries': [{'threshold': i, 'model': {'type': 'model', 'model': f'boom:{b}/{i}', 'tints': TINT}} for i in range(len(shapes))],
        'fallback': {'type': 'model', 'model': f'boom:{b}/0', 'tints': TINT}}})
if not os.path.exists(f'{OUT}/pack.mcmeta'): put('pack.mcmeta', {'pack': {'description': 'BoomCity voxels', 'min_format': 75, 'max_format': 999}})
os.makedirs(RES, exist_ok=True)
open(f'{RES}/materials.txt', 'w').write('\n'.join(lines) + '\n')
with open(f'{RES}/shapes.txt', 'w') as f:
    # Where every kind ends: shapes by corners, by kept sides, by hammer pit, loose pieces, the 32 voxels of a whole block. Then the key of each shape, and the size of each loose piece.
    f.write(f'{CORNERS} {CORES} {SOLID} {LOOSE} {len(shapes)}\n')
    for i in range(SOLID): f.write(f'{keys[i]}\n')
    for i in range(SOLID, LOOSE): f.write(' '.join(str(n / G) for n in boxes[i]) + '\n')
print(' '.join(own)); print(len(own), 'materials,', len(lines), 'blocks,', len(own) * len(shapes), 'models,', len(own) * sum(quads), 'quads in memory')
# Which voxels every cut shape still has, bit = x + 4 z + 16 y, so that loose pieces lie on what is really there. Only the plugin needs it.
with open(f'{RES}/masks.txt', 'w') as f:
    for m in shapes[:SOLID]: f.write('%016x\n' % sum(1 << int(x + G * z + G * G * y) for x, y, z in np.argwhere(m)))
# The server compares this with its plugin, so players never get a pack that does not fit.
shutil.copy(f'{RES}/shapes.txt', f'{OUT}/assets/boom/shapes.txt')
