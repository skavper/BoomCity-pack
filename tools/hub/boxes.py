"""Boxes with a drawn texture, for hammers.py.
A model is made of boxes. x: left and right, y: up from the floor, z: back and front (the front is +z). 48 units at most each way,
from -24 to 24, and one unit is one pixel of the texture."""
import random
import numpy as np
hx=lambda s:np.array([int(s[i:i+2],16) for i in(0,2,4)],float)
# ---------- one texture for all models: 25 materials of 48 x 48 ----------
T=48; atlas=np.zeros((256,256,4)); atlas[...,3]=255; MAT={}
def blobs(seed,size):
    r=np.random.default_rng(seed); g=r.random((T//size+2,T//size+2)); y,x=np.mgrid[0:T,0:T]/size; i,j=y.astype(int),x.astype(int); f,h=y-i,x-j
    return g[i,j]*(1-f)*(1-h)+g[i+1,j]*f*(1-h)+g[i,j+1]*(1-f)*h+g[i+1,j+1]*f*h
def mat(name,base,noise=10,draw=None):
    n=len(MAT); MAT[name]=(n%5*T,n//5*T); r=np.random.default_rng(n+7); a=np.zeros((T,T,3))+hx(base); a+=(r.integers(-1,2,(T,T,1))*noise*.55)+(r.random((T//4,T//4)).repeat(4,0).repeat(4,1)[...,None]-.5)*noise
    if draw: draw(a)
    x,y=MAT[name]; atlas[y:y+T,x:x+T,:3]=np.clip(a,0,255)
def camo(cols):
    def f(a):
        b,c=blobs(3,7),blobs(9,6); a[b>.58]+=hx(cols[1])-hx(cols[0]); a[c>.64]+=hx(cols[2])-hx(cols[0])
    return f
def planks(a): a[::6]*=.72
def ribs(a): a[:,::4]*=.6; a[:,1::4]*=1.15
def cloth(a): a[::2,::2]*=.93; a[1::2,1::2]*=1.04
def screen(a):
    a[::3]*=.75; y,x=np.mgrid[0:T,0:T]; a[abs(np.hypot(x%16-8,y%16-8)-5)<.6]=hx('7dff8a'); a[(x%16==8)&(y%16<8)]=hx('c8ffd0')
def tape(a): y,x=np.mgrid[0:T,0:T]; a[(x+y)//4%2==0]=hx('1c1d21')
mat('olive','5c6a35',9); mat('olive_dark','424d28',8); mat('camo','5f6c38',8,camo(('5f6c38','3b4425','7d6c43'))); mat('steel','70757c',9); mat('dark','2d3035',7)
mat('track','3a3b3d',9,ribs); mat('rubber','232427',5); mat('sand','b69c69',12,cloth); mat('sand_dark','967f52',12,cloth); mat('wood','8a6338',10,planks)
mat('red','b5352c',9); mat('yellow','e8b02c',9); mat('white','dcdcd4',6); mat('glass','6fa3b8',14); mat('screen','0f2a17',4,screen)
mat('brass','c99a3b',14); mat('tape','e8b02c',6,tape); mat('gun','43474d',8); mat('light','fff3c4',4); mat('black','17181b',4)
mat('rust','7a4a2f',14); mat('map','cdbf94',8,lambda a:(a.__setitem__(blobs(5,8)>.55,hx('8fa866')),a.__setitem__(abs(blobs(6,9)-.5)<.03,hx('b5352c')))); mat('green_light','6bff6b',4); mat('canvas','6b6f45',9,cloth); mat('copper','b56a3c',10)
# ---------- models ----------
models={}
class M:
    def __init__(s,name): s.e=[]; s.r=random.Random(name); models[name]=s
    def box(s,x0,y0,z0,x1,y1,z1,m,rot=None,faces=None):
        """rot: (axis, angle, origin). faces: another material for some sides."""
        x0,x1=sorted((x0,x1)); y0,y1=sorted((y0,y1)); z0,z1=sorted((z0,z1)); a,b,c=x1-x0,y1-y0,z1-z0; f={}
        for d,(w,h) in dict(north=(a,b),south=(a,b),east=(c,b),west=(c,b),up=(a,c),down=(a,c)).items():
            mm=(faces or {}).get(d,m); u,v=MAT[mm]; w,h=min(w,T),min(h,T); du=s.r.randint(0,max(0,int(T-w)))//4*4 if mm!='screen' else 0; dv=s.r.randint(0,max(0,int(T-h)))//4*4 if mm!='screen' else 0
            f[d]={'uv':[round((u+du)/16,4),round((v+dv)/16,4),round((u+du+max(w,.5))/16,4),round((v+dv+max(h,.5))/16,4)],'texture':'#t'}
        e={'from':[round(x0+8,3),round(y0-16,3),round(z0+8,3)],'to':[round(x1+8,3),round(y1-16,3),round(z1+8,3)],'faces':f}
        assert min(e['from'])>=-16 and max(e['to'])<=32,(e['from'],e['to'])
        if rot: ax,an,o=rot; e['rotation']={'axis':ax,'angle':an,'origin':[o[0]+8,o[1]-16,o[2]+8]}
        s.e.append(e); return s
    def both(s,x0,y0,z0,x1,y1,z1,m,**k): s.box(x0,y0,z0,x1,y1,z1,m,**k); return s.box(-x1,y0,z0,-x0,y1,z1,m,**k)
    def wheel(s,x0,x1,y,z,r,m,hub=None):
        """A round one on its side: three boxes on top of each other, turned."""
        h=r*.4142
        for an in(0,45): s.box(x0,y-h,z-r,x1,y+h,z+r,m,rot=('x',an,(0,y,z))); s.box(x0,y-r,z-h,x1,y+r,z+h,m,rot=('x',an,(0,y,z)))
        if hub: s.box(x0-.4,y-r*.35,z-r*.35,x1+.4,y+r*.35,z+r*.35,hub)
        return s
    def post(s,x,z,y0,y1,r,m):
        """A round one that stands."""
        h=r*.4142
        for an in(0,45): s.box(x-r,y0,z-h,x+r,y1,z+h,m,rot=('y',an,(x,0,z))); s.box(x-h,y0,z-r,x+h,y1,z+r,m,rot=('y',an,(x,0,z)))
        return s
    def pipe(s,x,y,z0,z1,r,m):
        """A round one that lies, from the back to the front."""
        h=r*.4142
        for an in(0,45): s.box(x-r,y-h,z0,x+r,y+h,z1,m,rot=('z',an,(x,y,0))); s.box(x-h,y-r,z0,x+h,y+r,z1,m,rot=('z',an,(x,y,0)))
        return s
