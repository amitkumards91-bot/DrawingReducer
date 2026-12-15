# Changes

## 1.1
- New: Windows `.exe` that runs without Python (see README).
- PDF reading now uses pypdfium2 and pikepdf instead of PyMuPDF (removes the
  AGPL license requirement). Results on the same test PDFs are identical.
- Fix: multi-page PDF/TIF files that mix black-and-white, grey and colour pages
  could not be saved as TIF. Mixed pages are now saved in one common mode.
- The packaged program saves results next to the .exe (or in
  Documents\Reduced_Files when that place is read-only).
- The scan resolution of a PDF is now read from the file itself.

## 1.0
- First release.
