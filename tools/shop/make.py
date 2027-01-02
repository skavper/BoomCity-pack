"""Makes the menu with the weapons, the quests and the store: pictures and fonts in the pack, and shop.json for BoomVoxels.   usage: python3 make.py ../boomcity
The shader part is shop.glsl here. After a change there run tools/citymenu/make.py, which puts it in text.fsh. The things that turn come from gear.py."""
import json,os,re,shutil,sys
from PIL import Image,ImageDraw
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=f'{HERE}/../..'; sys.path[:0]=[f'{HERE}/../citymenu',f'{HERE}/../skills']
from letters import PIXEL,TINY
import numpy as np
import make,pieces
from make import DROP,mark,new,tiny
A=f'{ROOT}/pack/assets/boomlobby'; FONT,TEX=f'{A}/font/shop',f'{A}/textures/font/shop'; REPO=sys.argv[1] if len(sys.argv)>1 else f'{ROOT}/../boomcity'
make.KINDS.update(shop=40,shoptab=41,box=42,city=43,stat=44,button=45,part=46,quest=47,item=48,start=49,gear=50,gauge=51,**pieces.KINDS)
W,H=400,179
# How much bigger than 1, and how big a window has to be for it, in interface pixels. The first one is for windows that are nearly square. It is
# 300 wide, because the game takes no clicks closer to the edge of the window than 10. SHOP_SIZES in text.vsh has the
# same numbers. old: which size the changelog and the city menu have there.
SIZES={'t':(.75,320,240,0),'s':(1,420,240,0),'b':(1.15,480,264,0),'m':(1.5,620,335,1),'l':(2,820,425,2),'h':(2.4,980,497,3)}
LETTER={'t':.75,'s':1,'b':1,'m':1.5,'l':2,'h':2}         # how big the letters are. Whole numbers are the sharpest
# The weapons in the order of the shop: Arm.java. A new one goes in here, in gear.py and in tools/menus.
GUNS=('starter','grenade','rocket','drum','mortar','quad','missile','guided','cluster','inferno','drill','swarm','titan','rail'); BOMBS=('dynamite','big_bomb'); GADGETS=('c4','quake','cryo','storm','ball','tornado','airstrike','laser','blackhole','meteor'); HAMMERS=('basic_hammer','hammer','wrecker','mega_hammer')
CARDS=((39,41),(100,62),(203,62),(39,62),(49,62),(49,41))               # the shapes in SHOP_CARD
TABS=(('Guns','rocket',23),('Bombs','big_bomb',26),('Gadgets','ball',22),('Hammers','hammer',17),('Quests','plan',19),('Store','crate',25))     # word, picture, where the word starts
# The garage of BoomVehicles: word, slot in Gear.java, where the word starts. What is in it comes from Gear.java, and what has no picture in gear/ yet is a closed crate.
GARAGE=(('Vehicles','BODY',26),('Main gun','MAIN',26),('Sides','SIDE',24),('Front','FRONT',24))
def garage():
    s=open(f'{REPO}/vehicles/src/main/java/dev/kacper/vehicles/Gear.java').read()
    out={'BODY':re.findall(r'new Body\("(\w+)"',s),'MAIN':[],'SIDE':[],'FRONT':[]}
    for n,slot in re.findall(r'new Module\("(\w+)".*?Slot\.(\w+)',s): out[slot].append(n)
    return out
def shelf(n):
    """Which cards fit for so many things: shape, how many in a row, how far apart."""
    return (1,2,103,65) if n<=4 else(4,4,51,65) if n<=8 else(5,4,51,43) if n<=12 else(0,5,41,43)
# The first page, for everybody once: the button for each size is in another place, and the one that was clicked tells the size. For each size: from where to where it is high,
# and how big. The text is 768 wide, and in smaller windows it starts 10 from the left edge, so the button is somewhere between two places: start() says which.
START={'s':(9,36,1),'b':(36,63,1),'h':(63,99,1.25),'m':(99,135,1.25),'l':(135,171,1.25),'t':(135,171,.8)}
# For games that skip our shaders: high from, to, left, right. It can be clicked by others too, who do not see it. So it only counts after a second click, in another place.
NONES={'none':(9,36,60,200),'none2':(63,90,60,200)}
def start():
    out=dict(NONES)
    for n,(y0,y1,z) in START.items():
        mid=lambda w:min(w//2-10,384); out[n]=(y0,y1,round(mid(SIZES[n][1])+10*z),round((mid(420) if n=='t' else 384)+140*z))
    for a,p in out.items():
        for b,q in out.items(): assert a==b or p[1]<=q[0] or q[1]<=p[0] or p[3]<=q[2] or q[3]<=p[2],(a,b,p,q)
    return out
EXTRA='''/ ....# ....# ...#. ..#.. .#... #.... #.... .....
: . # . . . # . .
+ ..... ..#.. ..#.. ##### ..#.. ..#.. ..... .....
- ..... ..... ..... ##### ..... ..... ..... .....
> #... .#.. ..#. ...# ..#. .#.. #... ....
< ...# ..#. .#.. #... .#.. ..#. ...# ....
! # # # # # . # .
? .###. #...# ....# ...#. ..#.. ..... ..#.. .....
' # # . . . . . .
( ..# .#. #.. #.. #.. .#. ..# ...
) #.. .#. ..# ..# ..# .#. #.. ...
& ..#.. .#.#. ..#.. .##.# #.##. #..#. .##.# .....
£ ..##. .#..# .#... ####. .#... .#... ##### .....'''
EXTRA_TINY=''', . . . . # #
/ ...# ..#. ..#. .#.. #...
: . # . # .
+ ... .#. ### .#. ...
- ... ... ### ... ...
> #.. .#. ..# .#. #..
< ..# .#. #.. .#. ..#
! # # # . #
? ##. ..# .#. ... .#.
. . . . . #
$ .#### #.#.. .###. ..#.# ####.
£ .##. .#.. ###. .#.. ####
' # # . . .'''
EXTRA=dict((l[0],l[2:].split()) for l in EXTRA.split('\n')); PIXEL={**PIXEL,**EXTRA}; TINY={**TINY,**{l[0]:l[2:].split() for l in EXTRA_TINY.split('\n')}}
# What lies together in the picture of an item of the store, and on which places: SHOWN in ShopPage.java. Alone it is always on place 0.
PILES={'rocket':(2,3),'missile':(),'quad':(1,3),'hammer':(1,4),'dynamite':(1,4),'big_bomb':(2,5)}
CELL,ROWS=60,range(-27,14)                              # letters have a lot of room below them, so a text can be drawn from a line further down, and lies on top. ROWS: how far from it
hx=lambda s,a=255:(*(int(s[i:i+2],16) for i in(0,2,4)),a)
def sized(im,w,h): im.putpixel((252,255),(w%256,w//256,h,255)); return im
def gear(name,place=0,shape=0,kind=0):
    """place: how late it comes. kind: the colour of its page. They stand where the other pictures have them, but the colour is in the pixel for the size."""
    im=Image.open(f'{HERE}/gear/{name}.png').convert('RGBA'); mark(im,'gear',place,kind,b=shape); return im
def light(im):
    """The same thing with only its bigger cells. The shader reads nothing else of it on a card or a tab (fine in sceneThing of menu.glsl), and the fine ones are most of the
    picture. The game reads the whole picture again for every letter, so this makes the pack much quicker to load."""
    a=np.array(im).reshape(-1,4); out=a.copy(); out[:65024]=0; head=255*256; at=[int(a[head+3+k,0])+256*int(a[head+3+k,1]) for k in range(3)]
    used=np.flatnonzero(a[:65024].any(1)); end=int(used[-1])+1; out[:end-at[0]]=a[at[0]:end]
    for k in range(3): n=at[k]-at[0]; out[head+3+k,:2]=(n&255,n>>8); out[head+k]=out[head+3+k]
    return Image.fromarray(out.reshape(256,256,4),'RGBA')
def sheet(name,letters,high):
    """All letters in one picture, 16 in a row."""
    keys=sorted(letters); w=max(len(r[0]) for r in letters.values()); rows=-(-len(keys)//16); im=Image.new('RGBA',(16*w,rows*CELL),(255,255,255,0))
    for n,c in enumerate(keys):
        for j,l in enumerate(letters[c]):
            for i,q in enumerate(l):
                if q=='#': im.putpixel((n%16*w+i,n//16*CELL+j),(255,255,255,255))
    im.save(f'{TEX}/{name}.png',optimize=True); return keys,rows
def flat(w,h,f,u=2):
    im=Image.new('RGBA',(w*u,h*u)); d=ImageDraw.Draw(im); f(lambda x,y,a,b,c:d.rectangle((x*u,y*u,(x+a)*u-1,(y+b)*u-1),c)); return im
def fit(r):
    r(0,0,46,12,hx('1e1e1f')); r(1,1,44,10,hx('ffe58c')); r(1,9,44,2,hx('b4740f')); r(2,2,42,7,hx('ffc42b'))
def words(im,s,x,y,c,u=2,z=1):
    for ch in s:
        if ch==' ': x+=3*z; continue
        for j,l in enumerate(TINY[ch.upper()]):
            for i,q in enumerate(l):
                if q=='#': im.paste(c,(round((x+i*z)*u),round((y+j*z)*u),round((x+i*z+z)*u),round((y+j*z+z)*u)))
        x+=(len(TINY[ch.upper()][0])+1)*z
    return im
def news(r):
    r(0,0,14,12,hx('1e1e1f')); r(1,1,12,10,hx('6d6d6e')); r(2,2,10,7,hx('d0d1d4')); r(1,9,12,2,hx('313233'))
    for i,c in enumerate(('6cc349','ffc42b','4e9bff')): r(3,3+2*i,1,1,hx(c)); r(5,3+2*i,6-i%2,1,hx('1e1e1f'))
def check():
    """The game does not load a font at all when one picture in it has its ascent above its height, and leaves out a letter that is bigger than 256 x 256."""
    for f in sorted(os.listdir(FONT)):
        for p in json.load(open(f'{FONT}/{f}'))['providers']: assert p['type']!='bitmap' or p['ascent']<=p['height'],(f,p['file'],p['ascent'],p['height'])
    for f in os.listdir(TEX): assert f in('pixel.png','tiny.png') or max(Image.open(f'{TEX}/{f}').size)<=256,f
def main():
    for d in(FONT,TEX): shutil.rmtree(d,ignore_errors=True); os.makedirs(d)
    pictures={}; todo=[]; cards={}                       # todo: name, picture, corner on the page, how high, line of text (what is on top is on a later line)
    def add(name,im,x,y,u,line,of=None):
        # Only the stage shows a thing in all its detail. What leaves the stage is the same letter as what comes, so it is not read twice.
        if of and of.startswith('gear_') and not name.startswith(('big_','left_','jet_')): pictures.setdefault(of.replace('gear_','small_'),light(pictures[of])); of=of.replace('gear_','small_')
        pictures.setdefault(of or name,im); todo.append((name,of or name,x,y,u,line))
    im=new(); w=tiny(im,'BoomCity'); add('page',sized(mark(im,'shop',unit=424,b=w),W,H),-12,-12,424,0)
    tabs=[]; x=8                                          # a tab is as wide as its word needs, so there is room for six
    for i,(n,g,at) in enumerate(TABS):
        im=new(); w=tiny(im,n); wide=round(at+3.7+w*4/3); add(f'tab_{i}',sized(mark(im,'shoptab',i,unit=80,b=w),wide,22),x-1,17,80,1); tabs.append((x,wide)); x+=wide+2
    assert x-2<=392,x
    # the weapons: a card in the list, and the same picture on the stage
    where={}
    for i,n in enumerate(GUNS): where[n]=(8+41*(i%5),47+43*(i//5),0,i,0)
    for i,n in enumerate(BOMBS): where[n]=(8,47+65*i,2,2*i,1)
    for i,n in enumerate(GADGETS): where[n]=(8+41*(i%5),47+65*(i//5),3,i,2)
    for i,n in enumerate(HAMMERS): where[n]=(8+103*(i%2),47+65*(i//2),1,i,3)
    for n,(x,y,shape,place,kind) in where.items():
        w,h=CARDS[shape]; pictures[f'gear_{n}']=gear('rocket' if n=='missile' else n,place,shape,kind); cards[n]=[x,y,w,h,kind]
        add(f'card_{n}',None,x-2,y-2,max(w,h)+4,2,f'gear_{n}'); add(f'big_{n}',None,213,46,180,3,f'gear_{n}'); add(f'left_{n}',None,213,46,180,3,f'gear_{n}')
    # the garage
    im=new(); w=tiny(im,'Garage'); add('garage',sized(mark(im,'shop',unit=424,b=w),W,H),-12,-12,424,0)
    gtabs=[]; gcards={}; x=8; more=386-sum(round(at+3.7+tiny(new(),n)*4/3)+2 for n,_,at in GARAGE)      # so that the tabs fill the whole row
    for i,((n,slot,at),ids) in enumerate(zip(GARAGE,garage().values())):
        im=new(); w=tiny(im,n); wide=round(at+3.7+w*4/3)+more//4+(i<more%4); add(f'gtab_{i}',sized(mark(im,'shoptab',i,unit=122,b=w),wide,22),x-1,17,122,1); assert wide<=120,n; gtabs.append((x,wide))
        shape,row,dx,dy=shelf(len(ids)); w,h=CARDS[shape]; assert len(ids)<=15,slot
        for k,n in enumerate(ids):
            cx,cy=8+dx*(k%row),47+dy*(k//row); pictures[f'gear_{n}']=gear(n if os.path.exists(f'{HERE}/gear/{n}.png') else 'crate',k,shape,i); gcards[n]=[cx,cy,w,h,i]
            add(f'card_{n}',None,cx-2,cy-2,max(w,h)+4,2,f'gear_{n}'); add(f'big_{n}',None,213,46,180,3,f'gear_{n}'); add(f'left_{n}',None,213,46,180,3,f'gear_{n}'); add(f'gicon_{n}',None,x+2,18,24,2,f'gear_{n}')
        x+=wide+2
    assert x-2<=392,x
    for i in range(3): add(f'gauge_{i}',sized(mark(new(),'gauge',i,unit=180),178,12),213,113+13*i,180,2)
    for n in('plan','crate','coin','jet'): pictures[f'gear_{n}']=gear(n,0,0,5)
    for i,(_,g,_) in enumerate(TABS): add(f'icon_{i}',None,tabs[i][0],18,24,2,f'gear_{g}')
    add('city',sized(mark(new(),'city',unit=180),178,64),213,46,180,1)
    for i in range(3): add(f'stat_{i}',sized(mark(new(),'stat',i,unit=180),178,12),213,113+13*i,180,2)
    def button(name,x,y,w,h): add(name,sized(mark(new(),'button',unit=w+2),w,h),x-1,y-1,w+2,4,f'button_{w}_{h}')
    button('buy',214,154,178,20); button('hire',214,154,108,20); button('drive',324,154,68,20)
    # the quests and the store: parts on the left, and what is in them
    for i,y in enumerate((47,86,125)):
        for c in(4,5): add(f'part_{c}_{i}',sized(mark(new(),'part',c,unit=102),100,36),7,y-1,102,2,f'part_{c}')
    add('blocks',sized(mark(new(),'box',unit=102),100,49),7,124,102,1)
    icons=('rocket','hammer','dynamite','big_bomb','coin'); rows=(47,79,112,144)
    for i,y in enumerate(rows):
        for c in range(4): add(f'quest_{c}_{i}',sized(mark(new(),'quest',i,unit=283,b=c),281,30),110,y-1,283,2)
        for g in icons: add(f'do_{g}_{i}',None,116,y+1,28,3,f'gear_{g}')
    for i in range(6):
        x,y=111+94.5*(i%3),47+65*(i//3)
        for c in range(3): add(f'item_{c}_{i}',sized(mark(new(),'item',i,unit=94,b=c),92,62),x-1,y-1,94,2,f'item_{c}')
        button(f'get_{i}',x+4,y+43,84,15)
        for g in('rocket','missile','quad','hammer','dynamite','big_bomb'):
            for j,(dx,dy,u) in enumerate(((46,26,36),(33,22,26),(60,31,26),(46,20,24),(28,32,24),(64,32,24))):
                if j and j not in PILES[g]: todo.append(None)      # its number stays free, so an older plugin still works with this pack
                else: add(f'pic_{g}_{i}_{j}',None,x+dx-u/2,y+dy-u/2,u,3,f'gear_{g}')
    add('city_wide',sized(mark(new(),'city',unit=283),281,62),110,111,283,1); add('jet_wide',None,110,111,283,3,'gear_jet'); button('get_wide',118,152,86,17)
    add('city_all',sized(mark(new(),'city',unit=283),281,127),110,46,283,1); add('jet_all',None,110,46,283,3,'gear_jet'); button('get_all',118,149,104,19)
    had=len(todo); pieces.add(add,REPO,new,PIXEL,mark,sized,button,flat,words,hx,lambda n:todo.extend([None]*(had+n-len(todo))))
    im=flat(46,24,fit); words(im,'Resize',10,3,hx('1e1e1f')); add('fit',im,22,2,24,1); add('sfit',im,40,2,24,1,'fit'); add('news',flat(14,24,news),5,2,24,1)      # both have as much air below them, because of check()
    im=new(); w=tiny(im,'BoomCity'); tiny(im,'Weapons, quests, store',0,8); tiny(im,'Open',0,16); im.putalpha(im.getchannel('A').point(lambda v:v and 20))      # so faint that a game without our shaders leaves the words out (it skips everything below a tenth)
    pictures['start']=sized(mark(im,'start',unit=304,b=w),300,46)
    im=flat(140,26,lambda r:[r(*p,hx(c)) for *p,c in((0,0,140,26,'1e1e1f'),(1,1,138,24,'639d52'),(1,22,138,3,'1d4d13'),(2,2,136,20,'3c8527'))],1); pictures['start_none']=words(im,'Open',51,7,hx('ffffff'),1,2)
    pieces.dark(FONT,TEX,new,mark)
    for n in {'start','start_none',*(t[1] for t in todo if t)}: pictures[n].save(f'{TEX}/{n}.png',optimize=True)
    sizes={}
    for size,(k,*_,old) in SIZES.items():
        # The game reads a picture again for every letter that has it. So two that look the same at the same height are one letter. The others keep their numbers.
        out=[]; info={}; same={}; code=0xE000; lines=int(((DROP(k)+184*k+.01)-8)//9)
        for t in todo:
            if not t: code+=1; continue
            n,f,x,y,u,line=t
            im=pictures[f]; high=round(u*k); top=round(y*k)+DROP(k)-4; key=(f,high,7-(top-9*line)); once=key not in same; info[n]=[same.setdefault(key,code),round(x*k),line,int(.5+high*im.width/im.height)+1]
            if once: out.append({'type':'bitmap','file':f'boomlobby:font/shop/{f}.png','height':high,'ascent':key[2],'chars':[chr(code)]})
            code+=1
        json.dump({'providers':out},open(f'{FONT}/{size}.json','w'),separators=(',',':'))
        sizes[size]={'k':k,'drop':DROP(k),'lines':lines,'old':old,'letter':LETTER[size],'pieces':info}
    out=[]; info={}
    # + 4: that is where the lines of text are that get the clicks.
    for i,(n,(y0,y1,z)) in enumerate([*START.items(),*((n,(*p[:2],1)) for n,p in NONES.items())]):
        f='start_none' if n in NONES else 'start'; high=26 if n in NONES else round(304*z); mid=(y0+y1)/2+4; top=round(mid-13 if n in NONES else min(mid-23*z,188-50*z))-4; line=1 if n in NONES else 0
        info[n]=[0xE000+i,NONES[n][2] if n in NONES else round(384-152*z),line,(140 if n in NONES else high)+1]; out.append({'type':'bitmap','file':f'boomlobby:font/shop/{f}.png','height':high,'ascent':7-(top-9*line),'chars':[chr(0xE000+i)]})
    json.dump({'providers':out},open(f'{FONT}/start.json','w'),separators=(',',':'))
    letters={}; back={chr((0xF800 if i<0 else 0xF820)+abs(i)):i for i in range(-9,10) if i}
    for name,al,high in(('pixel',PIXEL,8),('tiny',TINY,5)):
        keys,rows=sheet(name,al,high); letters[name]={'keys':''.join(keys),'wide':[len(al[c][0]) for c in keys]}
        for z in sorted({int(l*m*20+.5)/20 for l in LETTER.values() for m in((1,1.5) if name=='pixel' else(1,1.5,2))}):
            big=round(CELL*z); p=[]
            for o in ROWS: p.append({'type':'bitmap','file':f'boomlobby:font/shop/{name}.png','height':big,'ascent':7-o,'chars':[''.join(chr(0xE000+(o-ROWS[0])*128+r*16+c) if r*16+c<len(keys) else '\0' for c in range(16)) for r in range(rows)]})
            json.dump({'providers':[{'type':'space','advances':back},*p]},open(f'{FONT}/{name}_{round(z*20)}.json','w'),separators=(',',':'))
    json.dump({'cards':cards,'tabs':tabs,'garage':{'cards':gcards,'tabs':gtabs},'start':{n:[*r,*info[n]] for n,r in start().items()},'first':ROWS[0],'last':ROWS[-1],'cell':CELL,'letters':letters,'smooth':pieces.java(),'sizes':sizes},open(f'{REPO}/voxels/src/main/resources/shop.json','w'),separators=(',',':'))
    check(); print(len(os.listdir(TEX)),'pictures,',sum(os.path.getsize(f'{TEX}/{f}') for f in os.listdir(TEX))//1024,'KB')
if __name__=='__main__': main()
