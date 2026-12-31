"""Makes the pictures and fonts of the menus, and menu.json for the plugin.   usage: python3 tools/menus/menu.py [path/to/BoomCity]
Run it again after a weapon model changed or a weapon was added, then python3 tools/build.py.

The weapons are pictures of the pack's own item models (WEAPONS below), the city is a picture of the map (city/picture.py), the letters are
Minecraft's own: the fonts point at the game's ascii.png, so there is no copy of it here. The look is that of the boxes on the screen, see
tools/hud/hud.py: see-through black with round corners, gold for what is chosen, small icons.

How a menu works: a dialog is lines of text 9 pixels apart, and every picture is a letter of a font. All coordinates here are for the
smallest size, 320 x 188. The other sizes are 1.5, 2 and 2.4 times that. A line's letters have no fixed order, so what lies on top goes on a
later line: layer 0 (background) on the first line, 1 (boxes), 2 (pictures, buttons) and 3 (text) on lines below. So layer 1 starts at
y 31, layer 2 at 22, text at 13. Layer 4 is for a picture at the very top, and 5 for a whole page on top of another. Nothing over 256 x 256."""
import json,math,os,shutil,sys
import numpy as np
from PIL import Image,ImageChops,ImageDraw,ImageFilter,ImageEnhance
from models import render
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(os.path.dirname(HERE)); A=f'{ROOT}/pack/assets'
# The id of the weapon in Arm.java of the plugin, and the model that people hold.
WEAPONS={'basic_hammer':'boomcity:item/basic_hammer','hammer':'boomcity:item/sledgehammer','wrecker':'boomcity:item/wrecker','mega_hammer':'boomcity:item/mega_hammer','rocket':'boomweapons:item/rpg/full','missile':'boomweapons:item/rpg/full',
 **{n:f'boomweapons:item/{n}/full' for n in ('starter','grenade','drum','quad','guided','cluster','mortar','inferno','drill','swarm','titan','rail')},      # the launchers of tools/launchers.py in BoomCity
 'dynamite':'boomweapons:item/dynamite','big_bomb':'boomweapons:item/big_bomb',
 **{n:f'boomweapons:item/gadget/{n}' for n in ('c4','quake','cryo','storm','ball','tornado','airstrike','laser','blackhole','meteor')}}      # tools/gadgets.py in BoomCity
# The model on the banner of the store, and how it is turned.
JET=('warjet:item/jet/far',[20,125,0])
# More pictures for the store: weapons on top of each other, or a heap of coins (how many in each row).
STORE={'every_weapon':('rocket','big_bomb','dynamite'),'guns':('rocket','missile'),'bombs':('dynamite','big_bomb'),'starter':('hammer','big_bomb'),
 'boom':('big_bomb','rocket','dynamite'),'coins_1':(2,1),'coins_2':(3,2),'coins_3':(5,4,3,2,1),'coins_4':(6,5,4,3,2)}
# size: how much bigger, lines of text. The page is as big as the text block of the dialog: 320 * k wide, 9 * lines + 8 high.
SIZES={'s':(1,20),'m':(1.5,31),'l':(2,41),'h':(2.4,49)}
# text style: how many times as big as Minecraft's normal letters, which have capitals of 7.
STYLES={'sm':1,'md':1,'lg':2,'xl':2,'sm_ink':1,'md_ink':1}
# Most words are written by the plugin. These letters are for the few in pictures that text.vsh hides: rows from the top of a capital, own drawings.
OWN={'B':'1111. 1...1 1...1 1111. 1...1 1...1 1111.','C':'.111. 1...1 1.... 1.... 1.... 1...1 .111.','G':'.111. 1...1 1.... 1.111 1...1 1...1 .111.','O':'.111. 1...1 1...1 1...1 1...1 1...1 .111.',
 'R':'1111. 1...1 1...1 1111. 1.1.. 1..1. 1...1','S':'.1111 1.... 1.... .111. ....1 ....1 1111.','a':'..... ..... .111. ....1 .1111 1...1 .1111','d':'....1 ....1 .1111 1...1 1...1 1...1 .1111','e':'..... ..... .111. 1...1 11111 1.... .1111',
 'h':'1.... 1.... 1111. 1...1 1...1 1...1 1...1','i':'1 . 1 1 1 1 1','m':'..... ..... 11.1. 1.1.1 1.1.1 1.1.1 1.1.1','n':'..... ..... 1111. 1...1 1...1 1...1 1...1','o':'..... ..... .111. 1...1 1...1 1...1 .111.','p':'..... ..... 1111. 1...1 1...1 1111. 1.... 1....',
 'q':'..... ..... .1111 1...1 1...1 .1111 ....1 ....1','r':'..... ..... 1.11. 11..1 1.... 1.... 1....','s':'..... ..... .1111 1.... .111. ....1 1111.','t':'.1. .1. 111 .1. .1. .1. .11','u':'..... ..... 1...1 1...1 1...1 1...1 .1111',
 'y':'..... ..... 1...1 1...1 1...1 .1111 ....1 1111.','z':'..... ..... 11111 ...1. ..1.. .1... 11111',',':'. . . . . . 1 1',' ':'...'}
# The worlds of the play page: city/worlds.py makes these pictures.
WORLDS=('broken_city','boom_city','metro')
W,H=320,188
# How far the game goes on after each letter, and where the letters are in its ascii.png.
WIDTHS={c:w for c,w in json.load(open(f'{ROOT}/tools/boomcity_ui/art/minecraft_widths.json')).items() if len(c)==1 and '!'<=c<='~'}|{'£':6}
ROWS=[''.join('£' if r*16+c==0x9c else chr(r*16+c) if 33<=r*16+c<=126 else '\0' for c in range(16)) for r in range(16)]
hx=lambda s,a=255:(int(s[0:2],16),int(s[2:4],16),int(s[4:6],16),a)
INK=hx('0d0e11'); WHITE=hx('ffffff'); YEL=hx('ffd24a'); GRN=hx('9be86a'); BLACK=(0,0,0,122); DARK=(0,0,0,170); LIGHT=(255,255,255,46)
KINDS={'red':'ff5a48','teal':'35d0c0','blue':'4a9bff','yellow':'ffc61e'}                      # quests
GLOWS={'gold':'ffb52e','purple':'b06bff','blue':'4aa3ff'}   # store
BUTTONS={'yellow':('ffd24a','ffe58c','c98f14'),'grey':None,'green':('56b947','8fe07c','35832c'),'red':('d8483c','f0776c','96291f')}      # face, light, shade

# ---------- drawing ----------
class Art:
    """Draws in page units on a picture with 2 texture pixels per interface pixel."""
    def __init__(s,k,im=None,w=0,h=0): s.u=k; s.k=k*2; s.im=im or Image.new('RGBA',(math.ceil(w*k)*2,math.ceil(h*k)*2))
    def rect(s,x,y,w,h,c):
        x0,y0=round(x*s.k),round(y*s.k); s.im.alpha_composite(Image.new('RGBA',(max(1,round((x+w)*s.k)-x0),max(1,round((y+h)*s.k)-y0)),c),(x0,y0))
    def box(s,x,y,w,h,fill=BLACK,line=None):
        """Round corners, like the boxes on the screen: the corner is empty and its two neighbours are half there."""
        x0,y0,x1,y1=(round(v*s.k) for v in(x,y,x+w,y+h)); w,h=x1-x0,y1-y0; u=round(s.k)
        def shape(i):
            m=np.zeros((h,w)); m[i:h-i,i:w-i]=1
            for fy in(0,1):
                for fx in(0,1):
                    q=m[::-1] if fy else m; q=q[:,::-1] if fx else q; q[i:i+u,i:i+u]=0; q[i+u:i+2*u,i:i+u]=.55; q[i:i+u,i+u:i+2*u]=.55
            return m
        def lay(m,c): L=Image.new('RGBA',(w,h),c[:3]+(255,)); L.putalpha(Image.fromarray((m*c[3]).round().astype('uint8'))); s.im.alpha_composite(L,(x0,y0))
        if fill: lay(shape(0),fill)
        if line: lay(np.clip(shape(0)-shape(u),0,1),line)
    def put(s,im,x,y): s.im.alpha_composite(im,(max(0,round(x*s.k)),max(0,round(y*s.k))))
    def text(s,t,x,y,c,z=1,middle=False):
        rows=[OWN[q].split() for q in t]; w=(sum(len(r[0])+1 for r in rows)-1)*z; x-=w/2 if middle else 0; u=max(1,round(z*s.k)); px,py=round(x*s.k),round(y*s.k)
        for r in rows:
            for j,line in enumerate(r):
                for i,on in enumerate(line):
                    if on=='1': s.im.alpha_composite(Image.new('RGBA',(u,u),c),(px+i*u,py+j*u))
            px+=(len(r[0])+1)*u
    def mid(s,im,x,y): s.put(im,x-im.width/2/s.k,y-im.height/2/s.k)
def glow(k,w,h,cx,cy,rx,ry,c,a):
    y,x=np.mgrid[0:round(h*k*2),0:round(w*k*2)]; r=np.hypot((x-cx*k*2)/(rx*k*2),(y-cy*k*2)/(ry*k*2)); g=np.zeros((*r.shape,4)); g[...,:3]=c[:3]; g[...,3]=np.clip(1-r,0,1)**1.4*a; return Image.fromarray(g.astype('uint8'),'RGBA')
pictures={}
def weapon(id,w,h,k,line=True):
    """The model as the inventory shows it, as big as fits, with a dark line around it."""
    m=WEAPONS[id]
    if (m,w,h,k) not in pictures:
        ns,p=m.split(':'); j=json.load(open(f'{A}/{ns}/models/{p}.json')); w_,h_=round(w*k)*2,round(h*k)*2
        if 'elements' in j: im=render(A,m,h_,wide=w_)
        else:                                                  # a flat item: its texture, in whole pixels
            ns,p=j['textures']['layer0'].split(':'); im=Image.open(f'{A}/{ns}/textures/{p}.png').convert('RGBA'); im=im.crop(im.getbbox()); z=max(1,min(w_//im.width,h_//im.height)); im=im.resize((im.width*z,im.height*z),0)
        im=im.crop(im.getbbox())
        if line:
            t=max(1,round(k)); q=Image.new('RGBA',(im.width+2*t,im.height+2*t)); q.paste(im,(t,t)); im=Image.new('RGBA',q.size,INK); im.putalpha(q.getchannel('A').filter(ImageFilter.MaxFilter(2*t+1))); im.alpha_composite(q)
        pictures[m,w,h,k]=im
    return pictures[m,w,h,k]
def jet(w,h,k):
    """The biggest that fits, with a dark line around it."""
    im=render(A,JET[0],round(h*k)*2,rotation=JET[1],wide=round(w*k)*2); t=max(1,round(k/2)) if h<20 else max(1,round(k)); im=im.crop(im.getbbox()); q=Image.new('RGBA',(im.width+2*t,im.height+2*t)); q.paste(im,(t,t))
    o=Image.new('RGBA',q.size,INK); o.putalpha(q.getchannel('A').filter(ImageFilter.MaxFilter(2*t+1))); o.alpha_composite(q); return o
def coin(k,size):
    im=Image.open(f'{A}/boomcity/textures/item/coin.png').convert('RGBA'); im=im.crop(im.getbbox()); n=round(size*k)*2; return im.resize((n,n),Image.LANCZOS if n<im.width else 0)
def pile(what,w,h,k):
    im=Image.new('RGBA',(round(w*k)*2,round(h*k)*2)); at=lambda q,x,y:im.alpha_composite(q,(max(0,min(im.width-q.width,int(x-q.width/2))),max(0,min(im.height-q.height,int(y)))))
    if isinstance(what[0],int):
        c=coin(k,13); [at(c,im.width/2+(i-(n-1)/2)*c.width*.62,im.height-c.height-r*c.height*.42) for r,n in enumerate(what) for i in range(n)]
    else:
        spots,z=(((.36,.36),(.64,.66)),.68) if len(what)==2 else (((.40,.24),(.62,.48),(.36,.74)),.56)
        for i,(x,y) in zip(what,spots): q=weapon(i,w*z*1.1,h*z,k); at(q,im.width*x,im.height*y-q.height/2)
    return im.crop(im.getbbox())
def city(k): return Image.open(f"{HERE}/city/{dict((v[0],n) for n,v in SIZES.items())[k]}.png").convert('RGBA')

# ---------- pages ----------
TABS=(('GUNS',8,40),('QUESTS',51,48),('STORE',102,44))
def page(k,lines,tab,money):
    """money: with the box for the money of a match. It is in the background, because in the smallest size no line of text is left between that and the numbers."""
    im=city(k); assert im.size==(int(W*k)*2,(lines*9+8)*2),im.size
    im=ImageEnhance.Color(im.filter(ImageFilter.GaussianBlur(3*k))).enhance(1.1); im.alpha_composite(Image.new('RGBA',im.size,(16,24,40,105))); p=Art(k,im)
    for t,x,w in TABS: p.box(x,8.5,w,16,DARK if t==tab else BLACK,YEL if t==tab else None)
    if money: p.box(226,8.5,66,16); p.put(coin(k,11),229,11)
    p.box(295,8.5,17,16,hx('d8483c'))
    for i in range(6): p.rect(300.5+i,13.5+i,1,1,WHITE); p.rect(305.5-i,13.5+i,1,1,WHITE)
    return p
def edge(p):
    """The game draws a white line on the edge of the block that was clicked. This lies exactly on top of it."""
    w,h=p.im.size; d=ImageDraw.Draw(p.im); [d.rectangle((i,i,w-1-i,h-1-i),outline=INK) for i in range(3)]; return p.im
def guns(k,lines,money=False):
    p=page(k,lines,'GUNS',money); p.box(200,31,112,150); p.box(204,35,104,46,DARK); p.put(glow(k,104,46,52,24,60,30,hx('ff9a1f'),60),204,35); return edge(p)
def quests(k,lines,money=False):
    p=page(k,lines,'QUESTS',money); p.box(8,98,80,83); p.mid(weapon('dynamite',56,38,k),48,121); p.box(96,31,216,21); return edge(p)
def store(k,lines,money=False): return edge(page(k,lines,'STORE',money))

def play(k,lines):
    """Where a group picks its world. No tabs, because it belongs to a square and not to /menu."""
    im=city(k); im=ImageEnhance.Color(im.filter(ImageFilter.GaussianBlur(3*k))).enhance(1.1); im.alpha_composite(Image.new('RGBA',im.size,(16,24,40,105))); p=Art(k,im)
    p.box(8,8.5,154,16,DARK); p.box(295,8.5,17,16,hx('d8483c'))
    for i in range(6): p.rect(300.5+i,13.5+i,1,1,WHITE); p.rect(305.5-i,13.5+i,1,1,WHITE)
    return edge(p)

# The first page that somebody opens: a title and one button, as a strip for each size of window. text.vsh in the pack only shows the one that fits
# (MENUS there), and the button that was clicked tells the plugin which one that is. So no two buttons may be in the same place.
# The text is as wide as the biggest strip, 768. In a smaller window the game puts it 10 from the left edge, and the shader moves the picture to the
# middle, but what can be clicked stays where it was. So a button can be clicked in every place that it may be seen.
# size: the button from the middle and from the top, its width and height, and from where to where in the 768 it can be clicked, all in interface pixels.
# 'none' is for games that skip our shader. It lies on top of the others, with everything on the left, where every window shows it.
OPEN={'s':(-65,148,130,26,85,449),'m':(-95,112,190,26,145,479),'l':(130,148,170,26,450,684),'h':(105,76,265,35,489,754),'none':(-304,67,160,35,80,240)}
def opening(n):
    big=SIZES['h'][0]; k=SIZES[n][0] if n in SIZES else big; top={'s':0,'m':22,'l':34,'h':40,'none':40}[n]; im=city(k).crop((0,round(top*k)*2,round(W*k)*2,round(top*k)*2+376)); side=n in('l','h','none')
    v=np.zeros((376,im.width,4)); v[...,:3]=(12,13,18); v[...,3]=np.interp(np.linspace(0,1,im.width),[0,.5,1],[225,150,90]) if side else 165; im=im.filter(ImageFilter.GaussianBlur(k)); im.alpha_composite(Image.fromarray(v.astype('uint8'),'RGBA')); k=1 if n=='none' else k; p=Art(k,im)
    x,y,w,b=(v/k for v in OPEN[n][:4]); x+=im.width/p.k/2; ty={'s':62,'m':24,'l':26,'h':18,'none':22}[n]
    words='Guns, quests and the store'
    if side and n!='none': p.text('BoomCity',18,ty,WHITE,2); p.rect(18,ty+18,24,1.5,YEL); p.text(words,18,ty+25,hx('c9cad0'))
    else: p.text('BoomCity',160,ty,WHITE,2,True); p.text(words,160,ty+22,hx('c9cad0'),1,True)
    q=Art(k,w=w,h=b); button(q,w,b,'green'); p.put(q.im,x,y); p.text('Open',x+w/2,y+b/2-4,WHITE,1,True); return edge(p)

# ---------- pieces ----------
def draw(k,w,h,f): p=Art(k,w=w,h=h); f(p); return p.im
def button(p,w,h,c):
    if not BUTTONS[c]: p.box(0,0,w,h,DARK); return
    f,hi,lo=map(hx,BUTTONS[c]); p.box(0,0,w,h,lo); p.box(0,0,w,h-1.5,hi); p.box(0,1,w,h-2.5,f)
def buy(p,w,h):
    """A green button with a present. The price goes in the middle of what is right of the present."""
    button(p,w,h,'green'); g=h*1.15; u=h/14; q=lambda i,j,w,h,c:p.rect(g/2+(i-3)*u,(j+2.5)*u,w*u,h*u,hx(c))
    for r in((-1,1,9,3,'1d3f1a'),(-.5,4,8,5.5,'1d3f1a'),(0,2,7,1.5,'ffe58c'),(.5,4,6,4.5,'ffd24a'),(3,2,1,6.5,'d8483c'),(1.5,.5,1.5,1.5,'d8483c'),(4,.5,1.5,1.5,'d8483c')): q(*r)
def corners(p,w,h): p.box(0,0,w,h,None,YEL)
def card(p,on): p.box(0,0,98,68.5,(24,62,20,150) if on else BLACK)
def slot(p,on): p.box(0,0,84,45,DARK if on else BLACK,YEL if on else None)
def quest(p,c,done):
    p.box(0,0,216,30,DARK if done else BLACK,YEL if done else None); p.box(4,3,24,24,hx(c,70)); p.rect(38,24.5,80,2,(255,255,255,50))
def tab(p,on): p.box(0,0,80,28,DARK if on else BLACK,YEL if on else None); p.box(48,8,28,12)
def sub(p,name,picture,on):
    p.box(0,0,74,16,DARK if on else BLACK,YEL if on else None)
    p.mid(coin(p.u,10) if picture=='coin' else jet(17,12,p.u) if picture=='jet' else weapon(picture,15,11,p.u),12,8)
def panel(p,w,h,c):
    p.box(0,0,w,h,BLACK,hx(c,150)); p.put(glow(p.u,w-4,h-4,w*(.5 if w<120 else .4),h*.6,w*.4,h*.43,hx(c),95),2,2)
def banner(p,h,top):
    z=p.k; b=city(p.u).crop((round(8*z),round(top*z),round(8*z)+p.im.width,round(top*z)+p.im.height)).filter(ImageFilter.GaussianBlur(1.2*p.u)); v=np.zeros((*b.size[::-1],4)); v[...,:3]=(12,13,18); v[...,3]=np.interp(np.linspace(0,1,b.width),[0,.45,.62,1],[205,50,30,170])
    b.alpha_composite(Image.fromarray(v.astype('uint8'),'RGBA')); p.put(b,0,0); j=jet(200,98,p.u) if h>100 else jet(140,53,p.u)
    big=h>100; p.put(glow(p.u,304,h,140 if big else 158,h*.62,130 if big else 90,h*.55,hx('ffd9a0'),95),0,0); p.mid(j,132 if big else 156,h*.60 if big else h*.5)
    m=Art(p.u,w=304,h=h); m.box(0,0,304,h,(0,0,0,255)); p.im.putalpha(ImageChops.multiply(p.im.getchannel('A'),m.im.getchannel('A'))); p.box(0,0,304,h,None,hx(GLOWS['gold'],150))
def world(p,name,locked):
    """The picture of a world. The middle is darker, because its name is written there."""
    w,h=p.im.size; b=Image.open(f'{HERE}/city/worlds/{name}.png').convert('RGBA').resize((w,h),Image.LANCZOS)
    if locked: b=ImageEnhance.Brightness(ImageEnhance.Color(b.filter(ImageFilter.GaussianBlur(p.u))).enhance(.15)).enhance(.5)
    y,x=np.mgrid[0:h,0:w]; v=np.zeros((h,w,4)); v[...,:3]=(12,13,18); v[...,3]=np.clip(1.25-np.hypot((x/w-.5)/.42,(y/h-.52)/.62),0,1)*165+np.clip(y/h-.75,0,1)*300; b.alpha_composite(Image.fromarray(np.clip(v,0,255).astype('uint8'),'RGBA'))
    p.put(b,0,0); m=Art(p.u,w=304,h=70); m.box(0,0,304,70,(0,0,0,255)); p.im.putalpha(m.im.getchannel('A')); p.box(0,0,304,70,None,(255,255,255,90))
def padlock(k):
    """A small one, for a weapon that needs a higher level."""
    im=Image.new('RGBA',(7,8)); g=['.sss.','s...s','s...s','yyyyy','yydyy','ggggg']
    for y,r in enumerate(g):
        for x,c in enumerate(r):
            if c!='.': im.putpixel((x+1,y),{'s':(201,206,216,255),'y':(255,210,74,255),'g':(217,138,11,255),'d':(60,40,8,255)}[c])
    return im.resize((round(7*k)*2,round(8*k)*2),Image.Resampling.NEAREST)
def lock(p):
    for r in((2,0,5,1.5),(1,1,1.5,4),(6.5,1,1.5,4)): p.rect(*r,hx('c9cad0'))
    p.rect(0,4.5,9,7,YEL); p.rect(4,7,1,2.5,INK)
def people(p,n,on):
    p.box(0,0,74,22,DARK if on else BLACK,YEL if on else None)
    for i in range(n): x=6+i*6.5; c=YEL if on else hx('b9bbc2'); p.rect(x+1,6.5,3,3,c); p.rect(x,10.5,5,5,c)
def pieces(k):
    """name: (picture, layer, how far its corner is from the place that the plugin names)"""
    o={}; add=lambda n,layer,w,h,f:o.update({n:(draw(k,w,h,f),layer,0,0)})
    for on in(0,1): s='_on'*on; add('slot'+s,1,84,45,lambda p:slot(p,on)); add('card'+s,1,98,68.5,lambda p:card(p,on)); add('tab'+s,1,83,28,lambda p:tab(p,on))
    for on in(0,1): add('row'+'_on'*on,1,98,33.5,lambda p:p.box(0,0,98,33.5,(24,62,20,150) if on else BLACK))
    add('row_line',2,98,33.5,lambda p:corners(p,98,33.5)); add('card_none',1,98,68.5,lambda p:p.box(0,0,98,68.5,(0,0,0,50))); add('corners',2,98,68.5,lambda p:corners(p,98,68.5)); add('chip',2,32,11,lambda p:p.box(0,0,32,11))
    add('equipped',2,52,11,lambda p:p.box(0,0,52,11,None,GRN)); add('price',2,52,11,lambda p:(p.box(0,0,52,11),p.put(coin(k,7),3,2)))
    for w in(20,26,32,38,44): add(f'tag_{w}',2,w,11,lambda p:p.box(0,0,w,11))
    add('size',4,52,16,lambda p:(p.box(0,0,52,16),p.rect(5,7.5,5,1,WHITE),p.text('Size',26,4.5,WHITE,1,True),p.rect(42,7.5,5,1,WHITE),p.rect(44,5.5,1,5,WHITE)))
    add('fit',4,52,16,lambda p:(button(p,52,16,'yellow'),p.text('Resize',26,4,INK,1,True)))
    add('up',2,42,15,lambda p:button(p,42,15,'grey')); [add(f'main_{c}',2,104,20,lambda p:button(p,104,20,c)) for c in('yellow','grey','green')]
    for of in range(1,6):
        for n in range(of+1): add(f'bar_{n}_{of}',2,24,3,lambda p:[p.rect(i*(25/of),0,25/of-1,3,YEL if i<n else (255,255,255,60)) for i in range(of)])
    for n,c in KINDS.items(): add('quest_'+n,1,216,30,lambda p:quest(p,c,False)); add(f'quest_{n}_on',1,216,30,lambda p:quest(p,c,True))
    for n in range(1,41): add(f'fill_{n}',2,n*2,2,lambda p:p.rect(0,0,n*2,2,YEL if n==40 else GRN))
    add('claim',2,52,24,lambda p:button(p,52,24,'yellow')); add('coin',2,8,8,lambda p:p.put(coin(k,8),0,0)); [add('pip'+'_on'*on,2,7,7,lambda p:p.box(0,0,7,7,YEL if on else (255,255,255,60))) for on in(0,1)]
    for n,i in(('featured','missile'),('packs','big_bomb'),('money','coin'),('vehicles','jet')): [add(f'sub_{n}'+'_on'*on,2,74,16,lambda p:sub(p,n,i,on)) for on in(0,1)]
    for n,c in GLOWS.items(): [add(f'panel_{n}_{w}_{h}',1,w,h,lambda p:panel(p,w,h,c)) for w,h in((99,62),(99,66),(150.5,66))]
    [add(f'buy_{w}',2,w,h,lambda p:buy(p,w,h)) for w,h in((58,13),(56,14),(100,17))]; add('mark',2,2,7,lambda p:p.rect(0,0,2,7,YEL))
    [add(f'banner_{h}',1,304,h,lambda p:banner(p,h,t)) for h,t in((59,36),(134,44))]
    for w in WEAPONS:                                                                   # these are placed by their middle
        for n,(x,y) in {'slot':(50,24),'card':(80,32),'row':(42,24),'big':(92,36),'icon':(18,15)}.items(): im=weapon(w,x,y,k,n!='icon'); o[f'{n}_{w}']=(im,2,-(im.width//2),-(im.height//2))
    c=coin(k,13); o['icon_coin']=(c,2,-(c.width//2),-(c.height//2))
    for w in(*WEAPONS,*STORE): im=pile(STORE[w],56 if isinstance(STORE[w][0],int) else 44,34,k) if w in STORE else weapon(w,56,30,k); o['store_'+w]=(im,2,-(im.width//2),-(im.height//2))
    return o

def play_pieces(k):
    o={}; add=lambda n,layer,w,h,f:o.update({n:(draw(k,w,h,f),layer,0,0)})
    for n in WORLDS: [add(f'world_{n}'+'_locked'*l,1,304,70,lambda p:world(p,n,l)) for l in(0,1)]
    add('world_none',1,304,70,lambda p:p.box(0,0,304,70)); add('lock',2,9,12,lock); add('arrow',2,17,17,lambda p:button(p,17,17,'yellow'))
    [add('level'+'_on'*on,1,99,26,lambda p:p.box(0,0,99,26,DARK if on else BLACK,YEL if on else None)) for on in(0,1)]
    for n in range(1,6): [add(f'party_{n}'+'_on'*on,1,74,22,lambda p:people(p,n,on)) for on in(0,1)]
    add('prize',2,99,20,lambda p:(p.box(0,0,99,20),p.put(coin(k,11),5,4.5))); [add(f'go_{c}',2,99,20,lambda p:button(p,99,20,c)) for c in('green','grey','red')]
    for on in(0,1): add('small'+'_on'*on,1,84,33,lambda p:p.box(0,0,84,33,DARK if on else BLACK,YEL if on else None))      # the four kinds left on the page of the guns
    add('locked',2,52,11,lambda p:(p.box(0,0,52,11),p.put(padlock(k),3,2)))        # on the page of the guns
    return o

def part(n,w,h,k):
    """A vehicle or a part of one. tools/vehicles/gennie.py makes the big picture."""
    im=Image.open(f'{HERE}/../vehicles/pictures/{n}.png').convert('RGBA'); t=max(1,round(k/2)); z=min((w*k*2-2*t)/im.width,(h*k*2-2*t)/im.height); im=im.resize((max(1,round(im.width*z)),max(1,round(im.height*z))),Image.LANCZOS)
    q=Image.new('RGBA',(im.width+2*t,im.height+2*t)); q.paste(im,(t,t)); o=Image.new('RGBA',q.size,INK); o.putalpha(q.getchannel('A').filter(ImageFilter.MaxFilter(2*t+1))); o.alpha_composite(q); return o
def garage_pieces(k):
    """The garage of BoomVehicles, on the background of 'play'."""
    o={}; add=lambda n,layer,w,h,f:o.update({n:(draw(k,w,h,f),layer,0,0)}); P=f'{HERE}/../vehicles/pictures'
    for on in(0,1): add('gslot'+'_on'*on,1,84,33.5,lambda p:p.box(0,0,84,33.5,DARK if on else BLACK,YEL if on else None))
    add('gbox',1,112,150,lambda p:(p.box(0,0,112,150),p.box(4,4,104,46,DARK),p.put(glow(k,104,46,52,24,60,30,hx('ff9a1f'),60),4,4)))
    for n in range(1,11): add(f'gbar_{n}',2,54,4,lambda p:[p.rect(i*5.5,0,4.5,4,YEL if i<n else (255,255,255,60)) for i in range(10)])
    for f in sorted(os.listdir(P)) if os.path.isdir(P) else []:
        for n,(x,y) in {'part':(40,17),'full':(98,44)}.items(): im=part(f[:-4],x,y,k); o[f'{n}_{f[:-4]}']=(im,2,-(im.width//2),-(im.height//2))
    return o

def small(im):
    """256 colours when nothing is see-through: a quarter of the download."""
    return im.convert('RGB').quantize(256,Image.MEDIANCUT,dither=Image.FLOYDSTEINBERG) if im.getchannel('A').getextrema()[0]==255 and im.width*im.height>4000 else im
def main():
    T,F=f'{A}/boomcity/textures/font/menus',f'{A}/boomcity/font/menus'; [shutil.rmtree(d,ignore_errors=True) for d in(T,F)]
    def write(n,pr):
        os.makedirs(os.path.dirname(f'{F}/{n}.json'),exist_ok=True); json.dump({'providers':pr},open(f'{F}/{n}.json','w'),separators=(',',':'))
    seen={}; meta={}
    write('shift',[{'type':'space','advances':{**{chr(0xF801+i):-(1<<i) for i in range(11)},**{chr(0xF821+i):1<<i for i in range(11)}}}])
    os.makedirs(T); Image.new('RGBA',(1,9),(0,0,0,1)).save(f'{T}/hit.png'); write('hit',[{'type':'bitmap','file':'boomcity:font/menus/hit.png','height':9,'ascent':7,'chars':['\ue0ff']}])
    for size,(k,lines) in SIZES.items():
        os.makedirs(f'{T}/{size}'); code=0xE100; by={0:[],1:[],2:[],4:[],5:[]}; where={}
        todo={**{n:(f(k,lines),0,0,0) for n,f in(('guns',guns),('quests',quests),('store',store))},**pieces(k),**({'open_'+n:(opening(n),5 if n=='none' else 0,0,0) for n in OPEN} if size=='s' else {}),'play':(play(k,lines),0,0,0),**play_pieces(k),**{n+'_money':(f(k,lines,True),0,0,0) for n,f in(('guns',guns),('quests',quests),('store',store))},**garage_pieces(k)}   # new ones at the end: the numbers of the older ones stay, so an older plugin still works with this pack
        for n,(im,layer,dx,dy) in todo.items():
            if im.height%2: q=Image.new('RGBA',(im.width,im.height+1)); q.paste(im); im=q
            out=[]
            for y in range(0,im.height,256):
                for x in range(0,im.width,256):
                    t=im.crop((x,y,min(x+256,im.width),min(y+256,im.height)))
                    if t.getchannel('A').getextrema()[1]==0: continue
                    if t.getpixel((t.width-1,t.height-1))[3]==0: t.putpixel((t.width-1,t.height-1),(0,0,0,1))   # so its width is known
                    key=(size,layer,y,t.size,t.tobytes())
                    if key not in seen: f=f'{size}/{n}'+(f'_{x//256}{y//256}' if max(im.size)>256 else ''); small(t).save(f'{T}/{f}.png',optimize=True); seen[key]=code; by[layer].append((code,f,t.height//2,y//2)); code+=1
                    out.append([seen[key],x//2+int(dx/2),int(dy/2),int(.5+t.width/2)+1])
            where[n]={'layer':layer,'tiles':out}
        # Text and pictures can be at any height, so there is a font for each of the 9 pixels of a line. The lower parts of a high picture are
        # moved down by the font (y), so they are on the same line of text as the top, and stay below what is drawn on it.
        for layer,g in by.items():
            if not g: continue
            for o in range(9) if layer in(1,2,4) else (5,):     # the background starts 4 above the first line
                write(f'{size}/{layer}_{o}',[{'type':'bitmap','file':f'boomcity:font/menus/{f}.png','height':h,'ascent':(7-o-9*(3-layer) if layer else 11)-y,'chars':[chr(c)]} for c,f,h,y in g])
        letters={}
        for st,z in STYLES.items():
            z=math.floor(z*k*2)/2; high=round(8*z); z=high/8
            # Whole or half steps only, or some pixels of a letter get wider than others. After a letter comes a small step, because the game rounds the width of a big letter down.
            back={chr((0xF800 if i<0 else 0xF820)+abs(i)):i for i in range(-9,10) if i}
            for o in range(9): write(f'{size}/{st}_{o}',[{'type':'space','advances':{' ':round(4*z),**back}},{'type':'bitmap','file':'minecraft:font/ascii.png','height':high,'ascent':7-o,'chars':ROWS}])
            letters[st]={' ':[round(4*z)]*2,**{c:[round(w*z),int(.5+(w-1)*z)+1] for c,w in WIDTHS.items()}}
        meta[size]={'k':k,'lines':lines,'width':int(W*k),'pieces':where,'letters':letters}
    meta['s']['open']=OPEN
    out=json.dumps(meta,separators=(',',':')); plugin=os.path.join(sys.argv[1] if len(sys.argv)>1 else os.path.join(ROOT,'..','boomcity'),'voxels/src/main/resources'); open(f'{plugin}/menu.json','w').write(out)
    n=sum(len(f) for _,_,f in os.walk(T)); print(n,'pictures',sum(os.path.getsize(os.path.join(d,x)) for d,_,f in os.walk(T) for x in f)//1024,'KB, menu.json',len(out)//1024,'KB in',plugin)
if __name__=='__main__': main()
