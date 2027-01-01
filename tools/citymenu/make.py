"""Makes the city menu: pictures, fonts and shaders in the pack, and city_menu.json for BoomVoxels.   usage: python3 make.py ../boomcity"""
import json,os,re,shutil,sys
from PIL import Image
from letters import PIXEL,TINY
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,f'{HERE}/../skills'); import pieces; PACK=f'{HERE}/../../pack'; REPO=sys.argv[1] if len(sys.argv)>1 else f'{HERE}/../../../boomcity'
A=f'{PACK}/assets/boomlobby'; FONT,TEX=f'{A}/font/citymenu',f'{A}/textures/font/citymenu'
# name: houses, blocks. From cities/Main.java with seed 7; every match has another city, so they say about
CITIES=(('small','Small','20','110K'),('medium','Medium','50','220K'),('large','Large','100','450K'),('mega','Mega','250','950K'),('ultra','ULTRA','470','1.8M'))
DROP=lambda k:round(5*k-1)                 # everything is this many pixels lower, because the game cuts off what is above the page
KINDS={'page':1,'hero':2,'info':3,'tab':4,'city':5,'chip':6,'play':7,'wave':8}
SIZES={'s':1,'m':1.5,'l':2,'h':2.4}        # as in tools/menus
MAN=('.###.','.###.','.###.','.....','#####','#####','#####')
CROWN=('#...#...#','##.###.##','#########','#########','.#######.','.#######.')
SKULL=('.###.','#####','#.#.#','#####','.###.','.#.#.')
def yml(name):
    """The list under this name in the config of BoomLobby. Every entry there is one line."""
    s=open(f'{REPO}/lobby/src/main/resources/config.yml').read(); part=re.split(rf'^{name}:\s*$',s,flags=re.M)[1]; out=[]
    for l in part.split('\n')[1:]:
        if not l.strip().startswith('- {'): break
        out.append({k.strip():v.strip() for k,v in(x.split(':') for x in l.strip()[3:-1].split(','))})
    return out
def mark(im,kind,i=0,n=0,unit=256,b=0):
    """The secret pixels in the last corner that text.fsh looks for."""
    for j,p in enumerate([(78,29,176,255),(KINDS[kind],i,n,255),(unit%256,unit//256,b,255)]): im.putpixel((255-j,255),p)
    return im
def sign(im,rows,x,y):
    for j,l in enumerate(rows):
        for i,q in enumerate(l):
            if q=='#': im.putpixel((x+i,y+j),(255,255,255,255))
def text(im,s,x=0,y=0):
    """Gives how wide it is."""
    for ch in s:
        if ch==' ': x+=4; continue
        sign(im,PIXEL[ch],x,y); x+=len(PIXEL[ch][0])+1
    return x-1
def tiny(im,s,x=0,y=0):
    for ch in s.upper():
        if ch==' ': x+=3; continue
        sign(im,TINY[ch],x,y); x+=len(TINY[ch][0])+1
    return x-1
new=lambda:Image.new('RGBA',(256,256),(255,255,255,0))
def money(n): return f'{int(n):,}'
def main():
    for d in(FONT,TEX): shutil.rmtree(d,ignore_errors=True); os.makedirs(d)
    worlds,levels=yml('worlds'),yml('levels'); assert[w['id'] for w in worlds]==[c[0] for c in CITIES]
    todo=[]                         # name, picture, corner on the page, how wide, line of text (what is on top is on a later line)
    im=new(); w=tiny(im,'Choose your city'); todo.append(('page',mark(im,'page',unit=344,b=w),-12,-12,344,0))
    im=new(); [tiny(im,c[1],0,8*i) for i,c in enumerate(CITIES)]; sign(im,SKULL,50,0); todo.append(('hero',mark(im,'hero',unit=306),7,20,306,1))
    for i,(n,title,houses,blocks) in enumerate(CITIES):
        for l,level in enumerate(levels):
            im=new(); w=text(im,f"{money(float(worlds[i]['prize'])*float(level['prize']))} XP"); text(im,f'{houses} houses',0,8); text(im,f'{blocks} blocks',0,16)
            sign(im,CROWN,0,25); c=text(im,str(int(worlds[i]['crowns'])*int(level['crowns'])),12,24)
            todo.append((f'info_{i}_{l}',mark(im,'info',i,n=c,unit=98,b=w),23,60,98,5))
        im=new(); w=tiny(im,title); todo.append((f'tab_{i}',mark(im,'tab',i,unit=62,b=w),7+61.25*i,106,62,1))
        todo.append((f'city_{i}',mark(Image.open(f'{HERE}/cities/{n}.png').convert('RGBA'),'city',i,unit=200),112,5,200,3))
        todo.append((f'small_{i}',f'city_{i}',8.5+61.25*i,95.5,58,3))
    for l,v in enumerate(levels):
        im=new(); tiny(im,v['title']); tiny(im,f"{v['win-percent']}% in {v['minutes']} min" if int(v['minutes']) else f"{v['win-percent']}% no time limit",0,8); todo.append((f'level_{l}',mark(im,'chip',5,unit=100,b=98),7,149,100,1))
    for n,(title,line) in{1:('Solo','just you'),2:('Duo','up to 2'),3:('Trio','up to 3'),4:('Squad','up to 4'),5:('Squad','up to 5')}.items():
        im=new(); tiny(im,title); tiny(im,line,0,8); sign(im,MAN,0,16); todo.append((f'party_{n}',mark(im,'chip',6,n,unit=100,b=88),108,149,100,1))
    im=new(); tiny(im,'PLAY'); todo.append(('play',mark(im,'play',7,unit=114,b=112),199,149,114,1)); todo.append(('wave',mark(new(),'wave',unit=320),0,0,320,6))
    meta={}
    for n,im,*_ in todo:
        if isinstance(im,str): continue
        im.save(f'{TEX}/{n}.png',optimize=True)
    for size,k in SIZES.items():
        out=[]; info={}; code=0xE000
        for n,im,x,y,u,line in todo:
            high=round(u*k); top=round(y*k)+DROP(k)-4; info[n]=[code,round(x*k),line,high+1]
            out.append({'type':'bitmap','file':f"boomlobby:font/citymenu/{im if isinstance(im,str) else n}.png",'height':high,'ascent':7-(top-9*line),'chars':[chr(code)]}); code+=1
        json.dump({'providers':out},open(f'{FONT}/{size}.json','w'),separators=(',',':')); meta[size]=info
    json.dump({'cities':[c[0] for c in CITIES],'drop':{s:DROP(k)/k for s,k in SIZES.items()},'pieces':meta},open(f'{REPO}/voxels/src/main/resources/city_menu.json','w'),separators=(',',':'))
    shaders()
    print(len(os.listdir(TEX)),'pictures,',sum(os.path.getsize(f'{TEX}/{f}') for f in os.listdir(TEX))//1024,'KB')
def shaders():
    menu=open(f'{HERE}/menu.glsl').read().replace('//CHANGELOG\n',open(f'{HERE}/../changelog/changelog.glsl').read()).replace('//SHOP\n',open(f'{HERE}/../shop/shop.glsl').read()).replace('//SKILLS\n',open(f'{HERE}/../skills/skills.glsl').read().replace('//PLACES\n',pieces.places(REPO)).replace('//SIZES\n',', '.join(f'{z:.2f}' for z in pieces.SIZES))); m=json.load(open(f'{PACK}/pack.mcmeta')); have={e['directory']:e for e in m['overlays']['entries']}
    menu=menu.replace('bool menuDraw(',open(f'{HERE}/../card/card.fsh.glsl').read().replace('@HOUSE@',','.join(map(str,json.load(open(f'{HERE}/../card/palette.json')))))+open(f'{HERE}/../map/map.fsh.glsl').read()+'bool menuDraw(',1)
    for v in(2,3,4):
        s=open(f'{HERE}/text_26_{v}.fsh').read(); inc='#moj_import' if v==2 else '#include'
        gate='#if !defined(AFFECTED_BY_FOG_AND_LIGHT) && !defined(IS_GRAYSCALE) && !defined(IS_SEE_THROUGH)\n'
        if v<4: s=s.replace('\n#if !defined(IS_GUI) && !defined(IS_SEE_THROUGH)','\n#if !defined(IS_GUI) && !defined(IS_SEE_THROUGH)\n#define AFFECTED_BY_FOG_AND_LIGHT\n#endif\n#if !defined(IS_GUI) && !defined(IS_SEE_THROUGH)',1)
        a=s.index('void main()'); s=s[:a]+gate+f'{inc} <minecraft:globals.glsl>\n{"" if v==2 else "layout(location = 4) "}flat in ivec3 menuBox;\n#endif\n'+menu+'\n'+s[a:]
        b=s.index('if (color.a < 0.1)'); s=s[:b]+gate.rstrip()+'\n    vec4 drawn;\n    if (mapDraw(drawn) || menuDraw(drawn)) {\n        color = drawn * ColorModulator;\n        if (color.a < 0.004) discard;\n    } else\n#endif\n    '+s[b:]
        d=f'{PACK}/boomlobby_26_{v}/assets/minecraft/shaders/core'; os.makedirs(d,exist_ok=True); open(f'{d}/text.fsh','w').write(s)
        f=f'boomweapons_26_{v}'; have[f'boomlobby_26_{v}']={**have[f],'directory':f'boomlobby_26_{v}'}
    m['overlays']['entries']=[have[k] for k in sorted(have)]; json.dump(m,open(f'{PACK}/pack.mcmeta','w'))
if __name__=='__main__': main()
