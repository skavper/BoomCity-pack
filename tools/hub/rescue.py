"""Makes the winch, the hook, the rope, the harness and the crew of the helicopter that brings a player home.   usage: python3 tools/hub/rescue.py ../boomcity
Writes server/hub/gennie/hub_rescue/data.json of BoomCity, in the format of the models that Gennie makes. Afterwards: python3 tools/hub/gennie.py ../boomcity rescue
Here x goes to the left, y up and z to the nose, and 16 units are 1 block, counted from the middle between the wheels of hub_transport. The places belong to
Flight.java of BoomVoxels: the rope leaves the winch at REACH and WINCH, the hook holds at HOOK under its end, and the ring of the harness is at FRONT and CHEST.
The winch and its operator are for the left side. Turned around by half they fit the right side, so the winch is the same to the front and to the back.
hook, strop, cable and harness stand around 0: the end of the rope, or the place where somebody sits."""
import base64,io,json,math,os,sys
import numpy as np
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); CITY=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else HERE+'/../../../boomcity'); OUT=CITY+'/server/hub/gennie/hub_rescue'
SIDE=512; dice=np.random.default_rng(11); pic=np.zeros((SIDE,SIDE,4),np.uint8); BONES=['hoist','drum','hook','cable','strop','harness','pilots','operator']; cubes=[]; spots=[]
REACH,WINCH,FRONT,CHEST,HOOK=2.62*16,3.36*16,.36*16,.52*16,.42*16
GREEN,DARK,STEEL,LIGHT,YELLOW,BLACK,ORANGE,WHITE,SUIT,VEST,SKIN,GLOVE,VISOR,LAMP,RED,GRAY=(74,82,62),(44,48,52),(128,134,142),(186,192,198),(226,166,34),(26,27,30),(232,98,28),(226,228,222),(82,88,62),(58,62,48),(206,150,112),(48,44,40),(28,44,52),(255,244,206),(206,44,34),(92,97,104)
def paint(w,h,colour,look,dense):
    c=np.ones((h,w,3))*np.array(colour,float); y,x=np.mgrid[:h,:w]; c*=1+dice.normal(size=(h,w,1))*.025
    if look=='hazard': c[((x+y)//max(2,round(2.2*dense))%2)==1]=BLACK
    if look=='strand': c*=(.62+.5*(((x*1.0+y*.9)%5)/5))[...,None]                       # twisted wires
    if look=='wound': c*=np.where(y%3==0,.55,np.where(y%3==1,1.1,.9))[...,None]           # the rope on the drum
    if look=='strap': c[:, :1]*=.72; c[:,-1:]*=.72; c*=np.where((y%4==0)&(x%3==1),1.18,1)[...,None]
    if look=='shine' and h>=5: c[h//2-1:h//2+1]=(232,236,228)                             # a band that reflects
    if look=='ribs': c*=np.where(x%4==0,.6,1)[...,None]
    if look=='lens': c*=(1.08-.3*np.hypot(x-(w-1)/2,y-(h-1)/2)/max(1,w/2))[...,None]
    if look in('','shine') and w>4 and h>4: c[0]*=1.16; c[-1]*=.8; c[:,0]*=1.08; c[:,-1]*=.88
    if look=='bolts' and w>7 and h>7:
        for a in(1,w-3):
            for b in(1,h-3): c[b:b+2,a:a+2]=np.array(colour)*1.5
    return np.clip(c,0,255).astype(np.uint8)
def box(bone,kind,lo,hi,colour,look='',turn=(0,0,0),pivot=None,dense=2,faces=None):
    """kind: what it is made of, see MADE in pbr.py. look: a name, or one for each of sides, ends and caps."""
    lo,hi=np.minimum(lo,hi).astype(float),np.maximum(lo,hi).astype(float); cubes.append([bone,kind,lo,hi,np.array(pivot if pivot is not None else(lo+hi)/2,float),turn,colour,look,dense,faces or{}])
def beam(bone,kind,a,b,wide,colour,look='',dense=2,deep=None):
    """A bar from a to b, wide to both sides of it."""
    a,b=np.array(a,float),np.array(b,float); d=b-a; n=np.linalg.norm(d); m=(a+b)/2; deep=deep or wide
    # Around x and then around z, so that y points along d.
    rx=math.degrees(math.asin(d[2]/n)); rz=math.degrees(math.atan2(-d[0],d[1])); box(bone,kind,m-(wide/2,n/2,deep/2),m+(wide/2,n/2,deep/2),colour,look,(rx,0,rz),m,dense)
def tube(bone,kind,middle,r,half,colour,look='',axis=2,sides=4,dense=2):
    """Round, out of boxes that are turned against each other."""
    w=r*math.tan(math.pi/(2*sides)); m=np.array(middle,float)
    for i in range(sides):
        h=np.array([w,r,half-.01*i]) if axis==2 else np.array([half-.01*i,r,w]) if axis==0 else np.array([w,half-.01*i,r]); t=[0,0,0]; t[axis]=180/sides*i; box(bone,kind,m-h,m+h,colour,look,tuple(t),m,dense)
# ---- the winch: a foot on the edge of the roof, the drum between two plates, and an arm with the wheel that the rope runs over
W=np.array([REACH-2.3,WINCH+1.6,0]); D=np.array([26.5,59.5,0])
box('hoist','steel',(19,54.2,-7.5),(29,55.6,7.5),GRAY,'bolts')
for z in(-1,1):
    box('hoist','paint',(22.5,55.4,z*5.2),(30,63,z*6.4),GREEN,'bolts'); box('hoist','steel',(24.6,57.6,z*6.4),(28.4,61.4,z*7),STEEL,'bolts'); tube('hoist','steel',(26.5,59.5,z*7.1),1.1,.5,LIGHT)
    beam('hoist','paint',(29,58.4,z*2.3),(W[0],W[1]+.2,z*2.3),1.7,GREEN); beam('hoist','steel',(27.6,55,z*2.3),(36,56.6,z*2.3),1,STEEL); box('hoist','paint',(W[0]-3.4,W[1]-2,z*1),(W[0]+3,W[1]+2.9,z*1.7),YELLOW,'hazard')
    box('hoist','rubber',(35.3,53.1,z*2.6),(38,55.4,z*5.2),BLACK); box('hoist','glow',(35.7,52.8,z*2.9),(37.6,53.2,z*4.9),LAMP,'lens')                       # lamps that shine down on the one on the rope
for x in(31.5,34.2): box('hoist','steel',(x,57.1,-2.4),(x+.9,58.1,2.4),STEEL)
box('hoist','steel',(22.4,62.4,-5.4),(29.4,63.4,5.4),GRAY,'ribs'); box('hoist','paint',(18.6,55.4,-4.4),(22.6,61,4.4),DARK,'ribs'); box('hoist','glow',(18.4,58.6,-.8),(18.8,59.6,.8),RED)
tube('hoist','steel',W,2.25,.6,LIGHT); tube('hoist','steel',W,.8,1.9,DARK)
beam('hoist','steel',(D[0]+1,D[1]+2.9,0),(W[0],W[1]+2.3,0),.75,STEEL,'strand',4); box('hoist','steel',(REACH-.9,WINCH-.2,-.9),(REACH+.9,WINCH+1,.9),DARK)      # where the rope comes out
beam('hoist','rubber',(20,56,5.6),(17.5,51.5,5.6),.7,BLACK); beam('hoist','rubber',(20,56,-5.6),(17.5,51.5,-5.6),.7,BLACK)
# ---- the drum
tube('drum','steel',D,3.1,4.2,STEEL,'wound',sides=4,dense=3)
for z in(-4.6,4.6): tube('drum','steel',D+(0,0,z),4,.4,LIGHT,sides=4); box('drum','paint',D+(2.2,-.5,z-.5),D+(3.6,.5,z+.5),YELLOW)
# ---- the end of the rope: a sleeve, a weight with a bumper, and a hook with a latch
tube('hook','steel',(0,-.9,0),.75,.9,LIGHT,axis=1,sides=2); tube('hook','rubber',(0,-2.9,0),1.75,1.1,YELLOW,axis=1); tube('hook','rubber',(0,-2.9,0),1.85,.35,BLACK,axis=1); tube('hook','steel',(0,-4.3,0),.7,.5,DARK,axis=1,sides=2)
for lo,hi in(((-.5,-5.1,-1.5),(.5,-4.6,.6)),((-.5,-6.9,-1.9),(.5,-4.8,-1.1)),((-.5,-7.6,-1.5),(.5,-HOOK,1.3)),((-.5,-7.2,1),(.5,-5.7,1.7))): box('hook','steel',lo,hi,LIGHT)
beam('hook','steel',(0,-5,.4),(0,-5.9,1.2),.35,RED)
# ---- the rope, 44 units long. The plugin hangs some of them under each other and makes them as long as it needs them
for t in(0,45): box('cable','steel',(-.42,-44,-.42),(.42,0,.42),(150,155,160),'strand',(0,t,0),(0,-22,0),dense=5,faces={'up':None,'down':None})
# ---- the harness without somebody in it, which hangs in the hook
for x in(-1,1): beam('strop','fabric',(x*.3,-HOOK+.1,0),(x*2.3,-13,0),1.5,ORANGE,'strap',deep=.5); beam('strop','fabric',(x*2.3,-12.9,0),(x*1.2,-17.5,0),1.5,ORANGE,'strap',deep=.5)
box('strop','fabric',(-1.9,-18.2,-.3),(1.9,-16.9,.3),ORANGE,'strap'); box('strop','steel',(-1,-HOOK-.6,-.35),(1,-HOOK+.1,.35),LIGHT); box('strop','fabric',(-2.9,-13.6,-.7),(2.9,-11.6,.7),ORANGE,'shine')
# ---- the harness on somebody: a band around the chest, a belt, straps over the shoulders, and all of them meet in the ring
for z in(-2.45,2.45): box('harness','fabric',(-4.35,7,z-.3),(4.35,10,z+.3),ORANGE,'shine'); box('harness','fabric',(-4.25,1.9,z-.25),(4.25,3.6,z+.25),DARK,'strap')
for x in(-1,1):
    box('harness','fabric',(x*4.1,7,-2.7),(x*4.5,10,2.7),ORANGE,'shine'); box('harness','fabric',(x*4,1.9,-2.6),(x*4.4,3.6,2.6),DARK,'strap')
    for z in(-2.5,2.5): box('harness','fabric',(x*1.7,3.4,z-.22),(x*3.3,13.1,z+.22),ORANGE,'strap')
    box('harness','fabric',(x*1.7,12.75,-2.7),(x*3.3,13.2,2.7),ORANGE,'strap'); box('harness','steel',(x*1.9,5.2,2.6),(x*3.1,6.2,3),LIGHT)
    beam('harness','fabric',(x*3.4,8.6,2.7),(x*.3,CHEST-.2,FRONT-.1),.9,ORANGE,'strap',deep=.45); beam('harness','fabric',(x*2.5,12.4,2.7),(x*.3,CHEST+.2,FRONT-.1),.9,ORANGE,'strap',deep=.45); beam('harness','fabric',(x*2.2,3.2,2.6),(x*.3,CHEST-.9,FRONT-.2),.9,DARK,'strap',deep=.45)
for lo,hi in(((-1.1,CHEST-.35,FRONT-.35),(1.1,CHEST+.15,FRONT+.35)),((-1.1,CHEST-2,FRONT-.35),(1.1,CHEST-1.5,FRONT+.35)),((-1.35,CHEST-1.8,FRONT-.35),(-.85,CHEST,FRONT+.35)),((.85,CHEST-1.8,FRONT-.35),(1.35,CHEST,FRONT+.35))): box('harness','steel',lo,hi,LIGHT)
# ---- the crew
def head(bone,at,face):
    """A helmet with a visor and a microphone. face: 0 looks ahead, 90 to the left."""
    at=np.array(at,float); a=math.radians(face); go=lambda s,u,f:at+(f*math.sin(a)+s*math.cos(a),u,f*math.cos(a)-s*math.sin(a)); q=face%180==90
    def part(kind,s,u,f,w,h,d,colour,look=''): m=go(s,u,f); half=np.array((d,h,w) if q else(w,h,d))/2; box(bone,kind,m-half,m+half,colour,look)
    part('skin',0,3.2,0,6,6,6,SKIN); part('paint',0,6,-.3,7.4,3.6,7.2,WHITE,'shine'); part('paint',0,3.6,-2.4,7.2,5,3,WHITE)
    for s in(-3.5,3.5): part('rubber',s,3.4,-.2,1.2,3.4,3.2,BLACK); part('paint',s*1.16,3.4,-.2,.5,1.6,1.6,ORANGE)
    part('glass',0,4.5,3.1,6.6,2.3,.7,VISOR); part('steel',0,5.8,3.2,7,.6,1,DARK); part('rubber',-1.8,1.2,3.3,3.4,.5,.5,BLACK); part('rubber',-.2,1.2,3.6,1,.9,.7,BLACK); part('skin',0,3.1,3.3,1.1,1.5,.7,SKIN)
for x in(-12,12):
    box('pilots','fabric',(x-4,22.5,55),(x+4,33.5,59.4),SUIT); box('pilots','fabric',(x-3.6,24,59),(x+3.6,32.6,60.2),VEST,'strap'); head('pilots',(x,33.6,57.4),0)
    for s in(-1,1): beam('pilots','fabric',(x+s*5,32.4,57.4),(x+s*5,26.4,60.5),3,SUIT); beam('pilots','fabric',(x+s*5,26.8,60),(x+s*2.6,26,66),2.7,SUIT); box('pilots','fabric',(x+s*2.6-1.4,24.9,65.4),(x+s*2.6+1.4,27.6,68),GLOVE)
# The operator stands in the door behind the winch, one hand on the rope of the one who comes, the other on the control.
X,Z,F=15.5,-15.5,14.1
for s in(-1,1): box('operator','rubber',(X-2.6,F,Z+s*2.2-1.9),(X+3,F+3,Z+s*2.2+1.9),BLACK); box('operator','fabric',(X-2.1,F+3,Z+s*2.2-1.9),(X+2,F+12,Z+s*2.2+1.9),SUIT); box('operator','fabric',(X+1.8,F+6,Z+s*2.2-1.3),(X+2.5,F+8.6,Z+s*2.2+1.3),VEST)
box('operator','fabric',(X-2.2,F+12,Z-4),(X+2.2,F+22.6,Z+4),SUIT); box('operator','fabric',(X-2.7,F+13.6,Z-4.3),(X+2.8,F+21.6,Z+4.3),VEST,'strap'); box('operator','fabric',(X-2.5,F+11.4,Z-4.2),(X+2.5,F+13,Z+4.2),BLACK,'strap')
for z in(-2.4,.2): box('operator','fabric',(X+2.6,F+14.6,Z+z),(X+3.7,F+17.4,Z+z+2.2),VEST)
box('operator','fabric',(X+2.7,F+19,Z-3),(X+3,F+20.4,Z+3),ORANGE,'shine'); head('operator',(X,F+22.6,Z),90)
beam('operator','fabric',(X,F+20.6,Z+5.2),(X+5.6,F+17.4,Z+7),3.2,SUIT); beam('operator','fabric',(X+5,F+17.4,Z+6.9),(X+10.4,F+19.4,Z+9.6),2.9,SUIT); box('operator','fabric',(X+9.6,F+18.2,Z+8.4),(X+12.4,F+21,Z+11),GLOVE)
beam('operator','fabric',(X,F+20.6,Z-5.2),(X+1.6,F+14.8,Z-5.4),3.2,SUIT); beam('operator','fabric',(X+1.3,F+15,Z-5.2),(X+5.4,F+14.6,Z-3),2.9,SUIT); box('operator','fabric',(X+4.6,F+13.4,Z-4.4),(X+7,F+16,Z-1.8),GLOVE)
box('operator','rubber',(X+5,F+15.6,Z-4),(X+6.6,F+18.2,Z-2.2),YELLOW,'hazard'); beam('operator','rubber',(X+5.4,F+14,Z-3.2),(X+3.6,F+4,Z-4.4),.6,BLACK)
beam('operator','fabric',(X-2.6,F+13,Z),(X-9,F+4,Z-1),.8,ORANGE,'strap',deep=.4)                                                                          # tied to the floor
# ---- the picture: every side gets its own place, the tall ones first
want=[]
for i,(bone,kind,lo,hi,pivot,turn,colour,look,dense,faces) in enumerate(cubes):
    s=hi-lo
    for side,(a,b) in{'north':(0,1),'south':(0,1),'east':(2,1),'west':(2,1),'up':(0,2),'down':(0,2)}.items():
        if side not in faces: want.append((max(2,round(s[b]*dense)),max(2,round(s[a]*dense)),i,side))
want.sort(reverse=True); x=y=row=0; where={}
for h,w,i,side in want:
    if x+w>SIDE: x=0; y+=row; row=0
    assert y+h<=SIDE,'the picture is full'
    row=max(row,h); c=cubes[i]; pic[y:y+h,x:x+w,:3]=paint(w,h,c[6],c[7],c[8]); pic[y:y+h,x:x+w,3]=255; where[i,side]=[x,y,x+w,y+h]; x+=w
out=[]
for i,(bone,kind,lo,hi,pivot,turn,colour,look,dense,faces) in enumerate(cubes):
    f=lambda v:round(float(v),4)+0.; out.append({'name':f'{kind}_{bone}_{i}','bone':BONES.index(bone),'from':[f(-hi[0]),f(lo[1]),f(-hi[2])],'to':[f(-lo[0]),f(hi[1]),f(-lo[2])],'rotation':[f(-turn[0]),f(turn[1]),f(-turn[2])],'pivot':[f(-pivot[0]),f(pivot[1]),f(-pivot[2])],'inflate':0,
        'faces':{s:where.get((i,s)) for s in('north','south','east','west','up','down')}})
b=io.BytesIO(); Image.fromarray(pic).save(b,'PNG',optimize=True); os.makedirs(OUT,exist_ok=True)
json.dump({'name':'hub_rescue','bones':[{'name':n,'parent':-1,'pivot':[0,0,0]} for n in BONES],'cubes':out,'clips':[],'texture':'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()},open(OUT+'/data.json','w'),separators=(',',':'))
print(len(out),'boxes, the picture is full up to',y+row,'of',SIDE)
