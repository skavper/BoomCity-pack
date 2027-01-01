"""The skill tree, /skills: its pictures for the font of the shop, and where every hexagon is for the shader. tools/shop/make.py and tools/citymenu/make.py call this.
Names, prices and places come from Skill.java in BoomVoxels. After a change there run both of them. The icons are drawn by icons.py."""
import json,os,re
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__))
KINDS=dict(skill=60,skillglow=61,skillpage=62,skillcard=63,skilldark=64)
P,ROW,X0,Y0,R=46,40,4,29.5,25.4                          # how far apart they are, where the first one is, how big they are. SkillPage.java has the same numbers
MIDDLE=(8,1)
def skills(repo):
    s=open(f'{repo}/voxels/src/main/java/dev/kacper/voxels/Skill.java').read()
    out=[(i,n,b,*map(int,(x,r,m,c))) for i,n,b,x,r,m,c in re.findall(r'^    [A-Z]+\("(\w+)", "([^"]+)", Branch\.(\w+), (\d+), (\d+), (\d+), (\d+)',s,re.M)]
    assert len(out)==24 and [b for _,_,b,*_ in out]==[b for b in('WEAPONS','MOVING','MONEY','GEAR') for _ in range(6)],'the shader knows the color of a skill from its place in the list'
    return out
def places(repo):
    return ', '.join(f'vec2({X0+P/2*(x+1):.1f}, {Y0+ROW*r:.1f})' for x,r in [(s[3],s[4]) for s in skills(repo)]+[MIDDLE])
def atlas(repo,new,letters):
    """One picture for all hexagons: the icons, the names in two lines, 0/3 and so on, the prices, and in the rows 250 and 251 how wide each of these is."""
    im=new(); all=skills(repo); put=lambda x,y,*c:im.putpixel((x,y),(*c,255))
    def word(t,x0,y):
        x=x0
        for l in map(letters.get,t.upper()):
            for j,r in enumerate(l):
                for k,q in enumerate(r):
                    if q=='#': put(x+k,y+j,255,255,255)
            x+=len(l[0])+1
        return x-1-x0
    for n,i in enumerate([s[0] for s in all]+['start','point']): im.paste(Image.open(f'{HERE}/icons/{i}.png').convert('RGBA'),(n%10*24,n//10*24))
    for n,(i,name,_,_,_,ranks,cost) in enumerate(all):
        words=name.split(' ') if ' ' in name else ['',name]; w=[word(t,n%5*51,72+n//5*12+6*j) if t else 0 for j,t in enumerate(words)]
        assert len(words)==2 and max(w)<=50 and ranks<=3 and cost<=3,i
        put(n,250,ranks,cost,w[0]); put(n,251,w[1],0,0)
    c=0
    for r in(1,2,3):
        for h in range(r+1): put(64+c,250,word(f'{h}/{r}',c*18,134),0,0); c+=1
    for n,t in enumerate(('1','2','3','Max')): put(80+n,250,word(t,n*18,141),0,0)
    return im
DARK=4000                                               # so big that it covers every screen
def dark(font,tex,new,mark):
    """The dark screen behind it has a font of its own, for the title of the dialog. That one starts about 12 below the edge of the screen."""
    mark(new(),'skilldark').save(f'{tex}/skilldark.png',optimize=True)
    json.dump({'providers':[{'type':'bitmap','file':'boomlobby:font/shop/skilldark.png','height':DARK,'ascent':400,'chars':['\ue000']}]},open(f'{font}/dark.json','w'),separators=(',',':'))
def add(add,repo,new,letters,mark,sized,button,flat,words,hx):
    a=mark(atlas(repo,new,letters),'skill',unit=64); g=mark(new(),'skillglow',unit=104)
    for r in range(4):
        y=Y0+ROW*r
        add(f'sglow_{r}',g,-52,y-52,104,1,'sglow')
        for n,line in(('shex',2),('stop',3)): add(f'{n}_{r}',a,-32,y-32,64,line,'skills')      # the chosen one is on top
    add('skillpage',mark(new(),'skillpage',unit=424),-12,-12,424,0)
    add('scard',sized(mark(new(),'skillcard',unit=160),156,38),238,136,160,2)
    add('spoint',a,-32,Y0+ROW*3-32,64,5,'skills'); button('sbuy',324,154,66,17); button('sreset',359,26,38,15)
    # the button in the menu. It is gold when there is a point to spend
    point=Image.open(f'{HERE}/icons/point.png').convert('RGBA')
    for n,c in(('tree',('1e1e1f','6d6d6e','313233','48494a','ffffff')),('tree_on',('1e1e1f','ffe58c','b4740f','ffc42b','1e1e1f'))):
        im=flat(46,24,lambda r:[r(*p,hx(q)) for *p,q in((0,0,46,12,c[0]),(1,1,44,10,c[1]),(1,9,44,2,c[2]),(2,2,42,7,c[3]))],3)
        words(im,'Skills',14,3,hx(c[4]),3); im.alpha_composite(point,(9,3)); add(n,im,74,2,24,1)
