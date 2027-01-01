"""Makes gear/*.png: the weapons, and what else turns in the shop, as small blocks for the shader shop.glsl, which walks through them with rays.
Such a file is no picture to look at.   usage: python3 gear.py [NAME ...]    after a model in the pack changed, or for a new one in THINGS

The model is cut into cells, and 4 x 4 x 4 cells are a brick. It is in there twice: fine for the big window, and with cells twice as big for the small
pictures, which is quicker and does not flicker. The 256 x 256 pixels, counted row after row, for both:
  columns one for each column of bricks (x + z * bricks in x): where its list starts (red + 256 green), how many bricks it is high (blue)
  lists   two bricks in each pixel: the number of the brick (red + 256 green, blue + 256 alpha), 0 is air
  bricks  16 pixels each, four cells in x in one pixel: the number of the colour, 0 is air
  row 254 the colours, from the third pixel
  row 255 three pixels for each of the two: where the columns, the lists and the bricks start (red + 256 green), and in blue how many bricks there are in x, y and z.
          The seventh: how far the thing reaches from its middle to the side and up, in fine cells, when it is turned by TILT. That is the blue one, in degrees + 128.
          The last pixels are the secret ones of make.py."""
import json,os,sys
import numpy as np
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); A=f'{HERE}/../../pack/assets'
sys.path.insert(0,f'{HERE}/../menus'); from models import rot,load,tex
# The id in Arm.java, and the model that people hold.
THINGS={'basic_hammer':'boomcity:item/basic_hammer','hammer':'boomcity:item/sledgehammer','wrecker':'boomcity:item/wrecker','mega_hammer':'boomcity:item/mega_hammer','rocket':'boomweapons:item/rpg/full','missile':'boomweapons:item/rpg/full',
 **{n:f'boomweapons:item/{n}/full' for n in('starter','grenade','drum','mortar','quad','guided','cluster','inferno','drill','swarm','titan','rail')},'dynamite':'boomweapons:item/dynamite','big_bomb':'boomweapons:item/big_bomb',**{n:f'boomweapons:item/gadget/{n}' for n in('c4','quake','cryo','storm','ball','tornado','airstrike','laser','blackhole','meteor')},'jet':'warjet:item/jet/far'}
CELLS=132                                  # along the longest side
# The garage: what BoomVehicles can drive, from vehicle_models.json of BoomCity, each vehicle with the gun it comes with (Gear.java).
VEHICLES={'veh_buggy':'gun_mg','veh_truck':'gun_mg','veh_apc':'gun_minigun','veh_tank':'gun_cannon','veh_carrier':'gun_missiles','veh_titan':'gun_twin'}
MODELS=f'{HERE}/../../../boomcity/vehicles/src/main/resources/vehicle_models.json'
LESS={'meteor':100}                         # for things with so many details that they do not fit in one picture
SIDES={'west':(0,-1),'east':(0,1),'down':(1,-1),'up':(1,1),'north':(2,-1),'south':(2,1)}
def vehicle(name):
    """All parts of a vehicle or of a part for it in one model. A block is 16."""
    every=json.load(open(MODELS)); out={'elements':[],'textures':{}}
    def add(name,at):
        for p in every[name]['parts']:
            if 'model' not in p: continue
            j=load(A,'boomvehicles:item/'+p['model']); k=p['scale']; move=(np.array(p['middle'])+at)*16-8*k
            out['textures'].update({f"{p['model']}/{t}":v for t,v in j['textures'].items()})
            for e in j['elements']:
                e={**e,**{q:list(np.array(e[q])*k+move) for q in('from','to')},'faces':{f:{**q,'texture':f"#{p['model']}/{q['texture'][1:]}"} for f,q in e['faces'].items()}}
                if 'rotation' in e: e['rotation']={**e['rotation'],'origin':list(np.array(e['rotation']['origin'])*k+move)}
                out['elements'].append(e)
    add(name,np.zeros(3))
    if name in VEHICLES: add(VEHICLES[name],np.array(every[name]['mounts']['main']))
    return out
def garage():
    """Everything of the garage that has a model by now."""
    every=json.load(open(MODELS)); return [n for n in every if not n.endswith('_left') and VEHICLES.get(n,n) in every]
def cells(name,most=CELLS):
    """Gives which colour every cell has (x, y, z, 4), alpha 0 for air. name: of a model, or the model."""
    j=load(A,name) if isinstance(name,str) else name; E=[]; textures={}
    for e in j['elements']:
        a,b=np.array(e['from'],float),np.array(e['to'],float); q=e.get('rotation'); R=np.eye(3); o=np.zeros(3)
        if q: o=np.array(q['origin'],float); R=rot(q['axis'],q['angle']) if 'axis' in q else rot('z',q.get('z',0))@rot('y',q.get('y',0))@rot('x',q.get('x',0))
        P=np.array([[(a,b)[i>>k&1][k] for k in range(3)] for i in range(8)]); E.append((np.minimum(a,b),np.maximum(a,b),R,o,(P-o)@R.T+o,e['faces']))
    lo=np.min([e[4].min(0) for e in E],0); hi=np.max([e[4].max(0) for e in E],0); s=(hi-lo).max()/most
    n=np.ceil((hi-lo)/s/4-1e-6).astype(int)*4; lo=(lo+hi)/2-n*s/2
    deep=np.full(n,1e9); col=np.zeros((*n,4))
    for a,b,R,o,P,faces in E:
        i0=np.maximum(np.floor((P.min(0)-lo)/s).astype(int)-1,0); i1=np.minimum(np.ceil((P.max(0)-lo)/s).astype(int)+1,n)
        g=np.stack(np.meshgrid(*[np.arange(u,v) for u,v in zip(i0,i1)],indexing='ij'),-1); p=lo+(g+.5)*s; p=(p-o)@R+o              # in the box's own directions
        fat=np.maximum(0,(s*1.02-(b-a))/2); inside=((p>=a-fat)&(p<=b+fat)).all(-1)            # thinner than a cell: one cell thick
        if not inside.any(): continue
        g,p=g[inside],p[inside]; d=np.full(len(p),1e9); c=np.zeros((len(p),4))
        for f,q in faces.items():
            ax,way=SIDES[f]; far=(b[ax]-p[:,ax]) if way>0 else(p[:,ax]-a[ax]); u=q.get('uv')
            t=q['texture']
            if t not in textures: textures[t]=tex(A,t,j['textures'])
            T=textures[t]; h,w=T.shape[:2]; h=min(h,w) if h%w==0 else h; r=np.clip((p-a)/np.maximum(b-a,1e-6),0,1); x,y,z=r.T
            U,V={'north':(1-x,1-y),'south':(x,1-y),'west':(z,1-y),'east':(1-z,1-y),'up':(x,z),'down':(x,1-z)}[f]
            for _ in range(q.get('rotation',0)//90): U,V=V,1-U
            u=u or[0,0,16,16]; px=T[np.clip(((u[1]+V*(u[3]-u[1]))/16*h-1e-6).astype(int),0,h-1),np.clip(((u[0]+U*(u[2]-u[0]))/16*w-1e-6).astype(int),0,w-1)]
            m=(far<d)&(px[:,3]>25); d[m]=far[m]; c[m]=px[m]
        i=tuple(g.T); m=(d<deep[i])&(c[:,3]>0); k=tuple(g[m].T); deep[k]=d[m]; col[k]=c[m]; col[k+(3,)]=255
    return col
def half(col):
    """Cells twice as big, with the colours mixed."""
    c=np.pad(col,[(0,-n%8) for n in col.shape[:3]]+[(0,0)]); X,Y,Z=(n//2 for n in c.shape[:3]); c=c.reshape(X,2,Y,2,Z,2,4).transpose(0,2,4,1,3,5,6).reshape(X,Y,Z,8,4)
    solid=c[...,3]>0; n=solid.sum(-1); out=np.zeros((X,Y,Z,4)); m=n>=2
    out[m,:3]=((c[...,:3]/255)**2.2*solid[...,None]).sum(3)[m]/n[m][:,None]; out[...,:3]=out[...,:3]**(1/2.2)*255; out[m,3]=255; return out
def shell(col):
    solid=col[...,3]>0; p=np.pad(solid,1); inner=solid.copy()
    for ax in range(3):
        for way in(-1,1): inner&=np.roll(p,way,ax)[1:-1,1:-1,1:-1]
    return solid,inner
def pack(col,tilt=0):
    """Puts the cells in the picture that the shader reads."""
    levels=[(c,*shell(c)) for c in(col,half(col))]; every=np.concatenate([c[s&~i][:,:3] for c,s,i in levels]).astype('uint8')
    im=Image.fromarray(np.concatenate([every])[None]).quantize(253,Image.MEDIANCUT,dither=0); im=Image.fromarray(every[None]).quantize(palette=im,dither=0)
    pal=np.array(im.getpalette()[:253*3]); pal=np.pad(pal,(0,253*3-len(pal))).reshape(-1,3); number=np.asarray(im)[0]+2; out=np.zeros((65536,4),'u1'); pen=0
    for l,(c,solid,inner) in enumerate(levels):
        idx=np.zeros(solid.shape,int); idx[solid]=1; seen=solid&~inner; n=int(seen.sum()); idx[seen]=number[:n]; number=number[n:]
        X,Y,Z=(v//4 for v in idx.shape); B=idx.reshape(X,4,Y,4,Z,4).transpose(4,0,2,3,5,1).reshape(Z,X,Y,64)      # brick z, x, y, and in it y, z, x
        ne=B.any(3); u,inv=np.unique(B[ne],axis=0,return_inverse=True); N=np.zeros(ne.shape,int); N[ne]=inv.ravel()+1; tops=np.where(ne.any(2),Y-ne[:,:,::-1].argmax(2),0); lst=[]
        for z in range(Z):
            for x in range(X): t=tops[z,x]; k=len(lst); out[pen+z*X+x]=(k&255,k>>8,t,255); lst+=list(N[z,x,:t])
        lst=np.array(lst+[0]*(len(lst)%2)); a=pen+X*Z; b=a+len(lst)//2; e=b+16*len(u); assert e<=254*256,f'too much detail: {e}'
        out[a:b]=np.stack([lst[::2]&255,lst[::2]>>8,lst[1::2]&255,lst[1::2]>>8],1); out[b:e]=u.reshape(-1,4)
        for i,(v,n) in enumerate(((pen,X),(a,Y),(b,Z))): out[255*256+3*l+i]=(v&255,v>>8,n,255)
        pen=e
    x,y,z=(np.stack(np.nonzero(levels[0][1]),0)+.5-np.array(col.shape[:3])[:,None]/2); r=np.radians(tilt); x,y=x*np.cos(r)-y*np.sin(r),x*np.sin(r)+y*np.cos(r)
    out[255*256+6]=(int(np.ceil(np.hypot(x,z).max())),int(np.ceil(np.abs(y).max())),tilt+128,255)
    out[254*256+2:254*256+255,:3]=pal; out[254*256:255*256,3]=255
    print('  cells',col.shape[:3],'pixels',pen,'reach',out[255*256+6][:2]); return Image.fromarray(out.reshape(256,256,4),'RGBA')
# ----- things without a model in the pack -----
def paint(size,*boxes):
    c=np.zeros((*size,4))
    for x,y,z,w,h,d,colour in boxes: c[x:x+w,y:y+h,z:z+d]=(*(int(colour[i:i+2],16) for i in(0,2,4)),255)
    return c
def plan():
    """The quests: a clipboard with a list."""
    b=[(4,0,8,72,96,6,'7a4a26'),(4,0,8,72,4,6,'5d371b'),(4,92,8,72,4,6,'8f5a31'),(10,6,14,60,82,2,'efe9da'),(24,86,12,32,10,6,'8e949e'),(30,92,12,20,8,6,'b9bfc9'),(24,86,12,32,2,6,'6b707a')]
    for i,(c,w) in enumerate((('4fae3a',34),('4fae3a',26),('d8483c',36),('c9c2b0',22))): y=70-i*18; b+=[(15,y-2,16,10,10,1,c),(17,y,16,6,6,1,'efe9da' if i==3 else c),(30,y+1,16,w,4,1,'5b5e66')]
    for i in range(2): y=70-i*18; b+=[(17,y+2,17,2,2,1,'ffffff'),(19,y,17,2,2,1,'ffffff'),(21,y+2,17,2,2,1,'ffffff'),(22,y+4,17,2,2,1,'ffffff')]
    return np.asarray(paint((80,104,24),*b))[::-1,:,::-1]                  # so its front is what people see first
def crate():
    """The store: a wooden box with a golden band around it."""
    b=[(4,0,4,72,56,72,'9a6534'),(0,56,0,80,16,80,'b27a42')]
    for y in(12,26,40): b+=[(4,y,4,72,2,72,'7c4e26')]
    for x,z in((4,4),(70,4),(4,70),(70,70)): b+=[(x-1,0,z-1,8,56,8,'6d4320')]
    b+=[(0,56,0,80,2,80,'8a5a2c'),(33,0,3,14,56,74,'f2b51d'),(3,0,33,74,56,14,'f2b51d'),(33,56,0,14,17,80,'ffcb3d'),(0,56,33,80,17,14,'ffcb3d')]
    b+=[(20,73,35,18,12,10,'d8483c'),(42,73,35,18,12,10,'d8483c'),(24,76,34,10,6,12,'a92f26'),(46,76,34,10,6,12,'a92f26'),(35,73,34,10,10,12,'f0644f')]
    return paint((80,88,80),*b)
def coin():
    c=np.zeros((88,88,16,4)); x,y=np.meshgrid(np.arange(88)+.5-44,np.arange(88)+.5-44,indexing='ij'); r=np.hypot(x,y)
    for m,z0,z1,q in((r<43,2,14,(214,142,20)),(r<43,3,13,(240,176,36)),(r<34,2,14,(255,205,66)),((r<43)&(r>=34),1,15,(255,190,44))): c[m,z0:z1]=(*q,255)
    S=('..#..','.####','#.#..','.###.','..#.#','####.','..#..')
    for j,l in enumerate(S):
        for i,q in enumerate(l):
            if q=='#': u,v=44-17+i*7,44+18-j*6; c[u:u+7,v:v+6,1:15]=(176,104,12,255)
    return c
OWN={'plan':plan,'crate':crate,'coin':coin}
# How far things lean to the side, in degrees. A hammer stands upright in its model.
TILT={'basic_hammer':38,'hammer':38,'wrecker':38,'mega_hammer':38}
if __name__=='__main__':
    os.makedirs(f'{HERE}/gear',exist_ok=True)
    for n in sys.argv[1:] or [*THINGS,*OWN,*garage()]:
        if THINGS.get(n)==THINGS['rocket'] and n!='rocket': continue          # the same model, make.py takes the picture of rocket
        print(n); most=LESS.get(n,CELLS)
        while True:
            try: im=pack(OWN[n]() if n in OWN else cells(THINGS[n] if n in THINGS else vehicle(n),most),TILT.get(n,0)); break
            except AssertionError:
                if n in THINGS or n in OWN or most<80: raise
                most-=8                                                        # a vehicle with many details gets bigger cells by itself
        im.save(f'{HERE}/gear/{n}.png',optimize=True)
