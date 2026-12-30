"""Art and fonts of the BoomCity dialog menus. Everything is drawn at 2 texture pixels per GUI pixel.
A dialog body is lines of text 9 px apart. A line's glyphs have no fixed draw order, so each layer gets its own line:
background on line 0, then layer 1 (cards, tabs, bars), 2 (icons, buttons), 3 (text). A glyph on layer L with its top at y
is drawn from line y//9 - (3-L), in font ui/<L>_<y%9>. No glyph image may be over 256x256."""
import json,os,random,math
from icons2 import *
DIG.update({'#':"01010 11111 01010 01010 01010 11111 01010",'$':"00100 01111 11000 01110 00011 11110 00100",'A':"01110 11011 11011 11111 11011 11011 11011",'C':"01110 11011 11000 11000 11000 11011 01110",'D':"11110 11011 11011 11011 11011 11011 11110",
'E':"11111 11000 11000 11110 11000 11000 11111",'F':"11111 11000 11000 11110 11000 11000 11000",'G':"01111 11000 11000 11011 11011 11011 01111",'H':"11011 11011 11011 11111 11011 11011 11011",
'I':"111 010 010 010 010 010 111",'J':"00011 00011 00011 00011 11011 11011 01110",'L':"11000 11000 11000 11000 11000 11000 11111",'N':"10011 11011 11111 11111 11111 11011 11001",
'O':"01110 11011 11011 11011 11011 11011 01110",'P':"11110 11011 11011 11110 11000 11000 11000",'Q':"01110 11011 11011 11011 11011 11110 00111",'R':"11110 11011 11011 11110 11110 11011 11011",
'S':"01110 11011 11000 01110 00011 11011 01110",'T':"11111 01110 00100 00100 00100 00100 00100",'U':"11011 11011 11011 11011 11011 11011 01110",'V':"11011 11011 11011 11011 11011 01110 00100",
'W':"10001 10001 10101 11111 11111 11011 10001",'X':"11011 11011 01110 00100 01110 11011 11011",'Y':"11011 11011 11011 01110 00100 00100 00100",'Z':"11111 00011 00110 00100 01100 11000 11111",
'!':"11 11 11 11 11 00 11",'?':"01110 11011 00011 00110 00100 00000 00100",':':"00 11 11 00 11 11 00",'/':"00011 00011 00110 00100 01100 11000 11000",'%':"11001 11011 00010 00100 01000 11011 10011",
"'":"11 11 01 00 00 00 00",'>':"11000 01100 00110 00011 00110 01100 11000",'<':"00011 00110 01100 11000 01100 00110 00011",'&':"01100 11010 11010 01100 11011 11010 01101",'(':"011 110 110 110 110 110 011",')':"110 011 011 011 011 011 110"})
CAPS=[c for c in DIG if c!='x']; WHT=[(v,v,v,255) for v in(255,255,255,246,236,220,206)]
W=440; TOP=23   # the pages start this far down, so the menu wastes no room above it
def build(P,NS,ref,out_java):
    T=f'{P}/assets/{NS}/textures/font/ui'; F=f'{P}/assets/{NS}/font/ui'; os.makedirs(T,exist_ok=True); os.makedirs(F,exist_ok=True)
    def wr(n,pr): json.dump({"providers":pr},open(f'{F}/{n}.json','w'))
    def pin(im):
        im=im.copy(); 
        if im.getpixel((im.width-1,im.height-1))[3]==0: im.putpixel((im.width-1,im.height-1),(0,0,0,1))
        return im
    meta=dict(glyphs={},backgrounds={},text={},width=W,top=TOP)
    # ---- lettering ----
    for s,cw,ch in((2,18,20),(3,24,28),(4,32,36)):
        rows=[CAPS[i:i+16] for i in range(0,len(CAPS),16)]; im=Image.new('RGBA',(cw*16,ch*len(rows))); adv={' ':s+2}
        for r,row in enumerate(rows):
            for c,k in enumerate(row):
                g=glyph(k,s,WHT); assert g.width<=cw and g.height<=ch,(k,s,g.size); im.alpha_composite(g,(c*cw,r*ch)); adv[k]=int(.5+g.getchannel('A').getbbox()[2]*.5)+1
        assert im.width<=1024; im.save(f'{T}/cap{s}.png')
        for o in range(9): wr(f'cap{s}_{o}',[{"type":"space","advances":{" ":adv[' ']}},{"type":"bitmap","file":f"{NS}:font/ui/cap{s}.png","height":ch//2,"ascent":7-o,"chars":[''.join(r)+'\0'*(16-len(r)) for r in rows]}])
        meta['text'][f'cap{s}']=dict(height=ch//2,caps=True,advance=adv)
    adv=json.load(open(ref))
    for o in range(9): wr(f'small_{o}',[{"type":"space","advances":{" ":4}},{"type":"bitmap","file":"minecraft:font/ascii.png","height":8,"ascent":7-o,"chars":[''.join(chr(r*16+c) if 0x21<=r*16+c<0x7f else '\0' for c in range(16)) for r in range(16)]}])
    meta['text']['small']=dict(height=8,caps=False,advance=adv)
    wr('shift',[{"type":"space","advances":{**{chr(0xF801+i):-(1<<i) for i in range(10)},**{chr(0xF821+i):1<<i for i in range(10)}}}])
    Image.new('RGBA',(1,9),(0,0,0,1)).save(f'{T}/hit.png'); wr('hit',[{"type":"bitmap","file":f"{NS}:font/ui/hit.png","height":9,"ascent":7,"chars":["\ue0ff"]}])
    # ---- pieces ----
    def box(d,x,y,w,h,fill=S[2],hi=S[4],lo=S[1],edge=S[0],b=2):   # GUI units
        x,y,w,h=(round(v*2) for v in(x,y,w,h)); X,Y=x+w-1,y+h-1
        d.rectangle((x+2,y,X-2,Y),fill=edge); d.rectangle((x,y+2,X,Y-2),fill=edge); d.rectangle((x+b,y+b,X-b,Y-b),fill=fill)
        d.rectangle((x+b,y+b,X-b,y+b+1),fill=hi); d.rectangle((x+b,y+b,x+b+1,Y-b),fill=hi); d.rectangle((x+b,Y-b-1,X-b,Y-b),fill=lo); d.rectangle((X-b-1,y+b,X-b,Y-b),fill=lo)
    def haz(im,x,y,w,h):
        p=im.load()
        for yy in range(y*2,(y+h)*2):
            for xx in range(x*2,(x+w)*2): p[xx,yy]=G[3] if ((xx+yy)//12)%2 else S[0]
    def new(w,h): im=Image.new('RGBA',(w*2,h*2)); return im,ImageDraw.Draw(im)
    pcs={}
    def card(edge,hi,fill,glow):
        im,d=new(97,108); box(d,0,0,97,108,fill,hi,S[1],edge)
        if edge!=S[0]: box(d,1,1,95,106,fill,hi,S[1],S[0])
        d.rectangle((8,34,185,137),fill=S[0]); d.rectangle((10,36,183,135),fill=glow[0])
        for i,c in enumerate(glow[1:]): r=(74-24*i,46-14*i); d.ellipse((97-r[0],86-r[1],97+r[0],86+r[1]),fill=c)
        for x in(4,186):
            for y in(4,208): d.rectangle((x,y,x+3,y+3),fill=S[5] if edge==S[0] else G[5])
        return im
    pcs['card']=(card(S[0],S[4],S[2],[hx('1b1e25'),hx('222732'),hx('2c3341')]),1)
    pcs['card_on']=(card(G[3],G[2],hx('3a3424'),[hx('2a2114'),hx('4a3512'),hx('75500f')]),1)
    pcs['card_lock']=(card(S[0],S[2],S[1],[S[0],hx('181b21'),hx('1c2027')]),1)
    BT={'green':(GR[1],GR[3],GR[0]),'red':(R_[1],R_[3],R_[0]),'gold':(G[2],G[5],G[1]),'blue':(hx('2a6fb8'),hx('6fb4f2'),hx('1a4478')),'grey':(S[3],S[4],S[1])}
    for k,(f,hi,lo) in BT.items():
        for n,w,h in(('s',85,20),('w',116,26)):
            im,d=new(w,h); box(d,0,0,w,h,f,hi,lo); d.rectangle((6,h*2-8,w*2-7,h*2-5),fill=lo); pcs[f'btn_{k}_{n}']=(im,2)
    for n,(f,hi) in{'tab_on':(G[2],G[5]),'tab_off':(S[2],S[4])}.items():
        im,d=new(120,24); box(d,0,0,120,24,f,hi,G[1] if n=='tab_on' else S[1]); pcs[n]=(im,1)
    im,d=new(26,24); box(d,0,0,26,24,S[3],S[5],S[1]); b=ICONS['back']().resize((32,32),0); im.alpha_composite(b,(10,8)); pcs['back']=(im,3)
    for n in range(11):
        im,d=new(126,12); d.rectangle((0,0,251,23),fill=S[0])
        for i in range(10):
            x=4+i*25; on=i<n; c=(GR[2],GR[3],GR[1]) if on else (S[1],S[2],S[1]); d.rectangle((x,4,x+21,19),fill=c[0]); d.rectangle((x,4,x+21,7),fill=c[1]); d.rectangle((x,16,x+21,19),fill=c[2])
        pcs[f'bar_{n}']=(im,1)
    WEAP=[k for k in ICONS if k not in('coin','coins','upgrade','lock','close','back')]
    for k in ICONS:
        im=ICONS[k](); pcs[f'i48_{k}']=(im.resize((96,96),0),2); pcs[f'i16_{k}']=(im,2)
    for k in WEAP:
        im=ICONS[k](); pcs[f'i96_{k}']=(im.resize((192,192),0),2); q=im.copy(); p=q.load()
        for y in range(32):
            for x in range(32):
                if p[x,y][3]: p[x,y]=S[0] if sum(p[x,y][:3])<110 else (46,51,63,255)
        q=q.resize((96,96),0); q.alpha_composite(lock().resize((64,64),0),(16,18)); pcs[f'i48_{k}_locked']=(q,2)
    by={1:[],2:[],3:[]}; code=0xE100
    for n,(im,l) in pcs.items():
        assert max(im.size)<=256,(n,im.size); pin(im).save(f'{T}/{n}.png'); meta['glyphs'][n]=[code,im.width//2,im.height//2,l]; by[l].append((code,n,im.height//2)); code+=1
    for l,g in by.items():
        for o in range(9): wr(f'{l}_{o}',[{"type":"bitmap","file":f"{NS}:font/ui/{n}.png","height":h,"ascent":7-o-9*(3-l),"chars":[chr(c)]} for c,n,h in g])
    # ---- backgrounds ----
    def shell(H,icon,plate=196):
        im,d=new(W,H); box(d,3,36,W-6,H-36,S[2],S[4],S[1],b=4)
        p=im.load()
        for y in range(120,H*2-12):                                   # faint tread-plate pattern
            for x in range(16,W*2-16):
                a,b=x%24,y%24
                if (a+b==12 and 2<a<10) or (a-b==0 and 14<a<22): p[x,y]=hx('3c4250')
        haz(im,6,39,W-12,16); d.rectangle((12,110,W*2-13,113),fill=S[0])
        box(d,40,28,plate,32,S[1],S[3],S[0]); d.rectangle((86,115,40*2+plate*2-7,117),fill=G[3])
        im.alpha_composite(ICONS[icon](),(92,72))
        box(d,310,31,120,22,hx('1b1e25'),S[3],S[0]); im.alpha_composite(coin(44),(606,62)); return im,d
    def hub():
        im,d=shell(308,'bomb'); rnd=random.Random(12)
        w,h=206,52; b=Image.new('RGBA',(w,h)); q=ImageDraw.Draw(b); sky=[hx(c) for c in('1a1338','2a1b4d','4a2560','7d3364','c04f56','ee8245','ffb84f')]
        for y in range(h): q.line((0,y,w,y),fill=sky[min(6,y*7//h)])
        for i in range(26): q.point((rnd.randrange(w),rnd.randrange(16)),fill=(255,255,255,255) if i%3 else G[4])
        q.ellipse((124,3,133,12),fill=hx("fff6c2")); q.ellipse((127,2,135,10),fill=sky[0])
        x=0
        while x<w: bw=rnd.randrange(7,15); t=rnd.randrange(22,38); q.rectangle((x,t,x+bw,h),fill=hx('3b2148')); x+=bw
        cx,cy=163,27                                                   # the explosion
        for r,c in((25,hx('8c2b1f')),(21,R_[2]),(17,G[2]),(12,G[4]),(7,G[5])):
            q.polygon([(cx+math.cos(j*math.pi/11)*r*(1 if j%2 else .68)*1.25,cy+math.sin(j*math.pi/11)*r*(1 if j%2 else .68)) for j in range(22)],fill=c)
        x=0
        while x<w:
            bw=rnd.randrange(9,19); t=rnd.randrange(28,42) if abs(x+bw/2-cx)>18 else rnd.randrange(41,46); c=rnd.choice([hx('1b1428'),hx('231a33'),hx('150f20')]); q.rectangle((x,t,x+bw,h),fill=c)
            if t<38 and rnd.random()<.5: q.line((x+bw//2,t-5,x+bw//2,t),fill=c); q.point((x+bw//2,t-5),fill=R_[3])
            for wy in range(t+3,h,4):
                for wx in range(x+2,x+bw-1,3):
                    if rnd.random()<.55: q.rectangle((wx,wy,wx,wy+1),fill=rnd.choice([G[4],G[3],hx('54d8ff')]) if rnd.random()<.8 else R_[3])
            x+=bw+1
        for i in range(30):
            a=rnd.uniform(math.pi,2*math.pi); r=rnd.uniform(18,38); X,Y=int(cx+math.cos(a)*r*1.2),int(cy+math.sin(a)*r*.7); q.rectangle((X,Y,X+rnd.randrange(3),Y+rnd.randrange(2)),fill=rnd.choice([S[0],S[2],G[2],R_[2]]))
        d.rectangle((24,124,856,340),fill=S[0]); d.rectangle((26,126,854,338),fill=G[1]); im.alpha_composite(b.resize((824,208),0),(28,128))
        x=58
        for ch in 'BOOMCITY':
            g=glyph(ch,10); 
            for o in(6,): im.alpha_composite(Image.composite(Image.new('RGBA',g.size,OUT),Image.new('RGBA',g.size),g.getchannel('A')),(x+o,170+o))
            im.alpha_composite(g,(x,170)); x+=g.width+4
        for i,(k,n) in enumerate((('rifle','GUNS'),('bomb','BOMBS'),('upgrade','UPGRADES'))):
            X=14+i*140; box(d,X,178,132,92,S[3],S[5],S[1]); d.rectangle((X*2+8,362,X*2+255,461),fill=S[0]); d.rectangle((X*2+10,364,X*2+253,459),fill=[hx('26384f'),hx('4a2320'),hx('23402a')][i])
            im.alpha_composite(ICONS[k]().resize((96,96),0),(X*2+16,364))
            g=[glyph(c,3) for c in n]; tw=sum(q.width-1 for q in g); x=X*2+(182 if i<2 else 186)-tw//2 if i<2 else X*2+118
            if i==2: g=[glyph(c,2) for c in n]; tw=sum(q.width-1 for q in g); x=X*2+184-tw//2
            for q in g: im.alpha_composite(q,(x,400)); x+=q.width-1
        for i in range(3): X=14+i*140; box(d,X,274,132,26,S[1],S[2],S[0])
        return im
    def shop(): return shell(311,'coins')[0]
    def upg():
        im,d=shell(298,'upgrade'); box(d,14,64,140,222,S[1],S[3],S[0]); cx,cy=168,238
        m=Image.new('L',im.size); md=ImageDraw.Draw(m); md.rectangle((36,136,299,349),fill=255); r=Image.new('RGBA',im.size,hx('4a2320')); rd=ImageDraw.Draw(r)
        for j in range(0,24,2): rd.polygon([(cx,cy)]+[(cx+math.cos((j+o)*math.pi/12)*400,cy+math.sin((j+o)*math.pi/12)*400) for o in(0,1)],fill=hx('6e2f22'))
        for rr,c in((76,hx('9c4a22')),(54,hx('c9701f'))): rd.ellipse((cx-rr,cy-rr,cx+rr,cy+rr),fill=c)
        im.paste(r,(0,0),m); d.rectangle((36,350,299,353),fill=G[3])
        for i in range(4): box(d,162,64+i*56,264,54,S[3],S[4],S[1])
        return im
    def popup():
        im,d=new(W,232); box(d,80,56,280,170,S[2],S[4],S[1],b=4); haz(im,83,59,274,14); box(d,110,48,220,32,S[1],S[3],S[0]); d.rectangle((226,155,653,157),fill=G[3])
        box(d,96,94,60,60,hx('1b1e25'),S[4],S[0]); return im
    bg=[]; code=0xE400
    for n,im in(('hub',hub()),('shop',shop()),('upgrade',upg()),('popup',popup())):
        tiles=[]
        for y in range(TOP*2,im.height,256):
            for x in range(0,im.width,256):
                t=im.crop((x,y,min(x+256,im.width),min(y+256,im.height)))
                if not t.getbbox(): continue
                if t.height%2: raise 0
                f=f'bg_{n}_{x//256}_{y//256}'; pin(t).save(f'{T}/{f}.png'); bg.append({"type":"bitmap","file":f"{NS}:font/ui/{f}.png","height":t.height//2,"ascent":7-(y//2-TOP),"chars":[chr(code)]}); tiles.append([code,x//2,t.width//2]); code+=1
        meta['backgrounds'][n]=dict(height=im.height//2-TOP,tiles=tiles)
    wr('bg',bg); json.dump(meta,open(out_java,'w')); return meta
