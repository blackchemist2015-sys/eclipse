"""Export a print-quality PDF (no image downsampling, lossless image compression, all fonts embedded).
python3 export_print_pdf.py <book.docx> <out.pdf>"""
import os, subprocess, sys, tempfile, time
import uno
from com.sun.star.beans import PropertyValue


def prop(n, v):
    p = PropertyValue(); p.Name, p.Value = n, v; return p


port = 2002 + os.getpid() % 1000
profile = tempfile.mkdtemp(prefix="lo_profile_")
proc = subprocess.Popen(["soffice", "--headless", "--invisible", "--nologo", "--norestore",
                         f"-env:UserInstallation=file://{profile}",
                         f"--accept=socket,host=127.0.0.1,port={port};urp;"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    local = uno.getComponentContext()
    resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
    for _ in range(60):
        try:
            ctx = resolver.resolve(f"uno:socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext"); break
        except Exception:
            time.sleep(1)
    desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
    doc = desktop.loadComponentFromURL(uno.systemPathToFileUrl(os.path.abspath(sys.argv[1])), "_blank", 0,
                                       (prop("Hidden", True),))
    doc.refresh()
    fd = uno.Any("[]com.sun.star.beans.PropertyValue", tuple([
        prop("ReduceImageResolution", False),
        prop("UseLosslessCompression", True),
        prop("Quality", 100),
        prop("EmbedStandardFonts", True),
        prop("ExportBookmarks", True),
        prop("ExportNotes", False),
        prop("UseTaggedPDF", False),
    ]))
    doc.storeToURL(uno.systemPathToFileUrl(os.path.abspath(sys.argv[2])),
                   (prop("FilterName", "writer_pdf_Export"), prop("FilterData", fd)))
    doc.close(True)
finally:
    proc.terminate()
    try: proc.wait(20)
    except Exception: proc.kill()
