from PIL import Image, ImageDraw, ImageFont
import math, random
def hx(s,a=255): s=s.lstrip('#'); return tuple(int(s[i:i+2],16) for i in (0,2,4))+(a,)
OUT=hx('2a1608'); INK=hx('14161c')
G=[hx('7a3d0c'),hx('b8650f'),hx('e8971a'),hx('ffc02e'),hx('ffe066'),hx('fff6c2')]
S=[hx('14161c'),hx('23262f'),hx('343945'),hx('4a5160'),hx('6b7486'),hx('9aa5b8'),hx('d5dde8')]
def coin(size, ang=0.0):
    """Analytic pixel coin with a dollar sign. ang = spin angle in radians."""
    im=Image.new('RGBA',(size,size)); p=im.load(); R=size/2; c=math.cos(ang); s=math.sin(ang)
    w=max(abs(c),0.02); th=abs(s)*0.30; side=1 if s*c>=0 else -1
    for y in range(size):
        for x in range(size):
            u=(x+.5-R)/R; v=(y+.5-R)/R
            if abs(v)>=1: continue
            k=math.sqrt(1-v*v); tot=(w*(1-th/2))
            fx=u-side*th/2*0.9; bx=u+side*th/2*0.9
            face=(fx/tot)**2+v*v
            inface=face<1
            lo=min(-side*th*.45,side*th*.45)-tot*k; hi=max(-side*th*.45,side*th*.45)+tot*k
            if not(lo<=u<=hi): continue
            px=2.4/size
            if u-lo<px or hi-u<px or abs(v)>1-px*1.0: p[x,y]=OUT; continue
            if not inface:
                p[x,y]=G[1] if (y//2)%2 else G[0]; continue
            fu=fx/tot; r=math.sqrt(face); d=(-fu-v)   # light from top left
            if r>0.76:
                p[x,y]=G[5] if d>0.95 else G[4] if d>0.25 else G[2] if d>-0.6 else G[1]
            elif r>0.67: p[x,y]=G[1] if d>-0.2 else G[3]
            else:
                col=G[3] if d>-0.35 else G[2]
                m=fu   # the same way round on both sides, so it can always be read
                q=EMB[min(18,max(0,int((v+0.66)/1.32*19)))][min(18,max(0,int((m+0.66)/1.32*19)))]
                if q!='.' and r<0.67: col={'#':OUT,'o':G[4],'f':G[0],'s':G[5]}[q]
                p[x,y]=col
    return im
EMB="""...................
........###........
........###........
.....#########.....
....###########....
...####.###.####...
...###..###........
...####.###........
....#########......
.....##########....
......##########...
........###.####...
........###..###...
...####.###.####...
....###########....
.....#########.....
........###........
........###........
...................""".split()
DIG={'0':"01110 11011 11011 11011 11011 11011 01110",'1':"00110 01110 00110 00110 00110 00110 01111",
'2':"01110 11011 00011 00110 01100 11000 11111",'3':"11110 00011 00011 01110 00011 00011 11110",
'4':"00011 00111 01111 11011 11111 00011 00011",'5':"11111 11000 11110 00011 00011 11011 01110",
'6':"01110 11000 11000 11110 11011 11011 01110",'7':"11111 00011 00110 00110 01100 01100 01100",
'8':"01110 11011 11011 01110 11011 11011 01110",'9':"01110 11011 11011 01111 00011 00011 01110",
'+':"00000 00100 00100 11111 00100 00100 00000",'-':"00000 00000 00000 11111 00000 00000 00000",
',':"00 00 00 00 11 11 01",'.':"00 00 00 00 00 11 11",
'K':"11011 11011 11110 11100 11110 11011 11011",'M':"10001 11011 11111 11111 10101 10001 10001",
'B':"11110 11011 11011 11110 11011 11011 11110",'x':"00000 00000 11011 01110 01110 11011 00000"}
CH='0123456789+-,.KMBx'
def glyph(ch,s,ramp=None):
    ramp=ramp or [G[5],G[4],G[4],G[3],G[3],G[2],G[2]]
    rows=DIG[ch].split(); w=len(rows[0]); im=Image.new('RGBA',(w*s+4,7*s+5))
    for dx,dy in [(a,b) for a in(-2,-1,0,1,2) for b in(-2,-1,0,1,2,3) if abs(a)+abs(min(b,2))<4]:
        for j,r in enumerate(rows):
            for i,c in enumerate(r):
                if c=='1': im.paste(OUT,(2+i*s+dx,2+j*s+dy,2+i*s+dx+s,2+j*s+dy+s))
    for j,r in enumerate(rows):
        for i,c in enumerate(r):
            if c=='1': im.paste(ramp[j],(2+i*s,2+j*s,2+i*s+s,2+j*s+s))
    return im
def alpha(im,a):
    im=im.copy(); im.putalpha(im.getchannel('A').point(lambda v:int(v*a))); return im
def outline(im,col=INK):
    a=im.getchannel('A'); o=Image.new('RGBA',im.size); W,H=im.size; p=a.load(); q=o.load()
    for y in range(H):
        for x in range(W):
            if p[x,y]==0 and any(0<=x+i<W and 0<=y+j<H and p[x+i,y+j] for i,j in((1,0),(-1,0),(0,1),(0,-1))): q[x,y]=col
    o.alpha_composite(im); return o
