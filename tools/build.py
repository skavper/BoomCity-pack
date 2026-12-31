"""Checks the pack and makes BoomCity-pack.zip and BoomCity-pack.sha1.   usage: python3 tools/build.py"""
import hashlib, json, os, sys, zipfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pack, bad, files = os.path.join(root, 'pack'), [], []
for folder, _, names in os.walk(pack):
    for n in names: files.append(os.path.relpath(os.path.join(folder, n), pack).replace(os.sep, '/'))
for f in files:
    if f != f.lower() or ' ' in f: bad.append(f'{f}: use small letters and no spaces')
    if f.endswith(('.json', '.mcmeta')):
        try: json.load(open(os.path.join(pack, f), encoding='utf-8'))
        except ValueError as e: bad.append(f'{f}: {e}')
if bad: sys.exit('The pack has mistakes:\n' + '\n'.join(bad))
out = os.path.join(root, 'BoomCity-pack.zip')
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for f in sorted(files):                 # fixed order and date, so the same files always give the same sha1
        info = zipfile.ZipInfo(f, (2026, 1, 1, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED; info.create_system = 3
        z.writestr(info, open(os.path.join(pack, f), 'rb').read(), compresslevel=9)
sha = hashlib.sha1(open(out, 'rb').read()).hexdigest()
open(os.path.join(root, 'BoomCity-pack.sha1'), 'w', newline='\n').write(sha + '\n')
print(len(files), 'files,', os.path.getsize(out) // 1024, 'KB, sha1', sha)
