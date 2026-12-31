"""Makes the changelog menu: pictures and fonts in the pack, and changelog.json for BoomVoxels.   usage: python3 make.py ../boomcity
The shader part is changelog.glsl here. After a change there run tools/citymenu/make.py, which puts it in text.fsh."""
import json,os,shutil,sys
from PIL import Image,ImageDraw
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=f'{HERE}/../..'; sys.path.insert(0,f'{HERE}/../citymenu')
from make import DROP,SIZES,mark,new,sign
import make
A=f'{ROOT}/pack/assets/boomlobby'; FONT,TEX=f'{A}/font/changelog',f'{A}/textures/font/changelog'; REPO=sys.argv[1] if len(sys.argv)>1 else f'{ROOT}/../boomcity'
make.KINDS.update(panel=20,filter=21,row=22,head=23,arrow=24,cover=25)
FILTERS=('Added','Changed','Fixed','Removed','All'); COLOURS=('6cc349','ffc42b','4e9bff','ea3b4e','ff791a'); PLACE=(1,2,3,4,0)
ROWS={'s':5,'m':7,'l':9,'h':8}; LETTER={'s':1,'m':1,'l':1,'h':1.5}; TITLE={'s':1,'m':2,'l':2,'h':3}      # updates on one page, and how big the letters are
TOP,HIGH,HEAD=45,113,13                    # the rows start here, all of them are this high, and the head of Added and so on
WIDTHS={c:w for c,w in json.load(open(f'{ROOT}/tools/boomcity_ui/art/minecraft_widths.json')).items() if len(c)==1 and '!'<=c<='~'}
ASCII=[''.join(chr(r*16+c) if 33<=r*16+c<=126 else '\0' for c in range(16)) for r in range(16)]
# The small capitals of the game, and in which column and row of its nonlatin_european.png they are. That picture has 16 x 67 letters.
SMALL='ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘʀꜱᴛᴜᴠᴡʏᴢ'; CELL=dict(zip(SMALL,[(7+i,37) for i in range(8)]+[(12,9),(15,37)]+[(i,38) for i in(0,1,2,3,4,5,7,8,9,10,11,12,13,14)]))
EUROPE=[''.join(next((c for c,a in CELL.items() if a==(x,y)),'\0') for x in range(16)) for y in range(67)]
# Our own small capitals for the words that the shader draws, 5 rows and 2 above them that stay empty.
TINY={'A':'.###. #...# ##### #...# #...#','C':'.###. #...# #.... #...# .###.','D':'####. #...# #...# #...# ####.','E':'##### #.... ###.. #.... #####','F':'##### #.... ###.. #.... #....','G':'.#### #.... #..## #...# .###.','H':'#...# #...# ##### #...# #...#',
 'I':'### .#. .#. .#. ###','L':'#.... #.... #.... #.... #####','M':'#...# ##.## #.#.# #...# #...#','N':'#...# ##..# #.#.# #..## #...#','O':'.###. #...# #...# #...# .###.','R':'####. #...# ####. #...# #...#','V':'#...# #...# #...# .#.#. ..#..','X':'#...# .#.#. ..#.. .#.#. #...#'}
def text(im,s,x=0,y=0):
    for ch in s.upper(): r=TINY[ch].split(); sign(im,r,x,y+2); x+=len(r[0])+1
    return x-1
hx=lambda s,a=255:(int(s[0:2],16),int(s[2:4],16),int(s[4:6],16),a)

def flat(w,h,f):
    """A plain picture with one pixel for one unit of the page, for games that skip our shader."""
    im=Image.new('RGBA',(w,h)); f(ImageDraw.Draw(im)); im.putpixel((w-1,h-1),im.getpixel((w-1,h-1))[:3]+(max(1,im.getpixel((w-1,h-1))[3]),)); return im
def box(d,x,y,w,h,fill,line='1e1e1f'): d.rectangle((x,y,x+w-1,y+h-1),hx(fill),hx(line))
def page(d):
    box(d,0,0,320,179,'313233'); d.rectangle((1,1,318,15),hx('48494a')); d.line((1,16,318,16),hx('1e1e1f'))
    for x,w in((8,105),(116,196)): box(d,x,42,w,133,'242526')
    for i in range(7): d.point([(304+i,4+i),(310-i,4+i)],hx('ffffff'))
def news(k):
    """The button in the menu, in the look of tools/menus."""
    u=2; im=Image.new('RGBA',(round(17*k)*u,round(16*k)*u)); d=ImageDraw.Draw(im); w,h=im.size; r=lambda a,b,c,e,q:d.rectangle((round(a*k*u),round(b*k*u),round((a+c)*k*u)-1,round((b+e)*k*u)-1),q)
    d.rectangle((0,0,w-1,h-1),(0,0,0,122)); o=round(k*u)
    for x,y in((0,0),(w-o,0),(0,h-o),(w-o,h-o)): d.rectangle((x,y,x+o-1,y+o-1),(0,0,0,0))
    r(4,3,9,10,hx('ffffff'))
    for i,c in enumerate(COLOURS[:4]): r(5,4+2*i,1,1,hx(c)); r(7,4+2*i,5 if i%2 else 4,1,hx('0d0e11'))
    im.putpixel((w-1,h-1),(0,0,0,1)); return im
def main():
    for d in(FONT,TEX): shutil.rmtree(d,ignore_errors=True); os.makedirs(d)
    pictures={}; glyphs=[]; saved={}                       # glyphs: name, picture, corner on the page, how high, line of text, whether every one of the 9 pixels of a line is needed
    def add(name,im,x,y,high,line,free=False,of=None): pictures.setdefault(of or name,im); glyphs.append((name,of or name,x,y,high,line,free))
    im=new(); w=text(im,'Changelog'); add('page',mark(im,'page',unit=344,b=w),-12,-12,344,0)
    add('panel',mark(new(),'panel',unit=320),0,0,320,1); add('cover',mark(new(),'cover',unit=320),0,0,320,-1)
    for i,n in enumerate(FILTERS): im=new(); w=text(im,n); add(f'filter_{i}',mark(im,'filter',i,unit=62,b=w),7+61.25*PLACE[i],19,62,2)
    for i,(x,y) in enumerate(((10,160),(94,160),(118,160),(293,160))): add(f'arrow_{i}',mark(new(),'arrow',i,unit=20),x-1,y-1,20,2)
    for size,n in ROWS.items(): pitch=HIGH/n; add(f'row_{size}',mark(new(),'row',unit=104,b=round(pitch*8)),10,0,104,2,True)
    add('head',mark(new(),'head',unit=190,b=HEAD*8),120,0,190,2,True)
    # the same without the shader
    whole=flat(320,179,page); q=new(); w=text(q,'Changelog'); whole.alpha_composite(q.crop((0,0,w,8)),(160-w//2,3)); add('flat_page_0',whole.crop((0,0,161,179)),0,0,179,0); add('flat_page_1',whole.crop((160,0,320,179)),160,0,179,0)
    for i,n in enumerate(FILTERS):
        for on in(0,1):
            f=lambda d:(box(d,0,0,59,18,'d0d1d4' if on else '48494a'),box(d,5,6,5,5,COLOURS[i],COLOURS[i]),d.line((1,16,57,16),hx(COLOURS[i] if on else '313233')))
            im=flat(59,18,f); q=new(); text(q,n)
            for x in range(44):
                for y in range(8):
                    if q.getpixel((x,y))[3]: im.putpixel((13+x,5+y),hx('1e1e1f' if on else 'ffffff'))
            add(f'flat_filter_{i}'+'_on'*on,im,8+61.25*PLACE[i],20,18,2)
    for i,(x,y) in enumerate(((10,160),(94,160),(118,160),(293,160))):
        def f(d):
            box(d,0,0,17,13,'d0d1d4')
            for a in range(3):
                for side in{3-a,3+a}: u,v=(side,2+a) if i==0 else(side,4-a) if i==1 else(2+a,side) if i==2 else(4-a,side); d.point((5+u,3+v),hx('1e1e1f'))
        add(f'flat_arrow_{i}',flat(17,13,f),x,y,13,2)
    for size,n in ROWS.items(): h=round(HIGH/n); add(f'flat_row_{size}',flat(101,h,lambda d:(d.rectangle((0,0,100,h-1),hx('4a4b4d')),d.rectangle((0,0,1,h-1),hx(COLOURS[4])))),10,0,h,2,True)
    for i in range(4): add(f'flat_head_{i}',flat(188,HEAD,lambda d:(d.rectangle((0,0,187,HEAD-1),hx(COLOURS[i],60)),d.rectangle((0,0,1,HEAD-1),hx(COLOURS[i])))),120,0,HEAD,2,True)
    for n,im in pictures.items(): im.save(f'{TEX}/{n}.png',optimize=True)
    sizes={}
    for size,k in SIZES.items():
        out=[]; where={}; code=0xE000; lines=(int((DROP(k)/k+184)*k+.01)-8)//9
        for n,f,x,y,u,line,free in glyphs:
            if n.split('_')[-1] in ROWS and not n.endswith('_'+size): continue
            n=n.removesuffix('_'+size); high=round(u*k); im=pictures[f]; wide=int(.5+high*im.width/im.height)+1; line=lines-2 if line<0 else line; top=0 if free else round(y*k)+DROP(k)-4
            where[n]=[code,round(x*k),line,wide]
            for o in range(9) if free else (0,): out.append({'type':'bitmap','file':f'boomlobby:font/changelog/{f}.png','height':high,'ascent':7-o-18 if free else 7-(top-9*line),'chars':[chr(code)]}); code+=1
        news(k).save(f'{TEX}/news_{size}.png',optimize=True); high=round(16*k)
        where['news']=[code,round(149.5*k),1,round(17*k)+1]; out.append({'type':'bitmap','file':f'boomlobby:font/changelog/news_{size}.png','height':high,'ascent':7-(round(8.5*k)-4-9),'chars':[chr(code)]})
        json.dump({'providers':out},open(f'{FONT}/{size}.json','w'),separators=(',',':'))
        sizes[size]={'k':k,'drop':DROP(k),'rows':ROWS[size],'letter':LETTER[size],'title':TITLE[size],'pieces':where}
    # Minecraft's own letters. They belong to one line of text above their place, and rows and heads to two, so the cover is always on a later line than both.
    for z in sorted({*LETTER.values(),*TITLE.values()}):
        back={chr((0xF800 if i<0 else 0xF820)+abs(i)):i for i in range(-3,4) if i}
        for o in range(9): json.dump({'providers':[{'type':'space','advances':{' ':round(4*z),**back}},{'type':'bitmap','file':'minecraft:font/ascii.png','height':round(8*z),'ascent':7-o-9,'chars':ASCII},{'type':'bitmap','file':'minecraft:font/nonlatin_european.png','height':round(8*z),'ascent':7-o-9,'chars':EUROPE}]},open(f'{FONT}/text_{round(z*2)}_{o}.json','w'),separators=(',',':'))
    json.dump({'top':TOP,'high':HIGH,'head':HEAD,'letters':{**WIDTHS,**{c:4 if c=='ɪ' else 6 for c in SMALL}},'sizes':sizes},open(f'{REPO}/voxels/src/main/resources/changelog.json','w'),separators=(',',':'))
    print(len(os.listdir(TEX)),'pictures,',sum(os.path.getsize(f'{TEX}/{f}') for f in os.listdir(TEX))//1024,'KB')
if __name__=='__main__': main()
