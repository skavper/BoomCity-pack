"""Turns the Titans that Gennie made into item models.   usage: python3 tools/titans/gennie.py ../boomcity [look clip ...]
Reads server/titans/<name>/data.json of BoomCity. Writes pack/assets/boomtitans/ here, and titan_models.json into the resources of titans
there: where every group sits and how it moves. Both belong together.
Gennie: 16 units are 1 block, the front is -Z. Every group with boxes is a part of its own. A clip is written out for every tick.
With clip names behind it, it draws those clips as pictures into tools/titans/look/ and writes nothing else."""
import base64,io,json,math,os,shutil,sys
import numpy as np
from PIL import Image,ImageDraw
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE+'/../menus')
from models import render
CITY=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else HERE+'/../../../boomcity')
REAL=HERE+'/../../pack/assets/boomtitans'; FROM=CITY+'/server/titans'; LOOK=sys.argv[2:]; ROOT=HERE+'/look/assets/boomtitans' if LOOK else REAL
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
def write(name,tex,W,H,groups):
    """groups: (name, parent, pivot, turn at rest, boxes). Gives the parts for the game."""
    out=[]
    for g,up,pivot,still,made in groups:
        e={'name':g,'parent':up,'pivot':[f4(v/16) for v in pivot]}
        if any(still): e['rest']=[f4(v) for v in still]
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
            part=f'{name}/{g}'; save(f'models/item/{part}.json',{'textures':{'t':f'boomtitans:item/{tex}','particle':f'boomtitans:item/{tex}'},'elements':el}); save(f'items/{part}.json',{'model':{'type':'model','model':f'boomtitans:item/{part}'}})
            e|={'model':part,'scale':f4(1/s),'middle':[f4(v/16) for v in mid],'low':[f4(v/16) for v in lo],'high':[f4(v/16) for v in hi]}
        out.append(e)
    return out
def value(keys,t,smooth,loop,length):
    """One track of a clip at a time, the same curve as in Gennie."""
    if t<=keys[0][0]: return np.array(keys[0][1:4],float)
    if t>=keys[-1][0]: return np.array(keys[-1][1:4],float)
    i=max(k for k in range(len(keys)) if keys[k][0]<=t); a,b=np.array(keys[i][1:4],float),np.array(keys[i+1][1:4],float); u=(t-keys[i][0])/(keys[i+1][0]-keys[i][0])
    if not smooth: return a+(b-a)*u
    before=np.array(keys[i-1 if i else (-2 if loop else 0)][1:4],float); after=np.array(keys[i+2 if i+2<len(keys) else (1 if loop else -1)][1:4],float)
    return .5*(2*a+(b-before)*u+(2*before-5*a+4*b-after)*u*u+(3*a-before-3*b+after)*u**3)
def clip(c,names):
    """Every tick of a clip: part -> turn in degrees and move in blocks."""
    n=max(1,round(c['length']*20)); out={}
    for bone,tracks in c['bones'].items():
        if bone.lower() not in names: continue
        e={}
        for kind,short,part in(('rotation','turn',1),('position','move',16)):
            keys=tracks.get(kind)
            if keys and any(abs(v)>1e-4 for k in keys for v in k[1:4]): e[short]=[round(float(v)/part,3)+0. for i in range(n+1) for v in value(keys,c['length']*i/n,c.get('smooth'),c.get('loop'),c['length'])]
        out[names.index(bone.lower())]=e
    return {'ticks':n,'loop':bool(c.get('loop')),'parts':out}
def posed(groups,c,t):
    """All boxes in one, as they stand at a tick of a clip. For the pictures."""
    at=[]; out=[]
    for i,(g,up,pivot,still,made) in enumerate(groups):
        e=(c or {'parts':{}})['parts'].get(i,{}); r=np.array(still,float)+np.array(e['turn'][t*3:t*3+3] if 'turn' in e else(0,0,0)); R=turn(*r); T=pivot-R@pivot+np.array(e['move'][t*3:t*3+3] if 'move' in e else(0,0,0))*16
        if up>=0: Q,S=at[up]; R,T=Q@R,Q@T+S
        at.append((R,T)); out+=[(R@x+T,h,R@m,f) for x,h,m,f in made]
    return out
def draw(name,W,H,boxes,size,rotation,extra=0):
    """extra: marks around it, so that all pictures of a clip have the same size"""
    write('look',name,W,H,[('all',-1,np.zeros(3),(0,0,0),boxes)]); im=render(ROOT+'/..','boomtitans:item/look/all',size,rotation=rotation,ss=2,wide=size*3//2)
    for k in('items','models/item'): shutil.rmtree(f'{ROOT}/{k}/look')
    return im
for k in('items','models','textures'): shutil.rmtree(f'{ROOT}/{k}',ignore_errors=True)
if not LOOK: save('items/empty.json',{'model':{'type':'empty'}})      # the thing in the hand of the player
every={}
for name in sorted(os.listdir(FROM)) if os.path.isdir(FROM) else []:
    if not os.path.exists(f'{FROM}/{name}/data.json'): continue
    d=json.load(open(f'{FROM}/{name}/data.json',encoding='utf8')); bones=d['bones']; raw=base64.b64decode(d['texture'].split(',',1)[1]); im=Image.open(io.BytesIO(raw)); W,H=im.size
    os.makedirs(f'{ROOT}/textures/item',exist_ok=True); open(f'{ROOT}/textures/item/{name}.png','wb').write(raw)
    groups=[(b['name'].lower(),-1 if b['parent'] is None else b['parent'],np.array(b['pivot'],float),b.get('rotation') or(0,0,0),[]) for b in bones]; names=[g[0] for g in groups]
    assert all(g[1]<i for i,g in enumerate(groups)),'a group stands before its parent'
    for c in d['cubes']:
        i=c.get('inflate') or 0; lo,hi=np.array(c['from'],float)-i,np.array(c['to'],float)+i; m=turn(*(c.get('rotation') or(0,0,0))); p=np.array(c.get('pivot') or(0,0,0),float)
        groups[c['bone']][4].append((m@((lo+hi)/2-p)+p,(hi-lo)/2,m,c['faces']))
    clips={c['name']:clip(c,names) for c in d['clips']}
    if LOOK:
        for want in LOOK:
            if want!='rest' and want not in clips: continue
            c=clips.get(want); n=c['ticks'] if c else 0; times=[0] if not c else [round(n*k/8) for k in range(9)]; tiles=[draw(name,W,H,posed(groups,c,t),300,(15,145,0)) for t in times]
            w=max(x.width for x in tiles); h=max(x.height for x in tiles); cols=min(3,len(tiles)); sheet=Image.new('RGB',(w*cols,h*math.ceil(len(tiles)/cols)),(150,170,190)); pen=ImageDraw.Draw(sheet)
            for k,x in enumerate(tiles): sheet.paste(x,(k%cols*w,k//cols*h),x if x.mode=='RGBA' else None); pen.text((k%cols*w+6,k//cols*h+4),f'{name} {want} tick {times[k]}',fill=(0,0,0))
            sheet.save(f'{HERE}/look/{name}_{want}.png')
        continue
    every[name]={'parts':write(name,name,W,H,groups),'clips':clips}
    print(f"{name}: {len(d['cubes'])} boxes, {sum(1 for g in groups if g[4])} parts, clips {', '.join(f'{k} {v['ticks']}' for k,v in clips.items())}")
if LOOK: shutil.rmtree(HERE+'/look/assets',ignore_errors=True)
else: to=CITY+'/titans/src/main/resources/titan_models.json'; os.makedirs(os.path.dirname(to),exist_ok=True); json.dump(every,open(to,'w',newline='\n'),separators=(',',':'))
