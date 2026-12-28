"""Add a scatter of stars in the dark sky around the corona on the front of the Flow cover.

python3 cover_stars.py <in> <out> <moon_cx> <moon_cy> <moon_r> [n_stars]

Stars go only on sky: dark, smooth pixels (low local texture), away from lettering and from the corona's glow,
in a ring from 1.7 to 4.5 moon radii. Each star is a small soft Gaussian; a few bright ones get a faint
four-point glint, as in a photograph taken during totality.
"""
import sys

import cv2
import numpy as np

src, dst = sys.argv[1], sys.argv[2]
cx, cy, R = (float(v) for v in sys.argv[3:6])
N = int(sys.argv[6]) if len(sys.argv) > 6 else 45
img = cv2.imread(src).astype(np.float32)
H, W = img.shape[:2]
L = img.mean(2)
tex = cv2.GaussianBlur(np.abs(L - cv2.GaussianBlur(L, (0, 0), 3)), (0, 0), 6)
bright = cv2.dilate((L > 120).astype(np.uint8), np.ones((31, 31), np.uint8)) > 0   # text, corona, map lights
ok = (L < 75) & (tex < 4.0) & ~bright
yy, xx = np.mgrid[0:H, 0:W]
d = np.hypot(xx - cx, yy - cy)
ok &= (d > 1.6 * R) & (d < 4.0 * R) & (xx < W * 0.47)               # front panel only
ok &= yy < cy - 0.9 * R                                              # the sky above the map's horizon
cand = np.argwhere(ok)
rng = np.random.default_rng(802)
stars, tries = [], 0
while len(stars) < N and tries < 20000:
    tries += 1
    y, x = cand[rng.integers(len(cand))]
    if all(np.hypot(x - a, y - b) > R * 0.3 for a, b, _ in stars):
        stars.append((x, y, rng.random()))
print(len(stars), "stars from", len(cand), "sky pixels")
s = R / 156.0                                                          # scale (R = 156 px on the 2x art)
k = int(30 * s) | 1
ax = np.arange(-k, k + 1)
X, Y = np.meshgrid(ax, ax)
for x, y, u in stars:
    big = u > 0.8
    amp = (255 if big else 150 + 105 * u ** 2)
    sig = s * (2.6 if big else 1.2 + 0.9 * u)
    g = np.exp(-(X ** 2 + Y ** 2) / (2 * sig ** 2))
    if big:   # faint glint
        g += 0.35 * np.exp(-(Y ** 2) / (2 * (0.6 * s) ** 2) - np.abs(X) / (7 * s))
        g += 0.35 * np.exp(-(X ** 2) / (2 * (0.6 * s) ** 2) - np.abs(Y) / (7 * s))
    tint = np.array([1.0, 0.97, 0.92]) if u < 0.5 else np.array([0.92, 0.96, 1.0])   # BGR: bluish / warm
    if u < 0.2:
        tint = np.array([0.85, 0.93, 1.0])
    y0, y1, x0, x1 = y - k, y + k + 1, x - k, x + k + 1
    if y0 < 0 or x0 < 0 or y1 > H or x1 > W:
        continue
    patch = img[y0:y1, x0:x1]
    add = (amp * g)[..., None] * tint[None, None]
    img[y0:y1, x0:x1] = 255 - (255 - patch) * (1 - np.clip(add / 255, 0, 1))      # screen blend
cv2.imwrite(dst, np.clip(img, 0, 255).astype(np.uint8))
print("->", dst)
