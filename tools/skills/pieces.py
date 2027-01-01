"""The skill tree, /skills: its pictures for the font of the shop, and where every hexagon is for the shader. tools/shop/make.py and tools/citymenu/make.py call this.
Names, prices and places come from Skill.java in BoomVoxels. After a change there run both of them. The icons are drawn by icons.py."""
import json,os,re
import smooth
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__))
KINDS=dict(skill=60,skillglow=61,skillpage=62,skillcard=63,skilldark=64,skillfont=65)
P,ROW,X0,Y0,R=46,40,4,29.5,25.4                          # how far apart they are, where the first one is, how big they are. SkillPage.java has the same numbers
MIDDLE=(8,1)
def skills(repo):
    s=open(f'{repo}/voxels/src/main/java/dev/kacper/voxels/Skill.java').read()
    out=[(i,n,b,*map(int,(x,r,m,c))) for i,n,b,x,r,m,c in re.findall(r'^    [A-Z]+\("(\w+)", "([^"]+)", Branch\.(\w+), (\d+), (\d+), (\d+), (\d+)',s,re.M)]
    assert len(out)==24 and [b for _,_,b,*_ in out]==[b for b in('WEAPONS','MOVING','MONEY','GEAR') for _ in range(6)],'the shader knows the color of a skill from its place in the list'
    return out
def places(repo):
    return ', '.join(f'vec2({X0+P/2*(x+1):.1f}, {Y0+ROW*r:.1f})' for x,r in [(s[3],s[4]) for s in skills(repo)]+[MIDDLE])
ZOOM,PAD,HIGH=2.5,3,26                                  # the words in the hexagons: how big a pixel of a letter is, what is around them, and how high a row is. skills.glsl has the same numbers
# The texts around the hexagons: how big a pixel of them can be, where their feet can be, and on which line (what is on top is on a later line). SkillPage.java asks for these numbers.
SIZES=(2,1,.8,.75); LINES=((19,1),(23,1),(29.5,1),(35,3),(39.5,2),(85,5),(149.5,5),(158.5,5),(161.8,5),(164.6,6),(165.1,6),(168.4,6),(171.7,6))
def atlas(repo,new):
    """One picture for all hexagons: the icons, and below them the words. Row 248 has where each word is and how wide, 249 in which of the three pictures, 250 the ranks and the price of each skill."""
    im=new(); all=skills(repo); words=[]
    for i,name,_,_,_,ranks,cost in all: assert name.count(' ')<2 and ranks<=3 and cost<=3,i
    words+=[n.split(' ')[0] if ' ' in n else '' for _,n,*_ in all]+[n.split(' ')[-1] for _,n,*_ in all]+[f'{h}/{r}' for r in(1,2,3) for h in range(r+1)]+['1','2','3','Max']
    s=smooth.Sheet(256,6*HIGH); x=y=part=0; put=lambda x,y,*c:im.putpixel((x,y),(*c,255)); where={'':(0,72,0,0)}
    for t in sorted({*words}-{''},key=smooth.wide,reverse=True):
        w=int(smooth.wide(t)*ZOOM+2*PAD+1); assert smooth.wide(t)<=51,t
        if x+w>256: x=0; y+=HIGH
        if y>=6*HIGH: y=0; part+=1
        s.put(smooth.draw(t,ZOOM,w,HIGH,PAD,PAD+7*ZOOM),x,y,part); where[t]=(x,72+y,w,part); x+=w
    s.on(im,72)
    for n,i in enumerate([s[0] for s in all]+['start','point']): im.paste(Image.open(f'{HERE}/icons/{i}.png').convert('RGBA'),(n%10*24,n//10*24))
    for n,(x,y,w,part) in enumerate(map(where.get,words)): put(n,248,x,y,w); put(n,249,part,0,0)
    for n,(*_,ranks,cost) in enumerate(all): put(n,250,ranks,cost,0)
    return im
def java():
    """What SkillPage.java needs to write with the smooth letters."""
    return {'keys':' '+smooth.KEYS,'wide':smooth.widths(),'sizes':SIZES,'feet':[y for y,_ in LINES]}
DARK=4000                                               # so big that it covers every screen
def dark(font,tex,new,mark):
    """The dark screen behind it has a font of its own, for the title of the dialog. That one starts about 12 below the edge of the screen."""
    mark(new(),'skilldark').save(f'{tex}/skilldark.png',optimize=True)
    json.dump({'providers':[{'type':'bitmap','file':'boomlobby:font/shop/skilldark.png','height':DARK,'ascent':400,'chars':['\ue000']}]},open(f'{font}/dark.json','w'),separators=(',',':'))
def add(add,repo,new,pixel,mark,sized,button,flat,words,hx):
    smooth.setup(pixel); a=mark(atlas(repo,new),'skill',unit=64); g=mark(new(),'skillglow',unit=104)
    for r in range(4):
        y=Y0+ROW*r
        add(f'sglow_{r}',g,-52,y-52,104,1,'sglow')
        for n,line in(('shex',2),('stop',3)): add(f'{n}_{r}',a,-32,y-32,64,line,'skills')      # the chosen one is on top
    add('skillpage',mark(new(),'skillpage',unit=424),-12,-12,424,0)
    add('scard',sized(mark(new(),'skillcard',unit=160),156,38),238,136,160,2)
    add('spoint',a,-32,Y0+ROW*3-32,64,5,'skills'); button('sbuy',324,154,66,17); add('sreset',sized(mark(new(),'button',unit=40),38,15),358,25,40,2)     # higher up than other buttons, or its letters can't lie on it
    f=mark(smooth.letters(new()),'skillfont',unit=34)
    for n,(y,line) in enumerate(LINES): add(f'sfont_{n}',f,-3,y-21,34,line,'sfont')
    # the button in the menu. It is gold when there is a point to spend
    point=Image.open(f'{HERE}/icons/point.png').convert('RGBA')
    for n,c in(('tree',('1e1e1f','6d6d6e','313233','48494a','ffffff')),('tree_on',('1e1e1f','ffe58c','b4740f','ffc42b','1e1e1f'))):
        im=flat(46,24,lambda r:[r(*p,hx(q)) for *p,q in((0,0,46,12,c[0]),(1,1,44,10,c[1]),(1,9,44,2,c[2]),(2,2,42,7,c[3]))],3)
        words(im,'Skills',14,3,hx(c[4]),3); im.alpha_composite(point,(9,3)); add(n,im,74,2,24,1)
