"""Draws the slim dark signs of the Hub.   usage: python3 tools/hub/signs.py
It also draws the small map of the base from hub.schem and hub.json in ../boomcity, so run server/hub/hub.py there first.
server/hub/hub.py of BoomCity puts them up: boomhub:sign_<name>, one block wide, so the scale there is how many blocks wide it is."""
import gzip,json,math,os,sys
from PIL import Image
H=os.path.dirname(os.path.abspath(__file__)); A=H+'/../../pack/assets/boomhub/'; sys.path.insert(0,H+'/../citymenu')
from letters import TINY
DARK,LINE,WHITE=(20,22,27,255),(44,48,57,255),(240,242,246,255)
ACCENT={'REPAIR':(255,150,40),'HAMMERS':(255,214,50),'LAUNCHERS':(240,80,66),'BOMBS':(236,110,220),'VEHICLES':(120,214,52),'HELIPAD':(96,184,240)}
ICON={'REPAIR':'...###...|..#...#..|..#......|..##...#.|...#####.|..###....|.###.....|###......|.#.......','HAMMERS':'.#######.|.#######.|.#######.|....#....|....#....|....#....|....#....|....#....|....#....',
'LAUNCHERS':'......###|.....####|....####.|.#.####..|.#####...|..###....|.#####...|#..#.....|#........','BOMBS':'......#.#|.....#...|...##..#.|..####...|.######..|.######..|.######..|..####...|.........',
'VEHICLES':'.........|...####..|########.|...#####.|.........|.#######.|#.#.#.#.#|.#######.|.........','HELIPAD':'#########|....#....|..#####..|.##..##.#|.########|..#####..|...#.#...|.#######.|.........'}
def draw(im,rows,x,y,c,k=1):
    for j,r in enumerate(rows):
        for i,p in enumerate(r):
            if p=='#': im.paste(c,(x+i*k,y+j*k,x+(i+1)*k,y+(j+1)*k))
def wide(t,k=1): return sum((len(TINY[c][0])+1)*k for c in t)-k
def write(im,t,x,y,c,k=1):   # a space is 3 wide
    for ch in t:
        if ch!=' ': draw(im,TINY[ch],x,y,c,k)
        x+=(len(TINY[ch][0])+1 if ch!=' ' else 4)*k
def panel(w,h):
    im=Image.new('RGBA',(w,h),(0,0,0,0)); im.paste(LINE,(1,0,w-1,h)); im.paste(LINE,(0,1,w,h-1)); im.paste(DARK,(1,1,w-1,h-1)); return im
def save(name,im,back=True):
    """A flat plate, one block wide. Its picture is a square, because the game wants that."""
    w,h=im.size; n=max(w,h); sq=Image.new('RGBA',(n,n),(0,0,0,0)); sq.paste(im,(0,0)); sq.save(A+f'textures/item/{name}.png',optimize=True)
    u,v=16*w/n,16*h/n; t=16*h/w; dark={'uv':[u*.5,v*.04,u*.52,v*.06],'texture':'#t'}; f={'south':{'uv':[0,0,u,v],'texture':'#t'},'north':{'uv':[0,0,u,v],'texture':'#t'} if back else dark}
    for s in('east','west','up','down'): f[s]=dark
    y0=8-t/2; json.dump({'textures':{'t':f'boomhub:item/{name}','particle':f'boomhub:item/{name}'},'elements':[{'from':[0,round(y0,4),7.8],'to':[16,round(y0+t,4),8.2],'faces':f}]},open(A+f'models/item/{name}.json','w'))
    json.dump({'model':{'type':'model','model':f'boomhub:item/{name}'}},open(A+f'items/{name}.json','w'))
def blocks(path):
    """The names of the blocks of a schematic made by hub.py, as [y][z][x]."""
    d=gzip.open(path).read()
    def num(key,n): i=d.index(key.encode())+len(key); return int.from_bytes(d[i:i+n],'big')
    w,h,l=num('Width',2),num('Height',2),num('Length',2); names={}; i=d.index(b'Palette',d.index(b'PaletteMax')+10)+7
    while d[i]==3: n=int.from_bytes(d[i+1:i+3],'big'); names[int.from_bytes(d[i+3+n:i+7+n],'big')]=d[i+3:i+3+n].decode().split('[')[0].replace('minecraft:',''); i+=7+n
    i=d.index(b'BlockData')+13; return [[[names[d[i+(y*l+z)*w+x]] for x in range(w)] for z in range(l)] for y in range(h)]
def base_map():
    """Two pixels for every block, dark like the menus. North is up."""
    G=H+'/../../../boomcity/'; B=blocks(G+'physics/src/main/resources/hub.schem'); hub=json.load(open(G+'voxels/src/main/resources/hub.json')); w,l=len(B[0][0]),len(B[0]); K,X,Y=2,8,22
    im=panel(w*K+2*X,l*K+Y+X); sea,sand=(27,52,84,255),(92,84,62,255); im.paste(sand,(X,Y,X+w*K,Y+l*K))
    for x in range(w): im.paste(sea,(X+x*K,Y+int(33+2*math.sin(x/9)+math.sin(x/4))*K,X+x*K+K,Y+l*K))
    tone=(('yellow',(150,122,34)),('orange',(176,104,34)),('red_',(168,62,54)),('magenta',(150,72,140)),('lime',(88,146,46)),('leaves',(44,88,40)),('white',(150,154,160)),('black',(36,39,46)),('gray_concrete',(48,52,60)),('deepslate',(36,39,46)))
    for z in range(l):
        for x in range(w):
            t=next((B[y][z][x] for y in range(len(B)-1,-1,-1) if B[y][z][x] not in('air','structure_void','barrier')),None)
            if t: im.paste(next((c for k,c in tone if k in t and 'light' not in t),(82,87,96))+(255,),(X+x*K,Y+z*K,X+x*K+K,Y+z*K+K))
    write(im,'BASE MAP',X,8,WHITE,1)
    def tag(n,x,z,c):
        t=wide(n); x=min(max(X+int(x*K)-t//2,X+3),X+w*K-t-3); y=Y+int(z*K)-2; im.paste(DARK,(x-3,y-3,x+t+3,y+8)); im.paste(c,(x-3,y+8,x+t+3,y+9)); write(im,n,x,y,WHITE)
    for p in hub['props']:
        n=p[0].split('sign_')[-1].upper() if 'sign_' in p[0] else 'HELIPAD' if p[0]=='@helicopter' else None
        if n: tag(n,p[1],p[3]+(3 if n=='VEHICLES' else 0),ACCENT[n]+(255,))
    for q in hub['props']:
        if q[0]=='boomhub:base_map': x,y=X+int(q[1]*K),Y+int(q[3]*K); im.paste(WHITE,(x-2,y-2,x+3,y+3)); im.paste((230,60,50,255),(x-1,y-1,x+2,y+2))
    save('base_map',im)
if __name__=='__main__':
    base_map()
    for n,c in ACCENT.items():
        c=c+(255,); W_,H_=72,13; im=panel(W_,H_); text=wide(n); x=(W_-(9+5+text))//2
        draw(im,ICON[n].split('|'),x,2,c); write(im,n,x+14,4,WHITE); save('sign_'+n.lower(),im)
