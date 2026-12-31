"""Makes the city menu: pictures, fonts and shaders in the pack, and city_menu.json for BoomVoxels.   usage: python3 make.py ../boomcity"""
import json,os,re,shutil,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from letters import BIG
HERE=os.path.dirname(os.path.abspath(__file__)); PACK=f'{HERE}/../../pack'; REPO=sys.argv[1] if len(sys.argv)>1 else f'{HERE}/../../../boomcity'
A=f'{PACK}/assets/boomlobby'; FONT,TEX=f'{A}/font/citymenu',f'{A}/textures/font/citymenu'
# name: houses, blocks. From cities/Main.java with seed 7; every match has another city, so they say about
CITIES=(('small','20','110K'),('medium','50','220K'),('large','100','450K'),('mega','250','950K'),('ultra','470','1.8M'))
DROP=lambda k:round(5*k-1)                 # everything is this many pixels lower, because the game cuts off what is above the page
KINDS={'page':1,'hero':2,'info':3,'tab':4,'city':5,'chip':6,'play':7,'wave':8}
SIZES={'s':1,'m':1.5,'l':2,'h':2.4}        # as in tools/menus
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
    px=[(78,29,176,255),(KINDS[kind],i,n,255),(unit%256,unit//256,b,255)]
    if im.mode=='P':
        pal=im.getpalette(); pal+=[0]*(768-len(pal))
        for j,p in enumerate(px): pal[(250+j)*3:(250+j)*3+3]=p[:3]; im.putpixel((255-j,255),250+j)
        im.putpalette(pal)
    else:
        for j,p in enumerate(px): im.putpixel((255-j,255),p)
    return im
def block(im,s,x,y,rows=BIG):
    for ch in s:
        if ch==' ': x+=4; continue
        r=rows[ch].split(' ')
        for j,l in enumerate(r):
            for i,q in enumerate(l):
                if q=='#': im.putpixel((x+i,y+j),(255,255,255,255))
        x+=len(r[0])+1
    return x-1
def words(im,s,x,y,size,weight,colour,unit):
    """x, y and size are in units of the page. y is the line that the letters stand on."""
    k=256/unit; ImageDraw.Draw(im).text((x*k,y*k),s,font=ImageFont.truetype(f'{HERE}/font/NotoSans-{weight}.ttf',size*k),fill=colour,anchor='ls')
new=lambda:Image.new('RGBA',(256,256),(255,255,255,0))
def money(n): return f'{int(n):,}'
def main():
    for d in(FONT,TEX): shutil.rmtree(d,ignore_errors=True); os.makedirs(d)
    worlds,levels=yml('worlds'),yml('levels'); assert[w['id'] for w in worlds]==[c[0] for c in CITIES]
    todo=[]                         # name, picture, corner on the page, how wide, line of text (what is on top is on a later line)
    im=new(); w=block(im,'CHOOSE YOUR CITY',0,0); todo.append(('page',mark(im,'page',unit=344,b=w),-12,-12,344,0))
    im=new(); [block(im,c[0].upper(),0,8*i) for i,c in enumerate(CITIES)]; block(im,'x',50,0,{'x':' '.join(SKULL)}); todo.append(('hero',mark(im,'hero',unit=306),7,27,306,1))
    for i,(n,houses,blocks) in enumerate(CITIES):
        for l,level in enumerate(levels):
            im=Image.new('RGBA',(256,256),(255,255,255,0)); words(im,f'{houses} houses',0,7.6,7.5,700,(255,255,255,255),98); words(im,f'{blocks} blocks to break',0,17,7,500,(208,209,212,255),98)
            words(im,f"${money(float(worlds[i]['prize'])*float(level['prize']))}",98-1-ImageFont.truetype(f'{HERE}/font/NotoSans-700.ttf',7.5*256/98).getlength(f"${money(float(worlds[i]['prize'])*float(level['prize']))}")*98/256,-0+7.6,7.5,700,(255,225,117,255),98)
            todo.append((f'info_{i}_{l}',mark(im,'info',i,unit=98),23,80,98,5))
        im=new(); w=block(im,n.upper(),0,0); todo.append((f'tab_{i}',mark(im,'tab',i,unit=62,b=w),7+61.25*i,115,62,1))
        for f in range(48): todo.append((f'city_{i}_{f}',mark(Image.open(f'{HERE}/cities/{n}_{f}.png'),'city',i,f,152),132,11,152,3))
        todo.append((f'small_{i}',f'city_{i}_6',8.5+61.25*i,104.5,58,3))
    for l,v in enumerate(levels):
        im=new(); words(im,v['title'],8,9.7,7.5,700,(30,30,31,255),100); words(im,f"{v['win-percent']}% in {v['minutes']} min",8,17.6,6.5,500,(72,73,74,255),100); todo.append((f'level_{l}',mark(im,'chip',5,unit=100,b=98),7,158,100,1))
    for n,(title,line) in{1:('Solo','just you'),2:('Duo','up to 2'),3:('Trio','up to 3'),4:('Squad','up to 4'),5:('Squad','up to 5')}.items():
        im=new(); words(im,title,8,9.7,7.5,700,(30,30,31,255),100); words(im,line,8,17.6,6.5,500,(72,73,74,255),100); d=ImageDraw.Draw(im); k=2.56
        for j in range(n): x=(80-j*6)*k; d.rectangle((x+k*.5,7*k,x+k*3.5,10*k-1),fill=(30,30,31,255)); d.rectangle((x,10.6*k,x+k*4-1,14.6*k),fill=(30,30,31,255))
        todo.append((f'party_{n}',mark(im,'chip',6,unit=100,b=88),108,158,100,1))
    im=new(); block(im,'PLAY',0,0); todo.append(('play',mark(im,'play',7,unit=114,b=112),199,158,114,1)); todo.append(('wave',mark(new(),'wave',unit=320),0,0,320,6))
    chars={}; meta={}
    for n,im,*_ in todo:
        if isinstance(im,str): continue
        im.save(f'{TEX}/{n}.png',optimize=True,**({'transparency':255} if im.mode=='P' else {}))
    for size,k in SIZES.items():
        out=[]; info={}; code=0xE000
        for n,im,x,y,u,line in todo:
            high=round(u*k); top=round(y*k)+DROP(k)-4; info[n]=[code,round(x*k),line,high+1]
            out.append({'type':'bitmap','file':f"boomlobby:font/citymenu/{im if isinstance(im,str) else n}.png",'height':high,'ascent':7-(top-9*line),'chars':[chr(code)]}); code+=1
        # One string has all pictures of a city: after each one a step back.
        out.append({'type':'space','advances':{'<':-info['city_0_0'][3]}}); json.dump({'providers':out},open(f'{FONT}/{size}.json','w'),separators=(',',':')); meta[size]=info
    json.dump({'cities':[c[0] for c in CITIES],'drop':{s:DROP(k)/k for s,k in SIZES.items()},'pieces':meta},open(f'{REPO}/voxels/src/main/resources/city_menu.json','w'),separators=(',',':'))
    shaders()
    print(len(os.listdir(TEX)),'pictures,',sum(os.path.getsize(f'{TEX}/{f}') for f in os.listdir(TEX))//1024,'KB')
def shaders():
    menu,cull=open(f'{HERE}/menu.glsl').read(),open(f'{HERE}/cull.glsl').read(); m=json.load(open(f'{PACK}/pack.mcmeta')); have={e['directory']:e for e in m['overlays']['entries']}
    for v in(2,3,4):
        s=open(f'{HERE}/text_26_{v}.fsh').read(); inc='#moj_import' if v==2 else '#include'
        gate='#if !defined(AFFECTED_BY_FOG_AND_LIGHT) && !defined(IS_GRAYSCALE) && !defined(IS_SEE_THROUGH)\n'
        if v<4: s=s.replace('\n#if !defined(IS_GUI) && !defined(IS_SEE_THROUGH)','\n#if !defined(IS_GUI) && !defined(IS_SEE_THROUGH)\n#define AFFECTED_BY_FOG_AND_LIGHT\n#endif\n#if !defined(IS_GUI) && !defined(IS_SEE_THROUGH)',1)
        a=s.index('void main()'); s=s[:a]+gate+f'{inc} <minecraft:globals.glsl>\n#endif\n'+menu+'\n'+s[a:]
        b=s.index('if (color.a < 0.1)'); s=s[:b]+gate.rstrip()+'\n    vec4 drawn;\n    if (menuDraw(drawn)) {\n        color = drawn * ColorModulator;\n        if (color.a < 0.004) discard;\n    } else\n#endif\n    '+s[b:]
        d=f'{PACK}/boomlobby_26_{v}/assets/minecraft/shaders/core'; os.makedirs(d,exist_ok=True); open(f'{d}/text.fsh','w').write(s)
        f=f'boomweapons_26_{v}'; have[f'boomlobby_26_{v}']={**have[f],'directory':f'boomlobby_26_{v}'}
        p=f'{PACK}/{f}/assets/minecraft/shaders/core/text.vsh'; t=vertex(open(p).read(),cull); open(p,'w').write(t)
    m['overlays']['entries']=[have[k] for k in sorted(have)]; json.dump(m,open(f'{PACK}/pack.mcmeta','w'))
    p=f'{REPO}/weapons/tools/text.vsh'; t=vertex(open(p).read(),cull); open(p,'w').write(t)
def vertex(t,cull):
    """Puts cull.glsl in text.vsh, which belongs to weapons/tools in BoomCity. The rest of it stays as it is."""
    t=re.sub(r'// ===== CITY MENU: .*?// ===== end of CITY MENU =====\n\n','',t,flags=re.S).replace('\n    menuCull();','').replace('uniform sampler2D Sampler0;\n','')
    t=re.sub(r'\n#if [^\n]*\n    menuCull\(Color.rgb\);\n#endif','',t)
    a=t.index('void main()'); t=t[:a]+cull.replace('void menuCull','uniform sampler2D Sampler0;\nvoid menuCull')+'// ===== end of CITY MENU =====\n\n'+t[a:]
    x='    gl_Position = ProjMat * ModelViewMat * vec4(pos, 1.0);'; assert t.count(x)==1
    return t.replace(x,x+'\n#if !defined(AFFECTED_BY_FOG_AND_LIGHT) && !defined(IS_GRAYSCALE) && !defined(IS_SEE_THROUGH)\n    menuCull(Color.rgb);\n#endif')
if __name__=='__main__': main()
