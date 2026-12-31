import numpy as np,sys
from PIL import Image
OUT=sys.argv[1]
def make(name,hw,hl,head,light,dark,edge,wood,woodl,grip,band=None,stripe=None,tip=None,start=5.5):
    """hw: half of the thickness of the head, hl: half of its length, along the diagonal."""
    im=np.zeros((32,32,4),np.uint8); c=lambda h:tuple(int(h[i:i+2],16) for i in(0,2,4))+(255,)
    cx,cy=19.5,12.5
    for y in range(32):
        for x in range(32):
            u=((x-cx)-(y-cy))/2      # along the handle, up right
            v=((x-cx)+(y-cy))/2      # along the head, down right
            col=None
            if abs(v)<=1.25 and -14<=u<=0: col=grip if u<-10 else woodl if v<-.25 else wood
            if band and abs(v)<=2.6 and -hw-1.2<=u<-hw+.3: col=band
            if abs(u)<=hw and abs(v)<=hl:
                col=head
                if stripe and int((v+u*.9+40)//2)%2: col=stripe
                if u>hw-1: col=edge
                elif u>hw-2 and not stripe: col=light
                if abs(v)>hl-2.2: col=tip or dark
                if tip and abs(v)>hl-2.2 and u>hw-1: col=edge
            if col: im[y,x]=c(col)
    a=im[...,3]>0; p=np.pad(a,1); near=p[:-2,1:-1]|p[2:,1:-1]|p[1:-1,:-2]|p[1:-1,2:]
    im[near&~a]=(21,22,26,255); Image.fromarray(im,'RGBA').save(f'{OUT}/{name}.png')
make('basic_hammer',2.2,4.2,'8d8d8d','a8a8a8','6f6f6f','c4c4c4','7a4a21','a8703a','5c3516')
make('wrecker',3.6,8.2,'ffc02a','ffd766','3a3d46','ffe9a3','4c4f5a','70747f','d9342b',band='c9ccd4',stripe='1d1e23',tip='5a5e6a')
make('mega_hammer',4.6,9.2,'7d2fd0','a65cf0','4d1a8a','d9a8ff','2b2d35','4c4f5a','ffc02a',band='ffc02a',tip='ffc02a')
