"""Makes the voxel shapes, the resource pack and the lists the plugin needs.
usage: make_pack.py ASSETS_DIR OUT_PACK_DIR RESOURCES_DIR   (ASSETS_DIR holds blockstates, models and textures)"""
import json, os, sys, glob, shutil
import numpy as np
from PIL import Image
A, OUT, RES = sys.argv[1:4]
G = 8                                   # voxels along one side of a block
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
def dist(gone):
    best = np.full((G,)*3, 9.)
    for g in gone:
        q = [np.maximum(np.maximum(lo - v, v - lo - 1), 0) for v, lo in zip((X, Y, Z), g)]
        best = np.minimum(best, np.sqrt(sum(v * v for v in q)))
    return best
def noise():
    """Lumps of about three voxels, with single voxels on top."""
    k = rng.random((5, 5, 5)); t = c * 4; i = t.astype(int); f = t - i; f = f * f * (3 - 2 * f)
    r = k
    for ax in range(3):
        a = np.take(r, i, axis=ax); b = np.take(r, i + 1, axis=ax)
        s = [1, 1, 1]; s[ax] = G; r = a + (b - a) * f.reshape(s)
    return (r - .5) * 1.5 + (rng.random((G,)*3) - .5) * .12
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
shapes = []
def cut(gone, depth, n=1):
    d = dist(gone)
    for _ in range(n):
        for _try in range(50):
            m = biggest(d > depth + noise() * .55)
            if .22 * G**3 < m.sum() < .95 * G**3: break
        else: raise SystemExit('no shape for %s' % (gone,))
        shapes.append(m)
cut({N}, .16, 2); cut({N}, .32, 2); cut({N}, .5)
cut(hull(N, W), .15, 2); cut(hull(N, W), .3)
cut(hull(N, S), .16, 2); cut(hull(N, W, S), .14, 2); cut(hull(N, W, S, E), .13)
cut({U}, .18, 2); cut({U}, .42); cut({D}, .18, 2); cut({D}, .42)
cut(hull(U, N), .2, 2); cut(hull(D, N), .2, 2)
cut(hull(U, N, W), .16); cut(hull(D, N, W), .16); cut(hull(U, N, S), .15); cut(hull(D, N, S), .15); cut(hull(U, D), .15)
cut({add(N, W)}, .38); cut({add(N, U)}, .38); cut({add(N, D)}, .38); cut({add(N, W, U)}, .45); cut({add(N, W, D)}, .45)
SOLID = len(shapes)
# Loose pieces that fly: small lumps around the middle of the block.
ball = np.sqrt((X-.5)**2 + (Y-.5)**2 + (Z-.5)**2)
for r in (.13, .17, .2, .24, .2):
    m = biggest(ball * (1 + (rng.random((G,)*3) - .5) * .9) < r); shapes.append(m)
def faces(m):
    """Exposed voxel sides, joined into as few rectangles as possible."""
    out = []
    for ax, sign, name in ((0,1,'east'),(0,-1,'west'),(1,1,'up'),(1,-1,'down'),(2,1,'south'),(2,-1,'north')):
        for k in range(G):
            layer = np.take(m, k, ax)
            nk = k + sign
            see = layer & ~np.take(m, nk, ax) if 0 <= nk < G else layer.copy()
            edge = not 0 <= nk < G
            see = see.copy()
            for i in range(G):
                j = 0
                while j < G:
                    if not see[i, j]: j += 1; continue
                    w = 1
                    while j + w < G and see[i, j + w]: w += 1
                    h = 1
                    while i + h < G and see[i + h, j:j + w].all(): h += 1
                    see[i:i + h, j:j + w] = False
                    lo, hi = [0]*3, [0]*3; o = [a for a in range(3) if a != ax]
                    lo[ax] = hi[ax] = k + (sign > 0)
                    lo[o[0]], hi[o[0]], lo[o[1]], hi[o[1]] = i, i + h, j, j + w
                    out.append((lo, hi, name, edge)); j += w
    return out
q = 16 // G
shutil.rmtree(OUT, ignore_errors=True)
def put(path, data):
    path = os.path.join(OUT, path); os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(data, open(path, 'w'), separators=(',', ':'))
quads = []
for i, m in enumerate(shapes):
    f = faces(m); quads.append(len(f))
    put(f'assets/boom/models/s/{i}.json', {'gui_light': 'side', 'elements': [
        {'from': [v*q for v in lo], 'to': [v*q for v in hi], 'faces': {n: {'texture': '#' + n if edge else '#in'}}} for lo, hi, n, edge in f]})
print(SOLID, 'cuts,', len(shapes) - SOLID, 'loose; filled', [round(m.mean(), 2) for m in shapes], 'quads', quads, 'mean', sum(quads) / len(quads))
# ---- materials ----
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
        'concrete_powder', 'wool', 'cracked_', 'chiseled_', 'exposed_', 'weathered_', 'cut_red', 'smooth_red', 'red_sand', 'cinnabar', 'sulfur', 'soulshale',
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
own = [b for b in tex if b in KEEP or not any(s in b for s in SKIP) and not (b.endswith('_wood') or b.endswith('_hyphae'))]
col = {b: colour(t) for b, t in tex.items()}
lines = []
for b in tex:
    if 'glass' in b or 'leaves' in b or b in ('spawner', 'barrier', 'bedrock') or 'command' in b or 'structure' in b: continue
    m = b if b in own else next((x for x in (b.replace('waxed_', ''), b.replace('infested_', ''), b.replace('_wood', '_log'), b.replace('_hyphae', '_stem')) if x in own and x != b), None)
    for end in ('_wool', '_concrete_powder', '_glazed_terracotta'):
        if not m and b.endswith(end): m = b.replace(end, '_concrete')
    if b.endswith('_planks') and not m: m = min((o for o in own if o.endswith('_planks')), key=lambda o: ((col[o] - col[b]) ** 2).sum())
    m = m or min((o for o in own if not o.endswith('_log')), key=lambda o: ((col[o] - col[b]) ** 2).sum())
    lines.append(f'{b} {m}')
for b in own:
    t = dict(tex[b]); t['in'] = t['down'] if tex[b]['down'] != tex[b]['up'] or b.endswith('_log') or b.endswith('_stem') else t['north']; t['particle'] = t['north']
    for i in range(len(shapes)): put(f'assets/boom/models/{b}/{i}.json', {'parent': f'boom:s/{i}', 'textures': t})
    put(f'assets/boom/items/{b}.json', {'model': {'type': 'range_dispatch', 'property': 'custom_model_data', 'index': 0,
        'entries': [{'threshold': i, 'model': {'type': 'model', 'model': f'boom:{b}/{i}'}} for i in range(len(shapes))],
        'fallback': {'type': 'model', 'model': f'boom:{b}/0'}}})
put('pack.mcmeta', {'pack': {'description': 'BoomCity voxels', 'min_format': 75, 'max_format': 999, 'pack_format': 88, 'supported_formats': [75, 999]}})
os.makedirs(RES, exist_ok=True)
open(f'{RES}/materials.txt', 'w').write('\n'.join(lines) + '\n')
with open(f'{RES}/shapes.txt', 'w') as f:
    f.write(f'{SOLID}\n')
    for m in shapes:                    # one number for each layer from the bottom, bit = x + 8 z
        f.write(' '.join(format(sum(1 << (x + 8*z) for x in range(G) for z in range(G) if m[x, y, z]), 'x') for y in range(G)) + '\n')
print(' '.join(own)); print(len(own), 'materials,', len(lines), 'blocks,', len(own) * len(shapes), 'models,', len(own) * sum(quads), 'quads in memory')
