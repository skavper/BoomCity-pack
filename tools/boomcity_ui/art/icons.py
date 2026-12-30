from art import *
def new(): 
    im=Image.new('RGBA',(32,32)); return im,ImageDraw.Draw(im)
R_=[hx('5e0f14'),hx('9c1c1f'),hx('d8322b'),hx('ff5b45'),hx('ffa08a')]
W=[hx('4a2a15'),hx('7a4a24'),hx('a86c38'),hx('d09a5a')]
GR=[hx('1d4a22'),hx('2f7a34'),hx('4fb548'),hx('8be36a')]
def spark(d,x,y):
    d.point([(x-3,y),(x+3,y),(x,y-3),(x,y+3),(x-2,y-2),(x+2,y+2),(x-2,y+2),(x+2,y-2)],fill=G[2])
    d.rectangle((x-1,y-1,x+1,y+1),fill=G[4]); d.point((x,y),fill=(255,255,255,255))
def pistol():
    im,d=new()
    d.rectangle((3,8,27,14),fill=S[4]); d.rectangle((3,8,27,9),fill=S[5]); d.rectangle((3,14,27,14),fill=S[3])
    d.rectangle((25,6,26,7),fill=S[3]); d.rectangle((4,6,6,7),fill=S[3])
    for x in(5,7,9): d.line((x,10,x,13),fill=S[2])
    d.rectangle((16,10,21,11),fill=G[3]); d.rectangle((28,10,28,12),fill=S[2])
    d.rectangle((6,15,23,17),fill=S[3]); d.polygon([(5,15),(13,15),(11,27),(3,27)],fill=W[1]); d.line((5,16,3,27),fill=W[2])
    for y in(18,21,24): d.line((6,y,10,y),fill=W[0])
    d.line((13,21,18,21),fill=S[3]); d.line((19,18,19,20),fill=S[3]); d.line((15,18,14,20),fill=G[3])
    return outline(im)
def rifle():
    im,d=new()
    d.polygon([(1,13),(8,12),(8,18),(1,21)],fill=W[1]); d.line((1,13,8,12),fill=W[3])
    d.rectangle((8,11,20,17),fill=S[3]); d.rectangle((8,11,20,12),fill=S[5])
    d.rectangle((20,12,26,16),fill=W[2]); d.rectangle((20,12,26,12),fill=W[3]); d.rectangle((20,16,26,16),fill=W[1])
    d.rectangle((27,13,30,14),fill=S[4]); d.rectangle((29,11,29,12),fill=S[4])
    d.rectangle((10,8,17,9),fill=S[2]); d.rectangle((10,7,17,7),fill=S[4]); d.point((17,8),fill=hx('54d8ff')); d.rectangle((13,10,14,10),fill=S[2])
    d.polygon([(15,18),(20,18),(22,26),(17,27)],fill=S[4]); d.line((15,18,17,27),fill=S[5]); d.line((17,22,20,21),fill=G[3])
    d.polygon([(9,18),(12,18),(10,24),(7,24)],fill=W[1])
    return outline(im)
def rocket():
    im,d=new()
    d.rectangle((2,10,24,17),fill=GR[1]); d.rectangle((2,10,24,11),fill=GR[2]); d.rectangle((2,16,24,17),fill=GR[0])
    d.rectangle((1,8,3,19),fill=S[3]); d.rectangle((1,8,3,9),fill=S[5])
    d.rectangle((22,9,24,18),fill=S[3]); d.rectangle((22,9,24,10),fill=S[5])
    d.polygon([(25,10),(27,10),(30,13),(30,14),(27,17),(25,17)],fill=R_[2]); d.line((25,10,28,11),fill=R_[3]); d.line((25,17,27,17),fill=R_[1])
    for x in(8,12,16): d.polygon([(x,12),(x+1,12),(x+1,15),(x,15)],fill=G[3])
    d.rectangle((10,6,14,9),fill=S[2]); d.rectangle((10,6,14,6),fill=S[5])
    d.polygon([(7,18),(11,18),(9,26),(5,26)],fill=S[2]); d.rectangle((16,18,18,23),fill=S[3])
    return outline(im)
def bomb():
    im,d=new()
    d.ellipse((3,9,24,30),fill=S[1]); d.ellipse((4,10,21,27),fill=S[2]); d.ellipse((6,11,17,22),fill=S[3]); d.rectangle((8,14,10,16),fill=S[6]); d.point((11,13),fill=S[5])
    d.polygon([(16,8),(20,6),(24,10),(21,14)],fill=S[4]); d.line((16,8,20,6),fill=S[5])
    d.line((22,8,24,5),fill=W[3],width=2); d.line((24,5,26,5),fill=W[3],width=2)
    im=outline(im); spark(ImageDraw.Draw(im),28,4); return im
def grenade():
    im,d=new()
    d.ellipse((7,10,24,30),fill=GR[1]); d.ellipse((8,11,20,26),fill=GR[2]); d.ellipse((9,12,14,18),fill=GR[3])
    for y in(16,21,26): d.line((7,y,24,y),fill=GR[0])
    for x in(12,18): d.line((x,11,x,29),fill=GR[0])
    d.rectangle((12,6,19,10),fill=S[4]); d.rectangle((12,6,19,7),fill=S[5])
    d.line((19,5,25,9),fill=S[4],width=2); d.line((25,9,26,17),fill=S[4],width=2)
    d.ellipse((4,3,11,10),outline=G[3]); d.line((5,4,8,3),fill=G[5])
    return outline(im)
def dynamite():
    im,d=new()
    for x,t in((4,10),(18,10),(11,8)):
        d.rectangle((x,t,x+8,29),fill=R_[2]); d.rectangle((x,t,x+1,29),fill=R_[3]); d.rectangle((x+7,t,x+8,29),fill=R_[1]); d.rectangle((x,t,x+8,t+1),fill=R_[4])
    for x in(11,20): d.line((x-1 if x>11 else x,12,x-1 if x>11 else x,29),fill=R_[0])
    d.rectangle((4,17,26,22),fill=S[1]); d.rectangle((4,17,26,17),fill=S[3])
    for x in range(5,26,6): d.polygon([(x+2,18),(x+4,18),(x+2,21),(x,21)],fill=G[3])
    d.line((15,7,16,4),fill=W[3],width=2); d.line((16,4,20,3),fill=W[3],width=2)
    im=outline(im); spark(ImageDraw.Draw(im),23,4); return im
def c4():
    im,d=new()
    d.rectangle((3,9,28,27),fill=hx('d8cba4')); d.rectangle((3,9,28,11),fill=hx('f3e9c8')); d.rectangle((3,25,28,27),fill=hx('a8976b'))
    for x in(7,23): d.rectangle((x,9,x+2,27),fill=S[2])
    d.rectangle((10,13,22,23),fill=S[1]); d.rectangle((11,14,21,18),fill=hx('3a0d10'))
    for x in(12,15,18): d.rectangle((x,15,x+1,17),fill=R_[3])
    d.rectangle((12,20,14,21),fill=GR[2]); d.rectangle((17,20,19,21),fill=R_[2])
    d.line((12,8,14,5),fill=R_[2]); d.line((14,5,18,5),fill=R_[2]); d.line((18,5,20,8),fill=G[3])
    return outline(im)
def arrow_up():
    im,d=new()
    d.polygon([(15,3),(16,3),(28,15),(28,17),(21,17),(21,28),(10,28),(10,17),(3,17),(3,15)],fill=GR[2])
    d.line((15,3,3,15),fill=GR[3],width=2); d.rectangle((10,17,11,28),fill=GR[3]); d.rectangle((20,17,21,28),fill=GR[1]); d.line((22,17,28,17),fill=GR[1]); d.line((10,28,21,28),fill=GR[1])
    return outline(im)
def lock():
    im,d=new()
    d.arc((8,3,23,20),180,360,fill=S[5],width=3); d.rectangle((8,11,10,15),fill=S[5]); d.rectangle((21,11,23,15),fill=S[4])
    d.rectangle((5,14,26,29),fill=G[3]); d.rectangle((5,14,26,15),fill=G[5]); d.rectangle((5,27,26,29),fill=G[1]); d.rectangle((25,15,26,28),fill=G[2])
    d.rectangle((14,18,17,21),fill=OUT); d.rectangle((15,21,16,25),fill=OUT)
    return outline(im)
def close():
    im,d=new()
    for w,c in((7,R_[1]),(5,R_[2])):
        d.line((7,7,24,24),fill=c,width=w); d.line((24,7,7,24),fill=c,width=w)
    d.line((6,7,14,15),fill=R_[4]); d.line((24,6,17,13),fill=R_[4])
    return outline(im)
def back():
    im,d=new()
    d.polygon([(3,15),(14,4),(16,4),(16,11),(28,11),(28,20),(16,20),(16,27),(14,27),(3,16)],fill=G[3])
    d.line((3,15,14,4),fill=G[5],width=2); d.rectangle((16,11,28,12),fill=G[5]); d.rectangle((16,19,28,20),fill=G[1]); d.line((4,17,14,27),fill=G[1],width=2)
    return outline(im)
def coins():
    im=Image.new('RGBA',(32,32)); c=coin(20)
    for x,y in((0,11),(12,12),(6,0)): im.alpha_composite(c,(x,y))
    return im
ICONS=dict(coin=lambda:coin(32),coins=coins,pistol=pistol,rifle=rifle,rocket_launcher=rocket,bomb=bomb,grenade=grenade,dynamite=dynamite,c4=c4,upgrade=arrow_up,lock=lock,close=close,back=back)
if __name__=='__main__':
    s=Image.new('RGBA',(7*134,3*134),hx('8b8f98'))
    for i,(k,f) in enumerate(ICONS.items()): s.alpha_composite(f().resize((128,128),0),(i%7*134,i//7*134))
    s.alpha_composite(coin(40).resize((120,120),0),(6*134,140)); s.alpha_composite(coin(20).resize((60,60),0),(0,300))
    s.save('t.png')
