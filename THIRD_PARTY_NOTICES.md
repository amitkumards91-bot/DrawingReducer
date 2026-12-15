# Third-party libraries

Drawing Reducer uses the libraries below. When you run it from source they are
downloaded by `pip`; the Windows `.exe` contains copies of them. Each library
keeps its own license (check each project page for the exact, current terms).

| Library   | Used for                                     | License                         |
|-----------|----------------------------------------------|---------------------------------|
| Pillow    | Reading and writing images, TIF/JPEG output  | HPND (permissive)               |
| NumPy     | Fast pixel operations                        | BSD                             |
| img2pdf   | Lossless PDF output                          | LGPL                            |
| pikepdf   | Reading scans stored inside PDFs             | MPL 2.0                         |
| pypdfium2 | Drawing PDF pages (contains PDFium)          | BSD-3 / Apache 2.0              |
| PyInstaller | Building the .exe (build time only)        | GPL with an exception that allows any license for the built program |
| Tkinter / Python | The program window and runtime        | Python Software Foundation License |

**About the LGPL / MPL libraries inside the .exe:** the complete source code of
this program is public, and every library above is a normal, unmodified,
replaceable download, so anyone can rebuild the `.exe` with their own copy.

This list is a good-faith summary, not legal advice. If you plan to sell this
program, read each license first.

PyMuPDF (AGPL) was used in version 1.0 and has been removed in version 1.1.
