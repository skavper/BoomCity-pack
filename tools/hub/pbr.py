"""Bumps, shine and metal for a model of Gennie, without a shader mod.   Used by gennie.py for every model whose boxes say what they are made of.

A box called steel_mast is steel, paint_door is painted metal, and so on (MADE). The picture of such a model gets three parts beside each other, all of
SIDE x SIDE pixels: the colour, then which way each pixel looks and how dark its corner is, then how rough, how metal and how bright it is by itself. item.fsh
of the pack finds the other two parts from the colour, and lights the pixel with all of that. The last two bits of red, green and blue say which part it is
(SIGN), so no other item is touched. A pixel is one of ours only when all three fit."""
import numpy as np
SIDE=1024
SIGN=((1,2,1),(2,3,1),(3,1,2))
#        rough metal bright bump
MADE={'paint':(.42,.06,0,.6),'steel':(.3,1,0,.8),'rubber':(.86,0,0,.6),'glass':(.06,.0,0,0),'fabric':(.95,0,0,.9),'glow':(.5,0,1,0),'skin':(.7,0,0,.2)}
def kind(name): return name.split('_')[0] if name.split('_')[0] in MADE else None
def fits(cubes): return sum(kind(c['name']) is not None for c in cubes)>len(cubes)*.8
def sign(part,which):
    """part: 0 to 1 for each pixel."""
    return (np.clip(np.round(part*63),0,63).astype(np.uint8)<<2)|np.array(SIGN[which],np.uint8)
def make(colour,cubes):
    """colour: H x W x 4. Gives SIDE x 3 SIDE x 4. The places in the picture stay the same, so u only has to be made smaller."""
    H,W=colour.shape[:2]; assert SIDE%W==0 and SIDE%H==0,(W,H); by=SIDE//W; assert by==SIDE//H,'the picture has to be square'
    big=colour.repeat(by,0).repeat(by,1); lum=(big[...,:3]@np.array([.3,.59,.11]))/255
    rough=np.full((SIDE,SIDE),.6); metal=np.zeros((SIDE,SIDE)); glow=np.zeros((SIDE,SIDE)); nx=np.zeros((SIDE,SIDE)); ny=np.zeros((SIDE,SIDE)); shade=np.ones((SIDE,SIDE))
    for c in cubes:
        r,m,g,b=MADE[kind(c['name']) or 'paint']
        for q in c['faces'].values():
            if not q: continue
            x0,x1=sorted((q[0]*by,q[2]*by)); y0,y1=sorted((q[1]*by,q[3]*by)); x0,y0,x1,y1=int(np.floor(x0)),int(np.floor(y0)),int(np.ceil(x1)),int(np.ceil(y1))
            if x1<=x0 or y1<=y0: continue
            s=np.s_[y0:y1,x0:x1]; L=lum[s]; mean=L.mean(); h,w=L.shape
            # Lighter than the rest of its side: worn to the metal or polished. Darker: a groove with dirt in it.
            off=np.clip((L-mean)*4,-1,1)
            rough[s]=np.clip(r-.16*off*(r<.9),.05,1); metal[s]=np.clip(m+(.5*np.clip(off-.25,0,1) if c['name'].startswith('paint') else 0),0,1); glow[s]=g*np.clip(L*1.3,0,1); shade[s]=np.clip(1+.5*np.minimum(off,0),.4,1)
            # What is lighter stands higher.
            P=np.pad(L,1,mode='edge'); gx=(P[1:-1,2:]-P[1:-1,:-2])*2.6*b; gy=(P[2:,1:-1]-P[:-2,1:-1])*2.6*b
            # The edges of the box are round, so they catch the light.
            if g==0 and w>=3*by: k=max(1,by); gx[:,:k]+=.42; gx[:,-k:]-=.42
            if g==0 and h>=3*by: k=max(1,by); gy[:k]+=.42; gy[-k:]-=.42
            n=np.sqrt(gx*gx+gy*gy+1); nx[s]=-gx/n; ny[s]=-gy/n
    # Wiped and touched here and there. That is only seen where the light shines on it, the colours stay calm.
    dice=np.random.default_rng(3); f=np.hypot(np.fft.fftfreq(SIDE)[:,None],np.fft.fftfreq(SIDE)[None])*SIDE; wear=np.fft.ifft2(np.fft.fft2(dice.normal(size=(SIDE,SIDE)))*np.exp(-(f/110)**2)).real; rough=np.clip(rough+wear/wear.std()*.055*(rough>.1)*(rough<.85),.05,1)
    out=np.zeros((SIDE,SIDE*3,4),np.uint8); A=big[...,3]
    for i,p in enumerate((big[...,:3]/255,np.stack([(nx*31+31)/63,(ny*31+31)/63,shade],-1),np.stack([rough,metal,glow],-1))): out[:,i*SIDE:(i+1)*SIDE,:3]=sign(p,i); out[:,i*SIDE:(i+1)*SIDE,3]=A if i==0 else 255
    return out
