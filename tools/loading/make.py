"""Makes the loading screen that a group sees while its city is generated: pictures and fonts in the pack, and loading.json for BoomVoxels.
usage: python3 tools/loading/make.py ../boomcity      After it: python3 tools/build.py

The map is text. One letter is a strip of 1 to 64 cells in one colour, so a row of the map is one short text and no shader is needed. A bitmap letter can not
stand higher than its own height over the line, so every colour is there 9 times: once for each height between two lines of text.
KINDS belongs to Making.java in physics of BoomCity: what is in a cell. Change both together. LoadingPage.java in BoomVoxels puts it all on the page."""
import json,os,shutil,sys
from PIL import Image,ImageDraw
HERE=os.path.dirname(os.path.abspath(__file__)); PACK=f'{HERE}/../../pack'; REPO=sys.argv[1] if len(sys.argv)>1 else f'{HERE}/../../../boomcity'
sys.path.insert(0,f'{HERE}/../citymenu')
from letters import TINY
A=f'{PACK}/assets/boomlobby'; FONT,TEX=f'{A}/font/loading',f'{A}/textures/font/loading'
# name: how much bigger than the smallest page (as in tools/menus), pixels of one cell, pixels of one dot of the small and the big letters
SIZES={'s':(1,2,1,1),'m':(1.5,3,1,2),'l':(2,4,2,2),'h':(2.4,5,2,3)}
KINDS=('2b2e35','454953','7b8089','5da23f','3c7a34','e8d59a','3a86d6','a5733f','737a66','4c5a3a',      # wall, street, pavement, grass, tree, sand, sea, wood, base, its buildings
 'd0704a','b95a43','e0905c','e3c07a','cfa562','f0d596','8fb0cc','7798b8','a9c5da','f4f7fa','dfe7ef','c9d6e2')     # houses: low, middle, high, towers, three of each
BACK='0f1115'; WIDTHS=(1,2,4,8,16,32,64); CELLS=64; FIRST=0xE000
WIDE,HIGH=152,182                          # the box, on a page of 320 x 188
hx=lambda s:tuple(int(s[i:i+2],16) for i in(0,2,4))
mix=lambda a,b,t:tuple(round(x+(y-x)*t) for x,y in zip(a,b))
def colours():
    """The kinds three times: their chunk is empty, it just came to stand, it stands. Then the bar: its groove and the full part."""
    k=[hx(c) for c in KINDS]; b=hx(BACK)
    return [mix(b,c,.30) for c in k]+[mix(c,(255,255,255),.32) for c in k]+k+[hx('2b2e35'),hx('ffd24a')]
def main():
    for d in(FONT,TEX): shutil.rmtree(d,ignore_errors=True); os.makedirs(d)
    cs=colours(); im=Image.new('RGBA',(64*len(WIDTHS),len(cs)))
    for y,c in enumerate(cs):
        for i,w in enumerate(WIDTHS): im.paste(c+(255,),(64*i,y,64*i+w,y+1))
    im.save(f'{TEX}/cells.png',optimize=True)
    names=sorted(TINY); im=Image.new('RGBA',(6*len(names),5))
    for i,n in enumerate(names):
        for y,row in enumerate(TINY[n]):
            for x,q in enumerate(row):
                if q=='#': im.putpixel((6*i+x,y),(255,)*4)
    im.save(f'{TEX}/letters.png',optimize=True)
    out={'cells':CELLS,'widths':WIDTHS,'colours':len(cs),'kinds':len(KINDS),'first':FIRST,'wide':WIDE,'high':HIGH,'letters':{n:len(TINY[n][0]) for n in names},'sizes':{}}
    for size,(k,p,small,big) in SIZES.items():
        fonts=[]; n=FIRST
        for o in range(9):                 # the top of a cell is 5 + o pixels under the top of its line of text
            rows=[]
            for _ in cs: rows.append(''.join(chr(n+i) for i in range(len(WIDTHS)))); n+=len(WIDTHS)
            fonts.append({'type':'bitmap','file':'boomlobby:font/loading/cells.png','height':p,'ascent':2-o,'chars':rows})
        assert n<=0xF0C0
        # The box. A picture of a font has at most 256 x 256 pixels, so a big one is cut up. y is counted as on the other pages: 4 pixels lie over the first line.
        w,h=round(WIDE*k),round(HIGH*k); box=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(box)
        d.rounded_rectangle((0,0,w-1,h-1),2,fill=(16,18,23,238),outline=(54,58,68,255))
        m=CELLS*p; x0,y0=(w-m)//2,round(18*k); d.rectangle((x0-2,y0-2,x0+m+1,y0+m+1),fill=hx(BACK)+(255,),outline=(54,58,68,255))
        bw,bh=round(60*k),round(13*k); d.rounded_rectangle(((w-bw)//2,h-bh-round(5*k),(w-bw)//2+bw-1,h-1-round(5*k)),1,fill=(43,46,53,255),outline=(74,79,91,255))
        tiles=[]; n=0xF0C0; top=round(5*k-1)-4
        for ty in range(0,h,240):
            for tx in range(0,w,240):
                t=box.crop((tx,ty,min(w,tx+240),min(h,ty+240))); f=f'box_{size}_{len(tiles)}'; t.save(f'{TEX}/{f}.png',optimize=True)
                fonts.append({'type':'bitmap','file':f'boomlobby:font/loading/{f}.png','height':t.height,'ascent':7-(top+ty),'chars':[chr(n)]}); tiles.append([n,tx,t.width+1]); n+=1
        # Letters, small and big, for each height between two lines.
        code=0xF200
        for z in(small,big):
            for o in range(9):
                fonts.append({'type':'bitmap','file':'boomlobby:font/loading/letters.png','height':5*z,'ascent':2-o,'chars':[''.join(chr(code+i) for i in range(len(names)))]}); code+=len(names)
        assert code<0xF800
        space={chr(0xF800+i):-(1<<i) for i in range(11)}|{chr(0xF820+i):1<<i for i in range(11)}
        json.dump({'providers':[{'type':'space','advances':space}]+fonts},open(f'{FONT}/{size}.json','w'),separators=(',',':'))
        out['sizes'][size]={'k':k,'cell':p,'small':small,'big':big,'box':tiles,'top':round(5*k-1),'map':[x0,y0],'button':[(w-bw)//2,h-bh-round(5*k),bw,bh],'w':w,'h':h}
    out['order']=''.join(names); json.dump(out,open(f'{REPO}/voxels/src/main/resources/loading.json','w'),separators=(',',':'))
    print(len(cs),'colours,',len(os.listdir(TEX)),'pictures,',sum(os.path.getsize(f'{TEX}/{f}') for f in os.listdir(TEX))//1024,'KB')
if __name__=='__main__': main()
