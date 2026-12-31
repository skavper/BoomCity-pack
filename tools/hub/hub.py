"""Makes the models of the Hub, the military base in every match city, and the uniforms of its soldiers.   usage: python3 tools/hub/hub.py
Everything is drawn here, in pack/assets/boomhub/. BoomVoxels (Hub.java) puts the models in the world, by the names below.
A model is made of boxes. x: left and right, y: up from the floor, z: back and front (the front is +z). 48 units at most each way,
from -24 to 24, and one unit is one pixel of the texture. How big a unit is in the game is the scale in Hub.java."""
import json,os,random,shutil
import numpy as np
from PIL import Image
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../pack/assets/boomhub')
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
t=M('tank')                                                             # the gun points to the front
t.both(7,1,-22,12,8,12,'track').both(6.9,8,-20,12.6,9,13,'camo').both(7,2.5,12,12,7.5,14,'track').both(7,3,-24,12,7.5,-22,'track')
for z in(-19,-13,-7,-1,5,11): t.wheel(11.6,12.5,4,z,2.7,'olive_dark','steel'); t.wheel(-12.5,-11.6,4,z,2.7,'olive_dark','steel')
t.box(-7,3,-22,7,10,12,'camo').box(-7,4,12,7,8,14.5,'camo').box(-7,8,9,7,10,13,'camo',rot=('x',22.5,(0,10,9))).box(-6,10,-21,6,10.6,-12,'dark')
for z in(-20,-18,-16,-14): t.box(-5,10.6,z,5,11,z+1,'steel')
t.both(10,9,8,12,10.5,12,'dark').both(9.7,9.2,12,12.2,10.4,12.4,'light').both(8,9,-20,12,11.5,-13,'olive_dark').box(7.5,9,-10,12,11,-3,'canvas').box(-12,9,-10,-7.5,11,-6,'wood')
t.box(-7,10,-12,7,16,4,'camo').both(7,11,-10,8.5,15,1,'camo').box(-5,11,4,5,15,6.5,'camo').box(-6,10.8,-15,6,14.5,-12,'olive_dark').box(-3,11.3,6.5,3,14.7,8.5,'steel')
t.pipe(0,13,8.5,19,1.25,'olive').pipe(0,13,19,24,1.8,'dark').box(-.9,12.1,23.9,.9,13.9,24,'black').post(-3,-5,16,17.3,2.6,'olive_dark').box(2,16,-7,6,17,-2,'olive_dark')
t.box(3.5,17,-5,4.5,19,-4,'gun').box(3.3,18.4,-6,4.7,19.6,3,'gun').box(4.7,17.8,-4.5,6,19.2,-2.5,'brass').box(-6.4,16,-11,-6,26,-10.6,'dark')
t.box(-7.1,12,-6,-7,15,-3,'white').box(8.5,12,-6,8.6,15,-3,'white').box(-8.6,12,-6,-8.5,15,-3,'white')
j=M('jeep')
for x in((6,9),(-9,-6)):
    for z in(-12,12): j.wheel(x[0],x[1],4,z,4,'rubber','steel')
j.box(-6,4,-18,6,6,18,'dark').box(-7,6,-18,7,11,-7,'olive').box(-7,6,-7,7,7.5,6,'olive_dark').box(-7,6,6,7,12,18,'olive').box(-6.5,12,7,6.5,12.8,17,'olive').both(7,8.5,7,9.3,9.5,17,'olive').both(7,8.5,-17,9.3,9.5,-7,'olive')
j.box(-4,7,18,4,11,18.4,'black').both(4.6,8,18,6.6,10,18.6,'light').box(-7,5,18,7,6.5,20,'steel').box(-6.5,12,5.5,6.5,18,6.3,'glass').both(6.2,12,5.4,7,18.6,6.4,'olive').box(-7,18,5.4,7,18.8,6.4,'olive')
j.both(1,7.5,-4,6,9.5,1.5,'canvas').both(1,9.5,-5,6,15,-3.6,'canvas').box(2,11,3,5,14,3.6,'black').both(6,11,-7.6,6.8,21,-6.8,'dark').box(-6.8,20.2,-7.6,6.8,21,-6.8,'dark')
j.box(-6,8,-17,0,14,-9,'wood').box(1,8,-16,6,12.5,-9,'olive_dark').box(-3.5,7,-20,3.5,14,-18,'rubber').box(-1.2,9.5,-20.4,1.2,11.8,-18,'steel').box(-7.1,7.5,9,-7,10.5,12,'white').box(7,7.5,9,7.1,10.5,12,'white')
c=M('ammo_crate'); c.box(-11,0,-7,11,10,7,'olive').box(-11.6,9,-7.6,11.6,12,7.6,'olive_dark').both(6,0,-7.8,8,12.3,7.8,'dark').box(-4,3.5,7,4,7.5,7.1,'yellow').box(-2,7.6,7.2,2,9.8,8.4,'steel').both(11,5,-2.5,12.3,7,2.5,'dark')
c=M('ammo_open'); c.box(-11,0,-7,11,2,7,'olive').box(-11,2,-7,11,9,-6,'olive').box(-11,2,6,11,9,7,'olive').both(10,2,-6,11,9,6,'olive').box(-11.6,9,-8.5,11.6,21,-6.8,'olive_dark',rot=('x',-22.5,(0,9,-7))).box(-10,2,-6,10,5,6,'wood').box(-4,3,7,4,7,7.1,'yellow')
for x in(-7.5,-2.5,2.5,7.5): c.post(x,2.6,5,10,1.7,'brass').post(x,2.6,10,13,1.1,'red').post(x,-2.4,5,10,1.7,'brass').post(x,-2.4,10,13,1.1,'red')
c=M('drum'); c.post(0,0,0,22,7,'olive'); [c.post(0,0,y,y+1.2,7.5,'olive_dark') for y in(0,7,14,21)]; c.box(3,22,-1,5,23,1,'steel').box(-3,9,6.9,3,13,7.05,'yellow')
c=M('drum_red'); c.post(0,0,0,22,7,'red'); [c.post(0,0,y,y+1.2,7.5,'rust') for y in(0,7,14,21)]; c.box(3,22,-1,5,23,1,'steel').box(-3,9,6.9,3,13,7.05,'tape')
c=M('jerrycan'); c.box(-5,0,-2.5,5,13,2.5,'olive').box(-3.5,2,-2.9,3.5,11,2.9,'olive_dark').box(-4,13,-1,1,14.5,1,'olive').box(2,13,-1.2,4.5,15.5,1.2,'dark')
c=M('sandbags')                                                          # two blocks wide, on top of each other like bricks
for y,xs in((0,(-16,-5.3,5.4)),(5,(-21.4,-10.7,0,10.7)),(10,(-16,-5.3,5.4))):
    for x in xs:
        a,b=max(-16,x),min(16,x+10.4); m='sand' if int(x+y)%3 else 'sand_dark'; c.box(a+.2,y+.6,-5.5,b-.2,y+4.6,5.5,m).box(a+.9,y,-4.6,b-.9,y+5.1,4.6,m)
c=M('missile'); c.post(0,0,4,34,3,'white').post(0,0,34,38,2.3,'red').post(0,0,38,42,1.4,'red').post(0,0,42,45,.6,'dark').post(0,0,2,4,2.2,'dark').post(0,0,24,26,3.2,'yellow')
c.box(-8,3,-.4,8,11,.4,'red').box(-.4,3,-8,.4,11,8,'red')
c.box(-8,0,-1,-7,4,1,'steel').box(7,0,-1,8,4,1,'steel').box(-1,0,-8,1,4,-7,'steel').box(-1,0,7,1,4,8,'steel').box(-9,0,-9,9,1,9,'dark')
c=M('missile_rack'); c.both(9,0,-14,11,14,-12,'olive_dark').both(9,0,12,11,14,14,'olive_dark').box(-11,2,-14,11,3.4,14,'olive_dark').box(-11,8.6,-14,11,10,14,'olive_dark')
for y in(5.9,12.6):
    for x in(-6.8,0,6.8): c.pipe(x,y,-18,11,2.4,'white').pipe(x,y,11,15,1.7,'red').pipe(x,y,15,18,.8,'red').box(x-3.2,y-.3,-18,x+3.2,y+.3,-13,'dark')
c=M('radar'); c.post(0,0,0,3,6,'olive_dark').post(0,0,3,14,2.2,'steel').box(-4,13,-3,4,18,3,'olive')                  # the dish looks to the front
for x0,x1,y0,y1,z in((-20,20,12,24,2),(-16,16,8,28,1),(-10,10,5,31,0)): c.box(x0,y0,z+2,x1,y1,z+3.2,'canvas')
for x in(-20,-10,0,9,19): c.box(x,11,5,x+1,25,5.8,'steel')
c.box(-20,17.5,5,20,18.5,5.8,'steel').box(-.6,17.4,5,.6,18.6,15,'dark').box(-2,16,14,2,20,17,'red')
c=M('radio'); c.box(-14,0,-7,14,1.5,7,'wood').box(-14,12,-7,14,13.5,7,'wood').both(11.5,1.5,-6,13.5,12,6,'dark').box(-12,13.5,-6,0,22,3,'olive',faces={'south':'screen'}).box(1.5,13.5,-6,12,24,2,'olive_dark',faces={'south':'gun'})
for i,m in enumerate(('red','yellow','green_light')): c.box(3+i*3,21,2,4.4+i*3,22.4,2.5,m)
c.box(3,15.5,2,6,18.5,3,'steel').box(8,15.5,2,11,18.5,3,'steel').box(9.5,24,-4,10.1,42,-3.4,'dark').box(-10,13.5,4,-2,14.3,6.6,'black').box(1,13.5,4,7,14.6,6,'black')
c=M('rack')                                                              # rifles on a wall rack, three wide
c.box(-16,0,-3,16,2,5,'wood').box(-16,20,-3,16,22,1,'wood').both(15,2,-3,16.5,30,-1,'wood').box(-16,2,-3,16,30,-2,'olive_dark')
for x in(-12,-6,0,6,12): c.box(x-1,2,0,x+1,9,3.4,'wood').box(x-1.1,9,.2,x+1.1,17,2.8,'gun').box(x-.6,17,.9,x+.6,28,2.1,'dark').box(x-.7,10,2.8,x+.7,15,5.2,'black').box(x-.5,17,2.1,x+.5,18.4,3.4,'gun')
c=M('bench'); c.box(-16,11,-7,16,13,7,'wood').both(13,0,-6,15,11,-4,'dark').both(13,0,4,15,11,6,'dark').box(-14,3,-6,14,4,6,'wood').box(-10,4,-4,-1,9,4,'red').box(-10.2,8.4,-4.2,-.8,9,4.2,'steel').box(2,4,-4,10,8,4,'olive_dark')
c.box(-15,13,-7,15,26,-6,'steel').box(-12,15,-6,-10.6,23,-5.2,'red').box(-13.2,22,-6,-9.4,25,-5.2,'steel').box(-7,16,-6,-6,24,-5.2,'steel').box(-3,15,-6,-1.8,22,-5.2,'wood').box(-5,21,-6,.4,24.4,-4.6,'gun').box(4,16,-6,10,24,-5.4,'map').box(4,13,-2,9,17,3,'steel').box(5,17,-1,8,18.4,2,'steel').box(-9,13,-1,-2,14,1,'gun')
c=M('map_table'); c.box(-14,10,-10,14,12,10,'wood',faces={'up':'map'}).both(11,0,-8,13,10,-6,'dark').both(11,0,6,13,10,8,'dark').box(5,12,-6,7,14,-4,'red').box(-7,12,2,-5,14,4,'olive').box(-3,12,-5,-1,14,-3,'olive').box(8,12,4,12,13,8,'black')
c=M('spotlight'); c.post(0,0,0,1.5,6,'dark').box(-.8,1.5,-.8,.8,28,.8,'steel').box(-7,27,-2,7,28.4,1,'steel').both(1,28.4,-3,8,36,2,'dark',faces={'south':'light'})
c=M('barrier'); c.box(-16,0,-5,16,3,5,'white').box(-16,3,-3.4,16,8,3.4,'white').box(-16,8,-2.4,16,16,2.4,'tape')
c=M('camo_net')                                                          # hangs over a post, 3 blocks wide
g=np.random.default_rng(2)
for x in range(-24,24,4):
    for z in range(-24,24,4):
        if g.random()<.82: y=20-.012*(x*x+z*z)*.8+g.random()*1.2; c.box(x,y,z,x+4,y+.5,z+4,('camo','olive','olive_dark','canvas')[g.integers(4)])
# ---------- uniforms ----------
def soldier(name,skin,cloth_,vest,hat,hair,eyes='3a2a1c',beard=False,extra=None):
    im=np.zeros((64,64,4)); r=np.random.default_rng(len(name)*7)
    def area(x,y,w,h,col,noise=7,a=255):
        im[y:y+h,x:x+w,:3]=np.clip(hx(col)+r.integers(-1,2,(h,w,1))*noise,0,255); im[y:y+h,x:x+w,3]=a
    def cube(u,v,w,h,d,col,y0=0,y1=None,noise=7,top=True):
        y1=h if y1 is None else y1; area(u,v+d+y0,2*(w+d),y1-y0,col,noise)
        if top and y0==0: area(u+d,v,w,d,col,noise)
        if y1==h: area(u+d+w,v,w,d,col,noise)
    def spots(u,v,w,h,d,cols):
        for c_ in cols:
            for _ in range((w+d)*h//9): x=u+r.integers(0,2*(w+d)-2); y=v+d+r.integers(0,h-1); im[y:y+2,x:x+r.integers(2,4),:3]=hx(c_)
    cube(0,0,8,8,8,skin,noise=4); area(8,0,8,8,hair); area(0,8,32,2,hair); area(0,10,8,3,hair); area(16,10,16,4,hair)          # head and hair
    im[12,[9,14],:3]=255; im[12,[10,13],:3]=hx(eyes); im[11,[9,10,13,14],:3]=hx(hair); im[13,[11,12],:3]=hx(skin)*.86; im[14,10:14,:3]=hx(skin)*.72
    if beard: area(8,14,8,2,hair); area(5,13,3,3,hair); area(16,13,3,3,hair); im[14,11:13,:3]=hx(skin)*.7
    camo_=[cloth_[1],cloth_[2]]
    for u,v,w in((16,16,8),(40,16,4),(32,48,4),(0,16,4),(16,48,4)): cube(u,v,w,12,4,cloth_[0]); spots(u,v,w,12,4,camo_)
    for u,v in((40,16),(32,48)): cube(u,v,4,12,4,skin if name=='mechanic' else '2f3126',9 if name!='mechanic' else 7,12,4)                # hands or gloves
    for u,v in((0,16),(16,48)): cube(u,v,4,12,4,'1f1c19',8,12,5); area(u,v+4+4,16,2,cloth_[2],4)                                          # boots, knee pads
    area(16,29,24,2,'2a2520',4); area(23,29,2,2,'c9a24a',2)                                                                             # belt
    if vest:
        cube(16,32,8,12,4,vest,0,9,6)
        for x in(20,23,26): area(x,41,2,3,'2b2e22',4)
        area(21,38,2,1,'c9a24a',3); area(25,37,2,2,'b5352c' if extra=='bomb' else '3b4425',3)
    if hat=='helmet':
        cube(32,0,8,8,8,cloth_[0],0,4); spots(32,0,8,4,8,camo_); area(32,12,8,2,cloth_[2]); area(48,12,16,2,cloth_[2]); area(40,11,8,1,'2b2e22',3)
        if extra=='goggles' or extra=='bomb': area(40,9,8,2,'1b1c20',2); im[9:11,[41,42,45,46],:3]=hx('e8b02c'); im[9:11,[41,42,45,46],3]=255
    elif hat=='beret': cube(32,0,8,8,8,'8e2a25',0,2,5); area(32,10,8,1,'8e2a25'); area(46,10,2,1,'e8c04a',2)
    elif hat=='cap': cube(32,0,8,8,8,cloth_[0],0,2); area(40,10,8,1,cloth_[2]); area(43,9,2,1,'e8b02c',2)
    if extra=='bomb': cube(40,32,4,12,4,vest,0,4,5); cube(48,48,4,12,4,vest,0,4,5)
    os.makedirs(f'{ROOT}/textures/soldier',exist_ok=True); Image.fromarray(im.clip(0,255).astype('uint8'),'RGBA').save(f'{ROOT}/textures/soldier/{name}.png')
def main():
    shutil.rmtree(ROOT,ignore_errors=True)
    for d in('items','models/item','textures/item'): os.makedirs(f'{ROOT}/{d}')
    Image.fromarray(atlas.astype('uint8'),'RGBA').convert('RGB').save(f'{ROOT}/textures/item/base.png',optimize=True)
    for n,m in models.items():
        json.dump({'textures':{'t':'boomhub:item/base','particle':'boomhub:item/base'},'elements':m.e},open(f'{ROOT}/models/item/{n}.json','w'),separators=(',',':')); json.dump({'model':{'type':'minecraft:model','model':f'boomhub:item/{n}'}},open(f'{ROOT}/items/{n}.json','w')); print(n,len(m.e),end='  ')
    G=('5f6c38','3b4425','7d6c43'); D=('a58f62','7d6a45','c0ab7c')
    soldier('mechanic','c98f6a',('4e5b6b','3f4a58','5d6b7d'),None,'cap','3a2718',beard=True)
    soldier('sergeant','e0ac86',G,'3b4425','beret','6b4a2a',beard=True)
    soldier('gunner','8a5a3c',G,'4a5230','helmet','1d1512',extra='goggles')
    soldier('bomber','e6b894',D,'6b5c3a','helmet','a5702f',extra='bomb')
    soldier('guard','d9a07a',G,'2f3426','helmet','241a12')
    print()
if __name__=='__main__': main()
