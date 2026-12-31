"""Makes cities/<name>.png: a whole city as small blocks, for the shader menu.glsl, which walks through it with rays. It is no picture to look at.
usage: python3 city.py FOLDER [NAME ...]     with small.bin, medium.bin ... in the folder, from tools/menus/city/fetch.py and a generated .schem

The city has 160 x 160 cells, 4 x 4 x 4 cells are a brick. Bricks that look the same are saved once. The 256 x 256 pixels, counted row after row:
  0       one for each of 40 x 40 columns of bricks: where its list starts (red + 256 green), how many bricks it is high (blue)
  1600    the lists, two bricks in each pixel: the number of the brick (red + 256 green, blue + 256 alpha), 0 is air
  after   the bricks, 16 pixels each, four cells in x in one pixel: the number of the colour, 0 is air
  row 254 the colours. The first pixel is no colour: where the bricks start (red + 256 green) and how many bricks the city is high (blue)"""
import struct,sys
import numpy as np
CITIES={'small':(160,1),'medium':(240,1.5),'large':(320,2),'mega':(480,3),'ultra':(640,4)}
def load(p):
    b=open(p,'rb').read(); W,H,L,nb,nt=struct.unpack_from('<5i',b); o=20; ids=np.frombuffer(b,'<u2',W*H*L,o).reshape(H,L,W); o+=2*W*H*L; bl=[]
    for i in range(nb):
        n,=struct.unpack_from('<i',b,o); o+=4; bl.append(np.frombuffer(b,'<f4',n*42,o).reshape(n,42)); o+=n*168
    return ids,bl,np.frombuffer(b,'u1',nt*1024,o).reshape(nt,16,16,4).astype(float)
def looks(bl,tx):
    """solid 0..1, top colour, side colour of every kind of block, light is linear"""
    vol=np.zeros(len(bl)); col=np.zeros((len(bl),2,3))
    for i,b in enumerate(bl):
        for part,fs in((0,(1,)),(1,(2,3,4,5))):
            s=np.zeros(3); w=1e-6
            for q in b:
                d=(q[3:6]-q[:3])/16
                for f in fs:
                    F=q[6+f*6:12+f*6]
                    if F[0]<0: continue
                    x0,x1=sorted((int(F[1]),int(F[3]))); y0,y1=sorted((int(F[2]),int(F[4]))); t=tx[int(F[0])][y0:max(y1,y0+1),x0:max(x1,x0+1)].reshape(-1,4); a=t[:,3:]/255; ar=d[0]*d[2] if f==1 else d[1]*max(d[0],d[2])
                    s+=((t[:,:3]/255)**2.2*a).sum(0)/len(t)*ar; w+=a.mean()*ar
            col[i,part]=s/w
        vol[i]=min(1,sum(np.prod(np.maximum(q[3:6]-q[:3],.0))/4096 for q in b)) if len(b) else 0
    m=col.sum(2)<1e-4; col[m[:,0],0]=col[m[:,0],1]; col[m[:,1],1]=col[m[:,1],0]
    return vol,col
def grid(name):
    s,z=CITIES[name]; ids,bl,tx=load(C+f'{name}.bin'); vol,col=looks(bl,tx); H,L,W=ids.shape; print(name,ids.shape,len(bl))
    full=vol[ids]; solid=full>.09; p=np.pad(solid,1); inner=p[1:-1,1:-1,:-2]&p[1:-1,1:-1,2:]&p[1:-1,:-2,1:-1]&p[1:-1,2:,1:-1]&p[:-2,1:-1,1:-1]&p[2:,1:-1,1:-1]
    top=solid&~p[2:,1:-1,1:-1]; side=solid&~inner
    n=160; h=int(np.ceil(H/z)); h=(h+3)//4*4; Y,Z,X=np.nonzero(solid); cx,cz,cy=[np.minimum((a/z).astype(int),m-1) for a,m in((X,n),(Z,n),(Y,h))]; k=(cy*n+cz)*n+cx; N=h*n*n
    cnt=np.bincount(k,full[solid]**.5,N); ex=side[solid]; tp=top[solid]; i=ids[solid]; w=np.where(tp,1.5,1.)*ex; c=np.where(tp[:,None],.7*col[i,0]+.3*col[i,1],col[i,1])
    ws=np.bincount(k,w,N)+1e-9; rgb=np.stack([np.bincount(k,w*c[:,j],N)/ws for j in range(3)],1); room=lambda m,size:np.maximum(np.bincount(np.minimum((np.arange(size)/z).astype(int),m-1),minlength=m),1); most=(room(h,H)[:,None,None]*room(n,L)[None,:,None]*room(n,W)[None,None]).ravel(); occ=cnt>=.3*most # with 1.5 some cells hold 1 block and some 8
    return occ.reshape(h,n,n),rgb.reshape(h,n,n,3)
def bricks(occ,idx):
    h,n,_=occ.shape; return np.where(occ,idx,0).reshape(h//4,4,n//4,4,n//4,4).transpose(0,2,4,1,3,5).reshape(h//4,n//4,n//4,64)
from scipy import ndimage
def shell(occ):
    """Rooms that no light gets into are filled. Gives what is solid and what can be seen."""
    air=np.pad(~occ,((0,1),(1,1),(1,1)),constant_values=True); lab,_=ndimage.label(air); out=(lab==lab[-1,0,0]); occ=~out[:-1,1:-1,1:-1]
    p=np.pad(out,((1,0),(0,0),(0,0)),constant_values=False)[:]; near=ndimage.binary_dilation(out)[:-1,1:-1,1:-1]
    return occ,occ&near
def merge(u,cnt,rgb,budget):
    """Puts the bricks together that look the most alike, until there is room."""
    n=len(u); to=np.arange(n)
    if n<=budget: return to
    o=(u>0).astype('f4'); f=np.concatenate([o*1.0,rgb[u].reshape(n,-1)*.9],1).astype('f4'); q=(f*f).sum(1); d=q[:,None]+q[None]-2*f@f.T; np.fill_diagonal(d,1e9); order=np.argsort(d,1)[:,:24]
    c=np.take_along_axis(d,order,1); alive=np.ones(n,bool); w=cnt.astype(float); import heapq; h=[(c[i,0]*w[i],i,0) for i in range(n)]; heapq.heapify(h); left=n; bad=0
    while left>budget:
        v,i,k=heapq.heappop(h)
        if not alive[i]: continue
        j=order[i,k]
        if not alive[j]:
            if k+1<24: heapq.heappush(h,(c[i,k+1]*w[i],i,k+1))
            continue
        if v<c[i,k]*w[i]-1e-6: heapq.heappush(h,(c[i,k]*w[i],i,k)); continue
        alive[i]=False; to[i]=j; w[j]+=w[i]; left-=1; bad=max(bad,c[i,k])
    for _ in range(40): to=to[to]
    print('  worst that was put together:',round(float(bad),2)); return to
if __name__=='__main__':
    from PIL import Image,ImageEnhance
    import os; C=sys.argv[1].rstrip('/')+'/'; HERE=os.path.dirname(os.path.abspath(__file__))
    for name in sys.argv[2:] or CITIES:
        occ,rgb=grid(name); occ,surf=shell(occ); inner=occ&~surf; g=Image.fromarray((np.clip(rgb,0,1)**(1/2.2)*255).astype('uint8')[surf][None]); g=ImageEnhance.Color(g).enhance(1.15 if CITIES[name][1]<3 else 1.4) # mixed colours are pale
        im=g.quantize(254,Image.MEDIANCUT,dither=0); im=g.quantize(palette=im,dither=0); pal=np.array(im.getpalette()[:254*3]+[0]*(254*3-len(im.getpalette()[:254*3]))).reshape(-1,3); idx=np.zeros(occ.shape,int); idx[surf]=np.asarray(im)[0]+2; idx[inner]=1
        B=bricks(occ,idx); ne=B.any(3); h=ne.shape[0]; tops=np.where(ne.any(0),h-ne[::-1].argmax(0),0); u,inv,cnt=np.unique(B[ne],axis=0,return_inverse=True,return_counts=True); inv=inv.ravel()
        total=int(tops.sum()); start=1600+(total+1)//2; col=np.zeros((256,3)); col[2:]=(pal/255); to=merge(u,cnt,col,(254*256-start)//16); keep,num=np.unique(to[inv],return_inverse=True); N=np.zeros(ne.shape,int); N[ne]=num.ravel()+1
        out=np.zeros((65536,4),'u1'); lst=[]; k=0
        for z in range(40):
            for x in range(40): t=tops[z,x]; out[z*40+x]=(k&255,k>>8,t,255); lst+=list(N[:t,z,x]); k+=t
        lst=np.array(lst+[0]*(total%2)); out[1600:start]=np.stack([lst[::2]&255,lst[::2]>>8,lst[1::2]&255,lst[1::2]>>8],1); b=u[keep].reshape(-1,4); out[start:start+len(b)]=b
        out[254*256]=(start&255,start>>8,h,255); out[254*256+2:255*256,:3]=pal; out[254*256+2:255*256,3]=255
        os.makedirs(f'{HERE}/cities',exist_ok=True); Image.fromarray(out.reshape(256,256,4),'RGBA').save(f'{HERE}/cities/{name}.png',optimize=True); print(name,len(u),'bricks, kept',len(keep),', pixels used',start+len(b),'of 65024')
