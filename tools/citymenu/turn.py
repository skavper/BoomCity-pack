"""Makes cities/<name>_<number>.png: 48 pictures of a city that turns, each 256 x 256. Under each picture lies how far away everything is, at nearly half
the size, so that the shader can turn it further by itself. That is why it moves smoothly at every frame rate.
usage: python3 turn.py FOLDER      with small.schem, medium.schem ... in it, made with BoomCity's cities/Main.java, sizes as in CITIES"""
import math,os,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image,ImageEnhance
HERE=os.path.dirname(os.path.abspath(__file__)); FETCH=f'{HERE}/../menus/city/fetch.py'
# size of the city, where the sun is, how high the camera looks. The shader needs 1.02 + (25 - this) / size, see TALL in menu.glsl
CITIES={'small':(160,(.75,.6,.35),52),'medium':(240,(.8,.5,.4),42),'large':(320,(.8,.36,.45),34),'mega':(480,(.6,.42,.7),30),'ultra':(640,(.85,.32,.3),30)}
W,H,FOV,N=256,213,39,48; NEAR,FAR=1.3,3.15; GRID=(112,93); COLOURS=192; LEVELS=56
def near(d):
    """Gives the empty places next to a house its distance too, so its edges are not cut off."""
    for _ in range(14):
        p=np.pad(d,1); n=np.stack([p[1:-1,:-2],p[1:-1,2:],p[:-2,1:-1],p[2:,1:-1]]); m=(n>0).sum(0); d=np.where((d<=0)&(m>0),n.sum(0)/np.maximum(m,1),d)
    return np.where(d>0,d,2.2)
def shot(ray,tmp,name,i):
    s,sun,ly=CITIES[name]; a=2*math.pi*(i%N)/N+math.pi/5; c=s/2; R=1.95*s; sa=a+.9; sl=math.hypot(sun[0],sun[2]); o=f'{tmp}/{name}_{i}.o'
    subprocess.run([ray,f'{tmp}/{name}.bin',o,*map(str,(W,H,4,c+R*math.cos(a),1.02*s+25,c+R*math.sin(a),c,ly,c,FOV,sl*math.cos(sa),sun[1]+.12,sl*math.sin(sa),.0001)),o+'d'],check=True)
    im=Image.fromarray(np.fromfile(o,'uint8').reshape(H,W,4),'RGBA'); d=near(np.fromfile(o+'d','float32').reshape(H,W)/s); os.remove(o); os.remove(o+'d')
    al=im.getchannel('A'); im=ImageEnhance.Color(ImageEnhance.Brightness(im.convert('RGB')).enhance(1.4)).enhance(1.2)
    q=im.quantize(COLOURS,Image.MEDIANCUT,dither=Image.NONE); pal=(q.getpalette()+[0]*768)[:COLOURS*3]; k=np.asarray(q).copy(); k[np.asarray(al)<128]=255
    y=(np.arange(GRID[1])+.5)*H/GRID[1]; x=(np.arange(GRID[0])+.5)*W/GRID[0]; g=d[np.ix_(y.astype(int),x.astype(int))]
    lv=np.clip((g-NEAR)/(FAR-NEAR)*(LEVELS-1)+.5,0,LEVELS-1).astype(int).ravel(); out=np.full((256,256),255,'uint8'); out[:H]=k; low=np.full(41*256,255,'uint8'); low[:lv.size]=COLOURS+lv; out[H:H+41]=low.reshape(41,256)
    p=Image.fromarray(out,'P'); p.putpalette(pal+[v for j in range(LEVELS) for v in[round(j*255/(LEVELS-1))]*3]+[0]*(768-3*(COLOURS+LEVELS))); return p
if __name__=='__main__':
    tmp=sys.argv[1]; ray=f'{tmp}/rayd'
    if not os.path.exists(ray): subprocess.run(['cc','-O3','-fopenmp','-o',ray,f'{HERE}/ray.c','-lm'],check=True,stderr=subprocess.DEVNULL)
    os.makedirs(f'{HERE}/cities',exist_ok=True)
    for n in sys.argv[2:] or CITIES:
        if not os.path.exists(f'{tmp}/{n}.bin'): subprocess.run([sys.executable,FETCH,f'{tmp}/{n}.schem',f'{tmp}/{n}.bin',f'{tmp}/vanilla/'],check=True)
        with ThreadPoolExecutor(2) as e: [p.save(f'{HERE}/cities/{n}_{i}.png',transparency=255,optimize=True) for i,p in enumerate(e.map(lambda i:shot(ray,tmp,n,i),range(N)))]
        print(n)
