"""Makes the pictures and fonts of the menus, and menu.json for the plugin.   usage: python3 tools/menus/menu.py [path/to/BoomCity]
Run it again after a weapon model changed or a weapon was added, then python3 tools/build.py.

The weapons are pictures of the pack's own item models (WEAPONS below), the city is a picture of the map (city/picture.py).

How a menu works: a dialog is lines of text 9 pixels apart, and every picture is a letter of a font. All coordinates here are for the
smallest size, 320 x 188. The other sizes are 1.5 and 2 times that. A line's letters have no fixed order, so what lies on top goes on a
later line: layer 0 (background) on the first line, 1 (rows), 2 (pictures, buttons) and 3 (text) on lines below. Nothing over 256 x 256."""
import json,math,os,shutil,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from models import render
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(os.path.dirname(HERE)); A=f'{ROOT}/pack/assets'
# The id of the weapon in Arm.java of the plugin, and the model that people hold.
WEAPONS={'hammer':'boomcity:item/sledgehammer','rocket':'boomweapons:item/rpg/full','missile':'boomweapons:item/rpg/full',
 'dynamite':'boomweapons:item/dynamite','big_bomb':'boomweapons:item/big_bomb'}
# size: how much bigger, lines of text. The page is as big as the text block of the dialog: 320 * k wide, 9 * lines + 8 high.
SIZES={'s':(1,20),'m':(1.5,31),'l':(2,41)}
W,H=320,188
hx=lambda s,a=255:(int(s[0:2],16),int(s[2:4],16),int(s[4:6],16),a)
DARK=hx('0c0e15'); GLASS=(12,14,21,222); LINE=hx('323a52'); WHITE=hx('ffffff'); MUTED=hx('9fa9c2'); ORANGE=hx('ff8a1f')
BUTTONS={'green':('35b558','6fe08a','1f7a3c'),'blue':('2f7de0','74b0ff','1c4f96'),'grey':('39415a','525c7a','262c3f'),'orange':('e8770f','ffb45c','96480a')}

class Art:
    """Draws in page units on a picture with 2 texture pixels per interface pixel."""
    def __init__(s,k,im=None,w=0,h=0):
        s.k=k*2; s.im=im or Image.new('RGBA',(math.ceil(w*k)*2,math.ceil(h*k)*2))
    def rect(s,x,y,w,h,c):
        x0,y0,x1,y1=(round(v*s.k) for v in(x,y,x+w,y+h))
        if c[3]==255: ImageDraw.Draw(s.im).rectangle((x0,y0,x1-1,y1-1),fill=c)
        else: s.im.alpha_composite(Image.new('RGBA',(x1-x0,y1-y0),c),(x0,y0))
    def box(s,x,y,w,h,fill,line=None,cut=1):
        """A box without its corner pixels."""
        def shape(x,y,w,h,c):
            s.rect(x+cut,y,w-2*cut,cut,c); s.rect(x,y+cut,w,h-2*cut,c); s.rect(x+cut,y+h-cut,w-2*cut,cut,c)
        if line:
            L=Art(s.k/2,w=w+1,h=h+1); shape_on=L.box; L.box(0,0,w,h,line,None,cut); i=Art(s.k/2,w=w+1,h=h+1); i.box(1,1,w-2,h-2,WHITE,None,cut)
            f=Image.new('RGBA',L.im.size,fill); L.im.paste(f,(0,0),i.im.getchannel('A')); s.im.alpha_composite(L.im,(round(x*s.k),round(y*s.k)))
        else: shape(x,y,w,h,fill)
    def letters(s,t,x,y,c,z=1,middle=False):
        """Text that never changes. In the pixels of Minecraft's own letters, drawn here from SHAPES."""
        if middle: x-=(sum(len(SHAPES[ch][0])+1 for ch in t)-1)*z/2
        for ch in t:
            for j,row in enumerate(SHAPES[ch]):
                for i,on in enumerate(row):
                    if on=='#': s.rect(x+i*z,y+j*z,z,z,c)
            x+=(len(SHAPES[ch][0])+1)*z
    def put(s,im,x,y): s.im.alpha_composite(im,(max(0,round(x*s.k)),max(0,round(y*s.k))))
def shape(t): return [r.ljust(max(map(len,t.split('|'))),'.') for r in t.split('|')]
SHAPES={k:shape(v) for k,v in {'x':'#...#|.#.#.|..#..|.#.#.|#...#','<':'...#|..#.|.#..|#...|.#..|..#.|...#','-':'.....|.....|.....|#####','+':'.....|..#..|..#..|#####|..#..|..#..',
 'W':'#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#','e':'.....|.....|.###.|#...#|#####|#....|.####','a':'.....|.....|.###.|....#|.####|#...#|.####','p':'.....|.....|#.##.|##..#|#...#|####.|#....|#....',
 'o':'.....|.....|.###.|#...#|#...#|#...#|.###.','n':'.....|.....|####.|#...#|#...#|#...#|#...#','s':'.....|.....|.####|#....|.###.|....#|####.',
 'S':'.####|#....|.###.|....#|....#|#...#|.###.','i':'#|.|#|#|#|#|#','z':'.....|.....|#####|...#.|..#..|.#...|#####',' ':'...'}.items()}

def shadow(im,k):
    p=round(4*k); o=Image.new('RGBA',(im.width+3*p,im.height+3*p)); m=Image.new('L',o.size); m.paste(im.getchannel('A'),(round(p*1.6),round(p*1.7)))
    o.paste((0,0,0,255),(0,0),m.filter(ImageFilter.GaussianBlur(1.3*k)).point(lambda v:v*120//255)); o.alpha_composite(im,(p,p)); return o
def weapon(model,w,h,k):
    """The model as the inventory shows it, as big as fits."""
    ns,p=model.split(':'); j=json.load(open(f'{A}/{ns}/models/{p}.json')); W_,H_=round(w*k)*2,round(h*k)*2
    if 'elements' in j: im=render(A,model,H_,wide=W_)
    else:                                                      # a flat item: its texture, in whole pixels
        ns,p=j['textures']['layer0'].split(':'); im=Image.open(f'{A}/{ns}/textures/{p}.png').convert('RGBA'); im=im.crop(im.getbbox())
        z=max(1,min(W_//im.width,H_//im.height)); im=im.resize((im.width*z,im.height*z),0)
    return im.crop(im.getbbox())
def coin(k,size):
    im=Image.open(f'{A}/boomcity/textures/item/coin.png').convert('RGBA'); im=im.crop(im.getbbox()); n=round(size*k)*2; return im.resize((n,n),Image.LANCZOS if n<im.width else 0)

def base(size,k,lines,dim):
    im=Image.open(f'{HERE}/city/{size}.png').convert('RGBA'); assert im.size==(int(W*k)*2,(lines*9+8)*2),(size,im.size)
    if dim: im=im.filter(ImageFilter.GaussianBlur(3*k)); im.alpha_composite(Image.new('RGBA',im.size,(14,17,26,208)))
    else:
        y=np.linspace(0,1,im.height); a=np.interp(y,[0,.12,.5,.72,1],[70,0,0,215,245]); v=np.zeros((im.height,im.width,4)); v[...,:3]=DARK[:3]; v[...,3]=a[:,None]; im.alpha_composite(Image.fromarray(v.astype('uint8'),'RGBA'))
    return Art(k,im)
def head(p,k):
    p.box(219,10,76,14,GLASS,cut=2); p.put(coin(k,12),220,11); p.box(299,10,14,14,GLASS,cut=2); p.letters('x',303.5,14.5,WHITE)
def edge(p):
    """The game draws a white line on the edge of the block that was clicked. This lies exactly on top of it."""
    w,h=p.im.size; d=ImageDraw.Draw(p.im); [d.rectangle((i,i,w-1-i,h-1-i),outline=DARK) for i in range(3)]
def hub(size,k,lines):
    p=base(size,k,lines,False); head(p,k); p.box(7,10,116,14,GLASS,cut=2); p.box(127,10,57,14,GLASS,cut=2); p.letters('Size',145,13.5,MUTED); p.letters('-',134,14,WHITE); p.letters('+',172,14,WHITE)
    for i,c in enumerate(('5aa9ff','ff8a1f','ff5447')): x=8+i*103; p.box(x,108,98,72,(27,33,48,236),LINE,cut=2); p.rect(x+3,109,92,1.5,hx(c))
    edge(p); return p.im
def weapons(size,k,lines):
    p=base(size,k,lines,True); head(p,k); p.box(7,10,14,14,GLASS,cut=2); p.letters('<',12,13.5,WHITE); p.letters('Weapons',27,9,WHITE,2)
    p.box(133,31,180,149,(22,27,40,242),LINE,cut=2); h,w=round(56*p.k),round(176*p.k); y,x=np.mgrid[0:h,0:w]; r=np.hypot((x-103*p.k)/(92*p.k),(y-30*p.k)/(36*p.k))
    g=np.zeros((h,w,4)); g[...,:3]=ORANGE[:3]; g[...,3]=np.clip(1-r,0,1)**1.4*150; p.put(Image.fromarray(g.astype('uint8'),'RGBA'),135,33)
    for i in range(3): p.rect(140,92+i*21,166,.5,LINE)
    edge(p); return p.im
def button(k,w,h,c):
    f,hi,lo=map(hx,BUTTONS[c]); p=Art(k,w=w,h=h); p.box(0,0,w,h,DARK); p.box(1,1,w-2,h-2,f,cut=.5); p.rect(1.5,1,w-3,1,hi); p.rect(1.5,h-2,w-3,1,lo); return p.im
def bar(k,n,of):
    p=Art(k,w=74,h=5); w=(74-2*(of-1))/of
    for i in range(of): p.rect(i*(w+2),0,w,5,ORANGE if i<n else hx('2a3146'))
    return p.im
def pieces(k):
    """name: (picture, layer, how far its corner is from the place that the plugin names)"""
    o={}
    for n,f,l in(('row',(27,33,48,236),LINE),('row_on',hx('2b3450'),ORANGE)): p=Art(k,w=121,h=28); p.box(0,0,121,28,f,l,cut=2); o[n]=(p.im,1,0,0)
    for c in BUTTONS: o[f'small_{c}']=(button(k,50,16,c),2,0,0); o[f'wide_{c}']=(button(k,166,18,c),2,0,0)
    for of in range(1,6):
        for n in range(of+1): o[f'bar_{n}_{of}']=(bar(k,n,of),2,0,0)
    done={}
    for w,m in WEAPONS.items():
        for n,(x,y) in {'card':(86,52),'row':(27,22),'big':(126,52)}.items():      # these are placed by their middle
            if (m,n) not in done:
                im=weapon(m,x,y,k); im=shadow(im,k) if n!='row' else im; done[m,n]=im
            im=done[m,n]; o[f'{n}_{w}']=(im,2,-(im.width//2),-(im.height//2))
    return o

def small(im):
    """256 colours when nothing is see-through: a quarter of the download."""
    return im.convert('RGB').quantize(256,Image.MEDIANCUT,dither=Image.FLOYDSTEINBERG) if im.getchannel('A').getextrema()[0]==255 else im
def main():
    T,F=f'{A}/boomcity/textures/font/menu',f'{A}/boomcity/font/menu'; [shutil.rmtree(d,ignore_errors=True) for d in(T,F)]
    def font(n,pr):
        os.makedirs(os.path.dirname(f'{F}/{n}.json'),exist_ok=True); json.dump({'providers':pr},open(f'{F}/{n}.json','w'),separators=(',',':'))
    widths=json.load(open(f'{ROOT}/tools/boomcity_ui/art/minecraft_widths.json')); seen={}; meta={}
    font('shift',[{'type':'space','advances':{**{chr(0xF801+i):-(1<<i) for i in range(11)},**{chr(0xF821+i):1<<i for i in range(11)}}}])
    os.makedirs(T); Image.new('RGBA',(1,9),(0,0,0,1)).save(f'{T}/hit.png'); font('hit',[{'type':'bitmap','file':'boomcity:font/menu/hit.png','height':9,'ascent':7,'chars':['\ue0ff']}])
    for size,(k,lines) in SIZES.items():
        os.makedirs(f'{T}/{size}'); code=0xE100; by={0:[],1:[],2:[]}; glyphs={}
        todo={**{n:(f(size,k,lines),0,0,0) for n,f in(('hub',hub),('weapons',weapons))},**pieces(k)}
        for n,(im,layer,dx,dy) in todo.items():
            if im.height%2: q=Image.new('RGBA',(im.width,im.height+1)); q.paste(im); im=q
            out=[]
            for y in range(0,im.height,256):
                for x in range(0,im.width,256):
                    t=im.crop((x,y,min(x+256,im.width),min(y+256,im.height)))
                    if t.getchannel('A').getextrema()[1]==0: continue
                    if t.getpixel((t.width-1,t.height-1))[3]==0: t.putpixel((t.width-1,t.height-1),(0,0,0,1))   # so its width is known
                    key=(size,layer,t.size,t.tobytes())
                    if key not in seen: f=f'{size}/{n}'+(f'_{x//256}{y//256}' if max(im.size)>256 else ''); small(t).save(f'{T}/{f}.png',optimize=True); seen[key]=code; by[layer].append((code,f,t.height//2)); code+=1
                    out.append([seen[key],x//2+int(dx/2),y//2+int(dy/2),int(.5+t.width/2)+1])
            glyphs[n]={'layer':layer,'tiles':out}
        # Text and pictures can be at any height, so there is a font for each of the 9 pixels of a line.
        for layer,g in by.items():
            for o in range(9) if layer else (5,):               # the background starts 4 above the first line
                font(f'{size}/{layer}_{o}',[{'type':'bitmap','file':f'boomcity:font/menu/{f}.png','height':h,'ascent':7-o-9*(3-layer) if layer else 11,'chars':[chr(c)]} for c,f,h in g] if layer else
                 [{'type':'bitmap','file':f'boomcity:font/menu/{f}.png','height':h,'ascent':11-128*(int(f[-1]) if f[-3]=='_' else 0),'chars':[chr(c)]} for c,f,h in g])
        h=int(8*k); adv={' ':int(4*k)}
        for c,a in widths.items():
            if c!=' ': adv[c]=int(.5+(a-1)*k)+1
        for o in range(9): font(f'{size}/3_{o}',[{'type':'space','advances':{' ':adv[' ']}},{'type':'bitmap','file':'minecraft:font/ascii.png','height':h,'ascent':7-o,
            'chars':[''.join(chr(r*16+c) if 0x21<=r*16+c<0x7f else '\0' for c in range(16)) for r in range(16)]}])
        meta[size]={'k':k,'lines':lines,'width':int(W*k),'pieces':glyphs,'letters':adv}
    out=json.dumps(meta,separators=(',',':')); plugin=os.path.join(sys.argv[1] if len(sys.argv)>1 else os.path.join(ROOT,'..','boomcity'),'voxels/src/main/resources'); open(f'{plugin}/menu.json','w').write(out)
    n=sum(len(f) for _,_,f in os.walk(T)); print(n,'pictures',sum(os.path.getsize(os.path.join(d,x)) for d,_,f in os.walk(T) for x in f)//1024,'KB, menu.json in',plugin)
if __name__=='__main__': main()
