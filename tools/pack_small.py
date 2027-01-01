"""Makes the finished pack small and quick to load. build.py calls it; the files in pack/ stay as they are, and nothing looks different.

Why: for every kind of file, every folder of assets/ and every overlay, the game walks through ALL names in the zip. With 23,500 files,
9 folders and 4 overlays that was more than half of the loading time. So here:
1. The overlays of one Minecraft version become one, and files that are the same in all of them go in assets/ once.
2. Pictures of fonts with the same size and the same place on the line are joined into one big picture.
3. build.py puts the voxel pieces, which are most of the files, in a zip of their own. The plain menus are another one. They are more than half of the
   download, but only for games that skip our shaders, so nobody else gets them.
4. JSON has no spaces, and PNG files are packed better, with exactly the same pixels.
5. What a new thing costs: every letter with a picture ("provider" in a font) reads its whole picture again, and the game keeps it in memory.
   So no second letter with the same picture, height and place, and no copies of big pictures for every size of window when one will do.
   The pictures that the shader draws may be 256 x 256 in pack/: here they get as small as what is in them (smaller_marks).
   Ten small pictures are slower than one sheet, and a file costs time for its name alone.
"""
import collections, hashlib, io, json, re
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image


def crunch(raw):
    """The same picture in fewer bytes, or the bytes as they were."""
    im = Image.open(io.BytesIO(raw)); im.load()
    if im.format != 'PNG' or im.mode not in ('RGBA', 'RGB', 'P', 'L', 'LA', '1'): return raw
    return save(np.asarray(im.convert('RGBA')), raw)


def save(px, best=None):
    h, w = px.shape[:2]
    ways = [Image.fromarray(px, 'RGBA')]
    if (px[..., 3] == 255).all(): ways.append(Image.fromarray(px[..., :3].copy(), 'RGB'))
    colours, at = np.unique(px.reshape(-1, 4).copy().view('<u4').ravel(), return_inverse=True)
    if len(colours) <= 256:
        rgba = colours.view('u1').reshape(-1, 4)
        order = np.argsort(rgba[:, 3], kind='stable')       # see-through ones first, so the list of them is short
        place = np.empty(len(order), 'u1'); place[order] = np.arange(len(order))
        p = Image.fromarray(place[at.reshape(-1)].reshape(h, w), 'P'); p.putpalette(rgba[order, :3].tobytes())
        clear = rgba[order, 3]; clear = clear[:int((clear < 255).sum())]
        if len(clear): p.info['transparency'] = clear.tobytes()
        ways.append(p)
    for im in ways:
        out = io.BytesIO(); im.save(out, 'PNG', optimize=True, **({'transparency': im.info['transparency']} if 'transparency' in im.info else {}))
        if best is None or out.tell() < len(best):
            if not (np.asarray(Image.open(io.BytesIO(out.getvalue())).convert('RGBA')) == px).all(): continue
            best = out.getvalue()
    return best


def one_overlay(files):
    """files: name -> bytes of pack/. The game looks at every overlay that fits, the last one in the list wins."""
    meta = json.loads(files['pack.mcmeta']); entries = meta.get('overlays', {}).get('entries', [])
    if not entries: return files
    low, high = meta['pack']['min_format'], meta['pack']['max_format']
    dirs = {e['directory'] for e in entries}
    base = {f: b for f, b in files.items() if f.split('/')[0] not in dirs}
    edges = sorted({low, high + 1} | {e['min_format'] for e in entries} | {e['max_format'] + 1 for e in entries})
    spans = []                                              # (from, to, what this version sees)
    for a, b in zip(edges, edges[1:]):
        if a < low or b > high + 1: continue
        sees = dict(base)
        for e in entries:
            if e['min_format'] <= a and b - 1 <= e['max_format']:
                cut = len(e['directory']) + 1
                sees.update({f[cut:]: x for f, x in files.items() if f.startswith(e['directory'] + '/')})
        spans.append((a, b - 1, sees))
    main = [s for s in spans if s[2].keys() != base.keys()] or spans     # the versions with overlays are the ones people play
    out = {'pack.mcmeta': b''}
    for f in base:
        if f == 'pack.mcmeta': continue
        out[f] = collections.Counter(s[2][f] for s in main).most_common(1)[0][0]
    listed, known = [], {}
    for a, b, sees in spans:
        own = {f: x for f, x in sees.items() if f != 'pack.mcmeta' and out.get(f) != x}
        if not own: continue
        key = hashlib.sha1(repr(sorted((f, hashlib.sha1(x).digest()) for f, x in own.items())).encode()).digest()
        name = known.setdefault(key, f'v{a}')
        out.update({f'{name}/{f}': x for f, x in own.items()})
        listed.append({'directory': name, 'min_format': a, 'max_format': b})
    meta['overlays']['entries'] = listed
    out['pack.mcmeta'] = json.dumps(meta).encode()
    return out


def texture(name):
    space, path = name.split(':', 1) if ':' in name else ('minecraft', name)
    return f'assets/{space}/textures/{path}'


MARK = (78, 29, 176, 255)


def smaller_marks(files):
    """The pictures that the shader draws (tools/citymenu/menu.glsl) are 256 x 256 with a secret pixel in the last corner, and mostly empty. The game reads
    each one again for every letter that has it, so here they get as small as what is in them: everything until the last row with something in it, and the last two
    rows, in a square of n x n. The alpha of the pixel beside the secret one says n - 1. menuTexel in the shader finds every pixel again."""
    fonts = [json.loads(b) for f, b in files.items() if f.split('/')[2:3] == ['font'] and f.endswith('.json')]
    shared = {texture(p['file']) for j in fonts for p in j['providers'] if p['type'] == 'bitmap' and (len(p['chars']) > 1 or len(p['chars'][0]) > 1)}
    for f, b in files.items():
        if '/textures/font/' not in f or not f.endswith('.png') or f in shared: continue
        im = Image.open(io.BytesIO(b))
        if im.size != (256, 256): continue
        px = np.asarray(im.convert('RGBA')); new = shrink(px)
        if new is not None: files[f] = save(new)
    return files


def shrink(px):
    """The smaller picture, or None when it has to stay as it is."""
    flat = px.reshape(-1, 4)
    if tuple(flat[-1]) != MARK or flat[-2, 3] != 255: return None
    faint = (flat[:, :3] == 255).all(1) & (flat[:, 3] > 0) & (flat[:, 3] < 30)
    if faint.any(): return None                             # for games without our shaders too, like the first button of the menu
    there = np.flatnonzero(flat.any(1) & ~(flat == (255, 255, 255, 0)).all(1)); head, tail = there[there < 65024], there[there >= 65024]
    head = (head[-1] // 256 + 1) * 256 + 1024 if len(head) else 0         # with four empty rows, so nobody who looks a bit below a word sees the last rows
    tail = 65536 - tail[0]; tail = 512 if tail > 256 else 256 if tail > 4 else 4
    n = -(-int(np.ceil(np.sqrt(head + tail))) // 16) * 16
    if n >= 256: return None
    out = np.zeros((n * n, 4), 'u1'); head = min(head, 65024); out[:head] = flat[:head]; out[n * n - tail:] = flat[65536 - tail:]; out[-2, 3] = n - 1
    assert not any(tuple(out[(k - 1) * n + k - 1]) == MARK for k in range(16, n, 16)), 'a pixel looks like the secret one'
    return out.reshape(n, n, 4)


def join_fonts(files):
    """Every picture of a font is read again for every font that has it. One big picture instead of 20 small ones is 19 files less each time."""
    fonts = {f: json.loads(b) for f, b in files.items() if f.startswith('assets/') and f.split('/')[2] == 'font' and f.endswith('.json')}
    over = {f.split('/', 1)[1] for f in files if not f.startswith('assets/') and '/' in f}
    used, stay = collections.defaultdict(set), set()
    for f, j in fonts.items():
        letters = collections.Counter(c for p in j['providers'] for row in p.get('chars', []) for c in row if c != '\0')
        letters.update(c for p in j['providers'] for c in p.get('advances', {}))
        for p in j['providers']:
            if p['type'] != 'bitmap': continue
            t = texture(p['file'])
            alone = len(p['chars']) == 1 and len(p['chars'][0]) == 1 and letters[p['chars'][0][0]] == 1 and not p.keys() - {'type', 'file', 'height', 'ascent', 'chars'}
            if alone and t in files and t not in over and f not in over: used[t].add((f, p.get('height', 8), p['ascent']))
            else: stay.add(t)
    # Pictures that something else than a font uses, as a sprite for example, are not in a font folder.
    groups = collections.defaultdict(list)
    for t, where in used.items():
        if t in stay or '/textures/font/' not in t or t + '.mcmeta' in files: continue
        px = np.asarray(Image.open(io.BytesIO(files[t])).convert('RGBA'))
        groups[frozenset(where), px.shape].append((t, px))
    place = {}
    for (where, (h, w, _)), g in sorted(groups.items(), key=lambda x: min(t for t, _ in x[1])):
        if len(g) < 2 or w > 256 or h > 256: continue
        g.sort(key=lambda x: x[0])
        across = max(1, min(len(g), 1024 // w)); most = across * max(1, 1024 // h)
        for i in range(0, len(g), most):
            part = g[i:i + most]
            if len(part) < 2: continue
            cols = min(across, len(part)); rows = -(-len(part) // cols)
            sheet = np.zeros((rows * h, cols * w, 4), 'u1')
            for n, (_, px) in enumerate(part): sheet[n // cols * h:(n // cols + 1) * h, n % cols * w:(n % cols + 1) * w] = px
            raw = save(sheet)
            if len(raw) > 1.03 * sum(len(files[t]) + 200 for t, _ in part): continue      # photos with their own 256 colours stay alone
            first = part[0][0].split('/')                   # assets/<space>/textures/font/...
            name = 'font/j/' + hashlib.sha1('\n'.join(t for t, _ in part).encode()).hexdigest()[:10] + '.png'
            for n, (t, _) in enumerate(part): place[t] = (f'{first[1]}:{name}', cols, rows, n)
            files[f'assets/{first[1]}/textures/{name}'] = raw
    for t in place: del files[t]
    for f, j in fonts.items():
        new, sheets = [], {}
        for p in j['providers']:
            at = place.get(texture(p['file'])) if p['type'] == 'bitmap' else None
            if not at: new.append(p); continue
            sheet, cols, rows, n = at; key = (sheet, p.get('height'), p['ascent']); again = 0
            while key + (again,) in sheets and sheets[key + (again,)][n // cols][n % cols] != '\0': again += 1     # one picture for two letters: the second one needs a part of its own
            key += (again,)
            if key not in sheets:
                sheets[key] = [['\0'] * cols for _ in range(rows)]
                new.append({**p, 'file': sheet, 'chars': sheets[key]})
            sheets[key][n // cols][n % cols] = p['chars'][0]
        for p in new:
            if p.get('chars') and isinstance(p['chars'][0], list): p['chars'] = [''.join(r) for r in p['chars']]
        files[f] = json.dumps({**j, 'providers': new}).encode()
    return files


def plain_menus(files):
    """Splits off the fonts of tools/menus with the pictures that only they have. Everybody needs hit, shift and the button for the size of the
    window (fit), so those stay. That button is in the same fonts: the game puts two halves of a font from two packs together again."""
    menus, rest = {}, dict(files)
    for f in files:
        if not re.fullmatch(r'assets/boomcity/font/menus/[a-z]/\w+\.json', f): continue
        j = json.loads(files[f]); own = [p for p in j['providers'] if p.get('file', '').endswith('/fit.png')]; other = [p for p in j['providers'] if p not in own]
        del rest[f]
        if own: rest[f] = json.dumps({'providers': own}).encode()
        if other: menus[f] = json.dumps({'providers': other}).encode()
    used = lambda some: {texture(p['file']) for f, b in some.items() if '/font/' in f and f.endswith('.json') for p in json.loads(b)['providers'] if p['type'] == 'bitmap'}
    # A version with its own copy of a picture keeps the game's order only when both are in the same zip.
    over = {f.split('/', 1)[1] for f in files if not f.startswith('assets/') and '/' in f}
    for f in used(menus) - used(rest) - over:
        if f in rest and '/textures/font/' in f: menus[f] = rest.pop(f)
    return menus, rest


def font_pixels(files):
    """How many pixels the game unpacks for the fonts: every provider reads its whole picture again."""
    n, size = 0, {}
    for f, b in files.items():
        if f.split('/')[2:3] != ['font'] or not f.endswith('.json'): continue
        for p in json.loads(b)['providers']:
            t = texture(p['file']) if p['type'] == 'bitmap' else None
            if t in files:
                if t not in size: size[t] = np.prod(Image.open(io.BytesIO(files[t])).size)
                n += int(size[t])
    return n


SIDES = ('down', 'up', 'north', 'south', 'east', 'west', 'particle')


def short_pieces(files):
    """Most blocks have one picture on all sides. The shape says that once, instead of 7 times in each of the 16,000 pieces."""
    shapes = {f: json.loads(b) for f, b in files.items() if f.startswith('assets/boom/models/s/')}
    if not shapes or any('textures' in j for j in shapes.values()): return files
    pieces = {}
    for f, b in files.items():
        if not f.startswith('assets/boom/models/') or f in shapes: continue
        j = json.loads(b); t = j.get('textures', {})
        if not j.get('parent', '').startswith('boom:s/') or not all(s in t for s in SIDES) or any(v.startswith('#') for v in t.values()): return files
        a = collections.Counter(t[s] for s in SIDES).most_common(1)[0][0]
        pieces[f] = json.dumps({**j, 'textures': {'a': a, **{k: v for k, v in t.items() if k not in SIDES or v != a}}}).encode()
    for f, j in shapes.items(): files[f] = json.dumps({'textures': {s: '#a' for s in SIDES}, **j}).encode()
    files.update(pieces)
    return files


def tidy(item):
    name, raw = item
    if name.endswith('.png'): return name, crunch(raw)
    if name.endswith(('.json', '.mcmeta')): return name, json.dumps(json.loads(raw), separators=(',', ':'), ensure_ascii=False).encode()
    return name, raw


def small(files):
    files = short_pieces(join_fonts(smaller_marks(one_overlay(dict(files)))))
    with ProcessPoolExecutor() as pool: return dict(pool.map(tidy, files.items(), chunksize=64))
