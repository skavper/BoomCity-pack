"""Turns the vehicles, guns and other parts that Gennie made into item models.   usage: python3 tools/vehicles/gennie.py ../boomcity
Reads server/vehicles/<name>/data.json of BoomCity. Writes pack/assets/boomvehicles/ here, and vehicle_models.json into the resources
of vehicles there: where every moving group sits. Both belong together.
Gennie: 16 units are 1 block, the front is -Z. A group with one of the names in MOVES is a part of its own and the game turns it, all
other groups belong to the moving group that carries them. A group mount_... is a place where another model fits: its middle is noted."""
import base64,io,json,math,os,re,shutil,sys
import numpy as np
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE+'/../menus')
from models import render
CITY=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else HERE+'/../../../boomcity')
ROOT=HERE+'/../../pack/assets/boomvehicles'; FROM=CITY+'/server/vehicles'
MOVES=re.compile(r'^(wheel_(fl|fr|bl|br)|wheels_\w+|links_(top|bottom)|turret|gun|barrels)$')
FULL=23.9          # a model reaches 24 units each way at most
def turn(x,y,z):
    (a,b),(c,d),(e,f)=((math.cos(math.radians(v)),math.sin(math.radians(v))) for v in(x,y,z))
    return np.array([[e*c,e*d*b-f*a,e*d*a+f*b],[f*c,f*d*b+e*a,f*d*a-e*b],[-d,c*b,c*a]])
def angles(m):
    y=math.asin(max(-1,min(1,-m[2][0])))
    if abs(m[2][0])>.99999: return math.degrees(math.atan2(-m[1][2],m[1][1])),math.degrees(y),0
    return math.degrees(math.atan2(m[2][1],m[2][2])),math.degrees(y),math.degrees(math.atan2(m[1][0],m[0][0]))
f4=lambda v:round(float(v),4)+0.
def save(path,data):
    path=f'{ROOT}/{path}'; os.makedirs(os.path.dirname(path),exist_ok=True); open(path,'w',newline='\n').write(json.dumps(data,separators=(',',':')))
def rest(bones):
    """Every group as it stands: turn and move, so that a point of the model lands on its place."""
    out=[]
    for b in bones:
        v=np.array(b['pivot'],float); R=turn(*(b.get('rotation') or(0,0,0))); T=v-R@v
        if b['parent'] not in(None,-1): Q,S=out[b['parent']]; R,T=Q@R,Q@T+S
        out.append((R,T))
    return out
FLIP=np.diag([-1.,1.,1.])
def mirror(box):
    c,h,m,faces=box; new={}
    for side,q in faces.items():
        if q: new[{'east':'west','west':'east'}.get(side,side)]=[q[2],q[1],q[0],q[3]]
    return FLIP@c,h,FLIP@m@FLIP,new
def picture(name,W,H,groups):
    """The whole thing in one, for the garage: pictures/<name>.png, which tools/menus/menu.py makes small."""
    write('picture',name,W,H,[('all',-1,None,[b for g in groups for b in g[3]])]); im=render(ROOT+'/..','boomvehicles:item/picture/all',420,rotation=(22,ANGLE.get(name.split('_')[0],145),0),ss=2,wide=640); im=im.crop(im.getbbox())
    os.makedirs(HERE+'/pictures',exist_ok=True); im.save(f'{HERE}/pictures/{name}.png',optimize=True)
    for k in('items','models/item'): shutil.rmtree(f'{ROOT}/{k}/picture')
ANGLE={'gun':120,'side':120,'front':150}
def write(name,tex,W,H,groups):
    """groups: (name, parent, pivot, boxes). Gives the parts for the game."""
    out=[]
    for g,up,pivot,made in groups:
        e={'name':g,'parent':up,'pivot':[f4(v/16) for v in (np.zeros(3) if pivot is None else pivot)]}
        if made:
            P=np.array([c+m@(h*np.array([1 if i>>k&1 else -1 for k in range(3)])) for c,h,m,_ in made for i in range(8)]); lo,hi=P.min(0),P.max(0); mid=(lo+hi)/2
            reach=max(np.abs(c-mid).max()+h.max() for c,h,_,_ in made); s=min(1,FULL/reach); el=[]
            for c,h,m,faces in made:
                c=(c-mid)*s+8; h=np.maximum(h*s,.002); x={'from':[f4(v) for v in c-h],'to':[f4(v) for v in c+h],'faces':{}}
                for side,q in faces.items():
                    if q: x['faces'][side]={'uv':[f4(q[0]*16/W),f4(q[1]*16/H),f4(q[2]*16/W),f4(q[3]*16/H)],'texture':'#t'}
                a=angles(m)
                if sum(map(abs,a))>.001: x['rotation']={'origin':[f4(v) for v in c],'x':f4(a[0]),'y':f4(a[1]),'z':f4(a[2])}
                el.append(x)
            part=f'{name}/{g}'; save(f'models/item/{part}.json',{'textures':{'t':f'boomvehicles:item/{tex}','particle':f'boomvehicles:item/{tex}'},'elements':el}); save(f'items/{part}.json',{'model':{'type':'model','model':f'boomvehicles:item/{part}'}})
            e|={'model':part,'scale':f4(1/s),'middle':[f4(v/16) for v in mid],'low':[f4(v/16) for v in lo],'high':[f4(v/16) for v in hi]}
        out.append(e)
    return out
for k in('items','models','textures'): shutil.rmtree(f'{ROOT}/{k}',ignore_errors=True)
save('items/empty.json',{'model':{'type':'empty'}})      # the thing in the hand of a driver
every={}
for name in sorted(os.listdir(FROM)) if os.path.isdir(FROM) else []:
    if not os.path.exists(f'{FROM}/{name}/data.json'): continue
    d=json.load(open(f'{FROM}/{name}/data.json',encoding='utf8')); bones=d['bones']; at=rest(bones); raw=base64.b64decode(d['texture'].split(',',1)[1])
    strip=(d.get('motion') or {}).get('frames',1); im=Image.open(io.BytesIO(raw)); W,H=im.width,im.height//(strip if im.height%strip==0 and im.height>im.width*strip/2 else 1)
    os.makedirs(f'{ROOT}/textures/item',exist_ok=True); open(f'{ROOT}/textures/item/{name}.png','wb').write(raw)
    if H!=im.height: save(f'textures/item/{name}.png.mcmeta',{'animation':{'frametime':d['motion'].get('ticks',3),'height':H,'width':W}})
    names=[b['name'].lower() for b in bones]; spot=lambda b:at[b][0]@np.array(bones[b]['pivot'],float)+at[b][1]
    groups=[('hull',-1,np.zeros(3),[])]; owner={}; mounts={}
    for b,n in enumerate(names):
        up=owner[bones[b]['parent']] if bones[b]['parent'] not in(None,-1) else 0
        if n.startswith('mount_'): mounts[n[6:]]=[f4(v/16) for v in spot(b)]
        if MOVES.match(n): owner[b]=len(groups); groups.append((n,up,spot(b),[]))
        else: owner[b]=up
    for c in d['cubes']:
        i=c.get('inflate',0); lo,hi=np.array(c['from'],float)-i,np.array(c['to'],float)+i; m=turn(*c['rotation']); p=np.array(c['pivot'],float); R,T=at[c['bone']]
        groups[owner[c['bone']]][3].append((R@(m@((lo+hi)/2-p)+p)+T,(hi-lo)/2,R@m,c['faces']))
    every[name]={'parts':write(name,name,W,H,groups),'mounts':mounts}
    picture(name,W,H,groups)
    if name.startswith('side_'):       # the same part for the other side, as in a mirror
        every[name+'_left']={'parts':write(name+'_left',name,W,H,[(g,u,FLIP@p,[mirror(x) for x in bs]) for g,u,p,bs in groups]),'mounts':{}}
    print(f"{name}: {len(d['cubes'])} boxes, parts {', '.join(g[0] for g in groups if g[3])}, mounts {mounts}")
to=CITY+'/vehicles/src/main/resources/vehicle_models.json'; os.makedirs(os.path.dirname(to),exist_ok=True); json.dump(every,open(to,'w',newline='\n'),separators=(',',':'))
