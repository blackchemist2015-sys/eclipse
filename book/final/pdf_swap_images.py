"""Replace low-resolution pictures inside a Word-exported PDF with their
upscaled versions from a DOCX, keeping every page, position and size as is.

usage: python3 pdf_swap_images.py <in.pdf> <orig.docx> <hq.docx> <out.pdf>

Each image XObject in the PDF is matched to the DOCX picture whose original
pixel size equals it and whose content looks the same (grayscale 32x32 MSE);
its stream is replaced by the upscaled JPEG (DCT) at the new pixel size.
The page draws the image by its transformation matrix, so the printed size
and position do not change.
"""
import io, sys, zipfile
import numpy as np
from PIL import Image
import pikepdf
from pikepdf import Name, PdfImage

src, orig_docx, hq_docx, out = sys.argv[1:5]
zo, zh = zipfile.ZipFile(orig_docx), zipfile.ZipFile(hq_docx)

def thumb(im):
    return np.asarray(im.convert("L").resize((32, 32), Image.BILINEAR), float)

cands = {}  # (w,h) -> list of (name, thumb)
for n in zo.namelist():
    if not n.startswith("word/media/"):
        continue
    if zo.read(n) == zh.read(n):
        continue  # not upscaled
    im = Image.open(io.BytesIO(zo.read(n)))
    cands.setdefault(im.size, []).append((n, thumb(im)))

pdf = pikepdf.open(src)
done, seen = 0, {}
for page in pdf.pages:
    for key, obj in list(page.images.items()):
        og = obj.objgen
        if og in seen:
            continue
        seen[og] = True
        w, h = int(obj.Width), int(obj.Height)
        if (w, h) not in cands:
            continue
        try:
            pim = PdfImage(obj).as_pil_image()
        except Exception as e:
            print("skip decode", og, e)
            continue
        t = thumb(pim)
        name, best = min(((n, ((t - c) ** 2).mean()) for n, c in cands[(w, h)]),
                         key=lambda x: x[1])
        if best > 150:
            print("no good match", og, (w, h), best)
            continue
        hq = Image.open(io.BytesIO(zh.read(name)))
        if "A" in hq.getbands() or hq.mode == "P":
            hq = hq.convert("RGBA")
            bg = Image.new("RGB", hq.size, "white")
            bg.paste(hq, mask=hq.split()[3])
            hq = bg
        hq = hq.convert("RGB")
        buf = io.BytesIO()
        hq.save(buf, "JPEG", quality=95, subsampling=0)
        obj.write(buf.getvalue(), filter=Name.DCTDecode)
        obj.Width, obj.Height = hq.size
        obj.ColorSpace = Name.DeviceRGB
        obj.BitsPerComponent = 8
        for k in ("/DecodeParms", "/Decode", "/SMask", "/Mask", "/Intent"):
            if k in obj:
                if k in ("/SMask", "/Mask"):
                    print("note: removed mask on", name)
                del obj[k]
        done += 1
        print(f"[{done}] p{pdf.pages.index(page)+1} {name} {w}x{h} -> {hq.size} mse={best:.1f}")
pdf.save(out, compress_streams=True, object_stream_mode=pikepdf.ObjectStreamMode.generate)
print("replaced", done, "->", out)
