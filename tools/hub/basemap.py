"""Draws the map that stands on the square of the Hub.   usage: python3 tools/hub/basemap.py
The places and colours are the same as in server/hub/hub.py of BoomCity: change both together."""
import json,os
from PIL import Image,ImageDraw,ImageFont
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..'); A=R+'/pack/assets/boomhub/'
S=512; K=7; X0,Z0=74,92; font=lambda n:ImageFont.truetype(R+'/tools/menus/font/Oswald.ttf',n)
im=Image.new('RGB',(S,S),(24,26,31)); d=ImageDraw.Draw(im)
def box(x0,z0,x1,z1,fill,line=None,w=3): d.rectangle([X0+x0*K,Z0+z0*K,X0+x1*K-1,Z0+z1*K-1],fill=fill,outline=line,width=w)
def text(s,x,y,n,fill): d.text((x,y),s,font=font(n),fill=fill,anchor='mm',stroke_width=3,stroke_fill=(16,17,20))
d.rectangle([0,0,S,58],fill=(255,204,31)); d.text((S/2,28),'BASE MAP',font=font(42),fill=(20,20,24),anchor='mm')
d.rectangle([8,66,S-9,Z0-1],fill=(74,76,82)); d.rectangle([8,Z0,S-9,Z0+36*K],fill=(219,200,148)); d.rectangle([8,Z0+36*K,S-9,S-9],fill=(46,110,196))
box(0,0,52,52,(150,136,104),(60,56,48),4); box(21,0,31,52,(66,68,74)); box(0,22,52,30,(66,68,74))
for z in range(1,52,4): box(25.6,z,26.4,z+2,(230,230,230))
d.ellipse([X0+17*K,Z0+17*K,X0+35*K,Z0+35*K],fill=(118,120,124),outline=(255,204,31),width=4)
for n,x0,z0,x1,z1,c in(('VEHICLES',2,2,20,20,(120,214,52)),('HELIPAD',32,2,50,20,(96,184,240)),('REPAIR',2,31,20,41,(255,150,40)),('LAUNCHERS',32,31,50,41,(240,80,66)),('HAMMERS',2,42,20,51,(255,214,50)),('BOMBS',32,42,50,51,(236,110,220))):
    box(x0,z0,x1,z1,tuple(int(v*.42) for v in c),c,4); size=30
    while d.textlength(n,font=font(size))>(x1-x0)*K-16: size-=1
    text(n,X0+(x0+x1)*K/2,Z0+(z0+z1)*K/2-2,size,c)
text('CITY',X0+26*K,78,20,(255,255,255)); d.polygon([(X0+26*K-44,86),(X0+26*K-30,86),(X0+26*K-37,70)],fill=(255,255,255))
text('SEA',X0+26*K,S-22,22,(255,255,255)); text('BEACH',38,Z0+26*K-2,18,(255,255,255)); text('BEACH',S-39,Z0+26*K-2,18,(255,255,255))
x,y=X0+26*K,Z0+26*K; d.ellipse([x-11,y-11,x+11,y+11],fill=(230,40,40),outline=(255,255,255),width=3); text('YOU ARE HERE',x,y+27,19,(255,255,255))
d.rectangle([0,0,S-1,S-1],outline=(20,20,24),width=8)
os.makedirs(A+'textures/item',exist_ok=True); im.quantize(64).save(A+'textures/item/base_map.png',optimize=True)
quad=lambda u:{'uv':u,'texture':'#t'}
json.dump({'textures':{'t':'boomhub:item/base_map','particle':'boomhub:item/base_map'},'elements':[{'from':[0,0,7.9],'to':[16,16,8.1],'faces':{'south':quad([0,0,16,16]),'north':quad([0,0,16,16])}}]},open(A+'models/item/base_map.json','w'))
json.dump({'model':{'type':'model','model':'boomhub:item/base_map'}},open(A+'items/base_map.json','w'))
