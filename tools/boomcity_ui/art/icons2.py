from icons import *
def smg():
    im,d=new()
    d.rectangle((7,11,22,16),fill=S[3]); d.rectangle((7,11,22,12),fill=S[5]); d.rectangle((23,13,28,14),fill=S[4]); d.rectangle((26,12,28,15),fill=S[2])
    d.rectangle((2,12,6,13),fill=S[4]); d.rectangle((1,11,2,18),fill=S[3]); d.rectangle((9,9,12,10),fill=S[4]); d.rectangle((19,9,20,10),fill=S[4])
    d.polygon([(8,17),(12,17),(10,24),(7,24)],fill=W[1]); d.rectangle((16,17,19,28),fill=S[2]); d.rectangle((16,17,16,28),fill=S[4]); d.rectangle((16,27,19,28),fill=G[2]); d.rectangle((13,13,17,13),fill=G[3])
    return outline(im)
def shotgun():
    im,d=new()
    d.polygon([(1,17),(9,13),(9,18),(2,24)],fill=W[1]); d.line((1,17,9,13),fill=W[3]); d.rectangle((9,12,15,17),fill=S[3]); d.rectangle((9,12,15,12),fill=S[5])
    d.rectangle((16,11,30,12),fill=S[5]); d.rectangle((16,13,30,14),fill=S[3]); d.rectangle((18,15,25,18),fill=W[2]); d.rectangle((18,15,25,15),fill=W[3])
    for x in(20,23): d.line((x,16,x,18),fill=W[0])
    d.rectangle((11,14,13,15),fill=R_[2]); d.line((10,18,13,20),fill=S[3]); d.line((13,20,14,18),fill=S[3])
    return outline(im)
def sniper():
    im,d=new()
    d.polygon([(1,15),(8,14),(8,19),(1,22)],fill=GR[1]); d.line((1,15,8,14),fill=GR[2]); d.rectangle((8,14,19,18),fill=GR[1]); d.rectangle((8,14,19,14),fill=GR[2])
    d.rectangle((19,15,30,16),fill=S[4]); d.rectangle((19,15,30,15),fill=S[5]); d.rectangle((28,14,30,17),fill=S[2])
    d.rectangle((9,9,18,12),fill=S[2]); d.rectangle((9,9,18,9),fill=S[4]); d.rectangle((8,8,9,13),fill=S[3]); d.rectangle((18,8,19,13),fill=S[3]); d.rectangle((19,9,19,12),fill=hx('54d8ff')); d.rectangle((13,13,14,13),fill=S[3])
    d.polygon([(9,19),(12,19),(10,24),(7,24)],fill=GR[0]); d.rectangle((14,19,17,22),fill=S[3]); d.line((21,17,19,25),fill=S[4]); d.line((22,17,25,25),fill=S[4])
    return outline(im)
def minigun():
    im,d=new()
    d.rectangle((3,10,13,21),fill=S[3]); d.rectangle((3,10,13,11),fill=S[5]); d.rectangle((3,20,13,21),fill=S[2]); d.rectangle((5,13,11,17),fill=G[3]); d.rectangle((5,13,11,13),fill=G[5])
    for y,c in((10,S[5]),(13,S[4]),(16,S[5]),(19,S[3])): d.rectangle((14,y,29,y+1),fill=c)
    for x in(17,26): d.rectangle((x,9,x+2,21),fill=S[2]); d.rectangle((x,9,x+2,9),fill=S[4])
    d.rectangle((6,6,11,7),fill=S[4]); d.rectangle((6,8,7,9),fill=S[4]); d.rectangle((10,8,11,9),fill=S[4])
    d.polygon([(5,22),(12,22),(14,29),(8,29)],fill=G[2])
    for y in(23,25,27): d.line((6+(y-23)//2,y,12+(y-23)//2,y),fill=G[0])
    return outline(im)
def flamethrower():
    im,d=new()
    d.rectangle((2,13,17,18),fill=R_[2]); d.rectangle((2,13,17,14),fill=R_[3]); d.rectangle((2,17,17,18),fill=R_[1]); d.rectangle((5,13,6,18),fill=G[3]); d.rectangle((17,14,23,16),fill=S[4]); d.rectangle((21,13,24,17),fill=S[2])
    d.ellipse((5,19,12,28),fill=S[4]); d.ellipse((6,20,9,25),fill=S[6]); d.polygon([(14,19),(17,19),(17,25),(14,25)],fill=S[2]); d.line((7,11,14,11),fill=S[4],width=2)
    im=outline(im); d=ImageDraw.Draw(im); d.polygon([(25,15),(27,10),(28,13),(31,11),(30,15),(31,19),(28,17),(27,20)],fill=G[2]); d.polygon([(26,15),(28,13),(29,15),(28,17)],fill=G[5]); return im
def molotov():
    im,d=new()
    d.rounded_rectangle((8,14,22,30),3,fill=GR[1]); d.rectangle((9,19,21,29),fill=G[2]); d.rectangle((9,19,21,20),fill=G[4]); d.rectangle((10,16,11,27),fill=GR[3]); d.rectangle((12,9,18,14),fill=GR[1]); d.rectangle((12,9,13,14),fill=GR[3])
    d.rectangle((12,6,18,9),fill=hx('d8cba4')); d.rectangle((17,8,20,12),fill=hx('a8976b')); d.rectangle((12,22,19,26),fill=hx('f3e9c8')); d.rectangle((13,24,18,24),fill=R_[2])
    im=outline(im); d=ImageDraw.Draw(im); d.polygon([(11,6),(12,2),(14,4),(16,0),(18,3),(20,2),(19,6)],fill=G[2]); d.polygon([(13,6),(15,3),(17,6)],fill=G[5]); return im
def landmine():
    im,d=new()
    d.ellipse((2,15,29,28),fill=S[1]); d.ellipse((2,12,29,25),fill=S[3]); d.ellipse((5,13,26,22),fill=S[4]); d.ellipse((10,10,21,18),fill=R_[1]); d.ellipse((10,8,21,16),fill=R_[2]); d.ellipse((12,9,17,12),fill=R_[4])
    for x in(4,12,20,26): d.rectangle((x,22,x+2,24),fill=G[3])
    return outline(im)
def missile():
    im=Image.new('RGBA',(32,32)); d=ImageDraw.Draw(im)
    d.polygon([(10,18),(5,24),(5,28),(10,26)],fill=R_[1]); d.polygon([(21,18),(26,24),(26,28),(21,26)],fill=R_[1])
    d.rectangle((10,9,21,26),fill=S[6]); d.rectangle((10,9,12,26),fill=(255,255,255,255)); d.rectangle((19,9,21,26),fill=S[5]); d.polygon([(10,9),(15,1),(16,1),(21,9)],fill=R_[2]); d.line((10,9,15,1),fill=R_[3],width=2)
    d.rectangle((10,12,21,14),fill=G[3]); d.ellipse((13,16,18,21),fill=S[1]); d.rectangle((14,18,15,18),fill=G[4]); d.rectangle((12,27,19,28),fill=S[2])
    im=outline(im); ImageDraw.Draw(im).polygon([(13,29),(18,29),(16,31),(15,31)],fill=G[3]); return im
def nuke():
    im,d=new()
    d.polygon([(2,9),(8,12),(8,20),(2,23)],fill=S[3]); d.rectangle((2,14,7,17),fill=S[4]); d.ellipse((5,8,29,24),fill=GR[1]); d.ellipse((6,9,27,20),fill=GR[2]); d.arc((7,10,25,20),200,280,fill=GR[3],width=2)
    d.ellipse((12,10,23,21),fill=G[3]); c=(17.5,15.5)
    for a in(270,30,150): d.pieslice((13,11,22,20),a-28,a+28,fill=S[0])
    d.ellipse((16,14,19,17),fill=G[3]); d.rectangle((17,15,18,16),fill=S[0]); d.rectangle((9,10,10,21),fill=GR[0])
    return outline(im)
def sledgehammer():
    im,d=new()
    d.line((5,28,20,13),fill=W[1],width=4); d.line((5,27,19,13),fill=W[3],width=1); d.line((4,28,8,24),fill=R_[2],width=4)
    d.polygon([(12,8),(18,2),(30,14),(24,20)],fill=S[4]); d.polygon([(12,8),(18,2),(20,4),(14,10)],fill=S[3]); d.polygon([(22,18),(28,12),(30,14),(24,20)],fill=S[3])
    d.line((18,2,30,14),fill=S[6],width=1); d.line((19,5,26,12),fill=S[5],width=2); d.line((16,12,20,16),fill=G[3],width=2)
    return outline(im)
ICONS.update(sledgehammer=sledgehammer,smg=smg,shotgun=shotgun,sniper=sniper,minigun=minigun,flamethrower=flamethrower,molotov=molotov,landmine=landmine,missile=missile,nuke=nuke)
