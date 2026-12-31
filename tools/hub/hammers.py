"""Makes the four hammers as real 3D models.   usage: python3 tools/hub/hammers.py
They are plain item models without shaders, so every client shows them. All use one texture, boomcity:item/hammers.
y goes up along the handle, x is where the hammer hits, and 24 24 is the middle of what the game turns around."""
import json,os
import numpy as np
from PIL import Image
import boxes as hub
from boxes import M,mat,hx,T
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../pack/assets/boomcity')
hub.MAT.clear(); hub.models.clear(); hub.atlas[...,:3]=0
def grain(a): a[:,::3]*=.86; a[:,1::7]*=1.1
def wrap(a): y,x=np.mgrid[0:T,0:T]; a[(x+y)%4==0]*=.62; a[(x+y)%4==1]*=1.18
def worn(a): r=np.random.default_rng(4); a[r.random((T,T))<.05]*=1.35; a[r.random((T,T))<.05]*=.72
def stripes(a): y,x=np.mgrid[0:T,0:T]; a[(x+y)//3%2==0]=hx('1c1d21')
def glow(a): y,x=np.mgrid[0:T,0:T]; a[(x%6<2)|(y%6<2)]*=1.35
mat('wood','8a5a2c',9,grain); mat('wood_dark','5d3a1a',8,wrap); mat('iron','85888c',9,worn); mat('iron_light','b3b7bb',8,worn); mat('iron_dark','55585d',7,worn)
mat('steel','6f7d92',8); mat('steel_light','b9c6d8',7,worn); mat('steel_dark','414b5b',7); mat('red','c03528',9,wrap); mat('gold','f0b429',10); mat('gold_light','ffdc74',8)
mat('stripes','f2b325',6,stripes); mat('dark','2c2e35',7); mat('bar','565b66',8); mat('purple','7d2fd0',10); mat('purple_light','a65cf0',10,glow); mat('purple_dark','4a1a86',8); mat('glow','d79bff',6)
def head(m,x0,x1,y,r,mt,**k):
    """A head with eight sides, along x. Each of its four boxes is a bit shorter, or their ends would flicker."""
    h=r*.4142
    for i,(an,a,b) in enumerate(((0,h,r),(0,r,h),(45,h,r),(45,r,h))): m.box(x0+i*.03,y-a,-b,x1-i*.03,y+a,b,mt,rot=('x',an,(0,y,0)),**k)
def handle(m,y0,y1,mt,grip,knob,r=1.1):
    m.post(0,0,y0,y1,r,mt).post(0,0,y0+.8,y0+9,r+.25,grip).post(0,0,y0-.6,y0+.8,r+.6,knob)
b=M('basic_hammer'); handle(b,10,33,'wood','wood_dark','wood_dark')
b.box(-5,28.2,-2.4,4,33.2,2.4,'iron').box(4,27.6,-3,6.2,33.8,3,'iron_dark',faces={'east':'iron_light'}).box(-6.2,28.8,-1.9,-5,32.6,1.9,'iron_dark').box(-1.7,27.4,-2.7,1.7,34,2.7,'iron_dark')
s=M('sledgehammer'); handle(s,8,34,'wood','red','steel_dark',1.2)
head(s,-7,7,31.5,3.4,'steel'); head(s,6.6,8.6,31.5,3.9,'steel_dark',faces={'east':'steel_light'}); head(s,-8.6,-6.6,31.5,3.9,'steel_dark',faces={'west':'steel_light'})
s.box(-1.9,27.6,-3.7,1.9,35.4,3.7,'steel_dark').box(-1,35.3,-1,1,36,1,'wood').post(0,0,26.2,27.8,1.9,'gold')
w=M('wrecker'); handle(w,6,33,'bar','red','bar',1.3)
w.box(-7.5,27,-4,7.5,36,4,'stripes').box(7.5,26.2,-4.8,10.2,36.8,4.8,'dark',faces={'east':'iron_light'}).box(-10.2,26.2,-4.8,-7.5,36.8,4.8,'dark',faces={'west':'iron_light'})
w.box(-2,26.4,-4.5,2,36.6,4.5,'bar').post(0,0,24.4,26.6,2.2,'gold')
for x in(-1.2,1.2):
    for y in(28.5,34.5): w.box(x-.5,y-.5,-4.9,x+.5,y+.5,4.9,'iron_light')
g=M('mega_hammer'); handle(g,4,32,'bar','gold','gold_light',1.5)
head(g,-8,8,32.5,5.2,'purple',faces={}); head(g,7.6,11.6,32.5,6.2,'gold',faces={'east':'gold_light'}); head(g,-11.6,-7.6,32.5,6.2,'gold',faces={'west':'gold_light'})
head(g,-5.4,-3.8,32.5,5.6,'purple_light'); head(g,3.8,5.4,32.5,5.6,'purple_light'); g.box(-2.6,26.4,-5.8,2.6,38.6,5.8,'purple_dark').box(-1.3,29.5,-6.1,1.3,35.5,6.1,'glow').post(0,0,24,26.6,2.5,'gold_light')
def display(k,f):
    """The same places as the game's own tools have, for a model that stands upright. k: how big. f: the same in the own hand, where a big head must not cover the screen."""
    r=lambda a:[round(v,3) for v in a]; hand=lambda rot,t,s:{'rotation':rot,'translation':r(t),'scale':[round(s*k,3)]*3}
    return {'thirdperson_righthand':hand([0,-90,10],(0,8,1),.72),'thirdperson_lefthand':hand([0,90,-10],(0,8,1),.72),
     'firstperson_righthand':hand([0,-90,-14],(1.6,4,-.6),f/k),'firstperson_lefthand':hand([0,90,14],(1.6,4,-.6),f/k),
     'ground':hand([0,0,0],(0,3,0),.45),'gui':hand([20,-35,-40],(0,0,0),.56),'fixed':hand([0,0,-45],(0,0,0),.8),'head':hand([0,0,0],(0,14,0),.8)}
def main():
    a=hub.atlas; os.makedirs(f'{A}/textures/item',exist_ok=True); Image.fromarray(np.clip(a,0,255).astype('uint8'),'RGBA').quantize(200).save(f'{A}/textures/item/hammers.png',optimize=True)
    for n,m in hub.models.items():
        json.dump({'textures':{'t':'boomcity:item/hammers','particle':'boomcity:item/hammers'},'elements':m.e,'display':display({'mega_hammer':.92}.get(n,1),{'basic_hammer':.58,'sledgehammer':.5,'wrecker':.42,'mega_hammer':.4}[n])},open(f'{A}/models/item/{n}.json','w'),separators=(',',':')); print(n,len(m.e),'boxes')
if __name__=='__main__': main()
