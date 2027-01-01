"""Turns the models that Gennie made for the Hub into item models and movements.   usage: python3 tools/hub/gennie.py ../boomcity [name ...]
With names, such as rescue, only those models are made again and the others stay as they are.
Reads server/hub/gennie/<name>/data.json of BoomCity. Writes pack/assets/boomhub/{items,models/item,textures/item}/gennie/ here, and
hub_models.json into the resources of voxels there: where each part is at which tick. Actors.java plays that. Both belong together.
Gennie: 16 units are 1 block, the front is -Z. Every bone that moves is a part of its own, the others belong to the bone that carries them."""
import base64,io,json,math,os,shutil,sys
import numpy as np
from PIL import Image
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import pbr
HERE=os.path.dirname(os.path.abspath(__file__)); CITY=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else HERE+'/../../../boomcity')
ROOT=HERE+'/../../pack/assets/boomhub'; FROM=CITY+'/server/hub/gennie'
ONLY=set(sys.argv[2:])
CLIPS=('idle','talk','wave')
SMALL=.02          # blocks. Movements that nobody sees are left out, so they cost nothing
FULL=23.9          # a model reaches 24 units each way at most
def turn(x,y,z):
    (a,b),(c,d),(e,f)=((math.cos(math.radians(v)),math.sin(math.radians(v))) for v in(x,y,z))
    return np.array([[e*c,e*d*b-f*a,e*d*a+f*b],[f*c,f*d*b+e*a,f*d*a-e*b],[-d,c*b,c*a]])
def angles(m):
    y=math.asin(max(-1,min(1,-m[2][0])))
    if abs(m[2][0])>.99999: return math.degrees(math.atan2(-m[1][2],m[1][1])),math.degrees(y),0
    return math.degrees(math.atan2(m[2][1],m[2][2])),math.degrees(y),math.degrees(math.atan2(m[1][0],m[0][0]))
def sample(keys,t,smooth):
    if not keys: return np.zeros(3)
    if t<=keys[0][0]: return np.array(keys[0][1:4],float)
    for i in range(len(keys)-1):
        a,b=keys[i],keys[i+1]
        if t<=b[0]:
            u=(t-a[0])/max(1e-6,b[0]-a[0]); A,B=np.array(a[1:4],float),np.array(b[1:4],float)
            if not smooth: return A+(B-A)*u
            P,N=np.array(keys[max(0,i-1)][1:4],float),np.array(keys[min(len(keys)-1,i+2)][1:4],float)
            return .5*(2*A+(B-P)*u+(2*P-5*A+4*B-N)*u*u+(3*A-P-3*B+N)*u**3)
    return np.array(keys[-1][1:4],float)
def pose(d,clip,t):
    """bone -> (turn, move): where a point of the model goes."""
    out=[]
    for b in d['bones']:
        k=(clip['bones'] if clip else {}).get(b['name'],{}); r=sample(k.get('rotation'),t,clip and clip.get('smooth')); p=sample(k.get('position'),t,clip and clip.get('smooth'))
        v=np.array(b['pivot'],float); R=turn(*(r+np.array(b.get('rotation') or(0,0,0),float))); T=v+p-R@v
        if b['parent'] not in(None,-1): Q,S=out[b['parent']]; R,T=Q@R,Q@T+S
        out.append((R,T))
    return out
def quat(m):
    w=np.sqrt(max(0,1+m[0,0]+m[1,1]+m[2,2]))/2; x=np.sqrt(max(0,1+m[0,0]-m[1,1]-m[2,2]))/2; y=np.sqrt(max(0,1-m[0,0]+m[1,1]-m[2,2]))/2; z=np.sqrt(max(0,1-m[0,0]-m[1,1]+m[2,2]))/2
    return np.array([math.copysign(x,m[2,1]-m[1,2]),math.copysign(y,m[0,2]-m[2,0]),math.copysign(z,m[1,0]-m[0,1]),w])
HALF=np.diag([-1.,1.,-1.])        # the game turns an item in a display around
f4=lambda v:round(float(v),4)+0.
for k in('items','models/item','textures/item'):
    for one in ONLY or['']: shutil.rmtree(f'{ROOT}/{k}/gennie/{one}',ignore_errors=True)
def save(path,data):
    path=f'{ROOT}/{path}'; os.makedirs(os.path.dirname(path),exist_ok=True); open(path,'w').write(json.dumps(data,separators=(',',':')))
OUT=CITY+'/voxels/src/main/resources/hub_models.json'; every=json.load(open(OUT)) if ONLY else {}
for name in sorted(os.listdir(FROM)) if os.path.isdir(FROM) else []:
    if not os.path.exists(f'{FROM}/{name}/data.json'): continue
    d=json.load(open(f'{FROM}/{name}/data.json',encoding='utf8')); short=name.removeprefix('hub_')
    if ONLY and short not in ONLY: continue
    bones=d['bones']; n=len(bones)
    strip=(d.get('motion') or {}).get('frames',1); raw=base64.b64decode(d['texture'].split(',',1)[1]); im=Image.open(io.BytesIO(raw)); W,H=im.width,im.height//(strip if im.height%strip==0 and im.height>im.width*strip/2 else 1)
    os.makedirs(f'{ROOT}/textures/item/gennie',exist_ok=True); open(f'{ROOT}/textures/item/gennie/{short}.png','wb').write(raw)
    wide=1
    if pbr.fits(d['cubes']): Image.fromarray(pbr.make(np.array(im.convert('RGBA')),d['cubes'])).save(f'{ROOT}/textures/item/gennie/{short}.png',optimize=True); wide=3
    if H!=im.height: save(f'textures/item/gennie/{short}.png.mcmeta',{'animation':{'frametime':d['motion'].get('ticks',3),'height':H,'width':W}})
    clips={c['name']:c for c in d['clips'] if c['name'] in CLIPS}
    seen={c:[pose(d,k,t/20) for t in range(round(k['length']*20)+1)] for c,k in clips.items()}; rest=pose(d,None,0)
    boxes={}                                    # bone -> its boxes
    for c in d['cubes']:
        i=c.get('inflate',0); boxes.setdefault(c['bone'],[]).append((np.array(c['from'],float)-i,np.array(c['to'],float)+i,turn(*c['rotation']),np.array(c['pivot'],float),c['faces']))
    def below(b,a):
        while b not in(None,-1):
            if b==a: return True
            b=bones[b]['parent']
        return False
    def corners(bs): return np.array([m@(np.array([(lo,hi)[i>>k&1][k] for k in range(3)])-p)+p for lo,hi,m,p,_ in bs for i in range(8)])
    owner={}
    for b in range(n):
        up=bones[b]['parent']; own=[x for a in range(n) if below(a,b) for x in boxes.get(a,[])]
        if up in(None,-1): owner[b]=b; continue
        far=0
        if own:
            P=corners(own); R0,T0=rest[up][0].T@rest[b][0],rest[up][0].T@(rest[b][1]-rest[up][1])
            for fr in seen.values():
                for p in fr: R=p[up][0].T@p[b][0]; T=p[up][0].T@(p[b][1]-p[up][1]); far=max(far,np.linalg.norm(P@(R-R0).T+T-T0,axis=1).max()/16)
        owner[b]=b if far>SMALL else owner[up]
    parts=[]; moves={c:{} for c in clips}
    for o in sorted(set(owner.values())):
        bs=[(b,x) for b in range(n) if owner[b]==o for x in boxes.get(b,[])]
        if not bs: continue
        back=(rest[o][0].T,-rest[o][0].T@rest[o][1]); el=[]; made=[]
        for b,(lo,hi,m,p,faces) in bs:          # everything in the measure of the owner, also the boxes of bones that stand still on it
            R,T=back[0]@rest[b][0],back[0]@rest[b][1]+back[1]; mid=m@((lo+hi)/2-p)+p; made.append((R@mid+T,(hi-lo)/2,R@m,faces))
        P=np.array([c+m@(h*np.array([1 if i>>k&1 else -1 for k in range(3)])) for c,h,m,_ in made for i in range(8)]); mid=(P.min(0)+P.max(0))/2
        reach=max(np.abs(c-mid).max()+h.max() for c,h,_,_ in made); s=min(1,FULL/reach)
        for c,h,m,faces in made:
            c=(c-mid)*s+8; h=np.maximum(h*s,.002); e={'from':[f4(v) for v in c-h],'to':[f4(v) for v in c+h],'faces':{}}
            for side,q in faces.items():
                if q: e['faces'][side]={'uv':[f4(q[0]*16/W/wide),f4(q[1]*16/H),f4(q[2]*16/W/wide),f4(q[3]*16/H)],'texture':'#t'}
            x,y,z=angles(m)
            if abs(x)+abs(y)+abs(z)>.001: e['rotation']={'origin':[f4(v) for v in c],'x':f4(x),'y':f4(y),'z':f4(z)}
            el.append(e)
        part=f'{short}/{bones[o]["name"]}'.lower(); save(f'models/item/gennie/{part}.json',{'textures':{'t':f'boomhub:item/gennie/{short}','particle':f'boomhub:item/gennie/{short}'},'elements':el}); save(f'items/gennie/{part}.json',{'model':{'type':'model','model':f'boomhub:item/gennie/{part}'}})
        def at(p): R,T=p[o]; return np.concatenate([HALF@(R@mid+T)/16,quat(HALF@R@HALF)])
        for c,fr in seen.items():               # only the moments that are needed: the game draws everything in between
            K=[at(p) for p in fr]
            for i in range(1,len(K)):
                if K[i][3:]@K[i-1][3:]<0: K[i][3:]*=-1
            rad=np.linalg.norm(P-mid,axis=1).max()/16; keys=[0]
            def good(a,b):
                if K[a][3:]@K[b][3:]<.52: return False         # at most about 115 degrees at once
                for i in range(a+1,b):
                    v=K[a]+(K[b]-K[a])*(i-a)/(b-a); q=v[3:]/np.linalg.norm(v[3:])
                    if np.linalg.norm(v[:3]-K[i][:3])+2*math.acos(min(1,abs(q@K[i][3:])))*rad>SMALL*2.2: return False
                return True
            while keys[-1]<len(K)-1:
                a=keys[-1]; b=a+1
                while b+1<len(K) and b-a<100 and good(a,b+1): b+=1
                keys.append(b)
            keep=[[i]+[f4(v) for v in K[i]] for i in keys]
            if any(max(abs(p-q) for p,q in zip(k[1:],keep[0][1:]))>.002 for k in keep): moves[c][len(parts)]=keep
        parts.append({'model':f'gennie/{part}','scale':f4(1/s),'rest':[f4(v) for v in at(rest)]})
    every[short]={'parts':parts,'clips':{c:{'ticks':round(k['length']*20),'loop':bool(k.get('loop')),'parts':moves[c]} for c,k in clips.items()}}
    # Where people sit, for the film at the start of a match (Arrival.java): from the units of Gennie to blocks, x to the left, z to the front.
    if os.path.exists(f'{FROM}/{name}/seats.json'):
        every[short]['seats']=[[f4(-q['at'][0]/16),f4(q['at'][1]/16),f4(-q['at'][2]/16),f4(q['turn'])] for q in json.load(open(f'{FROM}/{name}/seats.json'))['seats']]
    print(short,len(d['cubes']),'boxes,',len(parts),'parts,',', '.join(f'{c} {clips[c]["length"]} s: {sum(len(k) for k in m.values())/clips[c]["length"]:.1f} changes a second' for c,m in moves.items()))
every=dict(sorted(every.items())); json.dump(every,open(OUT,'w'),separators=(',',':'))
