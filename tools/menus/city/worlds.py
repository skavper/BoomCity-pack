"""Makes the pictures of the worlds on the play page (worlds/<name>.png), from the maps and Minecraft's own textures, like picture.py.
usage: python3 worlds.py MAPS_FOLDER [name]     MAPS_FOLDER holds <name>.schem. A generated city has no file: make one first, see cities/README.md in BoomCity.
   metro is java dev/kacper/cities/Main.java ../resources/city.kit 7 400 metro.schem
A new world: a line in VIEWS, run this, then menu.py and tools/build.py, and a line under worlds in the config.yml of BoomLobby."""
import os,subprocess,sys
import numpy as np
from PIL import Image
from picture import HERE,TMP
# name: where the eye is, what it looks at, how wide, where the sun is, haze, and the colours of the sky from top to bottom
VIEWS={
 'broken_city':((215,75,245),(72,12,85),32,(.75,.60,.5),.0008,('5f8fc4','a9c6dc')),
 'boom_city':((165,82,205),(66,42,62),32,(.75,.40,.5),.0011,('43265f','a8476a','ff9a56')),
 'metro':((560,120,560),(180,48,180),32,(.75,.60,.5),.0008,('2f6fc0','8cc4ee'))}
W,H=1460,336        # 304 x 70 of the page, at the biggest size
if __name__=='__main__':
    ray=f'{TMP}/ray'; subprocess.run(['cc','-O3','-fopenmp','-o',ray,f'{HERE}/ray.c','-lm'],check=True,stderr=subprocess.DEVNULL); os.makedirs(f'{HERE}/worlds',exist_ok=True)
    for n,(eye,look,view,sun,haze,sky) in VIEWS.items():
        if n not in(sys.argv[2:] or VIEWS): continue
        subprocess.run([sys.executable,f'{HERE}/fetch.py',f'{sys.argv[1]}/{n}.schem',f'{TMP}/{n}.bin',f'{TMP}/vanilla/'],check=True)
        subprocess.run([ray,f'{TMP}/{n}.bin',f'{TMP}/o',*map(str,(W,H,4,*eye,*look,view,*sun,haze))],check=True)
        c=Image.fromarray(np.fromfile(f'{TMP}/o','uint8').reshape(H,W,4),'RGBA'); y=np.linspace(0,1,H); at=np.linspace(0,.8,len(sky))
        rgb=np.stack([np.interp(y,at,[int(b[i:i+2],16) for b in sky]) for i in(0,2,4)],-1)
        s=Image.fromarray(np.dstack([np.repeat(rgb[:,None],W,1),np.full((H,W),255)]).round().astype('uint8'),'RGBA'); s.alpha_composite(c)
        s.convert('RGB').save(f'{HERE}/worlds/{n}.png',optimize=True); print(n)
