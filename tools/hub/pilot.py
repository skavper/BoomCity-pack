"""Makes the pilot who stands at the helipad of the Hub and waves, out of the mechanic of Gennie.   usage: python3 tools/hub/pilot.py ../boomcity
Writes server/hub/gennie/hub_pilot/data.json of BoomCity. Afterwards: python3 tools/hub/gennie.py ../boomcity pilot
The suit becomes orange, the cap and the tools go, and a white helmet, sunglasses and a headset come. His clip "wave" lifts the right arm (Hub.java plays it)."""
import base64,colorsys,io,json,os,sys
import numpy as np
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); CITY=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else HERE+'/../../../boomcity'); FROM=CITY+'/server/hub/gennie/'
d=json.load(open(FROM+'hub_mechanic/data.json')); pic=np.array(Image.open(io.BytesIO(base64.b64decode(d['texture'].split(',')[1]))).convert('RGBA')); dice=np.random.default_rng(5)
# ---- the colours: olive gets orange, the gray of the overalls gets dark blue
for y,x in np.argwhere(pic[...,3]>0):
    h,s,v=colorsys.rgb_to_hsv(*pic[y,x,:3]/255)
    if .16<h<.45 and s>.2: h,s,v=.06+(.2-h)*.08,min(.93,s*1.85),min(1,v*1.7)
    elif .5<h<.75 and s<.35: h,s,v=.61,min(1,s*1.8+.1),v*.62
    pic[y,x,:3]=np.round(np.array(colorsys.hsv_to_rgb(h%1,s,v))*255)
# ---- what he does not wear or hold
GONE={'cap_crown','cap_top','cap_brim','goggle_strap','goggle_bridge','goggle_frame','goggle_glass','moustache','brow','bib','bib_pocket','pocket_pencil','rag','screwdriver','grip','wrench_band','wrench_neck','jaw_upper','jaw_lower','wrench_end'}
d['cubes']=[c for c in d['cubes'] if c['name'] not in GONE]; d['bones']=[b for b in d['bones'] if b['name']!='wrench']; HEAD=[b['name'] for b in d['bones']].index('head'); BODY=[b['name'] for b in d['bones']].index('body')
WHITE,RED,BLACK,GRAY,GLASS,ORANGE,YELLOW,LIGHT=(232,234,230),(204,48,40),(30,31,36),(92,97,104),(24,32,44),(240,122,30),(240,186,48),(188,194,200)
at=[0,104,0]
def side(w,h,colour,look):
    """A new place in the picture, 2 pixels for each unit."""
    w,h=max(2,round(w*2)),max(2,round(h*2))
    if at[0]+w>256: at[0]=0; at[1]+=at[2]; at[2]=0
    x,y=at[0],at[1]; assert y+h<=256,'the picture is full'; at[0]+=w; at[2]=max(at[2],h)
    c=np.ones((h,w,3))*colour*(1+dice.normal(size=(h,w,1))*.025)
    if look=='stripe' and w>5: m=w//2; c[:,m-1-(w%2==0):m+1+(w%2==1)]=RED
    if look=='glass': c[:max(1,h//3)]=(64,92,120); c[0,:max(1,w//3)]=(160,196,214)
    if look!='glass' and w>4 and h>4: c[0]*=1.08; c[-1]*=.8; c[:,-1]*=.9
    pic[y:y+h,x:x+w,:3]=np.clip(c,0,255); pic[y:y+h,x:x+w,3]=255; return [x,y,x+w,y+h]
def box(bone,name,lo,hi,colour,look='',turn=(0,0,0)):
    a,b,c=(hi[i]-lo[i] for i in range(3)); s=lambda w,h,l:side(w,h,colour,l); ends=look if look!='stripe' else ''
    d['cubes'].append({'name':name,'bone':bone,'from':list(lo),'to':list(hi),'rotation':list(turn),'pivot':[(lo[i]+hi[i])/2 for i in range(3)],'inflate':0,
        'faces':{'north':s(a,b,look),'south':s(a,b,look),'east':s(c,b,ends),'west':s(c,b,ends),'up':s(a,c,look),'down':s(a,c,ends)}})
# ---- the helmet (the front is -Z): round on top with a red stripe, open at the face, the visor pushed up
box(HEAD,'helmet',(-4.9,29.6,-4.9),(4.9,33,5.1),WHITE,'stripe'); box(HEAD,'helmet_top',(-4.2,32.8,-4),(4.2,34.1,4.3),WHITE,'stripe'); box(HEAD,'helmet_back',(-4.9,25.6,.6),(4.9,29.8,5.2),WHITE,'stripe')
box(HEAD,'visor',(-4.4,30.2,-5.8),(4.4,31.9,-4.7),GLASS,'glass',(-8,0,0)); box(HEAD,'visor_edge',(-4.9,29.5,-5.7),(4.9,30.4,-4.5),BLACK)
for s in(-1,1):
    lo,hi=sorted((s*4.5,s*5.9)); box(HEAD,'headset',(lo,25.6,-1.7),(hi,29.4,1.9),BLACK); lo,hi=sorted((s*5.8,s*6.3)); box(HEAD,'headset_cap',(lo,26.5,-.8),(hi,28.5,1),ORANGE)
    lo,hi=sorted((s*.5,s*4)); box(HEAD,'sunglasses',(lo,26.9,-4.9),(hi,29,-4.1),GLASS,'glass'); lo,hi=sorted((s*3.9,s*4.4)); box(HEAD,'sunglasses_side',(lo,28.1,-4.8),(hi,28.7,-1),BLACK)
box(HEAD,'sunglasses_bridge',(-.7,28.2,-4.8),(.7,28.8,-4.2),BLACK)
box(HEAD,'microphone_arm',(4.6,25.3,-4.9),(5.2,25.9,-.6),BLACK); box(HEAD,'microphone',(2.4,24.9,-5.4),(5.2,25.9,-4.5),BLACK)
box(HEAD,'smile',(-1.5,24.95,-4.25),(1.5,25.55,-3.9),(250,246,238))
# ---- a life vest in yellow with a zip, and a badge
for s in(-1,1): lo,hi=sorted((s*.4,s*3.7)); box(BODY,'vest',(lo,15.2,-3),(hi,23.4,-1.9),YELLOW); box(BODY,'vest_band',(lo,18.2,-3.15),(hi,19.3,-2.5),LIGHT)
box(BODY,'zip',(-.4,15.2,-2.7),(.4,23.2,-1.9),BLACK); box(BODY,'badge',(1.3,20.6,-3.2),(3,21.9,-2.9),ORANGE)
# ---- the wave: the arm goes up to the side, the hand goes back and forth, and then the arm comes down again
up=[[0,0,0,0],[.4,0,0,128]]
for i in range(4): up+=[[.65+.5*i,0,0,162],[.9+.5*i,0,0,126]]
up+=[[2.65,0,0,150],[3.05,0,0,0],[3.1,0,0,0]]
d['clips']=[c for c in d['clips'] if c['name'] in('idle','talk')]
for c in d['clips']: c['bones'].pop('wrench',None)
d['clips'].append({'name':'wave','length':3.1,'loop':False,'smooth':False,'bones':{'arm_right':{'rotation':up},'body':{'rotation':[[0,0,0,0],[.5,0,0,-3],[2.6,0,0,-3],[3.1,0,0,0]]},
    'head':{'rotation':[[0,0,0,0],[.5,-4,0,5],[1.4,-4,0,-3],[2.4,-4,0,5],[3.1,0,0,0]]},'arm_left':{'rotation':[[0,0,0,0],[.5,0,0,-7],[2.6,0,0,-7],[3.1,0,0,0]]}}})
d['name']='hub_pilot'; d['display']='Pilot'; b=io.BytesIO(); Image.fromarray(pic).save(b,'PNG',optimize=True); d['texture']='data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()
os.makedirs(FROM+'hub_pilot',exist_ok=True); json.dump(d,open(FROM+'hub_pilot/data.json','w'),separators=(',',':')); print(len(d['cubes']),'boxes, the picture is full up to',at[1]+at[2],'of 256')
