"""The skills, /skills: their pictures for the font of the shop. tools/shop/make.py and tools/citymenu/make.py call this.
The ids come from Skill.java in BoomVoxels. After a change there run both of them. The icons are drawn by icons.py."""
import json,os,re
import smooth
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__))
KINDS=dict(skill=60,skillpage=62,skillcard=63,skilldark=64,skillfont=65)
ICONS=dict(rapid='reload',double='spare',speed='walk',money='bag',xp='point',war='tank')      # the ones with another name than the skill
def skills(repo):
    s=open(f'{repo}/voxels/src/main/java/dev/kacper/voxels/Skill.java').read()
    out=re.findall(r'^    [A-Z]+\("(\w+)", "[^"]+", Branch\.(\w+),',s,re.M)
    assert [b for _,b in out]==[b for b in('WEAPONS','MOVING','MONEY','GEAR') for _ in range(3)],'the shader knows the color of a skill from its place in the list'
    return [i for i,_ in out]
# The texts: how big a pixel of them can be, where their feet can be, and on which line (what is on top is on a later line). SkillPage.java asks for these numbers.
SIZES=(2,1.5,1,.75); LINES=((10,1),(19,1),(30,1),(82,5),(98,5),(113,5),(123,5),(129.6,5),(144,5),(170,6))
CARD,TILE,BIG=92,167,(67,129)                            # the middle of a card, of the small tiles and of both rows of big tiles
OLD=32                                                  # so many pictures were here before. Their numbers stay free, so an older plugin still works with this pack
def java():
    """What SkillPage.java needs to write with the smooth letters."""
    return {'keys':' '+smooth.KEYS,'wide':smooth.widths(),'sizes':SIZES,'feet':[y for y,_ in LINES]}
DARK=4000                                               # so big that it covers every screen
def dark(font,tex,new,mark):
    """The dark screen behind it has a font of its own, for the title of the dialog. That one starts about 12 below the edge of the screen."""
    mark(new(),'skilldark').save(f'{tex}/skilldark.png',optimize=True)
    json.dump({'providers':[{'type':'bitmap','file':'boomlobby:font/shop/skilldark.png','height':DARK,'ascent':400,'chars':['\ue000']}]},open(f'{font}/dark.json','w'),separators=(',',':'))
def add(add,repo,new,pixel,mark,sized,button,flat,words,hx,free):
    smooth.setup(pixel); icons=new()
    for n,i in enumerate(skills(repo)+['point']): icons.paste(Image.open(f'{HERE}/icons/{ICONS.get(i,i)}.png').convert('RGBA'),(n%10*24,n//10*24))
    add('skillpage',mark(new(),'skillpage',unit=424),-12,-12,424,0)
    add('scard',mark(icons.copy(),'skillcard',unit=160),-80,CARD-80,160,2)
    t=mark(icons,'skill',unit=72); add('stile',t,-36,TILE-36,72,2,'skills')
    for n,y in enumerate(BIG): add(f'sbig_{n}',t,-36,y-36,72,2,'skills')
    add('sreset',sized(mark(new(),'button',unit=40),38,15),358,160,40,2)
    f=mark(smooth.letters(new()),'skillfont',unit=34)
    for n,(y,line) in enumerate(LINES): add(f'sfont_{n}',f,-3,y-21,34,line,'sfont')
    free(OLD-2)
    # the button in the menu. It is gold when there is a point to spend
    point=Image.open(f'{HERE}/icons/point.png').convert('RGBA')
    for n,c in(('tree',('1e1e1f','6d6d6e','313233','48494a','ffffff')),('tree_on',('1e1e1f','ffe58c','b4740f','ffc42b','1e1e1f'))):
        im=flat(46,24,lambda r:[r(*p,hx(q)) for *p,q in((0,0,46,12,c[0]),(1,1,44,10,c[1]),(1,9,44,2,c[2]),(2,2,42,7,c[3]))],3)
        words(im,'Skills',14,3,hx(c[4]),3); im.alpha_composite(point,(9,3)); add(n,im,74,2,24,1)
