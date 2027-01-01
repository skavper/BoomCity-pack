"""Smooth letters for the skill tree: the letters of the game with their steps made into slanted lines, as the xBR way of making pixel pictures bigger does it. Nothing is copied
from a pack that has such letters. Here every pixel of a letter loses the corners where the line goes on slantwise, and the gap between the two is filled.
A picture holds how far every point is from the edge of its letter, and the shader makes sharp letters of any size out of that, with a dark edge around them."""
import numpy as np
from PIL import Image
FAR=4                                                   # how many pixels away from the edge the picture still knows it
FINE=8                                                  # drawn so much finer first
GAP=1                                                   # between two letters
def setup(al):
    """al: the letters, as rows of # and . with the feet of the capitals in the 7th."""
    global LETTERS,KEYS; LETTERS=dict(al); LETTERS[' ']=['...']*8; KEYS=''.join(sorted(al))
def wide(t): return sum(len(LETTERS[c][0])+GAP for c in t)-GAP
def rows(t):
    out=['']*9
    for c in t:
        l=LETTERS[c]
        for j in range(9): out[j]+=(l[j] if j<len(l) else '.'*len(l[0]))+'.'*GAP
    return [r[:-GAP] for r in out]
def shape(t,px):
    """The smooth text, px x FINE for every pixel of the letters."""
    r=rows(t); n=round(px*FINE); h,w=len(r),len(r[0]); on=lambda x,y:0<=x<w and 0<=y<h and r[y][x]=='#'
    M=n; out=np.zeros((h*n+2*M,w*n+2*M),bool); gy,gx=np.mgrid[0:3*n,0:3*n]; u,v=(gx+.5)/n-1.5,(gy+.5)/n-1.5          # 0, 0 is the middle of the pixel
    link=lambda x,y,a,b:on(x+a,y+b) and not on(x+a,y) and not on(x,y+b)
    for y in range(h):
        for x in range(w):
            if not on(x,y): continue
            s=(abs(u)<=.5)&(abs(v)<=.5)
            for a in(-1,1):
                for b in(-1,1):
                    if not(on(x+a,y) or on(x,y+b) or on(x+a,y+b)) and (link(x,y,a,-b) or link(x,y,-a,b)): s&=(u*a+v*b)*.70711<=.5
            for a in(-1,1):
                if link(x,y,a,1): along=(u*a+v)*.70711; s|=(abs(u*a-v)*.70711<=.5)&(along>=0)&(along<=1.41422)
            out[y*n:y*n+3*n,x*n:x*n+3*n]|=s
    return out[M:-M,M:-M]
def draw(t,px,w,h,x,base):
    """A text with its left end at x and its feet at base, in w x h pixels: 128 is the edge, more is inside."""
    s=shape(t,px); a=np.zeros((h*FINE,w*FINE),bool); top,left=round(base*FINE)-7*round(px*FINE),x*FINE
    assert top>=0 and left+s.shape[1]<=w*FINE,t
    s=s[:h*FINE-top]; a[top:top+s.shape[0],left:left+s.shape[1]]=s
    e=np.zeros_like(a); e[:,1:]|=a[:,1:]!=a[:,:-1]; e[1:]|=a[1:]!=a[:-1]; ey,ex=np.nonzero(e)
    gy,gx=np.mgrid[0:h,0:w]; cy,cx=(gy+.5)*FINE,(gx+.5)*FINE
    d=np.sqrt(((cy[...,None]-ey)**2+(cx[...,None]-ex)**2).min(-1))/FINE
    return Image.fromarray(np.clip(128+np.where(a[gy*FINE+FINE//2,gx*FINE+FINE//2],d,-d)*128/FAR,0,255).astype('uint8'))
class Sheet:
    """Three pictures in one: red, green and blue."""
    def __init__(s,w,h): s.parts=[Image.new('L',(w,h)) for _ in range(3)]
    def put(s,im,x,y,part): s.parts[part].paste(im,(x,y))
    def on(s,im,y):
        w,h=s.parts[0].size; im.paste(Image.merge('RGBA',[*s.parts,Image.new('L',(w,h),255)]),(0,y)); return im
# ----- the letters for everything around the hexagons. SkillPage.java writes with them -----
CELL,ZOOM,LEFT,BASE=32,3,4,25
def letters(im):
    s=Sheet(256,224)
    for i,c in enumerate(KEYS): s.put(draw(c,ZOOM,CELL,CELL,LEFT,BASE),i%8*CELL,i//8%7*CELL,i//56)
    return s.on(im,0)
def widths(): return [(len(LETTERS[c][0])+GAP)*1000 for c in ' '+KEYS]
