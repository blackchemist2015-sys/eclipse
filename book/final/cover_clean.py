"""Remove the lettering from the front-cover art (for the text-free cover) by inpainting.
python3 cover_clean.py <front.jpg> <out.jpg> [mask.png]"""
import sys
import cv2
import numpy as np

im = cv2.imread(sys.argv[1])
h, w = im.shape[:2]
f = w / 1664.0
# text boxes on the 1664 x 2496 art: (x0, y0, x1, y1, brightness threshold)
SKY = (150, 90, 1530, 540)              # rows below 505 fade back to the original              # title + subtitle sit on smooth sky: rebuilt by interpolation
FULL = [(55, 1190, 600, 1310)]          # the badge: inpaint the whole lozenge
BOXES = [
         (420, 1620, 1240, 1800, 150),  # author
         (330, 2260, 1340, 2480, 110)]  # preface line + affiliation
mask = np.zeros((h, w), np.uint8)
hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
for x0, y0, x1, y1, thr in BOXES:
    x0, y0, x1, y1 = (round(v * f) for v in (x0, y0, x1, y1))
    v = hsv[y0:y1, x0:x1, 2].astype(int)
    bgv = np.median(v)
    m = (v > max(thr, bgv + 55)).astype(np.uint8) * 255
    mask[y0:y1, x0:x1] = np.maximum(mask[y0:y1, x0:x1], m)
x0, y0, x1, y1 = (round(v * f) for v in SKY)
a = im[y0:y1, x0 - 6:x0].astype(float).mean(axis=1)          # sky just left of the lettering, per row
b = im[y0:y1, x1:x1 + 6].astype(float).mean(axis=1)          # and just right of it
t = np.linspace(0, 1, x1 - x0)[None, :, None]
fill = a[:, None, :] * (1 - t) + b[:, None, :] * t
rng = np.random.default_rng(7)
fill += rng.normal(0, 1.2, fill.shape)                        # keep the photographic grain
ys = np.arange(y0, y1)
alpha = np.clip((round(540 * f) - ys) / (35 * f), 0, 1)                 # 1 above ~505, 0 at 540
alpha = np.minimum(alpha, np.clip((ys - y0) / (20 * f), 0, 1))[:, None, None]
orig = im[y0:y1, x0:x1].astype(float)
im[y0:y1, x0:x1] = np.clip(orig * (1 - alpha) + fill * alpha, 0, 255).astype(np.uint8)
for bx in FULL:                                    # gold outline and gold letters only
    x0, y0, x1, y1 = (round(v * f) for v in bx)
    sub = im[y0:y1, x0:x1].astype(int)
    b_, g_, r_ = sub[..., 0], sub[..., 1], sub[..., 2]
    gold = ((r_ > 120) & (r_ - b_ > 35)) | (hsv[y0:y1, x0:x1, 2] > 170)
    mask[y0:y1, x0:x1] = np.maximum(mask[y0:y1, x0:x1], gold.astype(np.uint8) * 255)
mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=round(5 * f) or 1)
out = cv2.inpaint(im, mask, 12, cv2.INPAINT_TELEA)
out = cv2.inpaint(out, cv2.dilate(mask, np.ones((3, 3), np.uint8)), 6, cv2.INPAINT_NS)
# redraw the eclipse-path band across the area the badge covered: follow the red central line
# (fitted outside the badge) and carry a column of the band from just right of the badge along it
X0, X1 = round(230 * f), round(640 * f)
# red central line measured on the 1664-px art where the band is visible (x, y)
LINE = [(0, 1152), (60, 1151), (120, 1152), (180, 1155), (230, 1160), (605, 1250), (620, 1255),
        (640, 1261), (700, 1278), (760, 1294), (820, 1309), (880, 1324)]
cols = [x * f for x, _ in LINE]
ys_ = [y * f for _, y in LINE]
if len(cols) > 10:
    poly = np.polyfit(cols, ys_, 3)
    yc = lambda x: np.polyval(poly, x)
    src_x = X1 + round(10 * f)
    half = round(26 * f)
    ref = out[int(yc(src_x)) - half:int(yc(src_x)) + half, src_x].astype(float)
    feather = np.clip(np.minimum(np.arange(2 * half), 2 * half - 1 - np.arange(2 * half)) / (3 * f), 0, 1)[:, None]
    for x in range(X0, X1):
        y = int(round(yc(x)))
        seg = out[y - half:y + half, x].astype(float)
        fx = feather * min(1.0, (x - X0) / (50 * f))                 # fade in where the original band resumes
        out[y - half:y + half, x] = np.clip(seg * (1 - fx) + ref * fx, 0, 255).astype(np.uint8)
cv2.imwrite(sys.argv[2], out, [cv2.IMWRITE_JPEG_QUALITY, 96])
if len(sys.argv) > 3:
    cv2.imwrite(sys.argv[3], mask)
