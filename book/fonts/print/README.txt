The fonts of the printed book, built by make_print_fonts.py from the Noto Arabic fonts in book/fonts
(SIL Open Font License 1.1; the added characters come from Liberation Serif / Liberation Sans and
DejaVu Sans, both also under free licences that allow this).

* The tatweel (U+0640) is removed from the character map: without a tatweel glyph LibreOffice justifies
  Arabic lines by widening the spaces, as Word does, instead of stretching words with kashidas.
* Parentheses, dashes, the plus sign, ellipsis, copyright sign and other punctuation that the Noto Arabic
  fonts lack are added, so a line of Arabic never borrows them from another font.
