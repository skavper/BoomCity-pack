"""Pictures of the pack's own item models, the way the inventory shows them. Nothing here is drawn: only models and their textures."""
import json,math,os
import numpy as np
from PIL import Image
def rot(ax,d):
    a=math.radians(d);c,s=math.cos(a),math.sin(a)
    return np.array({'x':[[1,0,0],[0,c,-s],[0,s,c]],'y':[[c,0,s],[0,1,0],[-s,0,c]],'z':[[c,-s,0],[s,c,0],[0,0,1]]}[ax])
V={'north':lambda a,b:[(b[0],b[1],a[2]),(b[0],a[1],a[2]),(a[0],a[1],a[2]),(a[0],b[1],a[2])],
 'south':lambda a,b:[(a[0],b[1],b[2]),(a[0],a[1],b[2]),(b[0],a[1],b[2]),(b[0],b[1],b[2])],
 'west':lambda a,b:[(a[0],b[1],a[2]),(a[0],a[1],a[2]),(a[0],a[1],b[2]),(a[0],b[1],b[2])],
 'east':lambda a,b:[(b[0],b[1],b[2]),(b[0],a[1],b[2]),(b[0],a[1],a[2]),(b[0],b[1],a[2])],
 'up':lambda a,b:[(a[0],b[1],a[2]),(a[0],b[1],b[2]),(b[0],b[1],b[2]),(b[0],b[1],a[2])],
 'down':lambda a,b:[(a[0],a[1],b[2]),(a[0],a[1],a[2]),(b[0],a[1],a[2]),(b[0],a[1],b[2])]}
def load(assets,name):
    ns,p=name.split(':'); return json.load(open(f'{assets}/{ns}/models/{p}.json'))
def tex(assets,t,m):
    while t.startswith('#'): t=m[t[1:]]
    ns,p=t.split(':') if ':' in t else ('minecraft',t)
    return np.asarray(Image.open(f'{assets}/{ns}/textures/{p}.png').convert('RGBA')).astype(float)
def render(assets,name,size,rotation=None,ss=4,fill=.96,wide=None,light=(-.35,.8,.55)):
    """Fits the model into size x (wide or size) pixels."""
    j=load(assets,name); g=j.get('display',{}).get('gui',{}); r=rotation or g.get('rotation',[0,0,0])
    R=rot('x',r[0])@rot('y',r[1])@rot('z',r[2]); cache={}; quads=[]
    for e in j['elements']:
        a,b=e['from'],e['to']; q=e.get('rotation'); E=np.eye(3); o=np.zeros(3)
        if q:
            o=np.array(q['origin'],float)
            E=rot(q['axis'],q['angle']) if 'axis' in q else rot('z',q.get('z',0))@rot('y',q.get('y',0))@rot('x',q.get('x',0))
        for s,f in e['faces'].items():
            P=np.array(V[s](a,b),float); P=(P-o)@E.T+o; P=(P-8)@R.T
            n=np.cross(P[1]-P[0],P[2]-P[1]); l=np.linalg.norm(n)
            if l<1e-9: continue
            n/=l
            if n[2]<=1e-4: continue
            t=f['texture']
            if t not in cache: cache[t]=tex(assets,t,j['textures'])
            u=f.get('uv'); uv=np.array([(u[0],u[1]),(u[0],u[3]),(u[2],u[3]),(u[2],u[1])],float) if u else np.array([(0,0),(0,16),(16,16),(16,0)],float)
            uv=np.roll(uv,-(f.get('rotation',0)//90),0)
            quads.append((P,uv,n,cache[t]))
    A=np.concatenate([q[0] for q in quads]); lo,hi=A[:,:2].min(0),A[:,:2].max(0)
    W=(wide or size)*ss;H=size*ss; k=min(W/(hi[0]-lo[0]),H/(hi[1]-lo[1]))*fill; c=(lo+hi)/2
    img=np.zeros((H,W,4)); zb=np.full((H,W),-1e9); L=np.array(light);L/=np.linalg.norm(L)
    for P,uv,n,T in quads:
        X=(P[:,0]-c[0])*k+W/2; Y=H/2-(P[:,1]-c[1])*k; Z=P[:,2]
        sh=min(1.12,.5+.62*max(0,n@L))
        x0,x1=max(0,int(X.min())),min(W,int(X.max())+2); y0,y1=max(0,int(Y.min())),min(H,int(Y.max())+2)
        if x0>=x1 or y0>=y1: continue
        gx,gy=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5)
        # parallelogram: p = P0 + s*(P3-P0) + t*(P1-P0)
        ax,ay=X[3]-X[0],Y[3]-Y[0]; bx,by=X[1]-X[0],Y[1]-Y[0]; d=ax*by-ay*bx
        if abs(d)<1e-9: continue
        s=((gx-X[0])*by-(gy-Y[0])*bx)/d; t=((gy-Y[0])*ax-(gx-X[0])*ay)/d
        z=Z[0]+s*(Z[3]-Z[0])+t*(Z[1]-Z[0]); m=(s>=0)&(s<=1)&(t>=0)&(t<=1)&(z>zb[y0:y1,x0:x1])
        U=uv[0]+s[...,None]*(uv[3]-uv[0])+t[...,None]*(uv[1]-uv[0]); h,w=T.shape[:2]
        h=min(h,w) if h%w==0 else h
        px=T[np.clip((U[...,1]/16*h).astype(int),0,h-1),np.clip((U[...,0]/16*w).astype(int),0,w-1)]
        m&=px[...,3]>25; o=px.copy(); o[...,:3]=np.clip(o[...,:3]*sh,0,255); o[...,3]=255
        img[y0:y1,x0:x1][m]=o[m]; zb[y0:y1,x0:x1][m]=z[m]
    a=img[...,3:]/255; p=(img[...,:3]*a).reshape(H//ss,ss,W//ss,ss,3).mean((1,3)); a=a.reshape(H//ss,ss,W//ss,ss,1).mean((1,3))
    return Image.fromarray(np.concatenate([np.where(a>0,p/np.maximum(a,1e-6),0),a*255],-1).round().astype('uint8'),'RGBA')
