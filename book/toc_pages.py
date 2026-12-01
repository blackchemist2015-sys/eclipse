"""Lay the Word edition out in LibreOffice and return the page of every Heading 1/2 (for the static contents table).

Usage: python book/toc_pages.py <book.docx> [<out.pdf>]   → prints a JSON list of page numbers
"""
import json
import os
import subprocess
import sys
import tempfile
import time


def headings_pages(docx, pdf=None):
    import uno
    from com.sun.star.beans import PropertyValue

    def prop(n, v):
        p = PropertyValue()
        p.Name, p.Value = n, v
        return p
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
                ctx = resolver.resolve(f"uno:socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext")
                break
            except Exception:
                time.sleep(1)
        desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
        doc = desktop.loadComponentFromURL(uno.systemPathToFileUrl(os.path.abspath(docx)), "_blank", 0,
                                           (prop("Hidden", True),))
        doc.refresh()
        vc = doc.getCurrentController().getViewCursor()
        pages = []
        en = doc.getText().createEnumeration()
        while en.hasMoreElements():
            par = en.nextElement()
            if not par.supportsService("com.sun.star.text.Paragraph"):
                continue
            style = par.ParaStyleName
            if style in ("Heading 1", "Heading 2", "Heading1", "Heading2"):
                vc.gotoRange(par.getStart(), False)
                pages.append(vc.getPage())
        if pdf:
            doc.storeToURL(uno.systemPathToFileUrl(os.path.abspath(pdf)), (prop("FilterName", "writer_pdf_Export"),))
        doc.close(True)
        return pages
    finally:
        proc.terminate()
        try:
            proc.wait(20)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    print(json.dumps(headings_pages(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)))
