"""Linear-light shadow, motion, reflected spill, lens and camera post for the A3 home animation."""
from pathlib import Path
import os,json,time,sys
from math import pi,sin,cos
import cv2 as cv
import numpy as np
cv.setNumThreads(2)
os.chdir('.local/a3film')
H,W=720,1280
y,x=np.ogrid[:H,:W];x=x.astype('float32')/W;y=y.astype('float32')/H
vignette=1.02-.21*((x-.49)**2+(y-.50)**2)
dst=Path('master');dst.mkdir(exist_ok=True)
def ease(t,a=0,b=1):
 t=max(0,min((t-a)/(b-a),1))
 return t*t*(3-2*t)
def blur(im,s):
 if s>5:return cv.resize(cv.GaussianBlur(cv.resize(im,(W//5,H//5)),(0,0),s/5),(W,H),interpolation=cv.INTER_LINEAR)
 return cv.GaussianBlur(im,(0,0),s)
def oval(a,b,w,h):
 return np.exp(-((x-a)/w)**2)*np.exp(-((y-b)/h)**2)
def g(k):return np.asarray(k,dtype='float32')
def render(f):
 rng=np.random.default_rng(f)
 im=cv.imread('frames/%04d.png'%f,-1)
 meta=json.load(open('frames/%04d.json'%f))
 if im.shape[:2]!=(H,W):im=cv.resize(im,(W,H),interpolation=cv.INTER_CUBIC)
 im=im.astype('float32')
 la,lb=meta['lens']
 if f<=146:
  plate=cv.imread('bg/f%03d.jpg'%f)
  if f>=111:
   move=ease(f,108,146)
   # The macro insert uses the same physical lens position and tighter field of view.
   tx=int(303+126*move);ty=int(109-37*move)
   plate=cv.resize(plate[ty:ty+344,tx:tx+612],(W,H),interpolation=cv.INTER_CUBIC)
   plate=blur(plate,12.1)
  else:
   plate=cv.copyMakeBorder(plate[15:,:,:],0,15,0,0,cv.BORDER_REFLECT_101)
   plate=blur(plate,1.9)
  plate=plate.astype('float32')
  alpha=im[:,:,3]/255.
  if f<=110:
   feet=g(meta['contacts'])
   x0,y0=feet.mean(axis=0)
   shadow=1.-.55*oval(x0-.04,y0-.003,.135,.034)-.33*oval(x0,y0,.112,.018)
   for i,(a,b) in enumerate(feet):
    shadow*=1.-.92*oval(a,b,.031 if i<2 else .017,.009)
    shadow*=1.-.45*oval(a,b,.053 if i<2 else .028,.014)
   ax,bx=meta['can']
   shadow*=1.-ease(f,38,49)*(.82*oval(ax,bx,.022,.0071)+.34*oval(ax-.026,bx-.002,.049,.013))
   shadow*=1.-.27*ease(f,16,40)*oval(.215,.602,.083,.03)
   plate*=shadow[:,:,None]
  # Match cool window illumination and room depth. Premultiply before filtering.
  fg=im[:,:,:3]*g([.943,.874,.799])+g([1.8,.8,.48])
  fg+=np.maximum(0.,im[:,:,:3]-204.)*g([.32,.44,.43])
  if f<=110:
   light=.87+.19*y+.065*(1.-x)
   fg*=light[:,:,None]
  bluramt=.82 if f<111 else .7
  fg=blur(fg*alpha[:,:,None],bluramt)
  alpha=blur(alpha,bluramt)
  rgb=(1.-alpha[:,:,None])*plate+fg
  if f<=110:
   # Operator's subtle move on the wide take.
   scale=1.012+.013*ease(f,3,110)
   pan=-1.2*sin(f*.095);tilt=.86*sin(.085*f)+.3*sin(.22*f)
   t=cv.getRotationMatrix2D((W*.43,H*.67),.035*sin(f*.1),scale)
   t[:,2]+=pan,tilt
   rgb=cv.warpAffine(rgb,t,(W,H),flags=cv.INTER_CUBIC)
  if f>=111:
   amp=meta['amp']
   glow=1.0+1.32*ease(f,124,130)*(1.-ease(f,130,141))
   glow*=amp
   if glow>0:
    beams=oval(la,lb,.052,.09)*.57+oval(la,lb,.016,.028)*1.9+oval(la,lb,.18,.23)*.18
    beams+=oval(la,lb,.39,.008)*.16+oval(la,lb,.10,.006)*.28
    beams+=oval(1.-la,1.-lb,.053,.096)*.068
    rgb+=beams[:,:,None]*g([119,87,49])*glow
    rgb+=g([6,4,1.4])*glow
 else:
  rgb=im[:,:,:3].copy()
  screen=g(meta['screen'])
  pw=screen*g([W,H])
  mask=np.zeros((H,W),dtype='float32')
  cv.fillConvexPoly(mask,np.round(pw).astype(np.int32),1.)
  mask=blur(mask,1.24)
  easeOn=.22+.78*ease(f,146,155)
  rgb=(rgb-40)*g([1.08,1.06,1.04])+g([33,31,30])
  rgb*=g([.83,.775,.715])
  # Projector light on plaster, with diffuse spill into the room and visible dust.
  screen_im=(im[:,:,:3]-127.)*g([1.28,1.26,1.28])+g([131,122,105])
  screen_im+=rng.normal(0,.7,(H,W,1)).astype('float32')
  rgb=rgb*(1-mask[:,:,None])+(screen_im*easeOn+g([58,46,34])*(1-easeOn))*mask[:,:,None]
  rgb+=blur(mask,61)[:,:,None]*g([17.,9.,4.])*easeOn
  # Visible portion of the frustum is bounded by the illuminated rectangle and the chassis silhouette.
  beam=np.zeros((H,W),dtype='float32')
  sx,sy=screen[1];sx2,sy2=screen[2]
  tip=g((la-.026,lb-.017))
  cv.fillConvexPoly(beam,np.rint(g([tip,screen[1],screen[0],screen[3],screen[2]])*g([W,H])).astype(np.int32),1.)
  beam=blur(beam,4.9)
  beam*=.5*(.7+.3*sin(.29*f))*(.16+.95*oval(*tip,.155,.32))
  beam*=np.clip((tip[0]-.033-x)*65,0.,1.)
  spill=beam*1.26+.38*oval(la-.058,lb-.018,.105,.123)+.052*oval(.42,.37,.5,.46)
  rgb+=spill[:,:,None]*g([68,47,31])*easeOn
  rgb+=oval(.118,.696,.079,.131)[:,:,None]*g([7,14,28])
  rgb=blur(rgb,.66)
  if f>218:rgb*=1-.77*ease(f,218,227)
 rgb*=vignette[:,:,None]
 grain=rng.normal(0,1.18,(H,W)).astype('float32')
 rgb+=grain[:,:,None]
 rgb+=g([3.6,2.8,2.4])
 cv.imwrite(str(dst/f'{f:04d}.jpg'),np.clip(rgb,0,255).astype(np.uint8),[int(cv.IMWRITE_JPEG_QUALITY),98,cv.IMWRITE_JPEG_SAMPLING_FACTOR,cv.IMWRITE_JPEG_SAMPLING_FACTOR_444])
if __name__=='__main__':
 for t in sys.argv[1:]:
  if '-'in t:
   a,z=map(int,t.split('-'));seq=range(a,z+1)
  else:seq=[int(t)]
  for f in seq:
   if os.getenv('WAIT'):
    while not Path(f'frames/{f:04}.png').exists():time.sleep(.5)
    time.sleep(.13)
   render(f)
   if f%15==0:print(f,flush=True)
