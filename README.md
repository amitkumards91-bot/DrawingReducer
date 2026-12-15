# Drawing Size Reducer

A small free tool that makes scanned drawings (PDF, TIF, PNG, JPG) much smaller
without losing lines, dimensions or text. Your original files are never changed.

Typical result on a black-and-white line drawing: **13.5 MB -> about 40 KB**.

## Easiest: the Windows program (no Python needed)

1. Download **DrawingReducer-windows.zip** and unzip it.
2. Double-click **DrawingReducer.exe**.
   The first start takes a few seconds while it unpacks itself.
3. If Windows shows "Windows protected your PC", click **More info -> Run
   anyway**. This happens with every new program that is not code-signed.
   If you prefer, you can read the source code here and build the program
   yourself (see "Build the .exe" below).

## How it works

The tool looks at each page and picks the best method:

| Page type            | Saved as                          |
|----------------------|-----------------------------------|
| Black and white line drawing | 1-bit CCITT G4 (lossless, tiny) |
| Grey scan with shading       | Grey JPEG, quality lowered only as far as needed |
| Colour page                  | Colour JPEG, quality lowered only as far as needed |

Safety checks: a file already under your target size is copied unchanged, a
result that would be bigger is discarded (the original is kept), and existing
files are never overwritten.

## Use

1. Click **1. Attach file(s)** and pick your PDF / TIF files.
2. Set the **target size** (MB) and the **output format** (pdf or tif).
3. Click **2. Reduce size**.
4. Results are saved in a folder called **Reduced_Files** next to the program,
   with `_reduced` added to the file name.

Tip: choose **pdf** for grey and colour drawings. TIF output is best for
black-and-white drawings; colour TIF files are much larger.

## Run from source (needs Python)

**Windows:** install Python 3.9 or newer from https://www.python.org/downloads/
(tick **Add Python to PATH**), then double-click **start_drawing_reducer.bat**.
The first run installs the libraries automatically.

**Mac / Linux:**

```
pip install -r requirements.txt
python3 reduce_app.py
```

On Linux you may also need Tkinter: `sudo apt install python3-tk`.

### Command line

```
python reduce_drawing.py drawing.pdf
python reduce_drawing.py scan.tif --out-format pdf --target-mb 1
python reduce_drawing.py a.pdf b.tif --out-format tif
```

## Build the .exe yourself

**Option A - on a Windows computer with Python:** double-click
**build_exe.bat**. When it finishes, your program is `dist\DrawingReducer.exe`.

**Option B - without Windows or Python (GitHub does the work):**
1. Put this folder in a GitHub repository (the folder `.github/workflows` must
   be included).
2. Open the repository's **Actions** tab, choose **Build Windows exe**, click
   **Run workflow**.
3. When it finishes, download **DrawingReducer-windows** from the run page.
   To publish it as a download, create a **Release** with a tag such as `v1.1`;
   the zip is attached automatically.

## Please note

- **Test on copies first and check the result by zooming in.** Converting to
  black and white is lossless afterwards, but very faint lines in a poor scan
  can be lost at the threshold step.
- The target size mainly affects grey and colour pages. Black and white pages
  are already as small as this method can make them.
- Optional: to save results in a shared network folder, create a file named
  `output_folder.txt` next to the program with one line, the folder path.

## License

MIT - see `LICENSE`. Third-party libraries are listed in
`THIRD_PARTY_NOTICES.md`. The software is provided as is, with no warranty.
