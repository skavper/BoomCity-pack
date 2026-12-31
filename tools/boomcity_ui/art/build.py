import json, os, shutil, sys
from art import *; from icons import spark, R_, GR
from icons2 import ICONS
import menu_art
P='out/pack'; D='out/datapack'; shutil.rmtree('out',ignore_errors=True)
def save(im,path): os.makedirs(os.path.dirname(f'{P}/assets/{path}'),exist_ok=True); im.save(f'{P}/assets/{path}')
def wr(path,o,root=P):
    os.makedirs(os.path.dirname(f'{root}/{path}'),exist_ok=True)
    open(f'{root}/{path}','w',encoding='utf8').write(o if isinstance(o,str) else json.dumps(o,indent=1,ensure_ascii=True))
DIG.update({'O':DIG['0'],'S':"01110 11011 11000 01110 00011 11011 01110",'H':"11011 11011 11011 11111 11011 11011 11011",'P':"11110 11011 11011 11110 11000 11000 11000"})
wr('pack.mcmeta',{"pack":{"description":{"text":"BoomCity UI","color":"gold"},"min_format":75,"max_format":999}})
wr('pack.mcmeta',{"pack":{"description":"BoomCity UI demo commands","min_format":82,"max_format":999}},D)
Image.new('RGBA',(1,1)); ic=Image.new('RGBA',(128,128),S[1]); ic.alpha_composite(coin(56).resize((112,112),0),(8,8)); ic.save(f'{P}/pack.png')

# ---------- digits ----------
def voxels(rows,adv,high,top,face,light,dark,side):
    """One letter made of small cubes, 4 real pixels for each pixel of the interface. It is exactly adv wide for the game."""
    im=Image.new('RGBA',(40,high*4)); d=ImageDraw.Draw(im)
    on=[(x*4,(y+top)*4) for y,r in enumerate(rows.split()) for x,c in enumerate(r) if c=='1']
    for k in (3,2,1):
        for x,y in on: d.rectangle((x+k,y+k,x+k+3,y+k+3),fill=side)
    for x,y in on:
        d.rectangle((x,y,x+3,y+3),fill=dark); d.rectangle((x,y,x+2,y+2),fill=light); d.rectangle((x+1,y+1,x+2,y+2),fill=face)
    w=4*(adv-1); im.paste((0,0,0,0),(w,0,40,high*4)); p=im.getpixel((w-1,0)); im.putpixel((w-1,0),p if p[3] else (0,0,0,1))
    return im
def sheet(chars,s,cw,ch,a=1.0):
    im=Image.new('RGBA',(cw*len(chars),ch))
    for i,c in enumerate(chars):
        g=glyph(c,s); assert g.width<=cw,(c,g.width); im.alpha_composite(g,(i*cw,0))
    return alpha(im,a) if a<1 else im
FADE=[1.0,.8,.6,.4,.22]
def adv(ch,s): return int(.5+glyph(ch,s).getchannel('A').getbbox()[2]*.5)+1
for i,a in enumerate(FADE): save(sheet(CH,3,20,128,a),f'boomcity/textures/font/pop/digits_{i}.png'); save(sheet(CH,2,20,128,a),f'boomcity/textures/font/pop/small_{i}.png')

# ---------- popup frames ----------
def ease(t): t=max(0,min(1,t)); return 1-(1-t)**2.2
def frame(t,N,W,HG,cs,y0,rise,big,seed):
    im=Image.new('RGBA',(W*2,HG*2)); d=ImageDraw.Draw(im); cx=W; rnd=random.Random(seed); q=cs/40
    k=ease((t-2)/(N-9)); cy=2*(y0-rise*k)-max(0,t-(N-7))*.8
    if t<8:
        by=2*y0; n=22 if big else 13 if cs>=32 else 7; f=(t+1)/8
        if t<3 and cs>20:
            r=[20,34,40][t]*q
            pts=[(cx+math.cos(j*math.pi/8)*r*(1 if j%2 else .62),by+math.sin(j*math.pi/8)*r*(1 if j%2 else .62)) for j in range(16)]
            d.polygon(pts,fill=G[2]); d.polygon([(cx+(x-cx)*.68,by+(y-by)*.68) for x,y in pts],fill=G[4])
        for j in range(n):
            an=rnd.uniform(0,2*math.pi); sp=rnd.uniform(.55,1)*W*.92; r=(.35+.65*ease(f))*sp
            x=cx+math.cos(an)*r; y=by+math.sin(an)*r*.62+f*f*8; z=2 if t<5 else 1
            c=[G[5],G[4],G[3],R_[3],R_[2],S[4],S[3],S[3]][t]
            if 0<x<W*2-3 and 0<y<HG*2-3: d.rectangle((int(x),int(y),int(x)+z,int(y)+z),fill=c)
    if big and 1<=t<20:
        for j,dx in enumerate((-1,1,-.55,.55)):
            u=(t-1)/18; x=cx+dx*W*.78*ease(u*1.3); y=2*y0-150*u*(1.05-u)*(1.15 if j>1 else .9)*1.6
            c=coin(18,t*.8+j)
            if u>.75: c=alpha(c,(1-u)*4)
            im.alpha_composite(c,(int(max(0,min(W*2-18,x-9))),int(max(0,min(HG*2-18,y-9)))))
    sc=[.45,.9,1.2,1.08][t] if t<4 else 1
    s=int(cs*sc)//2*2; a=2*math.pi*(2 if big else 1)*ease((t-2)/(N-10))
    c=coin(s,a if t>2 else 0); fi=max(0,t-(N-5))
    y=max(0,round(cy-s/2)); im.alpha_composite(c,(cx-s//2,y))
    for sx,sy,st in((-.42,-.35,N-10),(.38,.30,N-8),(.30,-.44,N-6)):
        g=t-st
        if 0<=g<3:
            X=int(cx+sx*cs); Y=int(cy+sy*cs); L=[2,4,2][g] if cs>30 else 2
            d=ImageDraw.Draw(im); d.line((X-L,Y,X+L,Y),fill=G[5]); d.line((X,max(0,Y-L),X,Y+L),fill=G[5]); d.point((X,Y),fill=(255,255,255,255))
    if fi: im=alpha(im,FADE[fi])
    px=im.load()
    if px[W*2-1,HG*2-1][3]==0: px[W*2-1,HG*2-1]=(0,0,0,1)   # invisible pixel: constant advance
    return im,cy,fi
SP={chr(0xF100+i):-(2**i) for i in range(8)}; SP.update({chr(0xF200+i):2**i for i in range(8)})
SLOTS=[-170,-102,-34,34,102,170]; LOOSE=[-136,-68,0,68,136]; JIT=[-6,0,6]; ROWS=[44,61,78]   # px from screen centre / px above the bottom
# name: frames, canvas w, coin px, digit scale, x positions, rows
KINDS={'s':(22,40,24,2,SLOTS,ROWS),'m':(22,40,32,2,SLOTS,ROWS),'l':(22,48,40,3,SLOTS,ROWS),'c':(20,32,20,0,LOOSE,ROWS),'big':(26,84,52,3,[0],[58])}
for name,(N,W,cs,ds,xs,rows) in KINDS.items():
    HG=72; y0=58 if name!='big' else 56; rise=28 if name!='big' else 39
    dw=adv('0',ds) if ds else 0; cw=adv(',',ds) if ds else 0
    if ds: assert all(adv(c,ds)==dw for c in CH if c not in ',.') and adv('.',ds)==cw
    left=W//2-cs//4; tail=-(W+1-(W//2+cs//4+3)) if ds else 0
    est=(cs//2+3+4*dw)//2 if ds else cs//4
    pos={}
    for i,x in enumerate(xs):
        for j,jx in enumerate(JIT if name!='big' else [0]):
            L=x+jx-est-left; pos[chr(0xE100+3*i+j)]=L; pos[chr(0xE120+3*i+j)]=-(L+W+1+tail+dw)
    for t in range(N):
        im,cy,fi=frame(t,N,W,HG,cs,y0,rise,name=='big',sum(map(ord,name))); save(im,f'boomcity/textures/font/{name}/f{t:02d}.png')
        for r,up in enumerate(rows):
            asc=up-65+y0; assert asc<=HG
            pr=[{"type":"space","advances":{**SP,"\uf002":tail,"\uf003":-dw,"\uf004":-cw,**pos}},{"type":"bitmap","file":f"boomcity:font/{name}/f{t:02d}.png","height":HG,"ascent":asc,"chars":["\ue000"]}]
            if ds and t<2: pr.append({"type":"space","advances":{c:adv(c,ds) for c in CH}})
            elif ds: pr.append({"type":"bitmap","file":f"boomcity:font/pop/{'digits' if ds==3 else 'small'}_{fi}.png","height":64,"ascent":asc-round(cy/2-2*ds),"chars":[CH]})
            wr(f'assets/boomcity/font/{name}/{r}/{t}.json',{"providers":pr})

# ---------- panels ----------
def panel(d,x0,y0,x1,y1,fill=S[2],hi=S[4],lo=S[1],b=2):
    d.rectangle((x0,y0,x1,y1),fill=S[0]); d.rectangle((x0+b,y0+b,x1-b,y1-b),fill=fill)
    d.rectangle((x0+b,y0+b,x1-b,y0+b+1),fill=hi); d.rectangle((x0+b,y0+b,x0+b+1,y1-b),fill=hi)
    d.rectangle((x0+b,y1-b-1,x1-b,y1-b),fill=lo); d.rectangle((x1-b-1,y0+b,x1-b,y1-b),fill=lo)
def slot(d,x,y,fill=hx('1b1e25'),n=32,edge=S[0]):
    d.rectangle((x-2,y-2,x+n+1,y+n+1),fill=edge); d.rectangle((x-2,y+n,x+n+1,y+n+1),fill=S[4]); d.rectangle((x+n,y-2,x+n+1,y+n+1),fill=S[4]); d.rectangle((x,y,x+n-1,y+n-1),fill=fill)
def hazard(im,x0,y0,x1,y1):
    p=im.load()
    for y in range(y0,y1+1):
        for x in range(x0,x1+1): p[x,y]=G[3] if ((x+y)//6)%2 else S[0]
H='minecraft/textures/gui/sprites/hud/'
hb=Image.new('RGBA',(364,44)); d=ImageDraw.Draw(hb); panel(d,0,0,363,43)
for i in range(9): slot(d,6+40*i,6,fill=(20,22,28,215))
for x in(0,362): 
    for y in(0,42): d.rectangle((x,y,x+1,y+1),fill=(0,0,0,0))
save(hb,H+'hotbar.png')
se=Image.new('RGBA',(48,46)); d=ImageDraw.Draw(se)
d.rectangle((0,0,47,45),fill=OUT); d.rectangle((2,2,45,43),fill=G[3]); d.rectangle((2,2,45,3),fill=G[5]); d.rectangle((2,2,3,43),fill=G[4]); d.rectangle((2,42,45,43),fill=G[1]); d.rectangle((44,3,45,43),fill=G[2])
d.rectangle((6,6,41,39),fill=OUT); d.rectangle((8,8,39,39),fill=(0,0,0,0))
for x in(0,46):
    for y in(0,44): d.rectangle((x,y,x+1,y+1),fill=(0,0,0,0))
save(se,H+'hotbar_selection.png')
for side,ix in(('left',3),('right',10)):
    o=Image.new('RGBA',(58,48)); d=ImageDraw.Draw(o); x=ix*2-6; panel(d,x,2,x+43,45); slot(d,x+6,8,fill=(20,22,28,215)); save(o,H+f'hotbar_offhand_{side}.png')
def bar(ramp):
    b=Image.new('RGBA',(364,10)); d=ImageDraw.Draw(b); d.rectangle((0,0,363,9),fill=S[0])
    d.rectangle((2,2,361,7),fill=ramp[1]); d.rectangle((2,2,361,3),fill=ramp[2]); d.rectangle((2,7,361,7),fill=ramp[0])
    for x in range(36,362,36): d.rectangle((x,2,x+1,7),fill=ramp[0])
    return b
save(bar([S[1],S[2],S[1]]),H+'experience_bar_background.png'); save(bar([G[1],G[3],G[5]]),H+'experience_bar_progress.png')
lb=Image.new('RGBA',(24,10)); d=ImageDraw.Draw(lb); d.rectangle((0,0,23,9),fill=S[0]); d.rectangle((2,2,21,7),fill=S[2]); d.rectangle((2,2,21,3),fill=S[1]); d.rectangle((2,2,3,7),fill=G[3]); d.rectangle((20,2,21,7),fill=G[3]); save(lb,H+'locator_bar_background.png')
wr('assets/'+H+'locator_bar_background.png.mcmeta',{"gui":{"scaling":{"type":"nine_slice","width":12,"height":5,"border":{"left":5,"right":5,"top":1,"bottom":1}}}})
# hearts
HM=["..................","...####....####...","..######..######..",".################.",".################.",".################.",".################.",".################.","..##############..","..##############..","...############...","....##########....",".....########.....","......######......",".......####.......","........##........","..................",".................."]
def mask(rows,fn):
    im=Image.new('RGBA',(18,18)); p=im.load()
    for y,r in enumerate(rows):
        for x,c in enumerate(r):
            if c!='.':
                v=fn(x,y)
                if v: p[x,y]=v
    return im
def solid(rows,x,y): return 0<=x<18 and 0<=y<18 and rows[y][x]!='.'
def edge(rows,x,y): return not all(solid(rows,x+i,y+j) for i,j in((1,0),(-1,0),(0,1),(0,-1)))
def tint(rows,ramp,hard=False):
    def f(x,y):
        if edge(rows,x,y): return None
        if hard and 6<=y<=8 and (4<=x<=6 or 11<=x<=13): return S[0]
        if 3<=x<=5 and 3<=y<=4: return ramp[4]
        if edge(rows,x+1,y) or edge(rows,x,y+1): return ramp[1]
        if edge(rows,x-1,y) or edge(rows,x,y-1): return ramp[3]
        return ramp[2]
    return mask(rows,f)
def half(im,right=False):
    o=Image.new('RGBA',im.size); b=(9,0,18,18) if right else (0,0,9,18); o.paste(im.crop(b),b[:2]); return o
def cont(rows,line): return outline(mask(rows,lambda x,y: line if edge(rows,x,y) else S[1]),S[0]) if False else mask(rows,lambda x,y: line if edge(rows,x,y) else (52,57,69,235))
lighten=lambda r:[tuple(min(255,int(v+(255-v)*.45)) for v in c[:3])+(255,) for c in r]
kinds={'':R_,'poisoned_':[hx(c) for c in('2e3a0c','55701a','8aa32c','b5cf4a','e2f39a')],'withered_':[S[0],S[1],S[2],S[3],S[5]],'absorbing_':[G[0],G[1],G[3],G[4],G[5]],'frozen_':[hx(c) for c in('17425c','2a7fa8','55c0e6','9be4fb','e6fbff')]}
for b,l in(('',S[0]),('_blinking',(255,255,255,255))):
    for h in('','_hardcore'): save(cont(HM,l),H+f'heart/container{h}{b}.png')
for k,r in kinds.items():
    for h in('','hardcore_'):
        for b in('','_blinking'):
            f=tint(HM,lighten(r) if b else r,bool(h)); save(f,H+f'heart/{k}{h}full{b}.png'); save(half(f),H+f'heart/{k}{h}half{b}.png')
# food = burger
BM=["..................","..................",".....########.....","...############...","..##############..",".################.",".################.",".################.",".################.",".################.",".################.",".################.",".################.",".################.","..##############..","..................","..................",".................."]
def burger(sick=False):
    bun=[hx('8a4b16'),hx('d98a32'),hx('f3b45c')] if not sick else [hx('4a5a1a'),hx('8ba03a'),hx('b7cb62')]
    def f(x,y):
        if edge(BM,x,y): return None
        if y<=6: return bun[2] if (y==3 or (x,y) in((5,5),(9,4),(12,5))) else bun[1]
        return {7:GR[3],8:GR[2],9:hx('6b3417'),10:hx('4a220d'),11:G[4] if x%4<2 else hx('4a220d'),12:bun[1],13:bun[0]}.get(y,bun[0])
    return mask(BM,f)
for s,k in(('',0),('_hunger',1)):
    save(cont(BM,S[0]),H+f'food_empty{s}.png'); save(burger(k),H+f'food_full{s}.png'); save(half(burger(k),True),H+f'food_half{s}.png')
# armour = vest plate
AM=["..................","...###......###...","..#####....#####..","..######..######..","..##############..","..##############..","...############...","...############...","...############...","...############...","...############...","...############...","...############...","...############...","....##########....","..................","..................",".................."]
vf=tint(AM,[S[2],S[3],S[5],S[6],(255,255,255,255)])
save(cont(AM,S[0]),H+'armor_empty.png'); 
for n,i in(('full',vf),('half',half(vf))):
    b=cont(AM,S[0]); b.alpha_composite(i); save(b,H+f'armor_{n}.png')
# buttons
for n,(f,hi,lo) in{'button':(S[3],S[4],S[1]),'button_highlighted':(hx('b8650f'),G[4],G[0]),'button_disabled':(S[1],S[2],S[0])}.items():
    b=Image.new('RGBA',(400,40)); panel(ImageDraw.Draw(b),0,0,399,39,f,hi,lo); save(b,f'minecraft/textures/gui/sprites/widget/{n}.png')
    wr(f'assets/minecraft/textures/gui/sprites/widget/{n}.png.mcmeta',{"gui":{"scaling":{"type":"nine_slice","width":200,"height":20,"border":3}}})
# white boss bar hidden: its title carries the balance pill
for n in('background','progress'): save(Image.new('RGBA',(182,5)),f'minecraft/textures/gui/sprites/boss_bar/white_{n}.png')
# ---------- money counter: letters made of small cubes on a thick dark slab ----------
HCH='0123456789$,.KMB'; HADV={c:3 if c in ',.' else 9 if c=='M' else 7 for c in HCH}      # BoomUI.balanceTitle has the same widths
HDIG={**{c:DIG[c] for c in '0123456789'},'$':"00100 01111 11000 01110 00011 11110 00100",',':"00 00 00 00 00 00 11 01",'.':"00 00 00 00 00 11 11",'K':"11011 11011 11110 11100 11110 11011 11011",'M':"1100011 1110111 1111111 1101011 1100011 1100011 1100011",'B':"11110 11011 11011 11110 11011 11011 11110"}
WHITE=((250,250,250),(255,255,255),(228,231,237),(84,88,100)); GREEN=((85,235,95),(150,255,150),(50,190,64),(20,92,34))      # front, edge in the light, edge in the dark, side
im=Image.new('RGBA',(40*len(HCH),56))
for i,c in enumerate(HCH): im.paste(voxels(HDIG[c],HADV[c],14,2,*(GREEN if c=='$' else WHITE)),(40*i,0))
save(im,'boomcity/textures/font/hud/digits.png')
BOXES=[28+6*i for i in range(8)]                          # the plugin takes the first one that fits
def slab(w):
    b=Image.new('RGBA',(w,18),(20,20,24,255)); d=ImageDraw.Draw(b)
    for area,c in (((1,1,w-2,14),(58,60,68)),((1,1,1,14),(92,96,106)),((1,1,w-2,1),(112,116,128)),((2,2,w-3,13),(38,39,45)),((1,15,w-2,16),(30,31,36))): d.rectangle(area,fill=c+(255,))
    for x in (0,w-1):
        for y in (0,17): b.putpixel((x,y),(0,0,0,0))
    return b
for w in BOXES: save(slab(w),f'boomcity/textures/font/hud/box_{w}.png')
sp={chr(0xF100+i):-(2**i) for i in range(8)}; sp.update({chr(0xF200+i):2**i for i in range(8)})
# \ue001 is only for BoomVoxels before 1.2.3
wr('assets/boomcity/font/hud.json',{"providers":[{"type":"space","advances":{" ":4,**sp}},*[{"type":"bitmap","file":f"boomcity:font/hud/box_{w}.png","height":18,"ascent":6,"chars":[chr(0xE010+i)]} for i,w in enumerate(BOXES)],{"type":"bitmap","file":"boomcity:font/hud/box_70.png","height":18,"ascent":6,"chars":["\ue001"]},{"type":"bitmap","file":"boomcity:font/hud/digits.png","height":14,"ascent":4,"chars":[HCH]}]})
# ---------- money popups: Minecraft's own letters in every size of the pop. text.vsh of BoomWeapons lifts and fades them ----------
GRID=["\0"*16]*16; GRID[2]="\0\0\0\0$\0\0\0\0\0\0\0,\0.\0"; GRID[3]="0123456789"+"\0"*6
for h in (4,8,9,10,11,12): wr(f'assets/boomcity/font/money/{h}.json',{"providers":[{"type":"space","advances":sp},{"type":"bitmap","file":"minecraft:font/ascii.png","height":h,"ascent":h-1,"chars":GRID}]})
# ---------- dialog menus ----------
os.makedirs('out/plugin',exist_ok=True); menu_art.build(P,'boomcity','minecraft_widths.json','out/plugin/boom_ui.json')
for n in('','_disabled','_highlighted'): save(Image.new('RGBA',(20,20)),f'minecraft/textures/gui/sprites/dialog/warning_button{n}.png')
# ---------- icons ----------
for k,f in ICONS.items():
    save(f(),f'boomcity/textures/item/{k}.png'); wr(f'assets/boomcity/models/item/{k}.json',{"parent":"minecraft:item/generated","textures":{"layer0":f"boomcity:item/{k}"}}); wr(f'assets/boomcity/items/{k}.json',{"model":{"type":"minecraft:model","model":f"boomcity:item/{k}"}})
wr('assets/boomcity/sounds.json',{"coin":{"sounds":["boomcity:coin"]},"jackpot":{"sounds":["boomcity:jackpot"]}})
# ---------- demo datapack ----------
F='data/boomcity/function/'
def fn(n,*l): wr(F+n+'.mcfunction','\n'.join(l)+'\n',D)
wr('data/minecraft/tags/function/load.json',{"values":["boomcity:zz/load"]},D); wr('data/minecraft/tags/function/tick.json',{"values":["boomcity:zz/tick"]},D)
lst=lambda c0,n:'['+','.join('"%s"'%chr(c0+i) for i in range(n))+']'
fn('zz/load','scoreboard objectives add bc dummy','scoreboard players reset * bc','scoreboard players set #pend bc 0','scoreboard players set #gap bc 0','scoreboard players set #run bc 0','scoreboard players set #6 bc 6',
   f'data modify storage boomcity:pop L set value {lst(0xE100,18)}',f'data modify storage boomcity:pop R set value {lst(0xE120,18)}',
   'data modify storage boomcity:pop seg set value {'+','.join('s%d:{text:""}'%i for i in range(9))+'}')
fn('coin','# Usage: /function boomcity:coin {amount:25}','$scoreboard players add #pend bc $(amount)')
fn('jackpot','# Usage: /function boomcity:jackpot {amount:5000}','$data modify storage boomcity:pop p8 set value {i:8,k:"big",r:0,L:"\ue100",R:"\ue120",undo:"",amount:$(amount)}','$scoreboard players set #a bc $(amount)','function boomcity:zz/undo {i:8}','scoreboard players set #t8 bc 0','execute as @a at @s run playsound boomcity:jackpot master @s ~ ~ ~ 0.6 1')
fn('rampage','# Pretends you break something every few ticks for 8 seconds','scoreboard players set #run bc 160')
fn('zz/tick','execute if score #run bc matches 1.. run function boomcity:zz/rampage','execute if score #gap bc matches 1.. run scoreboard players remove #gap bc 1',
   'execute if score #pend bc matches 1.. if score #gap bc matches 0 run function boomcity:zz/place',
   'scoreboard players set #live bc 0',*[f'execute if score #t{i} bc matches 0.. run function boomcity:zz/seg_{i}' for i in range(9)],
   'execute if score #live bc matches 1 run scoreboard players set #shown bc 1','execute if score #live bc matches 1 run function boomcity:zz/draw with storage boomcity:pop seg',
   'execute if score #live bc matches 0 if score #shown bc matches 1 run title @a actionbar ""','execute if score #live bc matches 0 run scoreboard players set #shown bc 0')
fn('zz/rampage','scoreboard players remove #run bc 1','execute store result score #x bc run random value 0..3','execute if score #x bc matches 0 store result score #x bc run random value 5..60','execute if score #x bc matches 5.. run scoreboard players operation #pend bc += #x bc')
fn('zz/place','scoreboard players set #done bc 0','execute store result score #p bc run random value 0..5',*['function boomcity:zz/try']*6,'execute if score #done bc matches 1 run function boomcity:zz/loose')
fn('zz/try','execute store result storage boomcity:pop arg.i int 1 run scoreboard players get #p bc','execute if score #done bc matches 0 run function boomcity:zz/try_slot with storage boomcity:pop arg','scoreboard players add #p bc 1','scoreboard players operation #p bc %= #6 bc')
fn('zz/try_slot','# keep the middle clear while a jackpot is playing','execute if score #t8 bc matches 0.. if score #p bc matches 2..3 run return 0','$execute if score #t$(i) bc matches 0.. run return 0','$function boomcity:zz/spawn {i:$(i)}')
fn('zz/spawn','scoreboard players set #done bc 1','scoreboard players set #gap bc 3','$scoreboard players set #t$(i) bc 0','$data modify storage boomcity:pop p$(i) set value {i:$(i),k:"s",r:1,undo:""}',
   'execute store result score #x bc run random value 0..9','$execute if score #x bc matches 5..7 run data modify storage boomcity:pop p$(i).k set value "m"','$execute if score #x bc matches 8..9 run data modify storage boomcity:pop p$(i).k set value "l"',
   '$execute store result storage boomcity:pop p$(i).r int 1 run random value 0..2','$execute if score #p bc matches 1..4 store result storage boomcity:pop p$(i).r int 1 run random value 1..2',
   '$execute store result storage boomcity:pop p$(i).amount int 1 run scoreboard players get #pend bc','scoreboard players operation #a bc = #pend bc','scoreboard players set #pend bc 0','$function boomcity:zz/undo {i:$(i)}',
   '$scoreboard players set #x bc $(i)','$function boomcity:zz/pos {i:$(i)}','execute as @a at @s run playsound boomcity:coin master @s ~ ~ ~ 0.4 1')
fn('zz/undo',*[f'$execute if score #a bc matches {10**(n-1)}.. run data modify storage boomcity:pop p$(i).undo set value "{chr(0xF003)*n}"' for n in range(1,10)])
fn('zz/pos','scoreboard players operation #x bc += #x bc','$scoreboard players add #x bc $(i)','execute store result score #j bc run random value 0..2','scoreboard players operation #x bc += #j bc','data modify storage boomcity:pop at set value {}','$data modify storage boomcity:pop at.i set value $(i)','execute store result storage boomcity:pop at.n int 1 run scoreboard players get #x bc','function boomcity:zz/pos2 with storage boomcity:pop at')
fn('zz/pos2','$data modify storage boomcity:pop p$(i).L set from storage boomcity:pop L[$(n)]','$data modify storage boomcity:pop p$(i).R set from storage boomcity:pop R[$(n)]')
fn('zz/loose','# one small coin without a number, at most two at a time','execute unless score #t6 bc matches 0.. run return run function boomcity:zz/loose_in {i:6}','execute unless score #t7 bc matches 0.. run function boomcity:zz/loose_in {i:7}')
fn('zz/loose_in','$scoreboard players set #t$(i) bc 0','$data modify storage boomcity:pop p$(i) set value {i:$(i),k:"c",r:1,L:"",R:""}','$execute store result storage boomcity:pop p$(i).r int 1 run random value 1..2','data modify storage boomcity:pop at set value {}','$data modify storage boomcity:pop at.i set value $(i)','execute store result storage boomcity:pop at.n int 1 run random value 0..14','function boomcity:zz/pos2 with storage boomcity:pop at')
for i in range(9):
    end=20 if i in(6,7) else 26 if i==8 else 22
    fn(f'zz/seg_{i}',f'execute if score #t{i} bc matches {end}.. run return run function boomcity:zz/end {{i:{i}}}','scoreboard players set #live bc 1',f'execute store result storage boomcity:pop p{i}.t int 1 run scoreboard players get #t{i} bc',f'function boomcity:zz/{"coin_text" if i in(6,7) else "text"} with storage boomcity:pop p{i}',f'scoreboard players add #t{i} bc 1')
fn('zz/end','$data modify storage boomcity:pop seg.s$(i) set value {text:""}','$scoreboard players reset #t$(i) bc')
ST='font:"boomcity:$(k)/$(r)/$(t)",color:"white",shadow_color:0'
fn('zz/text','$data modify storage boomcity:pop seg.s$(i) set value {text:"$(L)\ue000\uf002+$(amount)$(undo)$(R)",'+ST+'}')
fn('zz/coin_text','$data modify storage boomcity:pop seg.s$(i) set value {text:"$(L)\ue000$(R)",'+ST+'}')
fn('zz/draw','$title @a actionbar ["",'+','.join(f'$(s{i})' for i in range(9))+']')
fn('icons',*[f'give @s paper[item_model="boomcity:{k}",item_name="{k.replace("_"," ").title()}"]' for k in ICONS])
def back(n): return ''.join(chr(0xF100+i) for i in range(8) if n>>i&1)
def fwd(n): return ''.join(chr(0xF200+i) for i in range(8) if n>>i&1)
def balance(txt):
    txt='$'+txt; w=sum(HADV[c] for c in txt)-1; i=next(i for i,b in enumerate(BOXES) if b>=w+10); l=(BOXES[i]-w)//2
    return chr(0xE010+i)+back(BOXES[i]+1-l)+txt+fwd(BOXES[i]-l-w-1)
WID={c:adv(c,2) for c in CH}
fn('balance','bossbar add boomcity:balance ""',f'bossbar set boomcity:balance name {{text:"{balance("12,450")}",font:"boomcity:hud",color:"white",shadow_color:0}}','bossbar set boomcity:balance color white','bossbar set boomcity:balance players @s')
fn('balance_off','bossbar remove boomcity:balance')
json.dump(dict(bal=balance('12,450'),wid=WID),open('out/meta.json','w'))
print(HADV)
for f in('BoomUI','MenuArt','BoomMenus'): shutil.copy(f'java/{f}.java','out/plugin/')
shutil.copytree('sounds',f'{P}/assets/boomcity/sounds',dirs_exist_ok=True)
# demo dialogs: the plugin's own pages with sample guns and prices; clicks jump between them instead of asking the plugin
if os.path.isdir('demo_pages'):
    def go(o,page):
        if isinstance(o,list): [go(x,page) for x in o]
        elif isinstance(o,dict):
            c=o.get('click_event')
            if c:
                _,act,arg=c['id'].split(':')[1].split('/'); bomb=arg in('grenade','molotov','dynamite','landmine','c4','bomb','missile','nuke') or 'bomb' in page; k='bomb' if bomb else 'gun'
                to={'menu':'menu','guns':'guns','bombs':'bombs','upgrades':'up_gun','weapon':'up_'+k,'equip':k+'s','confirm':k+'s','buy':('buy_'+k) if arg in('sniper','landmine') else 'poor' if k=='gun' else 'poor_bomb'}.get(act,page)
                o['click_event']={'action':'show_dialog','dialog':'boomcity:'+to}
            [go(v,page) for k,v in o.items() if k!='click_event']
    for f in sorted(os.listdir('demo_pages')):
        n=f[:-5]; j=json.load(open('demo_pages/'+f)); go(j,n)
        wr(f'data/boomcity/dialog/{n}.json',{"type":"minecraft:notice","title":"","pause":False,"after_action":"close","body":[{"type":"minecraft:plain_message","contents":j,"width":562}],"action":{"label":"Close","width":150}},D)
    fn('menu','dialog show @s boomcity:menu')
import re
for r,_,fs in os.walk(D):
    for f in fs:
        if f.endswith('.mcfunction'):
            for l in open(f'{r}/{f}',encoding='utf8'): assert l.startswith('#') or l.startswith('$')==('$(' in l),(f,l)
