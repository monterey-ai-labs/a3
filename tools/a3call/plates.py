"""Prepare the walker's moving video texture for the Cycles shot."""

from pathlib import Path
import os
import cv2 as cv
import numpy as np
from scipy.ndimage import gaussian_filter1d

os.chdir(".local/a3call")
cv.setNumThreads(2)
Path("person").mkdir(exist_ok=True)


# The source is a tracking shot. Ease out the operator's drift, retaining
# the walker's cadence, head movement and gestures.
def matte(i):
    a = cv.resize(
        cv.imread("masks/%04d.png" % i, 0), (820, 1080), interpolation=cv.INTER_AREA
    )
    n, labels, bounds, _ = cv.connectedComponentsWithStats((a > 100).astype("uint8"))
    primary = np.argmax(bounds[1:, -1]) + 1
    a[cv.dilate((labels == primary).astype("uint8"), np.ones((5, 5), "uint8")) == 0] = 0
    return a


def measure(i):
    a = matte(i)
    y, x = np.nonzero(a > 180)
    return [
        np.median(x[(y > 360) & (y < 560)]),
        np.quantile(y, 0.9998),
        np.quantile(y, 0.001),
    ]


first = 39
count = 225
paths = gaussian_filter1d(
    np.array([measure(i) for i in range(first, first + count)]), 10, axis=0
)
for j, (cx, base, head) in enumerate(paths):
    i = first + j
    a = matte(i)
    # Pull the edge into the figure for clean motion against the interior.
    a = cv.erode(a, np.ones((3, 3), "uint8"))
    a = cv.GaussianBlur(
        np.clip(1.7 * (a.astype("float32") - 110.0), 0, 255), (0, 0), 0.85
    )
    frame = cv.imread("walk/%04d.jpg" % i).astype("float32")
    # Tame the direct outdoor light, preserve natural skin tones in the grade.
    grey = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
    frame = 0.72 * frame + 0.28 * grey[:, :, None]
    frame *= np.array([0.78, 0.78, 0.79])
    scale = 805 / (base - head)
    place = np.array([[scale, 0, 336 - cx * scale], [0, scale, 870 - base * scale]])
    out = cv.warpAffine(np.dstack((frame, a)).astype("uint8"), place, (672, 900))
    cv.imwrite("person/%04d.png" % (j + 1), out, [cv.IMWRITE_PNG_COMPRESSION, 2])
