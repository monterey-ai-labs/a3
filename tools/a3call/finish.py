"""Film finishing pass for the moving projection. Values are in camera space."""

from pathlib import Path
import json
import os
import sys
import time

import cv2 as cv
import numpy as np

os.chdir(".local/a3call")
cv.setNumThreads(1)
W, H = 1280, 720
X, Y = np.meshgrid(np.arange(W, dtype="float32") / W, np.arange(H, dtype="float32") / H)
vignette = 1.02 - 0.36 * ((X - 0.5) ** 2 + (Y - 0.52) ** 2)
size = np.float32([W, H])
output = Path("master")
output.mkdir(exist_ok=True)


def blur(a, s):
    if s > 8:
        a = cv.resize(a, (W // 6, H // 6), interpolation=cv.INTER_AREA)
        return cv.resize(cv.GaussianBlur(a, (0, 0), s / 6), (W, H))
    return cv.GaussianBlur(a, (0, 0), s)


def oval(x, y, rx, ry):
    return np.exp(-(((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2))


def wash(frame, matte, b, g, r):
    frame += matte[:, :, None] * np.float32([b, g, r])


def mask(corners):
    a = np.zeros((H, W), dtype="float32")
    shape = cv.convexHull(np.int32(np.round(np.float32(corners) * size)))
    cv.fillConvexPoly(a, shape, 1.0)
    return a


# Frames where a bus in the street plate crosses a hand in profile.
# Rightmost fingertip in the stabilised foreground clip, in source pixels.
edges = {
    43: 511,
    63: 503,
    76: 529,
    79: 478,
    80: 492,
    146: 502,
    147: 516,
    161: 500,
    170: 534,
    178: 517,
    186: 525,
}


def clean(plate, f):
    b, g, r, a = cv.split(plate.astype("int16"))
    y, x = np.ogrid[:900, :672]
    # In this take pavement shadows are navy, while the trousers are
    # neutral. Reject isolated colour spill near the shoe edges.
    shade = (y > 621) & (b - r > 11) & (b < 89) & (b > 29) & (a > 5)
    cuff = (y > 390) & (y < 491) & (x > 397) & (g > 45) & (r < g * 1.26) & (a > 5)
    cuff |= (y > 409) & (y < 461) & (x > 429) & (r < g * 1.24) & (g > 24) & (a > 5)
    n, labels, bounds, _ = cv.connectedComponentsWithStats(
        (shade | cuff).astype("uint8")
    )
    mat = (bounds[labels, -1] > 84) & (labels > 0)
    if f in edges:
        mat |= (y >= 391) & (y < 465) & (x >= edges[f]) & (a > 1)
    return mat


def contacts(frame, f, meta):
    # Feet are tracked from the actual matte, including the rise onto each toe.
    corners = np.float32(meta["walker"])
    mx, my = meta["base"]
    plate = cv.imread("person/%04d.png" % f, cv.IMREAD_UNCHANGED)
    alpha = plate[..., 3]
    h, w = alpha.shape
    mapping = cv.getPerspectiveTransform(
        np.float32([[0, 0], [w, 0], [w, h], [0, h]]), corners
    )
    # Remove occasional fragments of the original pavement and passing
    # traffic in the matte. Use the adjoining rendered plaster or floor.
    repair = clean(plate, f)
    alpha[repair] = 0
    screenmap = np.diag([W, H, 1]) @ mapping
    patches = cv.warpPerspective(np.uint8(repair) * 255, screenmap, (W, H))
    patches = cv.dilate(patches, np.ones((3, 3), "uint8"))
    # Horizontal samples preserve floorboard seams at the contact points.
    safe = cv.warpPerspective(alpha, screenmap, (W, H))
    occupied = (cv.dilate(safe, np.ones((9, 9), "uint8")) > 0) | (patches > 0)
    wall = np.int32(np.arange(W)[None, :])
    left = np.maximum.accumulate(np.where(occupied, 0, wall), axis=1)
    right = np.minimum.accumulate(np.where(occupied, W - 1, wall)[:, ::-1], axis=1)[
        :, ::-1
    ]
    pick = np.where(wall - left < right - wall, left, right)
    yy, xx = np.nonzero(patches > 0)
    local = frame.copy()
    local[yy, xx] = frame[yy, pick[yy, xx]]
    mask = blur(patches.astype("float32") / 255.0, 1.42)
    frame += mask[:, :, None] * (blur(local, 1.8) - frame)
    y, x = np.nonzero(alpha[839:] >= 160)
    shadow = 0.26 * oval(mx, my - 0.001, 0.080, 0.014) + 0.21 * oval(
        mx, my + 0.002, 0.055, 0.029
    )
    if x.size:
        pts = np.stack((x, y + 839), axis=1).astype("float32").reshape(1, -1, 2)
        out = cv.perspectiveTransform(pts, mapping)[0]
        shadow += 0.24 * oval(out[:, 0].mean(), out[:, 1].max() - 0.003, 0.126, 0.023)
        near = out[out[:, 1] > out[:, 1].max() - 0.013]
        # Ground contact with penumbra directly below shoes.
        footprint = np.zeros((H, W), dtype="float32")
        px, py = np.int32(np.rint(near * size)).T
        for ix in np.unique(px):
            iy = py[px == ix].max()
            footprint[iy : iy + 5, ix] = 1.0
        footprint = cv.dilate(footprint, np.ones((2, 4), np.uint8))
        shadow += 0.75 * blur(footprint, 3.5)
    frame *= np.clip(1 - shadow, 0.38, 1)[:, :, None]


def develop(f):
    source = Path("frames/%04d.png" % f)
    rgb = cv.imread(str(source)).astype("float32")
    rgb = cv.resize(rgb, (W, H), interpolation=cv.INTER_CUBIC)
    meta = json.loads(source.with_suffix(".json").read_text())
    tip = np.float32(meta["tip"])
    x, y = tip
    rng = np.random.default_rng(f)
    rgb = (rgb - 38) * np.float32([1.045, 1.018, 0.974]) + np.float32([36, 32, 30])
    if 98 <= f <= 143:
        # Side view of the projector. The lens is visible in this shot.
        streak = oval(x, y, 0.168, 0.009)
        bloom = oval(x, y, 0.040, 0.071) + 0.43 * oval(x, y, 0.129, 0.209)
        flash = oval(x, y, 0.011, 0.022)
        front = np.clip((X - x) * 180, 0, 1)
        cone = (
            front * np.clip((X - x) * 2.0 - abs(Y - y + 0.44 * (X - x)), 0, 0.05) * 20.0
        )
        beam = blur(cone, 5) * np.exp(-np.maximum(X - x, 0) * 3.8)
        wash(rgb, bloom + 0.20 * streak + 1.44 * flash + 0.54 * beam, 112, 74, 45)
        wash(rgb, oval(x - 0.29, y - 0.14, 0.09, 0.13), 9, 6, 1)
    else:
        # The light frustum travels with the swivelling upper body and the
        # four corners of the optically corrected image. It starts behind A3.
        corners = np.float32(meta["corners"])
        # Apply contrast and light spill only to the caller. Nothing should
        # reveal the old rectangular video plate, including the light cone.
        matte = cv.imread("screen-masks/%04d.png" % f, 0)
        h,w = matte.shape
        transform = cv.getPerspectiveTransform(
            np.float32([[0,0],[w,0],[w,h],[0,h]]),corners * size)
        image = blur(cv.warpPerspective(matte.astype("float32") / 255.,transform,(W,H)),1.32)
        hull = cv.convexHull(np.column_stack(np.nonzero(matte > 80)[::-1]).astype("float32"))
        points = cv.perspectiveTransform(hull,transform).reshape(-1,2) / size
        shade = (rgb - 126) * np.float32([1.30, 1.295, 1.265]) + np.float32(
            [129, 122, 113]
        )
        shade += rng.normal(0.0, 1.03, (H, W, 1)).astype("float32")
        rgb += image[:, :, None] * (shade - rgb)
        wash(rgb, blur(image, 65), 16, 10, 5)
        start = np.float32([x + 0.022, y - 0.012])
        beam = blur(mask([start, *points]), 8.5)
        beam *= np.clip((X - x - 0.021) * 102, 0, 1)
        beam *= 0.90 * oval(x + 0.036, y - 0.012, 0.167, 0.294) + 0.104
        # Retain the edge of the shoulder in front of the beam.
        beam *= 1.0 - 0.65 * oval(x + 0.026, y + 0.018, 0.028, 0.081)
        wash(rgb, beam + 0.31 * oval(x + 0.035, y - 0.015, 0.060, 0.088), 57, 38, 21)
        wash(rgb, oval(x + 0.068, y - 0.020, 0.107, 0.008), 11, 8, 5)
        contacts(rgb, f, meta)
    # Lens falloff and a very light emulsion grain sit over the entire shot.
    rgb *= vignette[:, :, None]
    rgb += rng.normal(0, 1.24, (H, W, 1)).astype("float32")
    rgb += np.float32([3.50, 2.50, 2.20])
    cv.imwrite(
        str(output / f"{f:04d}.jpg"),
        np.clip(rgb, 0, 255).astype("uint8"),
        [
            cv.IMWRITE_JPEG_QUALITY,
            98,
            cv.IMWRITE_JPEG_SAMPLING_FACTOR,
            cv.IMWRITE_JPEG_SAMPLING_FACTOR_444,
        ],
    )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for arg in sys.argv[1:]:
            develop(int(arg))
    else:
        remaining = set(range(1, 226))
        # A projection-only edit can preserve the existing, off-axis lens shot.
        if os.getenv("WIDE_ONLY"):
            if not all((output / f"{n:04d}.jpg").is_file() for n in range(98,144)):
                raise RuntimeError("Render the close-up first")
            remaining.difference_update(range(98,144))
        while remaining:
            for f in sorted(remaining):
                src = Path("frames/%04d.png" % f)
                if src.exists() and time.time() - src.stat().st_mtime > 1:
                    develop(f)
                    remaining.remove(f)
                    if len(remaining) % 15 == 0:
                        print(len(remaining), "frames left", flush=True)
            if remaining:
                if not os.getenv("WATCH"):
                    raise SystemExit("Missing frames")
                time.sleep(2.0)
