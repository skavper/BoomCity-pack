"""Gets the vanilla models and textures that a map needs, resolves each block state into boxes, and writes scene.bin for ray.c"""
import threading,json,os,sys,subprocess,struct,re
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from schem import load
R='https://raw.githubusercontent.com/InventivetalentDev/minecraft-assets/26.4/assets/minecraft/'; C=sys.argv[3]
def get(p):
    f=C+p
    if not os.path.exists(f):
        os.makedirs(os.path.dirname(f),exist_ok=True); q=f'{f}.{threading.get_ident()}'; r=subprocess.run(['curl','-sf','-m','30','--retry','3',R+p,'-o',q])
        if r.returncode: return None
        os.replace(q,f)
    return f
def js(p):
    f=get(p); return json.load(open(f)) if f else None
def model(n):
    n=n.split(':')[-1]; j=js(f'models/{n}.json')
    if j is None: return {}
    if 'parent' in j:
        q=model(j['parent']) if not j['parent'].endswith(('builtin/generated','block/block')) else {}
        o={**q,**j}; o['textures']={**q.get('textures',{}),**j.get('textures',{})}; 
        if 'elements' not in j and 'elements' in q: o['elements']=q['elements']
        return o
    return j
def props(s):
    m=re.match(r'([^\[]+)(?:\[(.*)\])?',s); return m[1].split(':')[1],dict(x.split('=') for x in m[2].split(',')) if m[2] else {}
def match(cond,p):
    if 'OR' in cond: return any(match(c,p) for c in cond['OR'])
    if 'AND' in cond: return all(match(c,p) for c in cond['AND'])
    return all(p.get(k,'false') in str(v).split('|') for k,v in cond.items())
def parts(state):
    n,p=props(state); b=js(f'blockstates/{n}.json')
    if not b: return []
    if 'variants' in b:
        best=None
        for k,v in b['variants'].items():
            kv=dict(x.split('=') for x in k.split(',')) if k else {}
            miss=sum(a not in p for a in kv)
            if all(p.get(a,c)==c for a,c in kv.items()) and (best is None or miss<best[0]): best=(miss,v)
        o=[best[1]] if best else []
    else: o=[x['apply'] for x in b['multipart'] if 'when' not in x or match(x['when'],p)]
    return [x[0] if isinstance(x,list) else x for x in o]
F=['down','up','north','south','west','east']; YR={'north':'east','east':'south','south':'west','west':'north','up':'up','down':'down'}
TINT={'grass_block':(124,189,82),'short_grass':(124,189,82),'fern':(124,189,82),'tall_grass':(124,189,82),'bush':(124,189,82),'oak_leaves':(106,160,60),'spruce_leaves':(97,153,97),'birch_leaves':(128,167,85),'vine':(106,160,60),'water':(63,118,228)}
def main(path,out,_):
    W,H,L,pal,ids=load(path); states=[pal[i] for i in range(max(pal)+1)]
    with ThreadPoolExecutor(16) as ex: list(ex.map(lambda s:js(f'blockstates/{props(s)[0]}.json'),states))
    def pre(s):
        for x in parts(s): model(x['model'])
    with ThreadPoolExecutor(16) as ex: list(ex.map(pre,states))
    tex={}; imgs=[]
    def tid(t,tint):
        k=(t,tint)
        if k not in tex:
            f=get(f'textures/{t.split(":")[-1]}.png'); im=np.asarray(Image.open(f).convert('RGBA'))[:16,:16].astype(float) if f else np.full((16,16,4),(255,0,255,255.))
            if im.shape[0]<16: im=np.resize(im,(16,16,4))
            if tint: im=im.copy(); im[...,:3]*=np.array(tint)/255
            tex[k]=len(imgs); imgs.append(im.astype('uint8'))
        return tex[k]
    blocks=[]
    for s in states:
        n,_=props(s); bx=[]
        if n in('air','barrier','cave_air','light'): blocks.append(bx); continue
        if n=='water': t=tid('block/water_still',TINT['water']); blocks.append([((0,0,0),(16,14,16),[(t,0,0,16,16,0)]*6)]); continue
        for x in parts(s):
            m=model(x['model'])
            for e in m.get('elements',[]):
                a,b=list(e['from']),list(e['to']); fs={}
                for k,f in e['faces'].items():
                    t=f['texture']
                    for _ in range(9):
                        if isinstance(t,dict): t=t.get('sprite','')
                        if t.startswith('#'): t=m['textures'].get(t[1:],'block/stone')
                    u=f.get('uv') or {'up':(a[0],a[2],b[0],b[2]),'down':(a[0],16-b[2],b[0],16-a[2]),'north':(16-b[0],16-b[1],16-a[0],16-a[1]),'south':(a[0],16-b[1],b[0],16-a[1]),'west':(a[2],16-b[1],b[2],16-a[1]),'east':(16-b[2],16-b[1],16-a[2],16-a[1])}[k]
                    fs[k]=(tid(t,TINT.get(n) if 'tintindex' in f else None),*u,f.get('rotation',0))
                if x.get('x',0)==180:
                    a,b=[a[0],16-b[1],16-b[2]],[b[0],16-a[1],16-a[2]]; fs={ {'up':'down','down':'up','north':'south','south':'north'}.get(k,k):v for k,v in fs.items()}
                for _ in range(x.get('y',0)//90):
                    a,b=[16-b[2],a[1],a[0]],[16-a[2],b[1],b[0]]; fs={YR[k]:v for k,v in fs.items()}
                bx.append((a,b,[fs.get(k,(-1,0,0,0,0,0)) for k in F]))
        blocks.append(bx)
    with open(out,'wb') as f:
        f.write(struct.pack('<5i',W,H,L,len(blocks),len(imgs))); f.write(np.array(ids,'<u2').tobytes())
        for b in blocks:
            f.write(struct.pack('<i',len(b)))
            for a,c,fs in b:
                f.write(struct.pack('<6f',*a,*c)); [f.write(struct.pack('<6f',*q)) for q in fs]
        for i in imgs: f.write(i.tobytes())
    print(out,W,H,L,len(blocks),'textures',len(imgs),'empty',[s for s,b in zip(states,blocks) if not b][:20])
main(*sys.argv[1:4])
