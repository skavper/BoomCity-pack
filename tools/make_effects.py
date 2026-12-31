"""Makes the retextured particles in pack/assets/boomfx: flying rubble and voxel bits.   usage: python3 tools/make_effects.py
The rubble is the lava particle of the game, so it also looks like this where real lava or a campfire spits.
The bits are the particles of an eaten item, with an item of our own, so nothing of the game looks different."""
import json, os, shutil
import numpy as np
from PIL import Image
pack = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'pack', 'assets')
fx = os.path.join(pack, 'boomfx')
shutil.rmtree(fx, ignore_errors=True)
def put(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True); json.dump(data, open(path, 'w'), separators=(',', ':'))
# Lumps of 4 x 4 voxels, burnt, light from above, and a few voxels still glow.
rng = np.random.default_rng(64)
SHAPES = ['.##.####.####.#.', '###.####.###..#.', '.#..###.######.#', '##..###..###..#.', '.##..#######.##.', '..#..####.##.#..', '.##..##.........', '#...##...#......']
STONE = [(92, 88, 84), (74, 70, 68), (108, 78, 64), (84, 80, 78), (58, 54, 54), (100, 94, 86), (70, 62, 58), (96, 84, 72)]
for i, (s, c) in enumerate(zip(SHAPES, STONE)):
    m = np.array([a == '#' for a in s]).reshape(4, 4); img = np.zeros((16, 16, 4), np.uint8)
    for y in range(4):
        for x in range(4):
            if not m[y, x]: continue
            top = y == 0 or not m[y - 1, x]; hot = rng.random() < .08
            col = np.array((255, 146, 40) if hot else c, float) * (1 if hot else rng.uniform(.9, 1.4))
            cell = np.tile(col, (4, 4, 1))
            if not hot:
                if top: cell[0] *= 1.3
                cell[3] *= .72; cell[:, 3] *= .82
            img[y*4:y*4+4, x*4:x*4+4, :3] = np.clip(cell, 0, 255); img[y*4:y*4+4, x*4:x*4+4, 3] = 255
    p = f'{fx}/textures/particle/rubble_{i}.png'; os.makedirs(os.path.dirname(p), exist_ok=True); Image.fromarray(img).save(p)
put(f'{pack}/minecraft/particles/lava.json', {'textures': [f'boomfx:rubble_{i}' for i in range(len(SHAPES))]})
# Soot that lies over a whole block: 4 strengths, 3 pictures of each. Black dots of one pixel, thicker for a stronger burn.
for level, cover in enumerate((.26, .47, .66, .82)):
    for v in range(3):
        lump = np.kron(rng.random((4, 4)), np.ones((4, 4))); fine = rng.random((16, 16))
        a = np.clip(cover + (lump - .5) * .28 + (fine - .5) * .3, 0.02, .94)
        grey = np.where(rng.random((16, 16)) < .06, 62, 14)          # a few flakes of ash
        img = np.dstack([grey, grey * .95, grey * .9, a * 255]).astype(np.uint8)
        p = f'{fx}/textures/block/soot_{level}_{v}.png'; os.makedirs(os.path.dirname(p), exist_ok=True); Image.fromarray(img).save(p)
        put(f'{fx}/models/soot/{level}_{v}.json', {'textures': {'a': f'boomfx:block/soot_{level}_{v}', 'particle': '#a'}, 'elements': [
            {'from': [0, 0, 0], 'to': [16, 16, 16], 'faces': {n: {'texture': '#a'} for n in ('up', 'down', 'north', 'south', 'east', 'west')}}]})
        put(f'{fx}/items/soot/{level}_{v}.json', {'model': {'type': 'model', 'model': f'boomfx:soot/{level}_{v}'}})
# Pieces of wall: several blocks in one model, each with its own full picture, so a big fall needs fewer moving things.
# tools/walls.json says which textures a block has: down, up, north, south, east, west.
walls = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'walls.json')))
SIDES = ('down', 'up', 'north', 'south', 'east', 'west')
BOXES = [(3,3,1), (3,1,3), (1,3,3), (2,2,2), (2,2,1), (2,1,2), (1,2,2), (3,1,1), (1,3,1), (1,1,3), (2,1,1), (1,2,1), (1,1,2)]
for w, h, d in BOXES:
    n, o = (w, h, d), [8 - 8 * v for v in (w, h, d)]; parts = []
    for axis, low, high in ((1, 'down', 'up'), (2, 'north', 'south'), (0, 'west', 'east')):
        a, b = [i for i in range(3) if i != axis]
        for i in range(n[a]):
            for j in range(n[b]):
                for side, at in ((low, 0), (high, n[axis])):
                    lo = [0] * 3; lo[axis] = o[axis] + 16 * at; lo[a] = o[a] + 16 * i; lo[b] = o[b] + 16 * j
                    hi = list(lo); hi[a] += 16; hi[b] += 16
                    parts.append({'from': lo, 'to': hi, 'faces': {side: {'texture': '#' + side, 'uv': [0, 0, 16, 16]}}})
    put(f'{fx}/models/box/{w}{h}{d}.json', {'gui_light': 'side', 'elements': parts})
for b, t in walls.items():
    tex = {s: 'minecraft:block/' + x for s, x in zip(SIDES, t)}; tex['particle'] = tex['north']
    for w, h, d in BOXES: put(f'{fx}/models/wall/{b}/{w}{h}{d}.json', {'parent': f'boomfx:box/{w}{h}{d}', 'textures': tex})
    model = lambda i: {'type': 'model', 'model': f'boomfx:wall/{b}/%d%d%d' % BOXES[i]}
    put(f'{fx}/items/wall/{b}.json', {'model': {'type': 'range_dispatch', 'property': 'custom_model_data', 'index': 0,
        'entries': [{'threshold': i, 'model': model(i)} for i in range(len(BOXES))], 'fallback': model(0)}})
mats = sorted(f[:-5] for f in os.listdir(f'{pack}/boom/items'))
for b in mats:
    t = f'boom:block/{b}'
    put(f'{fx}/models/bits/{b}.json', {'textures': {'particle': t}})
    put(f'{fx}/items/bits/{b}.json', {'model': {'type': 'model', 'model': f'boomfx:bits/{b}'}})
print(len(mats), 'materials,', len(SHAPES), 'lumps')
