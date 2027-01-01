#!/bin/sh
# Build the 14 x 21 cm print edition (Word file + PDF) from the review edition in book/final.
#   sh book/final/print_build/build.sh            (from anywhere; needs LibreOffice, python3-uno, Pillow, lxml)
# 1. print_ready.py: Noto Naskh / Noto Sans Arabic (book/fonts/print), body 11 pt on a 17 pt pitch, table text
#    at least 8 pt (7.5 pt in the two long appendix tables), the redrawn figures (larger text) at 300 ppi,
#    four Flow pictures shown wider (enlarge.json), one of them upscaled again (image112_x4.png).
# 2. export_print_pdf.py: PDF with every font embedded and no image recompression; writes the page of
#    every contents entry to refs.json.
# 3. set_toc_pages.py: those page numbers into the contents list of the Word file; the final PDF is
#    exported from that file.
set -e
cd "$(dirname "$0")/../../.."
F=book/final
B=$F/print_build
T=$(mktemp -d)
NAME="كتاب_كسوف_القرن_للطباعة_١٤x٢١_نهائي"
mkdir -p "$HOME/.fonts" && cp book/fonts/print/*.ttf "$HOME/.fonts/" && fc-cache -f >/dev/null 2>&1 || true
ENLARGE=$B/enlarge.json python3 $F/print_ready.py "$F/كتاب_الكسوف_نسخة_مراجعة_جودة_عالية.docx" "$T/book.docx" $B/figmap.json
python3 $F/export_print_pdf.py "$T/book.docx" "$T/book.pdf" "$T/refs.json"
python3 $F/set_toc_pages.py "$T/book.docx" "$T/refs.json" "$F/$NAME.docx"
python3 $F/export_print_pdf.py "$F/$NAME.docx" "$F/$NAME.pdf"
pdfinfo "$F/$NAME.pdf" | grep Pages
