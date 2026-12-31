"""Makes the pictures and fonts of the menus, and menu.json for the plugin.   usage: python3 tools/menus/menu.py [path/to/BoomCity]
Run it again after a weapon model changed or a weapon was added, then python3 tools/build.py.

The weapons are pictures of the pack's own item models (WEAPONS below), the city is a picture of the map (city/picture.py), the letters are
Oswald (font/, free to use: SIL Open Font License).

How a menu works: a dialog is lines of text 9 pixels apart, and every picture is a letter of a font. All coordinates here are for the
smallest size, 320 x 188. The other sizes are 1.5, 2 and 2.4 times that. A line's letters have no fixed order, so what lies on top goes on a
later line: layer 0 (background) on the first line, 1 (boxes), 2 (pictures, buttons) and 3 (text) on lines below. So layer 1 starts at
y 31, layer 2 at 22, text at 13. Layer 4 is for a picture at the very top, and 5 for a whole page on top of another. Nothing over 256 x 256."""
import json,math,os,shutil,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageFont,ImageEnhance
from models import render
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(os.path.dirname(HERE)); A=f'{ROOT}/pack/assets'
# The id of the weapon in Arm.java of the plugin, and the model that people hold.
WEAPONS={'hammer':'boomcity:item/sledgehammer','rocket':'boomweapons:item/rpg/full','missile':'boomweapons:item/rpg/full',
 'dynamite':'boomweapons:item/dynamite','big_bomb':'boomweapons:item/big_bomb'}
# The model on the banner of the store, and how it is turned.
JET=('warjet:item/jet/far',[20,125,0])
# More pictures for the store: weapons on top of each other, or a heap of coins (how many in each row).
STORE={'every_weapon':('rocket','big_bomb','dynamite'),'guns':('rocket','missile'),'bombs':('dynamite','big_bomb'),'starter':('hammer','big_bomb'),
 'boom':('big_bomb','rocket','dynamite'),'coins_1':(2,1),'coins_2':(3,2),'coins_3':(5,4,3,2,1),'coins_4':(6,5,4,3,2)}
# size: how much bigger, lines of text. The page is as big as the text block of the dialog: 320 * k wide, 9 * lines + 8 high.
SIZES={'s':(1,20),'m':(1.5,31),'l':(2,41),'h':(2.4,49)}
# text style: height of a capital, weight, outline. Without an outline there is a shadow, and _ink is dark text without one.
STYLES={'sm':(5,700,0),'md':(6.6,600,0),'lg':(10,600,1),'xl':(15,700,2),'sm_ink':(5,700,0),'md_ink':(6.6,600,0)}
LETTERS="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789$£€%+-/.,!?:'()>&#"
W,H=320,188
hx=lambda s,a=255:(int(s[0:2],16),int(s[2:4],16),int(s[4:6],16),a)
INK=hx('0d0e11'); BODY=hx('1a1c21'); CARD=hx('343740'); EDGE=hx('121317'); WHITE=hx('f4f1ea'); GREY=hx('9b9ea8'); TAB=hx('b9bbc2'); YEL=hx('ffc61e'); GRN=hx('5fd35a'); LINE=hx('3b3f4b'); BLACK=hx('0a0b0d')
KINDS={'red':'ff5a48','teal':'35d0c0','blue':'4a9bff','yellow':'ffc61e'}                      # quests
GLOWS={'gold':('8a5a10','ff9d14','160f05'),'purple':('5b2a8c','9b3dff','12081d'),'blue':('1d4a94','2b7dff','071022')}   # store: border, glow, inside
BUTTONS={'yellow':('ffc61e','ffdf7a','b98500'),'grey':('3a3d46','4b4f5a','24262c'),'green':('42b62f','8df06c','2a7d1c')}

# ---------- letters ----------
fonts,glyphs={},{}
def font(px,wt):
    """px: how high a capital is, in texture pixels."""
    n=px
    while (px,wt) not in fonts:
        f=ImageFont.truetype(f'{HERE}/font/Oswald.ttf',int(n)); f.set_variation_by_axes([wt]); n+=1
        if -f.getbbox('H',anchor='ls')[1]>=round(px): fonts[px,wt]=f
    return fonts[px,wt]
def letter(k,st,ch):
    """(picture with its dark outline or shadow, how far it reaches above the capitals, how far the game should go on)"""
    if (k,st,ch) not in glyphs:
        cap,wt,o=STYLES[st]; px=round(cap*k*2); f=font(px,wt); o*=max(1,round(k)); d=0 if o or '_' in st else max(1,round(k*.7)); b=f.getbbox(ch,anchor='ls'); w,h=b[2]-b[0]+2*o+d,b[3]-b[1]+2*o+d
        def mask(x,y,s=0): m=Image.new('L',(w,h)); ImageDraw.Draw(m).text((x+o-b[0],y+o-b[1]),ch,font=f,fill=255,anchor='ls',stroke_width=s); return np.asarray(m).astype(float)
        on=mask(0,0); a=mask(0,0,o) if o else np.maximum(on,mask(d,d)*.6); c=np.where(a>0,on/np.maximum(a,1)*255,0).clip(0,255)
        glyphs[k,st,ch]=(Image.fromarray(np.dstack([c,c,c,a]).astype('uint8'),'RGBA'),-b[1]+o-px,max(1,round(f.getlength(ch)/2+.12*k)))
    return glyphs[k,st,ch]
space=lambda k,st:round(STYLES[st][0]*k*.4)
step=lambda k,st,ch:space(k,st) if ch==' ' else letter(k,st,ch)[2]

# ---------- drawing ----------
class Art:
    """Draws in page units on a picture with 2 texture pixels per interface pixel."""
    def __init__(s,k,im=None,w=0,h=0): s.u=k; s.k=k*2; s.im=im or Image.new('RGBA',(math.ceil(w*k)*2,math.ceil(h*k)*2))
    def rect(s,x,y,w,h,c):
        x0,y0=round(x*s.k),round(y*s.k); s.im.alpha_composite(Image.new('RGBA',(max(1,round((x+w)*s.k)-x0),max(1,round((y+h)*s.k)-y0)),c),(x0,y0))
    def box(s,x,y,w,h,fill,line,t=.5): s.rect(x+t,y+t,w-2*t,h-2*t,fill); s.outline(x,y,w,h,line,t)
    def outline(s,x,y,w,h,c,t=.5): s.rect(x,y,w,t,c); s.rect(x,y+h-t,w,t,c); s.rect(x,y+t,t,h-2*t,c); s.rect(x+w-t,y+t,t,h-2*t,c)
    def poly(s,pts,c):
        L=Image.new('L',(s.im.width*4,s.im.height*4)); ImageDraw.Draw(L).polygon([(x*s.k*4,y*s.k*4) for x,y in pts],fill=c[3]); q=Image.new('RGBA',s.im.size,c); q.putalpha(L.resize(s.im.size,Image.BOX)); s.im.alpha_composite(q)
    def put(s,im,x,y): s.im.alpha_composite(im,(max(0,round(x*s.k)),max(0,round(y*s.k))))
    def mid(s,im,x,y): s.put(im,x-im.width/2/s.k,y-im.height/2/s.k)
    def text(s,t,x,y,c,st='md',middle=False):
        """Text that never changes, letter by letter as the game does it. y: the top of the capitals."""
        X=round(x*s.u)-(sum(step(s.u,st,q) for q in t)//2 if middle else 0); Y=round(y*s.u)
        for q in t:
            if q!=' ': g,up,_=letter(s.u,st,q); s.im.alpha_composite(Image.merge('RGBA',[g.getchannel(i).point(lambda v,m=c[i]:v*m//255) for i in range(3)]+[g.getchannel('A')]),(max(0,X*2),max(0,Y*2-up)))
            X+=step(s.u,st,q)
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
def page(k,lines,tab,tint,dark):
    im=city(k); assert im.size==(int(W*k)*2,(lines*9+8)*2),im.size
    im=ImageEnhance.Color(im.filter(ImageFilter.GaussianBlur(4*k))).enhance(.75); im.alpha_composite(Image.new('RGBA',im.size,(*tint,dark))); p=Art(k,im); solid=tab=='GUNS'
    if tab=='STORE': p.im.alpha_composite(glow(k,W,im.height/k/2,160,110,210,110,hx('b86a00'),90).crop((0,0,*im.size)))
    if solid: p.rect(0,0,W,29,hx('2f323a')); p.rect(0,29,W,.5,EDGE)
    for t,x,w in TABS: on=t==tab; p.box(x,8.5,w,16,hx('54575f') if on else hx('17181c'),hx('d9d7d0') if on else EDGE); p.text(t,x+w/2,13.2,WHITE if on else TAB,'md',True)
    p.rect(226,8.5,66,16,hx('15161a')); p.put(coin(k,11),229,11); p.rect(295,8.5,17,16,hx('ff7a1a')); p.text('X',303.5,13.2,INK,'md_ink',True); return p
def edge(p):
    """The game draws a white line on the edge of the block that was clicked. This lies exactly on top of it."""
    w,h=p.im.size; d=ImageDraw.Draw(p.im); [d.rectangle((i,i,w-1-i,h-1-i),outline=INK) for i in range(3)]; return p.im
def guns(k,lines):
    p=page(k,lines,'GUNS',BODY[:3],226); p.text('LOADOUT',9,31.5,hx('c9cad0'),'sm')
    p.box(200,31,112,150,hx('24262c'),EDGE,1); p.rect(204,35,104,46,BLACK); p.put(glow(k,104,46,52,24,60,30,hx('ff9a1f'),75),204,35); return edge(p)
def quests(k,lines):
    p=page(k,lines,'QUESTS',(13,16,24),205); G=lambda a:(16,18,24,a)
    p.box(8,98,80,83,G(190),hx('2f333d')); p.text('BROKEN BY YOU',48,150,GREY,'sm',True); p.mid(weapon('dynamite',56,40,k),48,124)
    p.box(96,31,216,21,G(225),LINE); p.rect(96,31,1.5,21,YEL); return edge(p)
def store(k,lines): return edge(page(k,lines,'STORE',(22,15,6),190))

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
    if n=='none': p.text('BOOMCITY',160,ty,WHITE,'xl',True); p.text('GUNS, QUESTS AND THE STORE',160,ty+24,hx('c9cad0'),'md',True)
    elif side: p.text('BOOMCITY',18,ty,WHITE,'xl'); p.rect(18,ty+21,24,1.5,YEL); p.text('GUNS, QUESTS AND THE STORE',18,ty+28,hx('c9cad0'),'md')
    else: p.text('BOOMCITY',160,ty,WHITE,'xl',True); p.text('GUNS, QUESTS AND THE STORE',160,ty+24,hx('c9cad0'),'md',True)
    q=Art(k,w=w,h=b); button(q,w,b,'yellow'); p.put(q.im,x,y); p.text('OPEN',x+w/2,y+b/2-3.3,INK,'md_ink',True); return edge(p)

# ---------- pieces ----------
def draw(k,w,h,f): p=Art(k,w=w,h=h); f(p); return p.im
def button(p,w,h,c):
    f,hi,lo=map(hx,BUTTONS[c]); p.rect(0,0,w,h,INK); p.rect(1,1,w-2,h-2,f); p.rect(1,1,w-2,.5,hi); p.rect(1,h-2,w-2,1,lo)
def slanted(p,x,w,h,f,hi,shine=False):
    s,t=h*.28,(h-2)*.28; a,b=x+1.3,x+w-1.3; p.poly([(x+s,0),(x+w,0),(x+w-s,h),(x,h)],INK); p.poly([(a+t,1),(b,1),(b-t,h-1),(a,h-1)],hx(f)); p.poly([(a+t,1),(b,1),(b-t*.45,1+(h-2)*.45),(a+t*.55,1+(h-2)*.45)],hx(hi))
    if shine: [p.poly([(q+t,1),(q+t+n,1),(q+n,h-1),(q,h-1)],hx('b9ff9c',90)) for q,n in((a+(b-a)*.72,4),(a+(b-a)*.82,1.6))]
def buy(p,w,h):
    """A present and a green button. The price goes in the middle of the green part."""
    g=h*1.15; slanted(p,0,g+.7,h,'f5b32a','ffd765'); u=h/14; q=lambda i,j,w,h,c:p.rect(g/2+(i-3.5)*u,(j+3)*u,w*u,h*u,hx(c))
    for r in((-.5,1.5,8,2.5,'4a2508'),(0,4,7,4.5,'4a2508'),(0,2,7,1.5,'8a4a16'),(.5,4,6,4,'7a3f12'),(3,2,1,6,'ffd765'),(1.5,.5,1.5,1.5,'4a2508'),(4,.5,1.5,1.5,'4a2508')): q(*r)
    slanted(p,g-h*.28+.6,w-g+h*.28-.6,h,'42b62f','63d646',True)
def corners(p,w,h,n=6,t=1.5):
    for x in(0,w-n): p.rect(x,0,n,t,YEL); p.rect(x,h-t,n,t,YEL)
    for y in(0,h-n): p.rect(0,y,t,n,YEL); p.rect(w-t,y,t,n,YEL)
def card(p,on):
    p.box(0,0,98,68.5,CARD,EDGE,1); p.rect(1,1,96,.5,hx('4a4e59'))
    if on: x=np.linspace(-1,1,round(192*p.u)); g=np.zeros((round(133*p.u),len(x),4)); g[...,:3]=GRN[:3]; g[...,3]=np.abs(x)**3*150; p.put(Image.fromarray(g.astype('uint8'),'RGBA'),1,1); p.outline(1,1,96,66.5,GRN,1)
def slot(p,on):
    p.box(0,0,84,45,CARD if on else hx('272a31'),EDGE,1); p.rect(1,1,82,.5,hx('4a4e59') if on else hx('343740'))
    if on: p.rect(1,1,3,43,YEL)
def quest(p,c,done):
    p.box(0,0,216,30,hx('3d404b',225) if done else (16,18,24,225),hx('c9c9c9') if done else LINE); p.rect(0,0,1.5,30,hx(c)); n=round(24*p.u)*2; o=Image.new('RGBA',(n*4,n*4))
    ImageDraw.Draw(o).ellipse((4,4,n*4-4,n*4-4),fill=(10,11,14,200),outline=(150,152,160,255),width=int(5.6*p.u)); p.put(o.resize((n,n),Image.LANCZOS),5,3); p.rect(33,4,.5,22,hx('5a5d67')); p.rect(38,4,1,6,hx(c)); p.rect(38,23.5,80,2,hx('4b4e58'))
    if not done: p.rect(161,3,52,24,BLACK); p.rect(161,26,52,1,YEL)
def tab(p,on):
    p.box(0,0,80,28,hx('4a4d58',200) if on else (16,18,24,210),hx('c9c9c9') if on else LINE); p.outline(54,8,20,12,hx('8c8f99'))
    if on: p.rect(81.5,0,1,28,WHITE)
def sub(p,name,picture,on):
    p.box(0,0,74,16,hx('2c2e36') if on else hx('17181d'),EDGE,1); p.rect(3,2,16,12,INK)
    p.mid(coin(p.u,10) if picture=='coin' else jet(17,12,p.u) if picture=='jet' else weapon(picture,15,11,p.u),11,8)
    p.text(name.upper(),23,4.7,YEL if on else TAB,'md')
    if on: p.rect(3,14,68,1.5,YEL)
def panel(p,w,h,c):
    a,b,d=map(hx,c); p.box(0,0,w,h,d,a,1); p.put(glow(p.u,w-2,h-2,w*(.5 if w<120 else .4),h*.6,w*.4,h*.43,b,175),1,1)
def banner(p,h,top):
    z=p.k; b=city(p.u).crop((round(8*z),round(top*z),round(8*z)+p.im.width,round(top*z)+p.im.height)).filter(ImageFilter.GaussianBlur(1.2*p.u)); v=np.zeros((*b.size[::-1],4)); v[...,:3]=(12,13,18); v[...,3]=np.interp(np.linspace(0,1,b.width),[0,.45,.62,1],[205,50,30,170])
    b.alpha_composite(Image.fromarray(v.astype('uint8'),'RGBA')); p.put(b,0,0); j=jet(200,98,p.u) if h>100 else jet(140,53,p.u)
    big=h>100; p.put(glow(p.u,304,h,140 if big else 158,h*.62,130 if big else 90,h*.55,hx('ffd9a0'),95),0,0); p.mid(j,132 if big else 156,h*.60 if big else h*.5); p.outline(0,0,304,h,EDGE,1); p.rect(206,h-37,92,11,(13,14,17,215))
def pieces(k):
    """name: (picture, layer, how far its corner is from the place that the plugin names)"""
    o={}; add=lambda n,layer,w,h,f:o.update({n:(draw(k,w,h,f),layer,0,0)})
    for on in(0,1): s='_on'*on; add('slot'+s,1,84,45,lambda p:slot(p,on)); add('card'+s,1,98,68.5,lambda p:card(p,on)); add('tab'+s,1,83,28,lambda p:tab(p,on))
    add('card_none',1,98,68.5,lambda p:p.outline(0,0,98,68.5,hx('30333b'),1)); add('corners',2,101,71.5,lambda p:corners(p,101,71.5)); add('chip',2,24,10,lambda p:p.rect(0,0,24,10,EDGE))
    add('equipped',2,42,9.5,lambda p:p.box(0,0,42,9.5,INK,GRN)); add('price',2,46,10,lambda p:(p.rect(0,0,46,10,EDGE),p.put(coin(k,7),2,1.5)))
    for w in(20,26,32,38,44): add(f'tag_{w}',2,w,9.5,lambda p:(p.rect(0,0,w,9.5,EDGE),p.rect(0,0,1,9.5,hx('8c8f99'))))
    add('size',4,52,16,lambda p:(p.rect(0,0,52,16,hx('15161a')),p.rect(6,7.5,5,1,WHITE),p.text('SIZE',26,5.5,GREY,'sm',True),p.rect(41.5,7.5,5,1,WHITE),p.rect(43.5,5.5,1,5,WHITE)))
    add('fit',4,52,16,lambda p:(button(p,52,16,'yellow'),p.text('FIT SCREEN',26,5.5,INK,'sm_ink',True)))
    add('up',2,42,15,lambda p:button(p,42,15,'grey')); [add(f'main_{c}',2,104,20,lambda p:button(p,104,20,c)) for c in BUTTONS]
    for of in range(1,6):
        for n in range(of+1): add(f'bar_{n}_{of}',2,57,2.5,lambda p:[p.rect(i*(58/of),0,58/of-1,2.5,YEL if i<n else hx('43464f')) for i in range(of)])
    for n,c in KINDS.items(): add('quest_'+n,1,216,30,lambda p:quest(p,c,False)); add(f'quest_{n}_on',1,216,30,lambda p:quest(p,c,True))
    for n in range(1,41): add(f'fill_{n}',2,n*2,2,lambda p:p.rect(0,0,n*2,2,YEL if n==40 else WHITE))
    add('claim',2,52,24,lambda p:button(p,52,24,'yellow')); add('coin',2,8,8,lambda p:p.put(coin(k,8),0,0)); [add('pip'+'_on'*on,2,7,7,lambda p:p.rect(0,0,7,7,YEL if on else hx('43464f'))) for on in(0,1)]
    for n,i in(('featured','missile'),('packs','big_bomb'),('money','coin'),('vehicles','jet')): [add(f'sub_{n}'+'_on'*on,2,74,16,lambda p:sub(p,n,i,on)) for on in(0,1)]
    for n,c in GLOWS.items(): [add(f'panel_{n}_{w}_{h}',1,w,h,lambda p:panel(p,w,h,c)) for w,h in((99,62),(99,66),(150.5,66))]
    [add(f'buy_{w}',2,w,h,lambda p:buy(p,w,h)) for w,h in((58,13),(56,14),(100,17))]; add('mark',2,1.5,7,lambda p:p.rect(0,0,1.5,7,YEL))
    [add(f'banner_{h}',1,304,h,lambda p:banner(p,h,t)) for h,t in((59,36),(134,44))]
    for w in WEAPONS:                                                                   # these are placed by their middle
        for n,(x,y) in {'slot':(50,24),'card':(80,32),'big':(92,36),'icon':(18,15)}.items(): im=weapon(w,x,y,k,n!='icon'); o[f'{n}_{w}']=(im,2,-(im.width//2),-(im.height//2))
    c=coin(k,13); o['icon_coin']=(c,2,-(c.width//2),-(c.height//2))
    for w in(*WEAPONS,*STORE): im=pile(STORE[w],56,34,k) if w in STORE else weapon(w,56,30,k); o['store_'+w]=(im,2,-(im.width//2),-(im.height//2))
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
        todo={**{n:(f(k,lines),0,0,0) for n,f in(('guns',guns),('quests',quests),('store',store))},**pieces(k),**({'open_'+n:(opening(n),5 if n=='none' else 0,0,0) for n in OPEN} if size=='s' else {})}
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
        for st in STYLES:
            g={c:letter(k,st,c) for c in LETTERS}; up=max(u for _,u,_ in g.values()); up+=up%2; w=max(i.width for i,_,_ in g.values()); h=max(i.height-u for i,u,_ in g.values())+up; h=max(h+h%2,up+16)
            rows=[LETTERS[i:i+11].ljust(11,'\0') for i in range(0,len(LETTERS),11)]; sheet=Image.new('RGBA',(w*11,h*len(rows)))
            for i,c in enumerate(LETTERS): sheet.paste(g[c][0],(i%11*w,i//11*h+up-g[c][1]))
            sheet.save(f'{T}/{size}/{st}.png',optimize=True)
            # The letters are closer together than the game puts them, so after a letter comes a small step back.
            back={chr((0xF800 if i<0 else 0xF820)+abs(i)):i for i in range(-9,10) if i}
            for o in range(9): write(f'{size}/{st}_{o}',[{'type':'space','advances':{' ':space(k,st),**back}},{'type':'bitmap','file':f'boomcity:font/menus/{size}/{st}.png','height':h//2,'ascent':7-o+up//2,'chars':rows}])
            letters[st]={' ':[space(k,st)]*2,**{c:[g[c][2],int(.5+g[c][0].getchannel('A').getbbox()[2]/2)+1] for c in LETTERS}}
        meta[size]={'k':k,'lines':lines,'width':int(W*k),'pieces':where,'letters':letters}
    meta['s']['open']=OPEN
    out=json.dumps(meta,separators=(',',':')); plugin=os.path.join(sys.argv[1] if len(sys.argv)>1 else os.path.join(ROOT,'..','boomcity'),'voxels/src/main/resources'); open(f'{plugin}/menu.json','w').write(out)
    n=sum(len(f) for _,_,f in os.walk(T)); print(n,'pictures',sum(os.path.getsize(os.path.join(d,x)) for d,_,f in os.walk(T) for x in f)//1024,'KB, menu.json',len(out)//1024,'KB in',plugin)
if __name__=='__main__': main()
