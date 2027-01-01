"""Makes the font of the card "WELL DONE!" (boomcity:card) and its sounds.   usage: python3 tools/card/make.py   (needs numpy, and ffmpeg for the sounds)
The shaders card.vsh.glsl and card.fsh.glsl go in with tools/map/make.py and tools/citymenu/make.py. Card.java in BoomVoxels sends it."""
import json,os,sys
HERE=os.path.dirname(os.path.abspath(__file__)); A=f'{HERE}/../../pack/assets/boomcity'; LOW=10000
ROWS=['\0'*16]*2+[''.join(chr(16*r+c) for c in range(16)) for r in range(2,8)]+['\0'*16]*8      # Minecraft's own letters
def main():
    # All of it in one font: then it is one picture for the game, and it draws the letters after what is behind them. The big letters are 0xE100 later.
    space={chr(0xF100+i):-(1<<i) for i in range(12)}|{chr(0xF200+i):1<<i for i in range(12)}|{' ':4,chr(0xE120):8}
    big=[''.join('\0' if c=='\0' else chr(0xE100+ord(c)) for c in r) for r in ROWS]
    json.dump({'providers':[{'type':'space','advances':space},{'type':'bitmap','file':'boomcity:font/map/dot.png','height':1,'ascent':7-LOW*20,'chars':['\ue000']}]+
        [{'type':'bitmap','file':'minecraft:font/ascii.png','height':8*k,'ascent':7-LOW*(20+k),'chars':r} for k,r in((1,ROWS),(2,big))]},open(f'{A}/font/card.json','w'),separators=(',',':'))
    sounds()
RATE=44100
def sounds():
    import numpy as np,subprocess,tempfile,wave
    rnd=np.random.default_rng(7); T=lambda sec: np.arange(int(sec*RATE))/RATE
    hz=lambda n: 440*2**((n-69)/12)
    def env(t,a,d): return np.minimum(t/a,1)*np.exp(-np.maximum(t-a,0)/d)
    def low(x,cut):                                             # a soft filter
        f=np.fft.rfft(x); w=np.fft.rfftfreq(len(x),1/RATE); return np.fft.irfft(f/(1+(w/cut)**4)**.5,len(x))
    def high(x,cut):
        f=np.fft.rfft(x); w=np.fft.rfftfreq(len(x),1/RATE); return np.fft.irfft(f*(1-1/(1+(w/cut)**4)**.5),len(x))
    def brass(n,sec,hold):
        t=T(sec); f=hz(n)*(1-.012*np.exp(-t/.03)+.004*np.sin(2*np.pi*5.5*t)*np.clip((t-.25)*3,0,1)); ph=2*np.pi*np.cumsum(f)/RATE
        e=np.minimum(t/.022,1)*np.where(t<hold,.78+.22*np.exp(-t/.12),.78*np.exp(-(t-hold)/.16)); bright=1.2+2.3*e*np.exp(-t/.7)
        return sum(np.sin(k*ph)*e*np.exp(-(k-1)/bright/1.6) for k in range(1,15))*.3
    def bell(n,sec,d=.8):
        t=T(sec); f=hz(n); return sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t/(d*q)) for r,a,q in((1,1,1),(2,.5,.6),(3.01,.25,.35),(4.2,.18,.2),(5.43,.1,.12)))*np.minimum(t/.002,1)*.35
    def string(n,sec,a,hold):
        t=T(sec); f=hz(n); x=0
        for d in(-.006,-.002,.003,.007):
            ph=f*(1+d)*t+rnd.random(); x=x+sum(np.sin(2*np.pi*k*ph)/k for k in range(1,9))
        return x*.09*np.minimum(t/a,1)*np.where(t<hold,1,np.exp(-(t-hold)/.35))
    def boom(sec,f0,f1,d):
        t=T(sec); f=f1+(f0-f1)*np.exp(-t/.05); return np.sin(2*np.pi*np.cumsum(f)/RATE)*np.exp(-t/d)*np.minimum(t/.002,1)
    def noise(sec,d,a=.001): t=T(sec); return rnd.standard_normal(len(t))*env(t,a,d)
    def mix(sec,parts):
        out=np.zeros((2,int(sec*RATE)))
        for at,pan,vol,x in parts:
            i=int(at*RATE); x=x[:max(0,out.shape[1]-i)]
            out[0,i:i+len(x)]+=x*vol*np.cos((pan+1)*np.pi/4); out[1,i:i+len(x)]+=x*vol*np.sin((pan+1)*np.pi/4)
        return out
    def room(x,much,d):
        n=x.shape[1]; m=int(d*2.5*RATE); size=1<<int(np.ceil(np.log2(n+m))); wet=[]
        for c in x:
            tail=low(rnd.standard_normal(m),5200)*np.exp(-np.arange(m)/RATE/d); tail[:int(.012*RATE)]=0; tail/=np.sqrt((tail**2).sum())
            wet.append(np.fft.irfft(np.fft.rfft(c,size)*np.fft.rfft(tail,size),size)[:n])
        return x+much*np.array(wet)
    def save(name,x,fade=.5):
        n=int(fade*RATE); x=x.copy(); x[:,-n:]*=np.linspace(1,0,n)**2; x=np.tanh(x/np.abs(x).max()*1.5); x*=.84/np.abs(x).max()
        os.makedirs(f'{A}/sounds/card',exist_ok=True)
        with tempfile.NamedTemporaryFile(suffix='.wav') as f:
            with wave.open(f.name,'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(RATE); w.writeframes((x.T*32767).astype('<i2').tobytes())
            subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f.name,'-map_metadata','-1','-fflags','+bitexact','-flags:a','+bitexact','-c:a','libvorbis','-q:a','4',f'{A}/sounds/card/{name}.ogg'],check=True)
    # 1: trumpets, ta ta ta taaa, and a cymbal
    p=[]
    for at,hold,notes in((.10,.08,(60,64,67)),(.24,.08,(60,64,67)),(.38,.08,(62,65,71)),(.56,1.15,(60,67,72,76,79))):
        for i,n in enumerate(notes): p.append((at,(-.5,.5,-.15,.2,0)[i],.5,brass(n,hold+.9,hold)))
        p.append((at,0,.55 if at>.5 else .28,boom(.9,120,65 if at>.5 else 82,.28 if at>.5 else .12)))
    p+=[(.56,.3,.16,high(noise(1.9,.55),4500)),(.56,-.3,.5,brass(48,1.9,1.1))]+[(.95+.07*i,.5-.16*i,.22,bell(n,1.2,.35)) for i,n in enumerate((84,88,91,96,100,103))]
    save('gold',room(mix(3.0,p),.38,.45))
    # 2: three stars, every one higher, then a warm chord and glitter
    p=[(at,pan,.8,bell(n,1.6,.5)) for at,pan,ns in((.15,-.5,(72,76)),(.35,0,(76,79)),(.55,.5,(79,84,88))) for n in ns]+[(at,pan,.14,high(noise(.25,.05),6000)) for at,pan in((.15,-.5),(.35,0),(.55,.5))]
    p+=[(.72,pan,.5,string(n,2.3,.10,1.25)) for n,pan in((48,0),(55,-.4),(60,.4),(64,-.2),(67,.2),(74,0))]+[(.80+.085*i,-.7+.14*i,.34,bell(n,1.1,.30)) for i,n in enumerate((72,76,79,84,88,91,96,100,103,108))]
    save('stars',room(mix(3.1,p),.42,.5))
    # 3: an explosion, a hard chord of low horns and strings, and a drum under it
    p=[(0,0,1.5,boom(1.6,170,36,.5)),(0,0,.55,low(noise(1.6,.35),900)),(0,.1,.22,high(noise(1.2,.16),2500)),(.02,-.5,.10,high(noise(1.9,.6),5000))]
    for at,hold,notes in((.34,.10,(36,48,55,60)),(.50,.10,(39,51,58,63)),(.66,1.1,(41,53,60,65,69,72))):
        for i,n in enumerate(notes): p+=[(at,(-.4,.4,0,-.2,.2,0)[i],.42,brass(n,hold+1.0,hold)),(at,(.4,-.4,.2,0,-.2,.1)[i],.30,string(n+12,hold+1.0,.02,hold))]
        p.append((at,0,.9 if at>.6 else .6,boom(1.0,110,48,.3)))
    p.append((.66,0,.15,high(noise(1.8,.5),4200)))
    save('blast',room(mix(3.0,p),.36,.5))
    f=f'{A}/sounds.json'; s=json.load(open(f))
    for n in('gold','stars','blast'): s[f'card.{n}']={'sounds':[f'boomcity:card/{n}']}
    json.dump(s,open(f,'w'),indent=1)
if __name__=='__main__': main()
