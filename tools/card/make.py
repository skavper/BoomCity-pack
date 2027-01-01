"""Makes the fonts of the ticket for a destroyed objective (boomcity:card and card_block), and house.txt in BoomVoxels.
usage: python3 tools/card/make.py [../boomcity] client.jar      (needs Pillow and numpy; without a jar house.txt stays as it is)
The shaders card.vsh.glsl and card.fsh.glsl go in with tools/map/make.py and tools/citymenu/make.py. Ticket.java in BoomVoxels sends it.
house.txt: the 63 colours that the little picture of the house has, and the middle colour of every block. Blocks that are not in it are not drawn, such as
plants and lamps. Nothing of Minecraft is copied."""
import io,json,os,re,sys,zipfile
HERE=os.path.dirname(os.path.abspath(__file__)); A=f'{HERE}/../../pack/assets/boomcity'; LOW=10000
ROWS=['\0'*16]*2+[''.join(chr(16*r+c) for c in range(16)) for r in range(2,8)]+['\0'*16]*8      # Minecraft's own letters
THIN=re.compile(r'torch|button|lever|sign|rail|lantern|flower|sapling|^air$|pressure|vine|ladder|rod|candle|bars|leaves|azalea|chain|fern|grass$|tulip|orchid|rose|lily|_air$|banner|head$|skull')
def font():
    # All of it in one font: then it is one picture for the game, and it draws in the same order as the text. The big letters are 0xE100 later.
    space={chr(0xF100+i):-(1<<i) for i in range(21)}|{chr(0xF200+i):1<<i for i in range(21)}|{' ':4,chr(0xE120):8}
    big=[''.join('\0' if c=='\0' else chr(0xE100+ord(c)) for c in r) for r in ROWS]
    dot=lambda c,side: {'type':'bitmap','file':'boomcity:font/map/dot.png','height':1,'ascent':7-LOW*side,'chars':[c]}
    save('card',[{'type':'space','advances':space},dot('\ue000',20),dot('\ue001',23)]+
        [{'type':'bitmap','file':'minecraft:font/ascii.png','height':8*k,'ascent':7-LOW*(20+k),'chars':r} for k,r in((1,ROWS),(2,big))])
    block=json.load(open(f'{A}/font/feed/block.json'))['providers']
    save('card_block',[block[0]]+[{**p,'ascent':7-LOW*24} for p in block[1:]])
def save(name,providers): json.dump({'providers':providers},open(f'{A}/font/{name}.json','w'),separators=(',',':'))
def colours(jar,repo):
    import numpy as np
    from PIL import Image
    z=zipfile.ZipFile(jar); have=set(z.namelist()); out=[]
    for f in sorted(have):
        m=re.fullmatch(r'assets/minecraft/blockstates/(\w+)\.json',f)
        if not m or THIN.search(m[1]): continue
        n=m[1]; b=n.replace('waxed_',''); names=[b]
        for s in('_stairs','_slab','_wall','_fence_gate','_fence','_trapdoor','_carpet','_pane','_wood','_hyphae'):
            if b.endswith(s): r=b[:-len(s)]; names+=[r,r+'s',r+'_planks',r+'_wool',r+'_log',r+'_block',r+'_stem']
        names+=[x+e for e in('_side','_front','_top') for x in names[:4]]+[b+'_block']
        if 'quartz' in n: names.append('quartz_block_bottom')
        if 'sandstone' in n: names.append(('red_' if 'red' in n else '')+'sandstone_top')
        for x in names:
            p=f'assets/minecraft/textures/block/{x}.png'
            if p not in have: continue
            a=np.asarray(Image.open(io.BytesIO(z.read(p))).convert('RGBA')).astype(float); a=a[a[...,3]>40]
            if len(a): out.append(f'{n} '+''.join(f'{round(v):02x}' for v in a[:,:3].mean(0)))
            break
    pal=json.load(open(f'{HERE}/palette.json')); open(f'{repo}/voxels/src/main/resources/house.txt','w').write(' '.join(f'{c:06x}' for c in pal[1:])+'\n'+'\n'.join(out)+'\n'); print(len(out),'blocks')
def main():
    font(); jar=[a for a in sys.argv[1:] if a.endswith('.jar')]; repo=[a for a in sys.argv[1:] if not a.endswith('.jar')]
    if jar: colours(jar[0],repo[0] if repo else f'{HERE}/../../../boomcity')
if __name__=='__main__': main()
