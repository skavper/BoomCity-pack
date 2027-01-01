"""Makes the font of the minimap and the big map and puts map.vsh.glsl in weapons/tools/text.vsh of BoomCity.   usage: python3 make.py [../boomcity]
Afterwards run weapons/tools/make_pack.py there (puts text.vsh in the pack) and tools/citymenu/make.py here (takes map.fsh.glsl)."""
import json,os,re,sys
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=f'{HERE}/../..'; ARGS=[a for a in sys.argv[1:] if a[0]!='-']; REPO=ARGS[0] if ARGS else f'{ROOT}/../boomcity'
A=f'{ROOT}/pack/assets/boomcity'; sys.path.insert(0,f'{HERE}/../citymenu')
from make import DROP,SIZES,mark,new,tiny
LOW=10000; UNIT=8
# Minecraft's own colours for maps, by number: MapColor.byId(i).col
PALETTE=[0,8368696,16247203,13092807,16711680,10526975,10987431,31744,16777215,10791096,9923917,7368816,4210943,9402184,16776437,14188339,11685080,6724056,15066419,8375321,15892389,5000268,10066329,5013401,8339378,3361970,6704179,6717235,10040115,1644825,16445005,6085589,4882687,55610,8476209,7340544,13742497,10441252,9787244,7367818,12223780,6780213,10505550,3746083,8874850,5725276,8014168,4996700,4993571,5001770,9321518,2430480,12398641,9715553,6035741,1474182,3837580,5647422,1356933,6579300,14200723,8365974,0,0]
SPACES=((0xE000,64,1),(0xE040,64,64),(0xE080,32,4096),(0xE0A0,8,131072))      # first letter, how many, what 1 of it means in the band. 0x100 later the same to the right
def font(sides,middle,more=0):
    space={}
    for a,n,w in SPACES:
        for i in range(n):
            if i: space[chr(a+i)]=-i*w*UNIT; space[chr(a+0x100+i)]=i*w*UNIT
    for i in range(1,8): space[chr(0xE1C0+i)]=-2*i
    return {'providers':[{'type':'space','advances':space}]+[{'type':'bitmap','file':'boomcity:font/map/dot.png','height':1,'ascent':7-middle-LOW*(s+more),'chars':[chr(0xE200+s)]} for s in sides]}
def glsl(name): return open(f'{HERE}/{name}').read().replace('@PALETTE@',','.join(map(str,PALETTE)))
def main():
    os.makedirs(f'{A}/font/map',exist_ok=True); os.makedirs(f'{A}/textures/font/map',exist_ok=True)
    Image.new('RGBA',(1,1),(255,255,255,255)).save(f'{A}/textures/font/map/dot.png'); Image.new('RGBA',(7,8),(255,255,255,1)).save(f'{A}/textures/font/map/clear.png')
    json.dump(font([10+p for p in range(10)],0),open(f'{A}/font/map/mini.json','w'),separators=(',',':'))
    im=new(); w=tiny(im,'City map'); mark(im,'page',unit=344,b=w).save(f'{A}/textures/font/map/page.png'); drop={}; wide={}
    for i,(n,k) in enumerate(SIZES.items()):
        line=3; middle=round(98*k)+DROP(k)-4-9*line      # the middle of the city on the page
        big=font([100+32*z+8*q+p for z in range(3) for q in range(4) for p in range(7)],middle,96*i)
        big['providers'].append({'type':'bitmap','file':'boomcity:font/map/page.png','height':round(344*k),'ascent':7-(round(-12*k)+DROP(k)-4),'chars':['\uE1FF']})
        big['providers'].append({'type':'bitmap','file':'boomcity:font/map/clear.png','height':8,'ascent':7,'chars':['\uE1FE']})     # the game skips a line of text when none of its letters is on the page
        json.dump(big,open(f'{A}/font/map/{n}.json','w'),separators=(',',':')); drop[n]=DROP(k)/k; wide[n]=round(344*k)+1
    json.dump({'drop':drop,'wide':wide,'palette':PALETTE},open(f'{REPO}/voxels/src/main/resources/city_map.json','w'),separators=(',',':'))
    f=f'{REPO}/weapons/tools/text.vsh'; s=open(f).read(); s=re.sub(r'// ===== CITY MAP: .*?// ===== end of CITY MAP =====\n','',s,flags=re.S); at='#endif\n// ===== end of SMOOTH HUD'
    assert s.count(at)==1 and 'cityMap(side' in s; open(f,'w').write(s.replace(at,glsl('map.vsh.glsl')+'// ===== end of CITY MAP =====\n'+at))
if __name__=='__main__': main()
