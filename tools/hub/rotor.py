"""Makes the sound of the big helicopter: the blades, the turbine and the wind.   usage: python3 tools/hub/rotor.py   (needs ffmpeg)
2 seconds that fit behind each other without a click. Arrival.java starts it again every 38 ticks, so the end fades into the next one."""
import os,subprocess
import numpy as np
R=44100; N=int(R*2.05); t=np.arange(N)/R; dice=np.random.default_rng(7); BEAT=10     # blades that pass in a second: 19 whole ones in 38 ticks
def band(lo,hi):
    f=np.fft.rfftfreq(N,1/R); s=np.fft.rfft(dice.normal(size=N)); s*=np.exp(-((np.log(np.maximum(f,1))-np.log((lo*hi)**.5))/np.log((hi/lo)**.5))**2); x=np.fft.irfft(s,N); return x/np.abs(x).max()
turn=(t*BEAT)%1; slap=np.exp(-turn*9)*np.minimum(1,turn*60); swish=np.exp(-((turn-.45)/.2)**2)
low=np.sin(2*np.pi*52*t+2.2*np.exp(-turn*12))*slap
x=1.0*low+.9*band(60,190)*slap+.45*band(250,900)*slap+.22*band(900,3200)*swish+.12*band(300,1200)
for f,a in((1180,.030),(1765,.018),(2360,.012),(610,.03)): x+=a*np.sin(2*np.pi*f*t+.6*np.sin(2*np.pi*3*t))        # the turbine
x=np.tanh(x*1.1); k=int(R*.15); x[:k]*=np.sin(np.linspace(0,np.pi/2,k)); x[-k:]*=np.cos(np.linspace(0,np.pi/2,k)); x*=.8/np.abs(x).max()
out=os.path.dirname(os.path.abspath(__file__))+'/../../pack/assets/boomhub'; os.makedirs(out+'/sounds/flight',exist_ok=True)
subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(R),'-ac','1','-i','-','-c:a','libvorbis','-q:a','4',out+'/sounds/flight/rotor.ogg'],input=(x*32767).astype('<i2').tobytes(),check=True)
open(out+'/sounds.json','w').write('{"flight.rotor":{"sounds":[{"name":"boomhub:flight/rotor","attenuation_distance":48}]}}\n')
