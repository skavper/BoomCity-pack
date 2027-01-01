"""Checks the pack and makes the three finished zips with their .sha1 files.   usage: python3 tools/build.py   (needs Pillow and numpy)

BoomCity-voxels.zip has the pieces of broken blocks (assets/boom), BoomCity-pack.zip all the rest. BoomCity-menus.zip has the plain menus
(tools/menus), which are only for games that skip our shaders: BoomVoxels sends that one only to the players who need it. Players only
download the ones that changed, so what is big and rarely changes stands alone. See pack_small.py for the reasons.
"""
import hashlib, json, os, sys, zipfile
import pack_small
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pack = os.path.join(root, 'pack')


def write(name, files):
    out = os.path.join(root, name + '.zip')
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(files):             # fixed order and date, so the same files always give the same sha1
            info = zipfile.ZipInfo(f, (2026, 1, 1, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED; info.create_system = 3
            z.writestr(info, files[f], compresslevel=9)
    sha = hashlib.sha1(open(out, 'rb').read()).hexdigest()
    open(os.path.join(root, name + '.sha1'), 'w', newline='\n').write(sha + '\n')
    print(f'{name}.zip:', len(files), 'files,', os.path.getsize(out) // 1024, 'KB, sha1', sha)


def main():
    files, bad = {}, []
    for folder, _, names in os.walk(pack):
        for n in names:
            f = os.path.relpath(os.path.join(folder, n), pack).replace(os.sep, '/')
            files[f] = open(os.path.join(pack, f), 'rb').read()
            if f != f.lower() or ' ' in f: bad.append(f'{f}: use small letters and no spaces')
            if f.endswith(('.json', '.mcmeta')):
                try: json.loads(files[f].decode('utf-8'))
                except ValueError as e: bad.append(f'{f}: {e}')
    if bad: sys.exit('The pack has mistakes:\n' + '\n'.join(bad))
    voxels = {f: b for f, b in files.items() if f.startswith('assets/boom/')}
    meta = json.loads(files['pack.mcmeta'])
    voxels['pack.mcmeta'] = json.dumps({'pack': {**meta['pack'], 'description': 'BoomCity voxel pieces'}}).encode()
    write('BoomCity-voxels', pack_small.small(voxels))
    rest = {f: b for f, b in files.items() if not f.startswith('assets/boom/')}
    menus, rest = pack_small.plain_menus(rest)
    menus['pack.mcmeta'] = json.dumps({'pack': {**meta['pack'], 'description': 'BoomCity menus'}}).encode()
    write('BoomCity-menus', pack_small.small(menus))
    rest = pack_small.small(rest)
    write('BoomCity-pack', rest)
    print('Fonts that everybody loads:', round(pack_small.font_pixels(rest) / 1e6), 'million pixels. More is slower: see rule 5 in pack_small.py')


if __name__ == '__main__': main()
