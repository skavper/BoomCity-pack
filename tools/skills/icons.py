#!/usr/bin/env python3
"""Draws the 26 skill tree icons (24x24 RGBA) into ./icons. Original art.
An icon is a pile of layers; every layer is a pixel grid or an integer shape and
gets its own 1px outline, so parts that overlap stay apart."""
import math, os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icons')
N = 24
PAL = {
 '#':'#17181c',
 'W':'#f8fbfd','1':'#cfd8e0','2':'#98a5b8','3':'#636e8a','4':'#424a66','5':'#2a3048',   # steel
 'y':'#fff5ad','Y':'#ffd83f','o':'#f89c1f','O':'#c8561d',                 # gold / orange
 'p':'#ffb094','r':'#ff6a48','R':'#d5382f','D':'#8e2039',                 # red
 'c':'#fff8e3','C':'#eed5a4','b':'#bb8c5f','B':'#7c4c3a',                 # cream / sack / wood
 'q':'#ffd07a','Q':'#ea9440','w':'#ad552f','z':'#74323a',                 # leather
 'g':'#d3f97a','G':'#68d53c','e':'#26884a','E':'#17574a',                 # green
 'l':'#d2d680','L':'#98a349','k':'#637239','K':'#404e3a',                 # olive
 's':'#c8f5ff','S':'#5ac5f2','t':'#2b6fb8',                               # sky
 'f':'#ffd9a8','F':'#dd9c6c',                                             # skin
}
def rgb(ch):
    h = PAL[ch]; return tuple(int(h[i:i+2], 16) for i in (1, 3, 5)) + (255,)

# ---- layers: dict (x,y) -> palette letter ---------------------------------
def grid(s):
    return {(x, y): ch for y, r in enumerate(s.strip('\n').split('\n'))
            for x, ch in enumerate(r) if ch not in '. '}
def shift(p, dx, dy): return {(x+dx, y+dy): c for (x, y), c in p.items()}
def flip(p):
    m = max(x for x, _ in p); return {(m-x, y): c for (x, y), c in p.items()}
def tilt(p, n):
    """two integer shears: leans to the right without holes"""
    h = max(y for _, y in p); q = {(x+(h-y)//n, y): c for (x, y), c in p.items()}
    return {(x, y+x//n): c for (x, y), c in q.items()}
def poly(pts, ch):
    im = Image.new('1', (N, N)); ImageDraw.Draw(im).polygon(pts, fill=1)
    return {(x, y): ch for y in range(N) for x in range(N) if im.getpixel((x, y))}
def burst(cx, cy, radii, ch, rot=0.0):
    k = len(radii)
    return poly([(round(cx+r*math.sin(rot+2*math.pi*i/k)), round(cy-r*math.cos(rot+2*math.pi*i/k)))
                 for i, r in enumerate(radii)], ch)
def disc(cx, cy, r, ch):
    """cx, cy may be halves"""
    return {(x, y): ch for y in range(N) for x in range(N) if (x-cx)**2+(y-cy)**2 <= r*r}
def merge(*ps):
    o = {}
    for p in ps: o.update(p)
    return o
def diag(a, tones):
    """45 degree bar to the upper right. a = list of half widths from tail to tip,
    tones(u, v) gives the letter; v<0 is the lit side."""
    o = {}; n = len(a)
    for x in range(-N, N):
        for y in range(-N, N):
            u, v = x-y, x+y
            if 0 <= u < n and abs(v) <= a[u]: o[(x, y)] = tones(u, v)
    mx = min(x for x, _ in o); my = min(y for _, y in o)
    return shift(o, -mx, -my)

class Icon:
    def __init__(s): s.im = Image.new('RGBA', (N, N))
    def add(s, p, x=0, y=0, line=True):
        p = shift(p, x, y)
        if line:
            for (a, b) in p:
                for q in ((a+1, b), (a-1, b), (a, b+1), (a, b-1)):
                    if q not in p: s.dot(q, '#')
        for q, c in p.items(): s.dot(q, c)
        return s
    def dot(s, q, c):
        if 0 <= q[0] < N and 0 <= q[1] < N: s.im.putpixel(q, rgb(c))
        elif c != '#': print('  cut', q, c)

# ---- shared parts ----------------------------------------------------------
UP = grid('''
...g...
..gGe..
.gGGGe.
gGGGGGe
..gGe..
..gGe..
..gGe..
''')
COIN = grid('''
..yyyY..
.yYYYYo.
yYYyOYYo
yYYyOYYo
yYYyOYoo
YYYyOYoO
.oYYooO.
..ooOO..
''')
COIN5 = grid('''
.yyY.
yYYYo
yYOYo
YYOoO
.oOO.
''')
BOOT_L = grid('''
.cccccccC......
cWcccCCCb......
cCCCCCCbb......
.qqQQQQw.......
.qQQQQcw.......
.qQQQQQw.......
.qQQQQcw.......
.qQQQQQw.......
.qQQQQcCw......
.qQQQQQQw......
.qQQQQQcCw.....
.qQQQQQQQqqqq..
qqQQQQQQQQQQQw.
qQQQQQQQQQQQQQw
QQQQQQQQQQQQQww
QQQQQQwwwwwwwww
cCCCCC.CCCCCCCb
CCCbbb.bbbbbbb.
''')
ROCKET = grid('''
...y...
..YoO..
..YoO..
.YYooO.
.W1123.
.W1123.
.oooOO.
.W1123.
.W1123.
.11223.
oW1223O
oW1223O
YoooOOO
oo333OO
o.333.O
''')
ROCKET_L = merge({q: c for q, c in ROCKET.items() if q[1] < 9}, shift({q: c for q, c in ROCKET.items() if q[1] > 3}, 0, 5))
BOOT = grid('''
cccccC.......
cCCCCb.......
.qQQQw.......
.qQQcw.......
.qQQQw.......
.qQQcQw......
.qQQQQQqqq...
qqQQQQQQQQQw.
qQQQQQQQQQQQw
QQQQQQQQwwwww
ccCCC.CCCCCCb
CCCbb.bbbbbb.
''')
BOOT_S = grid('''
ccccC.....
cCCCb.....
.qQQw.....
.qQcw.....
.qQQQw....
.qQQQQqq..
qQQQQQQQQw
QQQQQQQwww
cCCC.CCCCb
''')
def rocket_diag(n=26, flame=8, body='W123'):
    a = [0, 1, 2, 3, 4, 4, 4, 4][8-flame:] + [9]*4 + [9, 8, 7, 6] + [5]*(n-17) + [5, 5, 4, 4, 3, 3, 2, 1, 0]
    def tone(u, v):
        t = u-flame
        if t < 0: return 'W' if abs(v) < 1 and t > -5 else 'y' if abs(v) <= 2 and t > -6 else 'Y' if v <= 0 else 'o'
        if t < 8 and abs(v) > 4: return 'Y' if v < -7 else 'o' if v < 0 else 'O'
        if t < 2: return '3'
        if t >= n-10: return 'y' if v <= -4 else 'Y' if v <= -2 else 'o' if v <= 1 else 'O'
        if t in (n-14, n-13): return 'o' if v <= 1 else 'O'
        return body[0] if v <= -3 else body[1] if v <= 0 else body[2] if v <= 3 else body[3]
    return diag(a, tone)

def wrench():
    o = {}
    for x in range(N):
        for y in range(N):
            d, a = x-y, x+y
            top = (x-5.5)**2+(y-5.5)**2 <= 21 and not (abs(d) <= 1 and a <= 10)
            bot = (x-18)**2+(y-18)**2 <= 15 and not (abs(d) <= 1 and a >= 36)
            if top or bot or (abs(d) <= 2 and 10 < a < 36):
                o[(x, y)] = 'W' if d >= 2 and a < 30 else '1' if d >= 0 else '2' if d >= -2 else '3'
    return o
WRENCH = wrench()

# ---- icons -----------------------------------------------------------------
I = {}
def icon(f): I[f.__name__] = f; return f

@icon
def ammo():
    return Icon().add(ROCKET, 9, 2).add(ROCKET, 1, 6).add(UP, 16, 15)

@icon
def reload():
    i = Icon()
    i.add(grid('''
....YYo.....
111YYYooo...
W11YYoooooo.
122YoooooOOO
223oOOOOOO..
333OOOO.....
'''), 11, 12)
    i.add(grid('''
..kkk...
..LkK...
.LkK....
.LkK....
'''), 4, 18)
    i.add(grid('''
ll...........l
lLllllllllllll
lLLLLLLLLLLLLL
LLLLLkkLLLLLLL
LkkkkkkkkkkkLk
kkKKKKKKKKKKkK
kK...........K
'''), 1, 11)
    i.add(grid('''
....WWWWWW....
..WWWWWWWWWW..
.WWW1....1WW1.
.WW1......W11.
..........W1..
........WWWWWW
.........WW11.
..........11..
'''), 5, 1)
    return i

@icon
def booms():
    def star(k, x=11, y=11): return burst(x, y, [10.2*k, 6.2*k, 9.9*k, 6.2*k]*4, '?')
    def col(p, ch): return {q: ch for q in p}
    return Icon().add(merge(col(star(1), 'O'), col(star(.86), 'o'), col(star(.64), 'Y'), col(star(.44), 'y'), disc(10.5, 10.5, 2.3, 'W'))).add(UP, 16, 15)

@icon
def speed():
    i = Icon().add(rocket_diag(), 4, 1)
    dash = lambda n: diag([1]*n, lambda u, v: 'W' if v < 1 else '1')
    return i.add(dash(9), 1, 4).add(dash(9), 15, 17)

@icon
def spare():
    i = Icon().add(ROCKET_L, 1, 2)
    i.add(grid('''
..yYo..
..YYo..
yyYYYYo
YYYYYYo
ooYYooO
..YYo..
..ooO..
'''), 9, 8)
    return i.add(grid('''
..yYY.
.yYYo.
yYYYo.
YYYYo.
oOYYo.
..YYo.
..YYo.
..YYo.
..YYo.
.yYYYo
.oooOO
'''), 17, 5)

@icon
def salvage():
    return Icon().add(rocket_diag(30, 0, 'lLkK'), 2, 2).add(WRENCH)

@icon
def walk():
    i = Icon()
    for y, x, n in ((6, 3, 6), (11, 1, 8), (16, 3, 5)):
        i.add({(a, b): 'W' if b == 0 else '1' for a in range(n) for b in range(2)}, x, y)
    return i.add(BOOT_L, 8, 3)

@icon
def landing():
    i = Icon()
    i.add(grid('''
Yo..................Yo
YccC..............cCoO
.cWcC............cccC.
.cWcccCCCCCCCCCCccccC.
.cccccccccccccccccCCb.
.ccccccccccccccccCCCb.
.CCCCCCCCCCCCCCCCCCbb.
YobbbbbbbbbbbbbbbbbboO
oO..................oO
'''), 1, 14)
    i.add(BOOT, 4, 4)
    return i.add(grid('''
..yYo..
..yYo..
..yYo..
yYYYYoO
.YYYoO.
..YoO..
...O...
'''), 15, 2)

@icon
def climb():
    i = Icon()
    i.add(grid('''
................WWWWWW
................122223
................122223
................122223
................122223
................122223
.....WWWWWWWWWWW122233
.....12222222222222233
.....12222222222222233
.....12222222222222233
.....12222222222222333
WWWWW12222222222223333
1222222222222222233333
1222222222222223333333
3333333333333333333333
'''), 1, 8)
    return i.add(BOOT, 3, 1).add(grid('''
...y...
..yYo..
.yYYYo.
yYo.oYo
Yo...oO
'''), 15, 1)

@icon
def hat():
    i = Icon()
    i.add(grid('''
.......yyYYo.......
.....yYyyYYooo.....
...yyYYyyYYooYoo...
..yWyYYyyYYooYYoo..
..yWYYYyyYYooYYoo..
.yyYYYYyyYYooYYooo.
.yYYYYYyyYYooYYYoO.
yyyyyyyyyyyyyyYYYoo
YYYYYYYYYYYYYooooOO
.OOOOOOOOOOOOOOOOO.
'''), 2, 12)
    br = grid('prrrrR\nrrrrRR\nRRRDDD')
    return i.add(br, 2, 6).add(br, 9, 1).add(br, 16, 5)

@icon
def jump():
    ch = {(5+d, abs(d)+k): ('yYo' if d <= 0 else 'YoO')[k]
          for d in range(-5, 6) for k in range(3)}
    return Icon().add(ch, 12, 6).add(ch, 12, 1).add(BOOT, 1, 11)

@icon
def last():
    i = Icon()
    i.add(grid('''
...rrrr.....rrrr...
.rrpprrr...rrrrrRR.
.rpprrrrr.rrrrrrRR.
rppWrrrrrrrrrrrrRRR
rpprrrrrrrrrrrrrRRR
rprrrrrrrrrrrrrRRRR
rrrrrrrrrrrrrrrRRRR
rrrrrrrrrrrrrrRRRRD
.rrrrrrrrrrrrRRRRD.
..rrrrrrrrrRRRRRD..
...rrrrrrRRRRRRD...
....rrrrRRRRRRD....
.....RRRRRRRRD.....
......RRRRRRD......
.......RRRRD.......
........RRD........
.........D.........
'''), 2, 3)
    i.add(grid('..##\n.##.\n##..\n.##.\n..##\n.##.\n.#..\n'), 9, 4, False)
    return i.add(grid('''
yyyyyyy
yWWYooO
yWWYooO
yWWYooO
yYYYooO
.YYooO.
..YoO..
...O...
'''), 15, 14)

@icon
def cash():
    i = Icon()
    note = grid('''
ggggggggggggggg
gGGGGGGGGGGGGGe
gGgGGeeeeGGgGGe
gGGGeggggeGGGGe
gGGGegeegeGGGGe
gGGGeggggeGGGGe
gGgGGeeeeGGgGGe
eeeeeeeeeeeeeee
''')
    i.add(note, 6, 3).add(note, 4, 7).add(note, 2, 11)
    return i.add(COIN, 14, 14)

TOWER = '''
.....1.....
.....2.....
...WW112...
...W1122...
W1111111223
Wtt1tt1tt23
WtS1YY1tS23
W1111111223
WYY1tt1tt23
WYY1tS1tS23
W1111111223
Wtt1tt1YY23
WtS1tS1YY23
W1111111223
Wtt1YY1tt23
WtS1YY1tS23
W1111111223
W11BBBB1223
W11BBBB1223
W11BBBB1223
22222222233
'''
@icon
def bonus():
    return Icon().add(grid(TOWER), 3, 2).add(COIN, 13, 14)

@icon
def fall():
    i = Icon()
    i.add(grid('''
1........2...
W1.1..1.12.2.
W11111111112.
Wtt1YY1tt123.
WtS1YY1tS1232
2222222222233
'''), 1, 17)
    t = grid('W1111111123\nWtt1tt1YY23\nWtS1tS1YY23\n'*2+'W1111111123\nWYY1tt1tt23\nWYY1tS1tS23\n'+'W1111111123\nWtt1YY1tt23\nWtS1YY1tS23')
    i.add({(x+(11-y)//3, y+min(x//3, 3)): c for (x, y), c in t.items()}, 5, 1)
    return i.add(COIN5, 1, 7).add(COIN, 15, 15)

@icon
def bag():
    i = Icon()
    i.add(grid('''
.....cC.cC.Cb......
.....cCCCCCCb......
......cCCCCb.......
......ooooOO.......
......cCCCCb.......
.....cCCCCCCb......
...ccCCCCCCCCbb....
..ccCCCCeeCCCCbb...
.ccCCCeeeeeeCCCbb..
.cCCCeeCeeCCCCCbb..
ccCCCeeCeeCCCCCCbb.
cCCCCCeeeeeCCCCCbb.
cCCCCCCCeeCeeCCCbbb
cCCCCCCCeeCeeCCCbbb
CCCCCCeeeeeeCCCCbbb
CCCCCCCCeeCCCCCbbbb
.CCCCCCCCCCCCCbbbB.
..bbbbbbbbbbbbbBB..
'''), 2, 2)
    return i.add(UP, 16, 15)

def person(h, s):
    a, b, c = h; d, e_, f_ = s
    return grid(f'''
..{a}{a}{b}{b}..
.{a}{b}{b}{b}{b}{c}.
{a}{b}{b}{b}{b}{b}{c}{c}
.ffffff.
.f#ff#F.
.fffffF.
..fFFF..
{d}{d}{e_}{e_}{e_}{f_}{f_}{f_}
{d}{e_}{e_}{e_}{e_}{e_}{f_}{f_}
{d}{e_}{e_}{e_}{e_}{e_}{f_}{f_}
''')
@icon
def team():
    i = Icon()
    i.add(person('W12', 'sSt'), 1, 3).add(person('roO', 'WCb'), 15, 3)
    i.add(person('yYo', 'qQw'), 8, 7)
    return i.add(COIN, 8, 15)

@icon
def jackpot():
    i = Icon()
    i.add(grid('''
...yyyyYYYYooo...
..yYYYYYYYYYooo..
.yYrYYrYYrYYrooo.
yYYYYYYYYYYYYoooo
yY4444444444444oO
yYccccccccccccCoO
yYcRRRRRRRRRRcCoO
yYcRRRRRRRRRDcCoO
yYccccccccRRDcCoO
yYcccccccRRDccCoO
yYccccccRRDcccCoO
yYcccccRRDccccCoO
yYcccccRRDccccCoO
yYcccccRRDccccCoO
yYCCCCCCCCCCCCCoO
YYYooooooooooooOO
YYoo########ooOOO
YYooYyYYyYYYooOOO
ooooooooooooOOOOO
'''), 1, 3)
    return i.add(grid('''
..pr.
.prRD
.rRRD
..RD.
..12.
..12.
..12.
..12.
..12.
11122
22233
'''), 18, 4)

@icon
def gadget():
    i = Icon()
    d = merge(disc(11, 12, 10.2, '3'), disc(11, 11.4, 9.7, '2'), disc(10.5, 11, 9.2, '1'),
              disc(11, 12, 7.3, '4'))
    i.add(d)
    i.add(grid('''
.....yYYo
....yYYo.
...yYYo..
..yYYYYYo
.yYYYYYo.
yYYYYYo..
...YYo...
..YYo....
..Yo.....
.Yo......
.o.......
'''), 7, 6)
    return i.add(UP, 16, 15)

@icon
def hammer():
    i = Icon()
    i.add(diag([1]*2+[2]*26, lambda u, v: 'q' if v < 0 else 'Q' if v < 2 else 'w'), 1, 7)
    def head(u, v):
        if u in (4, 5, 17, 18): return '4' if v > 2 else '3'
        return 'W' if v <= -6 else '1' if v <= 0 else '2' if v <= 4 else '3'
    h = diag([6]+[7]*21+[6], lambda u, v: head(u, v))
    i.add(flip(h), 5, 1)
    return i.add(UP, 16, 15)

@icon
def boost():
    i = Icon()
    i.add(grid('''
.........oooo.
......ooooYYY.
..oooooYYYYYYY
.....ooYYyyyyy
...ooYYYyyyWWW
ooooYYyyyyWWWW
..ooYYYyyyyWWW
....oooYYyyyyy
.OOOOOooYYYYYY
....OOOOOoYYY.
........OOOO..
'''), 1, 4)
    i.add(grid('''
....yYY...
.11.YYo11.
W11WYYo111
111WYYo1112
111WYYo1112
111WYYo1122
112WYYo1122
222WYYo1222
222WYYo2223
223WYYo2233
.33.oOO33.
....OOO...
'''), 12, 3)
    return i.add(UP, 16, 15)

@icon
def hire():
    i = Icon()
    i.add(grid('''
yyyyyyyyyy...
yYYYeYYYYYY..
yYYeeeeYYYYY.
yYeYeYYYY##Yo
yYYeeeYYY##Yo
yYYYeYeYYYYYo
yYeeeeYYYYYo.
YYYYeYYYYYo..
oooooooooo...
'''), 9, 1)
    i.add(grid('''
WWWWWWWWWWW.......
W1111111112.oooo..
W1111111112.ossSo.
W1111111112.osSSoo
W1111111112.oooooO
W1111111112ooooooO
22222222223ooooooO
444444444444444444
'''), 2, 11)
    w = grid('.44.\n4WW4\n4W24\n.44.')
    return i.add(w, 4, 18).add(w, 14, 18)

@icon
def tank():
    i = Icon()
    i.add(grid('''
.........lk
.........Lk
llllllllkLk
LLLLLLLLkLk
kkkkkkkkKkK
.........kK
'''), 12, 4)
    i.add(grid('''
...1223......
..lllllll....
.lLLLLLLLk...
lLllLLLLLLk..
lLlLLLLLLkk..
LLLLLLLLkkk..
kkkkkkkkkKK..
'''), 3, 2)
    i.add(grid('''
..lllllllllllllll..
.lLLLLLLLLLLLLLLLk.
lLLLLLLLLLLLLLLLLkk
kkkkkkkkkkkkkkkkkKK
'''), 2, 10)
    return i.add(grid('''
..222222222222222222..
.34444444444444444443.
3455555555555555555543
345W115W1155W115W11543
3451325132551325132543
3451225122551225122543
.34444444444444444443.
..333333333333333333..
'''), 1, 15)

@icon
def fuse():
    i = Icon()
    st = grid('''
pRRRD
rRRRD
rRRRD
rRRRD
CCCCb
CCCCb
rRRRD
rRRRD
rRRRD
rRRRD
rRRRD
rRRRD
RRRDD
''')
    i.add(grid('..CCCC....\n.CC..CCC..\n.C.....CCC\n'), 2, 3)
    i.add(st, 1, 8).add({q: c for q, c in st.items() if q[1] < 9}, 11, 8).add(st, 6, 6)
    return i.add(grid('''
..prrR...
.prrrRR..
.rrRRRD..
WWWWWW112
W11111123
111111223
122222233
222222333
.3333333.
'''), 13, 13)

@icon
def point():
    def hexa(r, h, ch, dx=0, dy=0):
        return {(x, y): ch for y in range(N) for x in range(N)
                if abs(x-11.5-dx) <= r and abs(x-11.5-dx)*h/(2*r)+abs(y-11.5-dy) <= h}
    rim = {(x, y): 'y' if x+y < 19 else 'Y' if x+y < 25 else 'O' for x, y in hexa(9.5, 10.5, 'y')}
    face = {(x, y): 'o' for x, y in hexa(7.5, 8.5, 'o')}
    star = grid('''
.....WW.....
.....WW.....
....WWWW....
WWWWWWWWWWWW
WWWWWWWWWWWc
..WWWWWWWc..
..WWWWWWWc..
.WWWWWWWWWc.
.WWWW..WWcc.
.WW......cc.
''')
    return Icon().add(merge(rim, face)).add({q: 'O' for q in star}, 6, 7, False).add(star, 6, 6, False)

@icon
def start():
    i = Icon()
    i.add(grid('''
..cCC...
.cCbbC..
.Cb..CC.
.Cb...b.
.Cb.....
'''), 12, 1)
    i.add(merge(disc(9.5, 14, 8.6, '5'), disc(9, 13.5, 7.7, '4'), disc(8, 12.5, 5.4, '3'),
                {q: 'W' for q in ((5, 9), (6, 9), (5, 10), (6, 8), (7, 8), (4, 10), (4, 11))}, {(4, 12): '1', (5, 11): '1', (8, 8): '1'}))
    i.add(grid('.W12.\nW1123\n11223\n.223.'), 11, 5)
    return i.add(grid('''
...o...
.Y.Y.o.
..yWY..
oYWWWYo
..YWY..
.o.Y.o.
...o...
'''), 16, 3)

def main():
    os.makedirs(OUT, exist_ok=True)
    for n, f in I.items():
        im = f().im
        bb = im.getbbox()
        if bb[0] > 2 or bb[1] > 2 or bb[2] < 22 or bb[3] < 22: print(n, 'small', bb)
        im.save(os.path.join(OUT, n+'.png'))
@icon
def strike():
    i = Icon()
    i.add(grid('''
WW.................
W12.......WWW......
W122222222111SS....
WWWWWWWWWWWWWWSSS2.
.22222222222222SS13
...333322222233333.
......33222........
.......1222........
......1223.........
......122..........
......13...........
'''), 2, 1)
    for x, y in ((15, 12), (8, 15), (2, 12)):
        i.add(grid('''
Y.Y
333
r11
r11
.r.
'''), x, y)
    return i

@icon
def body():
    i = Icon()
    i.add(grid('''
..WWW..........111..
.WWWW1........W1112.
WWW11W1......W111122
WW111W111..W11111222
WW112W11111111122233
.1123W11111111122.33
..33.W1111SS1112..3.
.....W111SsSS112....
.....W11SssSS212....
.....W11SSSSt212....
.....1111SSt1122....
.....11111t11122....
.....33333333333....
.....WW11111122.....
.....WW11111122.....
.....3333333333.....
......W1111122......
......1111222.......
'''), 2, 3)
    return i

if __name__ == '__main__': main()
