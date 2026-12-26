"""Prepare the synchronized video signal. Black pixels emit no light."""
from pathlib import Path
import cv2 as cv
import numpy as np

base = Path('.local/a3call')
for folder in ['transparent', 'screen-masks']:
    (base / folder).mkdir(exist_ok=True)
cv.setNumThreads(2)
# The original shot ends at a laptop. Taper the lower projection above the lid.
rows = np.arange(650, dtype=np.float32)[:,None]
v = np.clip((602. - rows) / 103.,0.,1.)
fade = v*v*(3.-2.*v)
for f in range(1,226):
    frame = cv.imread(str(base / f'caller/{f+6:04d}.jpg'))
    a = cv.imread(str(base / f'masks-caller/{f+6:04d}.png'),0)
    a = cv.resize(a, (850,650), interpolation=cv.INTER_CUBIC)
    # Keep the main connected silhouette, close small holes along the earbuds,
    # and contract the high-contrast edge slightly to remove the white window.
    count, ids, stats, _ = cv.connectedComponentsWithStats(np.uint8(a>142))
    person = np.uint8(ids == np.argmax(stats[1:,4])+1)
    shape = cv.getStructuringElement(cv.MORPH_ELLIPSE, (9,9))
    person = cv.morphologyEx(person,cv.MORPH_CLOSE,shape)
    person = cv.erode(person,cv.getStructuringElement(cv.MORPH_ELLIPSE,(5,5)))
    alpha = cv.GaussianBlur(person.astype('float32'),(0,0),1.1) * fade
    light = cv.LUT(frame,np.rint(np.power(np.arange(256)/255.,.65)*255).astype('uint8'))
    light = np.clip(light * np.float32([1.02, 1.00, 1.06]),0,255)
    cv.imwrite(str(base / f'transparent/{f:04d}.png'),np.uint8(light*alpha[:,:,None]),[cv.IMWRITE_PNG_COMPRESSION,1])
    cv.imwrite(str(base / f'screen-masks/{f:04d}.png'),np.uint8(255*alpha))
