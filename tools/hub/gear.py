"""The landing gear of the jet that is parked at the Hub.   usage: python3 tools/hub/gear.py
The model of the jet (warjet:jet/far) has its wheels up. This one has the same middle and size, so hub.py of BoomCity puts both in the same place: boomhub:jet_gear.
The nose is at -z. The belly of the jet is at y 5.5, and the wheels stand on GROUND."""
import json,os,random
from PIL import Image
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../pack/assets/boomhub'); GROUND=2.07
SKIN={'steel':(0,0,(186,190,196)),'rubber':(8,0,(34,35,39)),'dark':(0,8,(74,79,88)),'paint':(8,8,(168,164,146))}       # a quarter of 8 x 8 pixels each
E=[]
def box(x0,y0,z0,x1,y1,z1,skin,rot=None):
    u,v,_=SKIN[skin]; n=lambda a:max(1,min(8,a*3)); f={}
    for s,(a,b) in {'north':(x1-x0,y1-y0),'south':(x1-x0,y1-y0),'east':(z1-z0,y1-y0),'west':(z1-z0,y1-y0),'up':(x1-x0,z1-z0),'down':(x1-x0,z1-z0)}.items(): f[s]={'uv':[u,v,round(u+n(a),2),round(v+n(b),2)],'texture':'#t'}
    e={'from':[round(k,3) for k in(x0,y0,z0)],'to':[round(k,3) for k in(x1,y1,z1)],'faces':f}
    if rot: e['rotation']={'axis':rot[0],'angle':rot[1],'origin':rot[2]}
    E.append(e)
def wheel(x,z,r,w):
    """Eight sides, around x."""
    y=GROUND+r; h=r*.4142
    for a in(0,45): box(x-w/2,y-h,z-r,x+w/2,y+h,z+r,'rubber',('x',a,[x,y,z])); box(x-w/2+.01,y-r,z-h,x+w/2-.01,y+r,z+h,'rubber',('x',a,[x,y,z]))
    box(x-w/2-.08,y-r*.45,z-r*.45,x+w/2+.08,y+r*.45,z+r*.45,'steel')
def leg(x,z,r,w,top,side=0):
    """side: 0 two wheels beside the leg, else one wheel on that side."""
    y=GROUND+r; lean=('x',22.5,[x,top,z])
    box(x-.3,y-.2,z-.3,x+.3,top,z+.3,'steel'); box(x-.42,y+(top-y)*.45,z-.42,x+.42,top,z+.42,'paint'); box(x-.16,y+.5,z-.16,x+.16,top+.3,z+.16,'dark',lean)
    for s in((-1,1) if side==0 else (side,)): wheel(x+s*(w/2+.38),z,r,w)
    box(x-(w+.4 if side<=0 else .3),y-.16,z-.16,x+(w+.4 if side>=0 else .3),y+.16,z+.16,'dark')
leg(8,-6.5,.95,.5,5.9); box(7.15,4.2,-5.5,7.3,5.8,-3.4,'paint'); box(8.7,4.2,-5.5,8.85,5.8,-3.4,'paint')
for s in(-1,1): leg(8+3.1*s,8.5,1.25,.8,6.1,s); box(8+2.2*s-.08,4.1,7.4,8+2.2*s+.08,5.9,10.2,'paint')
def main():
    im=Image.new('RGBA',(16,16)); r=random.Random(5)
    for u,v,c in SKIN.values():
        for x in range(8):
            for y in range(8): d=r.randint(-7,7); im.putpixel((u+x,v+y),tuple(k+d for k in c)+(255,))
    for d in('textures/item','models/item','items'): os.makedirs(f'{A}/{d}',exist_ok=True)
    im.save(f'{A}/textures/item/jet_gear.png',optimize=True)
    json.dump({'textures':{'t':'boomhub:item/jet_gear','particle':'boomhub:item/jet_gear'},'elements':E},open(f'{A}/models/item/jet_gear.json','w'),separators=(',',':'))
    json.dump({'model':{'type':'minecraft:model','model':'boomhub:item/jet_gear'}},open(f'{A}/items/jet_gear.json','w'),separators=(',',':'))
if __name__=='__main__': main()
