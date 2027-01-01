"""Proves that the finished zips look the same as pack/ in every version: same pixels, letters, models and files.   usage: python3 tools/check_small.py"""
import collections, hashlib, io, json, os, sys, zipfile
import numpy as np
from PIL import Image
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cache = {}


def px(raw):
    k = hashlib.sha1(raw).digest()
    if k not in cache: cache[k] = np.asarray(Image.open(io.BytesIO(raw)).convert('RGBA'))
    return cache[k]


def sees(files, version):
    """What the game reads: assets/, and then every overlay that fits, the last one wins."""
    out = {f: b for f, b in files.items() if f.startswith('assets/')}
    for e in json.loads(files['pack.mcmeta']).get('overlays', {}).get('entries', []):
        if e['min_format'] <= version <= e['max_format']:
            d = e['directory'] + '/'; out.update({f[len(d):]: b for f, b in files.items() if f.startswith(d)})
    return out


def whole(a):
    """A picture that the shader draws, as the shader sees it: the way back from smaller_marks in pack_small.py. Empty is white or black there, which looks the same."""
    n = a.shape[0]; flat = a.reshape(-1, 4)
    if a.shape[1] != n or n % 16 or n > 256 or tuple(flat[-1]) != (78, 29, 176, 255) or flat[-2, 3] != n - 1: return a
    out = np.zeros((65536, 4), 'u1'); tail = min(512, n * n)
    out[:n * n - tail] = flat[:n * n - tail]; out[65536 - tail:] = flat[n * n - tail:]; out[-2, 3] = 255
    out[(out == (255, 255, 255, 0)).all(1)] = 0
    return out.reshape(256, 256, 4)


def letters(files, font, pictures):
    """Every letter of a font: its pixels, its size and its place."""
    out = {}
    for p in json.loads(files[font])['providers']:
        if p['type'] != 'bitmap':
            for c, w in p.get('advances', {}).items(): out.setdefault(c, w)
            continue
        space, path = p['file'].split(':', 1) if ':' in p['file'] else ('minecraft', p['file'])
        name = f'assets/{space}/textures/{path}'; pictures.add(name); rows = p['chars']
        if name not in files:
            for y, r in enumerate(rows):
                for x, c in enumerate(r):
                    if c != '\0': out.setdefault(c, (name, x, y, len(r), len(rows), p.get('height', 8), p['ascent']))
            continue
        a = px(files[name]); h, w = a.shape[0] // len(rows), a.shape[1] // len(rows[0])
        for y, r in enumerate(rows):
            for x, c in enumerate(r):
                if c == '\0' or c in out: continue
                one = whole(np.ascontiguousarray(a[y * h:(y + 1) * h, x * w:(x + 1) * w]))
                out[c] = (*one.shape[:2], hashlib.sha1(one.tobytes()).digest(), p.get('height', 8), p['ascent'])
    return out


def model(files, name, short):
    j = json.loads(files[name]); parent = j.get('parent', '')
    if not short: return j
    t = {}; at = j
    while at is not None:
        for k, v in at.get('textures', {}).items(): t.setdefault(k, v)
        q = at.get('parent', ''); q = f'assets/boom/models/{q[5:]}.json' if q.startswith('boom:') else ''
        at = json.loads(files[q]) if q in files else None
    def real(v):
        while v.startswith('#'): v = t[v[1:]]
        return v
    return {**j, 'textures': {k: real(v) for k, v in t.items() if k != 'a'}}


def same(old, new):
    bad, pics, newpics = [], set(), set()
    fonts = {f for f in old if f.split('/')[2] == 'font' and f.endswith('.json')}
    for f in fonts:
        if f not in new or letters(old, f, pics) != letters(new, f, newpics): bad.append(f)
    for f in old.keys() - fonts:
        a, b = old[f], new.get(f)
        if b is None:
            if f not in pics: bad.append('gone: ' + f)
        elif a == b: pass
        elif f.endswith('.png'):
            one, two = (whole(px(x)) if f in pics else px(x) for x in (a, b))
            if one.shape != two.shape or not (one == two).all(): bad.append(f)
        elif f.startswith('assets/boom/models/s/'):
            j = json.loads(b); j.pop('textures', 0)
            if j != json.loads(a): bad.append(f)
        elif f.startswith('assets/boom/models/'):
            if model(old, f, False) != model(new, f, True): bad.append(f)
        elif not f.endswith(('.json', '.mcmeta')) or json.loads(a) != json.loads(b): bad.append(f)
    bad += ['new: ' + f for f in new.keys() - old.keys() if f not in newpics]
    return bad


def main():
    old = {}
    for d, _, names in os.walk(os.path.join(root, 'pack')):
        for n in names: old[os.path.relpath(os.path.join(d, n), os.path.join(root, 'pack')).replace(os.sep, '/')] = open(os.path.join(d, n), 'rb').read()
    zips = [{n: z.read(n) for n in z.namelist()} for z in (zipfile.ZipFile(os.path.join(root, f'BoomCity-{n}.zip')) for n in ('pack', 'voxels', 'menus'))]
    half = {n for n in zips[2] if n in zips[0] and n.startswith('assets/boomcity/font/menus/')}       # the game puts the halves of a font together
    twice = collections.Counter(n for z in zips for n in z if n != 'pack.mcmeta' and n not in half)
    if max(twice.values()) > 1: sys.exit('A file is in two zips: ' + twice.most_common(1)[0][0])
    edges = {json.loads(old['pack.mcmeta'])['pack']['min_format'], 999} | {v for e in json.loads(old['pack.mcmeta'])['overlays']['entries'] for v in (e['min_format'], e['max_format'], e['max_format'] + 1)}
    wrong = 0
    for v in sorted(edges):
        new = {}
        for z in zips: new.update(sees(z, v))
        for n in half: new[n] = json.dumps({'providers': json.loads(zips[2][n])['providers'] + json.loads(zips[0][n])['providers']})
        bad = same(sees(old, v), new); wrong += len(bad)
        print('pack format', v, 'is the same' if not bad else f'has {len(bad)} differences: {bad[:5]}')
    sys.exit(bool(wrong))


if __name__ == '__main__': main()
