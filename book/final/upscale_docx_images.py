"""Raise the resolution of the low-resolution pictures inside a .docx, changing nothing else.

python3 upscale_docx_images.py <in.docx> <out.docx> <work_dir> [max_dpi_to_treat=300]

Every picture printed below max_dpi_to_treat (pixels / displayed width) is enlarged 2x with the EDSR
super-resolution network (OpenCV dnn_superres), and written back under the same name in word/media,
so relationships, sizes on the page, crops, wrapping and layout stay byte-identical in document.xml.
JPEG stays JPEG (quality 95, 4:4:4), PNG stays PNG (alpha enlarged with Lanczos).
settings.xml gets <w:doNotAutoCompressPictures/> so Word does not shrink them again on save.
Enlarged files are cached in work_dir, so an interrupted run resumes.
"""
import io
import os
import re
import sys
import time
import zipfile

sys.path.insert(0, os.environ.get("CV2_CONTRIB", "/tmp/claude-0/s/570782932144/scratchpad/cv2c"))
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

MODEL = os.environ.get("EDSR_MODEL", "/tmp/claude-0/s/570782932144/scratchpad/sr/EDSR_x2.pb")


def sr_x2(rgb, sr, T=256, P=12):
    H, W = rgb.shape[:2]
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    out = np.zeros((H * 2, W * 2, 3), np.uint8)
    for y in range(0, H, T):
        for x in range(0, W, T):
            y0, x0 = max(0, y - P), max(0, x - P)
            y1, x1 = min(H, y + T + P), min(W, x + T + P)
            r = sr.upsample(bgr[y0:y1, x0:x1])
            oy, ox = (y - y0) * 2, (x - x0) * 2
            h, w = min(T, H - y) * 2, min(T, W - x) * 2
            out[y * 2:y * 2 + h, x * 2:x * 2 + w] = r[oy:oy + h, ox:ox + w]
    return cv2.cvtColor(out, cv2.COLOR_BGR2RGB)


def main(src, dst, work, max_dpi=300.0):
    os.makedirs(work, exist_ok=True)
    z = zipfile.ZipFile(src)
    doc = z.read("word/document.xml").decode()
    rels = dict(re.findall(r'Id="(rId\d+)"[^>]*Target="([^"]+)"', z.read("word/_rels/document.xml.rels").decode()))
    widest = {}
    for d in re.findall(r"<w:drawing>.*?</w:drawing>", doc, re.S):
        e, rid = re.search(r'<wp:extent cx="(\d+)"', d), re.search(r'r:embed="(rId\d+)"', d)
        if e and rid:
            t = "word/" + rels[rid.group(1)]
            widest[t] = max(widest.get(t, 0), int(e.group(1)) / 914400)      # inches
    todo = []
    for t, win in widest.items():
        im = Image.open(io.BytesIO(z.read(t)))
        if im.width / win < max_dpi:
            todo.append(t)
    print(len(todo), "pictures below", max_dpi, "dpi")
    sr = cv2.dnn_superres.DnnSuperResImpl_create()
    sr.readModel(MODEL)
    sr.setModel("edsr", 2)
    new = {}
    for k, t in enumerate(sorted(todo, key=lambda s: int(re.search(r"(\d+)", s.split("/")[-1]).group(1)))):
        cache = os.path.join(work, os.path.basename(t))
        if not os.path.exists(cache):
            t0 = time.time()
            im = Image.open(io.BytesIO(z.read(t)))
            alpha = im.getchannel("A") if im.mode in ("RGBA", "LA") else None
            big = Image.fromarray(sr_x2(np.asarray(im.convert("RGB")), sr))
            if alpha is not None:
                big = big.convert("RGBA")
                big.putalpha(alpha.resize(big.size, Image.LANCZOS))
            tmp = cache + ".part"
            if t.lower().endswith((".jpg", ".jpeg")):
                big.convert("RGB").save(tmp, "JPEG", quality=95, subsampling=0, dpi=(600, 600))
            else:
                big.save(tmp, "PNG", optimize=True)
            os.replace(tmp, cache)
            print(f"[{k + 1}/{len(todo)}] {t} {im.size} -> {big.size} {time.time() - t0:.0f}s", flush=True)
        new[t] = open(cache, "rb").read()
    settings = z.read("word/settings.xml").decode()
    if "doNotAutoCompressPictures" not in settings:
        settings = re.sub(r"(<w:settings[^>]*>)", r"\1<w:doNotAutoCompressPictures/>", settings, count=1)
    o = zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED)
    for it in z.infolist():
        if it.filename in new:
            o.writestr(it, new[it.filename], compress_type=zipfile.ZIP_STORED)
        elif it.filename == "word/settings.xml":
            o.writestr(it, settings.encode())
        else:
            o.writestr(it, z.read(it.filename))
    o.close()
    print("->", dst, round(os.path.getsize(dst) / 1e6, 1), "MB")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else 300.0)
