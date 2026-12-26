"""Original foley and short electric-piano cue, in stereo at 48 kHz."""
import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io.wavfile import write
from math import pi
from pathlib import Path
root=Path('.local/a3film')
sr=48000
duration=225/24
n=round(duration*sr)
t=np.arange(n,dtype=float)/sr
r=np.random.default_rng(302)
score=np.zeros((n,2))
room=score.copy()
def mix(dst,a,pan=0):
 dst[:,0]+=a*np.sqrt(.5*(1.-pan))
 dst[:,1]+=a*np.sqrt(.5*(1.+pan))
def noise(lo,hi):
 a=sosfilt(butter(2,(lo,hi),'bandpass',fs=sr,output='sos'),r.normal(size=n));return a/np.std(a)
def rise(q,d):
 a=np.minimum(1,np.maximum(0,q/d))
 return a*a*(3-2*a)
def ping(at,hz,a,length=.32,pan=-.3,hardness=.003):
 dt=np.maximum(0,t-at)
 sig=rise(dt,hardness)*np.exp(-4*dt/length)
 mix(room,a*sig*np.sin(2*pi*(hz*dt+.28*sig)),pan)
def servo(a,b,f,pan,volume=.05):
 win=rise(t-a,(b-a)*.34)*rise(b-t,(b-a)*.41)
 rot=np.cumsum(2*pi*f*(.28+.72*win)*(1.+.018*np.sin(t*69)+.007*np.sin(t*212)))/sr
 sig=.50*noise(f*.82,f*4.1)+.33*np.sin(rot)+.15*np.sin(3*rot)+.07*np.sin(7*rot)
 mix(room,win*sig*volume,pan)
def click(a,vol,hz,pan):
 ping(a,hz,vol,.16,pan,.001)
 ping(a+.002,hz*2.61,vol*.39,.28,pan,.0005)
 mix(room,rise(t-a,.0003)*np.exp(-np.maximum(0,t-a)*76)*noise(hz*.8,hz*4.7)*vol,pan)
mix(room,.011*noise(60,460)+.0016*noise(660,7600))
servo(-.085,1.70,113,.15,.042)
servo(.89,1.98,215,-.13,.026)
click(1.998,.126,149,-.56)
ping(1.999,1930,.010,.28,-.56)
servo(2,2.32,488,-.49,.016)
click(2.30,.040,311,-.36)
servo(2.33,3.19,272,-.21,.022)
servo(2.94,4.69,152,-.2,.04)
servo(3.34,4.22,432,-.27,.012)
servo(4.61,5.55,237,0,.018)
click(5.095,.079,488,.04)
click(5.142,.057,340,.04)
ping(5.158,1046.52,.055,.67,.08,.02)
ping(5.321,1567.98,.035,.79,.11,.03)
mix(room,noise(205,1732)*rise(t-5.12,.53)*.006)
for pan in [-.69,.48]:
 swell=rise(t-5.89,.99)*rise(9.7-t,1.43)
 wash=.54+.37*np.cos(t*3.42+.2*pan)
 mix(room,(.026*noise(72,412)+.012*noise(438,1900)+.014*noise(940,6740)*wash)*swell,pan)
def key(at,pitch,level,release,pan):
 hz=440*2**((pitch-69)/12)
 dt=np.maximum(0,t-at)
 a=dt*2*pi*hz
 body=np.exp(-dt/release)*np.sin(a+.29*np.exp(-dt*9)*np.sin(2*a))
 decay=np.exp(-dt*4)
 vib=.21*np.sin(2.01*a+.21)*decay+.096*np.sin(3.995*a)*np.exp(-dt*11)
 mix(score,level*rise(dt,.008)*(body+vib),pan)
for i,(at,notes) in enumerate([(.02,[41,57,60,64,67]),(2.43,[40,55,59,62,66]),(4.82,[38,53,57,60,64]),(6.03,[43,53,57,59,62]),(7.25,[36,52,55,59,62])]):
 for j,no in enumerate(notes):key(at+.018*j,no,[.108,.043,.043,.038,.035][j],.7 if i==2 else 1.15,(-.3+.18*j)*(-1)**i)
for at,no in [(.78,72),(1.22,76),(1.64,74),(3.28,71),(3.61,74),(4.1,69),(6.34,69),(6.77,71),(7.29,72),(7.8,67)]:
 key(at,no,.044,.34,.11)
music=room+score
for ch in [0,1]:
 h=r.normal(size=24500)*np.exp(-t[:24500]*14.5);h[:838]=0;h*=(.12/np.linalg.norm(h))
 music[:,ch]+=fftconvolve(music[:,ch],h)[:n]
music*= (rise(t,.019)*rise(duration-t,.52))[:,None]
music=.72*np.tanh(music*1.90)
write(root/'home.wav',sr,(music*32767).astype(np.int16))
