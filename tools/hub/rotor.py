"""Makes the sounds of the big helicopter in the film at the start of a match.   usage: python3 tools/hub/rotor.py   (needs numpy and ffmpeg)
All of it is calculated here, nothing is recorded or copied. Arrival.java of BoomVoxels plays it.
cabin, outside, door, chase, ground, walk: one for each picture of the film, in stereo, so they sound the same wherever the player is. Each one is a second
longer than its picture, for a server that is slow for a moment. Their times belong to the ticks in Arrival.java.
rotor: 2 seconds that go around, and leaves: the takeoff. Both have one channel, so they come from where the helicopter is."""
import json,os,subprocess
import numpy as np
R=44100; BEAT=12                      # blades that pass in a second. The model turns 54 degrees a tick and has 4 blades
dice=np.random.default_rng(7); soft=lambda x:(lambda p:p*p*(3-2*p))(np.clip(x,0,1)); db=lambda v:10**(v/20)
def noise(n): return dice.normal(size=n)
def cut(x,lo=None,hi=None,order=4):
    """Only what lies between lo and hi."""
    n=len(x); f=np.fft.rfftfreq(n*2,1/R); g=np.ones(len(f))
    if hi: g/=np.sqrt(1+(f/hi)**order)
    if lo: g*=np.sqrt((f/lo)**order/(1+(f/lo)**order))
    return np.fft.irfft(np.fft.rfft(x,n*2)*g,n*2)[:n]
def even(x): return x/np.sqrt((x**2).mean())
def heli(T,beat=BEAT,thump=0,slap=0,swish=0,rush=0,tail=0,whine=0,hiss=0,pitch=1,pan=0,wide=.35):
    """Two channels. Every part has its loudness in dB, as a number or for every moment. pan: -1 left to 1 right."""
    n=int(T*R); t=np.arange(n)/R; full=lambda v:np.broadcast_to(np.asarray(v,float),n); beat=full(beat)*full(pitch); turns=np.cumsum(beat)/R
    blade=np.floor(turns).astype(int); at=turns-blade; own=np.array([1,.86,.95,.8])[blade%4]*(1+.07*dice.normal(size=blade.max()+1))[blade]
    ms=at/beat*1000; hit=own*np.minimum(1,ms/7)*np.exp(-np.maximum(0,ms-7)/26); crack=own*np.minimum(1,ms/2.5)*np.exp(-np.maximum(0,ms-2.5)/11); air=np.exp(-((at-.5)/.2)**2)
    push=own*np.sin(2*np.pi*np.minimum(1,ms/34))*np.exp(-ms/30)                       # the pressure of a blade
    gust=1+.18*even(cut(noise(n),None,1.3,2))
    out=[]
    for side in(-1,1):
        mine=lambda lo,hi:(lambda a,b:even(a*(1-wide)+b*wide))(shared[lo,hi],cut(noise(n),lo,hi))
        x=full(db(thump))*(1.5*push+.8*hit*mine(45,170))
        x=x+full(db(slap))*(.5*hit*mine(180,650)+.34*crack*mine(700,2400))
        x=x+full(db(swish))*.12*air*own*mine(500,2600)+full(db(rush))*.16*gust*mine(90,700)+full(db(hiss))*.05*mine(2500,8000)
        spin=2*np.pi*np.cumsum(full(pitch)*(1+.002*np.sin(2*np.pi*.7*t+side)))/R
        x=x+full(db(tail))*.07*(np.sin(71*spin)+.6*np.sin(142*spin+1)+.35*np.sin(213*spin+2))*(1+.3*np.sin(2*np.pi*3*t))
        x=x+full(db(whine))*.022*(np.sin(2310*spin+.4*np.sin(2*np.pi*4*t))+.5*np.sin(3475*spin)+.35*np.sin(4620*spin+side)+.25*np.sin(1155*spin))
        out.append(x*np.sqrt(np.clip(1+side*full(pan)*.75,0,2)))
    return np.array(out)
class Same(dict):
    """The noise that both sides hear, or it would have no middle."""
    def __missing__(s,k): s[k]=cut(noise(s.n),*k); return s[k]
def play(T,**k):
    global shared
    shared=Same(); shared.n=int(T*R); return heli(T,**k)
def room(x,long,loud,hi):
    n=int(long*4*R); out=[]
    for c in x:
        e=cut(noise(n)*np.exp(-np.arange(n)/R/long*3),120,hi); e/=np.sqrt((e**2).sum()); m=len(c)+n
        out.append(c+db(loud)*np.fft.irfft(np.fft.rfft(c,m)*np.fft.rfft(e,m),m)[:len(c)])
    return np.array(out)
def echo(x,late,loud,hi): return np.array([c+db(loud)*cut(np.concatenate([np.zeros(int(l*R)),o])[:len(c)],80,hi) for c,o,l in zip(x,x[::-1],(late,late*1.27))])
def add(x,at,s,loud,pan=0):
    i=int(at*R); s=s[:x.shape[1]-i]
    for c,side in((0,-1),(1,1)): x[c,i:i+len(s)]+=s*db(loud)*np.sqrt(1+side*pan*.75)
def ring(freqs,long,T=.4):
    t=np.arange(int(T*R))/R; return sum(np.sin(2*np.pi*f*t+i)*np.exp(-t/long*(1+i*.25))/(1+i*.4) for i,f in enumerate(freqs))
def click(freqs,long=.02):
    s=ring(freqs,long,.2); n=len(s); return s*.5+cut(noise(n)*np.exp(-np.arange(n)/R/.004),900,7000)
def static(T):
    n=int(T*R); x=even(cut(cut(noise(n),500,2600),500,2600)); t=np.arange(n)/R; x=np.tanh(1.6*x*(1+.5*np.sign(np.sin(2*np.pi*23*t)))); return x*np.minimum(1,t/.004)*np.minimum(1,(T-t)/.012)*.3
def ends(x,start=.02,end=.3):
    n=x.shape[1]; a,b=int(start*R),int(end*R); x[:,:a]*=np.sin(np.linspace(0,np.pi/2,a)); x[:,n-b:]*=np.cos(np.linspace(0,np.pi/2,b)); return x
out=os.path.dirname(os.path.abspath(__file__))+'/../../pack/assets/boomhub'; os.makedirs(out+'/sounds/flight',exist_ok=True); every={}
def save(name,x,loud,far=48,**fade):
    """loud: how loud it is on average, in dB. The peaks are pressed together and never clip."""
    x=np.array([cut(c,28,None) for c in np.atleast_2d(x)]); x=x*db(loud)/np.sqrt((x**2).mean()); x=ends(np.tanh(x*1.15)/1.15,**fade); top=np.abs(x).max(); x*=min(1,.89/top)
    subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(R),'-ac',str(len(x)),'-i','-','-map_metadata','-1','-fflags','+bitexact','-flags:a','+bitexact','-c:a','libvorbis','-q:a','4',f'{out}/sounds/flight/{name}.ogg'],input=(x.T*32767).astype('<i2').tobytes(),check=True)
    every['flight.'+name]={'sounds':[{'name':'boomhub:flight/'+name,'attenuation_distance':far}]}; print(f'{name:8} {x.shape[1]/R:.2f} s, {len(x)} channels, average {20*np.log10(np.sqrt((x**2).mean())):.1f} dB, peak {20*np.log10(np.abs(x).max()):.1f} dB')
sec=lambda T:np.arange(int(T*R))/R
# In the cabin: deep and dull, with the turbine over the roof. Belts click, and the radio opens and closes.
T=5.2; t=sec(T); x=play(T,thump=2,slap=-11,swish=-16,rush=-1+2*soft(t/4),tail=-6,whine=1,hiss=-10,wide=.25); x=room(x,.09,-7,2200)
rattle=even(cut(noise(len(t)),1500,5200))*np.exp(-((t*BEAT)%1)*14); add(x,0,rattle*.05,0,.5)
for a,f,p in((.55,(1900,3150,4700),-.7),(.68,(2300,3900,5600),-.7),(1.5,(1750,2900,4300),.6),(1.62,(2150,3600,5200),.6)): add(x,a,click(f),-7,p)
add(x,2.15,static(.16),-10,.2); add(x,2.32,ring((1250,),.05,.12),-19,.2); add(x,3.3,static(.09),-11,.2)
save('cabin',x,-17,start=.5)
# From outside: it comes past close by, with the houses as an echo. The blades are the loudest here.
T=6.6; t=sec(T); s=soft(t/5.6); near=-3+5*np.exp(-((t-2.6)/1.7)**2); x=play(T,thump=near,slap=near+1,swish=near-3,rush=near-5,tail=near-3,whine=near-4+2*(1-s),hiss=near-5,pitch=1.035-.06*s,pan=-.55+1.1*s,wide=.4)
save('outside',echo(x,.17,-13,1500),-14.5)
# Out of the open door: the wind takes over, in gusts.
T=5; t=sec(T); x=play(T,thump=1,slap=-4,swish=-6,rush=5,tail=-6,whine=-5,hiss=0,wide=.6)
for c in x: g=even(cut(noise(len(t)),None,2.2,2)); c+=.2*even(cut(noise(len(t)),220,1500))*np.exp(.4*g)*(1-.35*soft((t-2.8)/1.2))+.07*even(cut(noise(len(t)),1800,5000))*np.exp(.6*np.roll(g,2000))
save('door',x,-15.5)
# Behind it: the exhaust and the tail rotor. It brakes, so the blades slap more and more.
T=6.3; t=sec(T); s=soft(t/5.3); x=play(T,thump=-1+3*s,slap=-5+7*s,swish=-4,rush=-1,tail=2,whine=-3-2*s,hiss=1-3*s,pitch=.985,pan=.3-.3*s,wide=.4); x=echo(x,.14,-14,1300)
save('chase',x,-15)
# From the ground: first far and dull, then right over the camera. The wheels touch at DOWN, and then the turbine lets go.
T=6.3; DOWN=4.4; t=sec(T); s=soft(t/3.9); slow=soft((t-DOWN)/1.5); x=play(T,thump=-7+9*s-3*slow,slap=-17+18*s-7*slow,swish=-15+13*s-3*slow,rush=-14+15*s-4*slow,tail=-10+8*s-2*slow,whine=-15+13*s+slow,hiss=-19+18*s-3*slow,pitch=1.02-.03*s-.05*slow,pan=.25*(1-s),wide=.3); x=echo(x,.11,-11,1400)
for c in x: c+=.16*even(cut(noise(len(t)),700,3800))*soft((t-1.8)/2.4)*(1-.6*slow)                             # dust and air over the ground
k=sec(.7); fall=np.sin(2*np.pi*np.cumsum(34+48*np.exp(-k/.05))/R)*np.exp(-k/.14); hard=even(cut(noise(len(k)),70,420))*np.exp(-k/.06)
add(x,DOWN,fall*1.6+hard*.5,0); add(x,DOWN+.02,ring((310,487,742,1130),.07,.5),-13,-.3); add(x,DOWN+.16,fall*.7+hard*.3,-2,.3); add(x,DOWN+.19,ring((365,590,880),.06,.5),-17,.4)
sq=sec(.32); add(x,DOWN+.07,np.sin(2*np.pi*np.cumsum(620+260*np.sin(np.pi*sq/.32))/R)*np.sin(np.pi*sq/.32)**2,-25,.2)      # the springs
save('ground',x,-15.5,start=.05)
# Everybody gets out: it stands there with turning blades, and it becomes quiet enough for the steps.
T=6.6; t=sec(T); s=soft(t/3.5); x=play(T,thump=-2-3*s,slap=-8-4*s,swish=-3-2*s,rush=-4-3*s,tail=-6-3*s,whine=1-2*s,hiss=-3-3*s,pitch=.94,pan=-.25+.2*s,wide=.45); x=echo(x,.12,-13,1400); add(x,.12,click((880,1420,2300),.05),-8,-.3)
save('walk',x*db(-3*soft((t-3.6)/1.6)),-18,end=1.2)
one=lambda x:x.mean(0)
# 40 ticks that go around: 24 whole blades, and the end lies over the start of the next one.
T=2.12; x=play(T,thump=0,slap=0,swish=-3,rush=-4,tail=-3,whine=-3,hiss=-4,wide=0); save('rotor',one(x),-15,start=.12,end=.12)
# It takes off, 10 ticks after the start, and flies away over the sea.
T=8.2; t=sec(T); up=soft((t-.3)/1.2); far=soft((t-3)/5); x=play(T,thump=-4+7*up-9*far,slap=-9+12*up-21*far,swish=-5+3*up-18*far,rush=-6+4*up-14*far,tail=-6+4*up-13*far,whine=0+2*up-20*far,hiss=-4+3*up-24*far,pitch=.94+.08*up-.05*far,wide=0)
save('leaves',one(x)*(1-soft((t-6)/2.2)),-16,start=.25)
# ---- for the ride home, see Ride.java: it needs some of its own, and takes door and chase from above
# It comes: far and dull over the houses, and after two seconds it is over the camera.
T=3.6; t=sec(T); s=soft(t/2.1); x=play(T,thump=-8+10*s,slap=-16+17*s,swish=-14+13*s,rush=-13+13*s,tail=-7+6*s,whine=-14+11*s,hiss=-18+16*s,pitch=1.05-.06*s,pan=.3*(1-s),wide=.35); save('near',echo(x,.15,-11,1400),-15.5,start=.15)
# It stands in the air over the one on the rope: the longest rope takes about six seconds.
T=7.4; t=sec(T); x=play(T,thump=-1,slap=-4,swish=-3,rush=-3,tail=-4,whine=-4,hiss=-3,pan=.15*np.sin(t*.7),wide=.45)
for c in x: c+=.1*even(cut(noise(len(t)),500,3200))*np.exp(.4*even(cut(noise(len(t)),None,1.6,2)))      # its wind on the ground
save('hover',echo(x,.12,-12,1500),-16,end=.8)
# The winch: an electric motor with its gears, and the rope that runs over the wheel. It comes from the helicopter and starts again after 36 ticks.
T=1.95; t=sec(T); up=np.minimum(1,t/.18); spin=2*np.pi*np.cumsum(.7+.3*up)/R; hum=np.sin(186*spin+.5*np.sin(23*spin))+.6*np.sin(372*spin)+.45*np.sin(558*spin+.6*np.sin(31*spin))+.25*np.sin(1116*spin)
teeth=((31*spin/2/np.pi)%1); x=.2*hum+.26*even(cut(noise(len(t)),900,4200))*np.exp(-teeth*7)+.07*even(cut(noise(len(t)),2500,7000)); save('winch',x,-19,far=40,start=.06,end=.16)
# The hook snaps shut around the ring.
x=np.zeros((1,int(.5*R))); k=x[0]; 
for a,f,l in((0,(1650,2830,4210,6100),1),(.07,(2240,3710,5480),.75),(.1,(940,1510),.35)): c=click(f,.035)*l; i=int(a*R); k[i:i+len(c)]+=c[:len(k)-i]
save('clip',x,-20,far=24,start=.001,end=.1)
open(out+'/sounds.json','w').write(json.dumps(every,separators=(',',':'))+'\n')
