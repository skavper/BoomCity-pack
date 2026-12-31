"""Makes the picture of the city behind the menu, from the map itself and Minecraft's own textures (downloaded once, not kept in this repo).
usage: python3 picture.py path/to/BoomCity/server/maps/boom_city.schem"""
import os,subprocess,sys,tempfile
import numpy as np
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); TMP=os.path.join(tempfile.gettempdir(),'boomcity_city'); os.makedirs(TMP,exist_ok=True)
EYE,LOOK,VIEW,SUN,HAZE=(150,74,178),(66,41,62),36,(.75,.40,.5),.0011        # the BOOM CITY sign, at sunset
SKY=[(0,'1b1740'),(.16,'43265f'),(.30,'a8476a'),(.42,'ff9a56'),(.55,'ffd08a'),(1,'ffd08a')]
SIZES={'s':(640,376),'m':(960,574),'l':(1280,754),'h':(1536,898)}
if __name__=='__main__':
    ray,scene=f'{TMP}/ray',f'{TMP}/scene.bin'
    subprocess.run(['cc','-O3','-fopenmp','-o',ray,f'{HERE}/ray.c','-lm'],check=True,stderr=subprocess.DEVNULL)
    subprocess.run([sys.executable,f'{HERE}/fetch.py',sys.argv[1],scene,f'{TMP}/vanilla/'],check=True)
    for n,(w,h) in SIZES.items():
        subprocess.run([ray,scene,f'{TMP}/o',*map(str,(w,h,4,*EYE,*LOOK,VIEW,*SUN,HAZE))],check=True)
        c=Image.fromarray(np.fromfile(f'{TMP}/o','uint8').reshape(h,w,4),'RGBA'); y=np.linspace(0,1,h)
        rgb=np.stack([np.interp(y,[a for a,_ in SKY],[int(b[i:i+2],16) for _,b in SKY]) for i in(0,2,4)],-1)
        sky=Image.fromarray(np.dstack([np.repeat(rgb[:,None],w,1),np.full((h,w),255)]).round().astype('uint8'),'RGBA'); sky.alpha_composite(c)
        sky.convert('RGB').save(f'{HERE}/{n}.png',optimize=True); print(n,w,h)
