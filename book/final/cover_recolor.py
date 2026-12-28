"""Recolour the night-sky background of the Flow cover, leaving lettering, map, corona, temples and glow.

python3 cover_recolor.py <in> <out> <hue_deg|keep> <sat_scale> <val_scale>

Only dark blue pixels change (hue 185-270 deg, value below ~50 %), with a soft mask so edges stay clean.
"""
import sys

import cv2
import numpy as np

src, dst, hue, ks, kv = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
bgr = cv2.imread(src)
hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV_FULL).astype(np.float32)
H, S, V = hsv[..., 0] * 360 / 256, hsv[..., 1] / 255, hsv[..., 2] / 255
w_h = np.clip(1 - np.maximum(0, np.abs(H - 228) - 42) / 15, 0, 1)        # blue band 185-270 deg
w_v = np.clip((0.55 - V) / 0.15, 0, 1)                                    # dark only
w_s = np.clip((S - 0.08) / 0.12, 0, 1)                                    # not grey/white
w = cv2.GaussianBlur((w_h * w_v * w_s).astype(np.float32), (0, 0), 1.2)
H2 = H if hue == "keep" else np.full_like(H, float(hue)) + (H - 228) * 0.35
S2, V2 = np.clip(S * ks, 0, 1), np.clip(V * kv, 0, 1)
out = np.stack([np.mod(H2, 360) * 256 / 360, S2 * 255, V2 * 255], -1)
new = cv2.cvtColor(out.astype(np.uint8), cv2.COLOR_HSV2BGR_FULL).astype(np.float32)
res = bgr * (1 - w[..., None]) + new * w[..., None]
cv2.imwrite(dst, np.clip(res, 0, 255).astype(np.uint8))
print("->", dst, "changed share", round(float(w.mean()), 2))
