"""Plays the music for the card "WELL DONE!" with real instruments.   usage: python3 tools/card/sounds.py OUT_DIR
Needs numpy, ffmpeg, and from apt: fluidsynth and fluid-soundfont-gm (FluidR3, MIT license, so what it plays may be in the pack)."""
import os,struct,subprocess,sys,tempfile,wave
import numpy as np
RATE=44100; FONT='/usr/share/sounds/sf2/FluidR3_GM.sf2'; DRUMS=9
def midi(parts):
    """parts: {(channel, instrument, volume, side): [(from, long, notes, how hard)]}, in seconds"""
    ev=[]
    for (ch,prog,vol,pan),notes in parts.items():
        ev+=[(0,0,bytes((0xC0|ch,prog))),(0,0,bytes((0xB0|ch,7,vol))),(0,0,bytes((0xB0|ch,10,pan))),(0,0,bytes((0xB0|ch,91,70)))]
        for at,long,ns,hard in notes:
            for n in ([ns] if isinstance(ns,int) else ns): ev+=[(at,2,bytes((0x90|ch,n,hard))),(at+long,1,bytes((0x80|ch,n,0)))]
    ev.sort(key=lambda e:(round(e[0]*1000),e[1])); out=b'\x00\xff\x51\x03\x0f\x42\x40'; last=0         # one second for 1000 steps
    for at,_,b in ev:
        d=round(at*1000)-last; last+=d; v=bytes((d&127,)); d>>=7
        while d: v=bytes((d&127|128,))+v; d>>=7
        out+=v+b
    out+=b'\x8f\x50\xff\x2f\x00'
    return b'MThd'+struct.pack('>IHHH',6,0,1,1000)+b'MTrk'+struct.pack('>I',len(out))+out
def play(parts,room=.6,level=.12):
    with tempfile.TemporaryDirectory() as d:
        open(d+'/a.mid','wb').write(midi(parts))
        subprocess.run(['fluidsynth','-ni','-q','-g',str(level),'-r',str(RATE),'-o','synth.reverb.active=1','-o',f'synth.reverb.room-size={room}','-o','synth.reverb.level=0.5','-o','synth.chorus.active=0','-F',d+'/a.wav',FONT,d+'/a.mid'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        with wave.open(d+'/a.wav') as w: return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).T/32768
def save(x,f,sec):
    x=x[:,:int(sec*RATE)].copy(); n=int(.7*RATE); x[:,-n:]*=np.linspace(1,0,n)**1.5
    x=x/np.sqrt((x**2).mean())*.105; x=np.where(np.abs(x)<.6,x,np.sign(x)*(.6+.35*np.tanh((np.abs(x)-.6)/.35)))      # equally loud, and only the highest tops are pressed down
    with tempfile.NamedTemporaryFile(suffix='.wav') as t:
        with wave.open(t.name,'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(RATE); w.writeframes((x.T*32767).astype('<i2').tobytes())
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i',t.name,'-map_metadata','-1','-fflags','+bitexact','-flags:a','+bitexact','-c:a','libvorbis','-q:a','5',f],check=True)
def orchestra():
    # The end of a film: A flat, B flat, C
    A,B,C=.30,.66,1.02; L=1.7
    return play({(0,61,120,64):[(A,.30,(56,60,63,68),112),(B,.30,(58,62,65,70),116),(C,L,(60,64,67,72),124)],(1,56,112,45):[(A,.30,(72,75),110),(B,.13,(74,77),105),(B+.18,.13,(74,77),112),(C,L,(76,79,84),122)],
        (2,60,112,80):[(A,.30,(51,56),110),(B,.30,(53,58),112),(C,L,(55,60,64),120)],(3,48,105,64):[(A,.34,(44,56,63,68,75),105),(B,.34,(46,58,65,70,77),110),(C,L,(48,60,67,72,76,84),118)],
        (4,47,127,64):[(.12+.045*i,.05,44,60+12*i) for i in range(4)]+[(A,.3,44,120),(B,.3,46,120),(C,.8,(36,48),127)]+[(C+.5+.05*i,.05,48,50+3*i) for i in range(16)],(5,52,95,64):[(C,L,(60,67,72,76),110)],
        (6,58,110,64):[(A,.3,32,112),(B,.3,34,115),(C,L,36,122)],(DRUMS,48,120,64):[(A,.3,(35,57),90),(B,.3,35,105),(C,2,(35,49,57),127)],(7,9,95,90):[(C+.06*i,.4,n,85) for i,n in enumerate((84,88,91,96))]},.8),3.4
def jackpot():
    run=(67,72,76,79,84,88,91,96); T=.085
    return play({(0,9,118,64):[(.12+T*i,.3,n,105) for i,n in enumerate(run)]+[(.95+T*i,.3,n,92) for i,n in enumerate((96,91,96,100,96,103,100,108))],(1,10,105,40):[(.12+T*i,.3,n,95) for i,n in enumerate(run)],
        (2,61,118,64):[(.80,.10,(67,71,74,79),112),(.95,.10,(67,71,74,79),112),(1.15,.75,(67,72,76,84),124)],(3,56,105,80):[(.80,.10,(79,83),112),(.95,.10,(79,83),112),(1.15,.75,(84,88),122)],
        (4,33,120,64):[(.12,.2,48,110),(.46,.2,43,110),(.80,.1,43,115),(.95,.1,43,115),(1.15,.7,(36,48),122)],(5,0,105,50):[(.12,.25,(60,64,67),95),(.46,.25,(59,62,67),95),(1.15,.8,(60,64,67,72),115)],
        (DRUMS,0,118,64):[(.12,.1,(36,46),110),(.29,.1,42,90),(.46,.1,(38,39),110),(.63,.1,42,90),(.72,.05,38,80),(.80,.1,(36,38),118),(.95,.1,(36,38),118),(1.15,.9,(36,49,39),127)]+[(1.2+T*i,.05,54,80) for i in range(10)]},.4),2.9
def epic():
    # Slow and heavy: two blows, then everything at once with a choir
    A,B,C=.18,.62,1.06; L=1.8
    return play({(0,57,122,64):[(A,.3,(38,45,50),118),(B,.3,(41,48,53),120),(C,L,(36,43,48,55),127)],(1,58,122,64):[(A,.3,(26,38),118),(B,.3,(29,41),120),(C,L,(24,36),127)],(2,60,118,50):[(A,.3,(50,57),115),(B,.3,(53,60),118),(C,L,(55,60,64),125)],
        (3,44,108,64):[(.0,.18,(62,65),100)],(4,52,120,64):[(C,L,(60,64,67,72,76),124)],(5,48,112,64):[(A,.3,(38,50,62),115),(B,.3,(41,53,65),118),(C,L,(36,48,60,64,67,72),122)],(6,19,80,64):[(C,L,(36,48,60,67,72,76),110)],
        (7,116,127,64):[(A,.4,(36,43),127),(B,.4,(36,43),127),(C,.8,(31,36,43),127)]+[(C-.22+.073*i,.1,43,90+12*i) for i in range(3)],(8,47,127,64):[(A,.4,38,125),(B,.4,41,125),(C,1,36,127)],(DRUMS,48,122,64):[(A,.4,35,120),(B,.4,35,120),(C,2,(35,49,57,55),127)]},.9),3.6
def rock():
    C=.62; G=lambda r:(r,r+7,r+12)
    hits=((C,.17,40),(C+.34,.17,43),(C+.68,1.6,45))
    return play({(0,30,112,30):[(a,l,G(r),122) for a,l,r in hits],(1,30,112,98):[(a+.008,l,G(r),118) for a,l,r in hits],(2,34,125,64):[(a,l,r-12,122) for a,l,r in hits],
        (3,29,112,64):[(C+.68,.15,76,118),(C+.85,.15,79,118),(C+1.02,1.2,81,124)],
        (DRUMS,0,127,64):[(.10+.065*i,.05,n,h) for i,(n,h) in enumerate(((38,100),(38,112),(48,112),(48,118),(45,118),(45,122),(41,124),(41,127)))]+[(a,.3,(36,49),127) for a,_,_ in hits]+[(C+.17,.1,38,120),(C+.51,.1,38,122),(C+.68,1,57,120)]},.35),3.0
if __name__=='__main__':
    out=sys.argv[1]; os.makedirs(out,exist_ok=True)
    for f in(orchestra,jackpot,epic,rock): x,sec=f(); save(x,f'{out}/{f.__name__}.ogg',sec); print(f.__name__,x.shape[1]/RATE,np.abs(x).max())
