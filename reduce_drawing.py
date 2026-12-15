#!/usr/bin/env python3
"""
reduce_drawing.py  -  Shrink scanned drawings (PDF / TIF / PNG / JPG) without
losing lines, dimensions or text.

USAGE
    python reduce_drawing.py                      # opens a file-picker window
    python reduce_drawing.py drawing.pdf          # writes Reduced_Files/drawing_reduced.pdf
    python reduce_drawing.py scan.tif -o out.pdf --target-mb 1
    python reduce_drawing.py a.pdf b.tif --out-format tif

HOW IT PICKS THE BEST OUTPUT (mode "auto")
    * Line drawing / black-and-white scan  -> 1-bit CCITT G4 (lossless, tiny)
    * Grey scan with real shading          -> 8-bit grey JPEG, quality lowered
                                              only as far as needed
    * Colour page                          -> colour JPEG, quality lowered
                                              only as far as needed
    Resolution is never reduced unless the target size cannot be reached
    otherwise (and only for grey/colour pages, never for line drawings).

REQUIREMENTS
    pip install pillow numpy
    PDF input needs:  pypdfium2 (pip install pypdfium2) and pikepdf (installed
    together with img2pdf)  -  or, as a fallback, poppler-utils (pdftoppm).  Optional: img2pdf (pip install img2pdf) - gives
    slightly cleaner PDF output; Pillow is used if it is missing.
"""
import argparse
import io
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageFile

import output_location as ol      # one common output folder: Reduced_Files

Image.MAX_IMAGE_PIXELS = None  # large engineering drawings are fine

try:
    import pypdfium2 as pdfium   # renders PDF pages (permissive license)
except Exception:
    pdfium = None
try:
    import pikepdf               # reads PDF structure / embedded scans (permissive license)
except Exception:
    pikepdf = None
try:
    import img2pdf
except Exception:
    img2pdf = None

SUPPORTED = (".pdf", ".tif", ".tiff", ".png", ".jpg", ".jpeg", ".bmp")


# --------------------------------------------------------------------------
# Loading pages
# --------------------------------------------------------------------------
def native_pdf_image(path, page_no):
    """If the page is a single embedded scan, return (image, dpi) at its
    ORIGINAL pixels (no re-sampling = no blur). Otherwise return None."""
    if pikepdf is None:
        return None
    try:
        with pikepdf.open(path) as pdf:
            page = pdf.pages[page_no - 1]
            imgs = list(page.images.values())
            if len(imgs) != 1:
                return None
            pimg = pikepdf.PdfImage(imgs[0])
            im = pimg.as_pil_image()
            im.load()
            # real resolution = image pixels / page width in inches
            box = [float(v) for v in page.mediabox]
            width_in = abs(box[2] - box[0]) / 72.0
            rot = int(page.get("/Rotate", 0)) % 180
            if rot == 90:
                width_in = abs(box[3] - box[1]) / 72.0
            dpi = int(round(im.width / width_in)) if width_in > 0 else 200
            if not 30 <= dpi <= 2400:
                dpi = 200
            return im, dpi
    except Exception:
        return None


def load_pdf_pages(path, dpi=None):
    """Yield (PIL.Image, dpi) for every page of a PDF."""
    if pdfium is not None:
        doc = pdfium.PdfDocument(path)
        n = len(doc)
    elif pikepdf is not None:
        with pikepdf.open(path) as pdf:
            n = len(pdf.pages)
        doc = None
    elif shutil.which("pdfinfo"):
        info = subprocess.run(["pdfinfo", path], capture_output=True, text=True).stdout
        n = int([l for l in info.splitlines() if l.startswith("Pages:")][0].split()[1])
        doc = None
    else:
        sys.exit("PDF input needs pypdfium2 (pip install pypdfium2) or poppler-utils.")
    for i in range(1, n + 1):
        if dpi is None:                      # default: use the embedded scan as-is
            nat = native_pdf_image(path, i)
            if nat:
                yield nat
                continue
        d = dpi or 200                       # vector / mixed pages: render
        if doc is not None:
            bitmap = doc[i - 1].render(scale=d / 72.0)
            yield bitmap.to_pil().convert("RGB"), d
        else:
            with tempfile.TemporaryDirectory() as tmp:
                subprocess.run(["pdftoppm", "-r", str(d), "-f", str(i), "-l", str(i),
                                "-png", path, os.path.join(tmp, "p")], check=True)
                img = Image.open(os.path.join(tmp, sorted(os.listdir(tmp))[0]))
                img.load()
            yield img, d


def load_image_pages(path):
    """Yield (PIL.Image, dpi) for each frame of a TIFF / PNG / JPG."""
    img = Image.open(path)
    n = getattr(img, "n_frames", 1)
    for i in range(n):
        img.seek(i)
        frame = img.copy()
        dpi = frame.info.get("dpi", (200, 200))[0] or 200
        yield frame, int(round(float(dpi)))


def load_pages(path, dpi=None):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        return load_pdf_pages(path, dpi)
    if ext in SUPPORTED:
        return load_image_pages(path)
    sys.exit(f"Unsupported file type: {ext}  (use PDF, TIF, PNG, JPG)")


# --------------------------------------------------------------------------
# Analysis + compression
# --------------------------------------------------------------------------
def classify(img):
    """Return 'bw', 'gray' or 'color'."""
    if img.mode == "1":
        return "bw"
    rgb = img.convert("RGB")
    step = max(1, max(rgb.size) // 1500)          # sample, do NOT blur
    arr = np.asarray(rgb)[::step, ::step].astype(int)
    sat = arr.max(axis=2) - arr.min(axis=2)
    if (sat > 40).mean() > 0.01:
        return "color"
    g = arr.mean(axis=2)
    mid = ((g >= 70) & (g <= 185)).mean()          # share of real grey tones
    # drawings/text scans: almost only black ink on white paper
    return "bw" if mid < 0.08 else "gray"


def otsu(gray_arr):
    hist = np.bincount(gray_arr.ravel(), minlength=256).astype(float)
    total = hist.sum()
    sum_all = (np.arange(256) * hist).sum()
    w_b = sum_b = 0.0
    best, thr = 0.0, 128
    for t in range(256):
        w_b += hist[t]
        if w_b == 0:
            continue
        w_f = total - w_b
        if w_f == 0:
            break
        sum_b += t * hist[t]
        m_b, m_f = sum_b / w_b, (sum_all - sum_b) / w_f
        var = w_b * w_f * (m_b - m_f) ** 2
        if var > best:
            best, thr = var, t
    return thr


def to_bw(img, threshold=None):
    g = np.asarray(img.convert("L"))
    if threshold is None:
        # Slightly above Otsu so faint thin lines survive; capped for safety
        threshold = int(min(max(otsu(g) + 25, 140), 200))
    return Image.fromarray(((g >= threshold) * 255).astype(np.uint8)).convert("1"), threshold


def jpeg_bytes(img, q):
    ImageFile.MAXBLOCK = max(ImageFile.MAXBLOCK, 2 ** 26)   # big pages need a big encoder buffer
    b = io.BytesIO()
    try:
        img.save(b, "JPEG", quality=q, optimize=True, progressive=True, subsampling=0)
    except OSError:                                          # "broken data stream": retry the plain way
        b = io.BytesIO()
        img.save(b, "JPEG", quality=q, subsampling=0)
    return b.getvalue()


def compress_page(img, dpi, mode, threshold, budget_bytes):
    """Return (PIL image ready to save, description, dpi)."""
    kind = classify(img) if mode == "auto" else mode
    if kind == "bw":
        bw, thr = to_bw(img, threshold)
        return bw, f"1-bit CCITT G4 lossless (threshold {thr})", dpi
    work = img.convert("L") if kind == "gray" else img.convert("RGB")
    scale = 1.0
    while True:
        cur = work if scale == 1.0 else work.resize(
            (int(work.width * scale), int(work.height * scale)), Image.LANCZOS)
        for q in (92, 88, 84, 80, 75, 70):
            if len(jpeg_bytes(cur, q)) <= budget_bytes:
                return cur, f"{kind} JPEG q={q}" + (f", scaled {scale:.2f}" if scale < 1 else ""), int(dpi * scale)
        if scale <= 0.5:  # give up shrinking; return best effort
            return cur, f"{kind} JPEG q=70 (target not reachable)", int(dpi * scale)
        scale -= 0.1


# --------------------------------------------------------------------------
# Writing output
# --------------------------------------------------------------------------
def save_pdf(pages, out_path):
    """pages: list of (PIL image, dpi). Writes a PDF keeping CCITT/JPEG streams."""
    if img2pdf is not None:
        blobs = []
        for im, dpi in pages:
            b = io.BytesIO()
            if im.mode == "1":
                im.save(b, "TIFF", compression="group4", dpi=(dpi, dpi))
            else:
                im.save(b, "JPEG", quality=100, dpi=(dpi, dpi))  # placeholder, replaced below
            blobs.append(b)
        # JPEG pages must be written at their chosen quality, so rebuild those
        final = []
        for (im, dpi), b in zip(pages, blobs):
            if im.mode == "1":
                final.append(b.getvalue())
            else:
                q = getattr(im, "_chosen_q", 85)
                jb = io.BytesIO()
                im.save(jb, "JPEG", quality=q, optimize=True, dpi=(dpi, dpi))
                final.append(jb.getvalue())
        layout = [img2pdf.get_fixed_dpi_layout_fun((p[1], p[1])) for p in pages][0]
        with open(out_path, "wb") as f:
            f.write(img2pdf.convert(final, layout_fun=layout))
        return
    first, *rest = [p[0] for p in pages]
    first.save(out_path, "PDF", save_all=True, append_images=rest,
               resolution=float(pages[0][1]), quality=85)


def save_tif(pages, out_path):
    imgs = [p[0] for p in pages]
    if len({im.mode for im in imgs}) > 1:
        # A TIFF file cannot mix colour modes between pages, so bring mixed
        # pages (black/white + grey + colour) to the richest mode among them.
        target = "L" if all(im.mode in ("1", "L") for im in imgs) else "RGB"
        imgs = [im if im.mode == target else im.convert(target) for im in imgs]
    for im in imgs:                       # drop leftovers of an earlier JPEG save; they
        im.info = {}                      # make Pillow's multi-page TIFF writer fail
        for leftover in ("encoderinfo", "encoderconfig", "_default_encoderinfo"):
            if hasattr(im, leftover):
                delattr(im, leftover)
    first, *rest = imgs
    comp = "group4" if first.mode == "1" else "tiff_adobe_deflate"
    first.save(out_path, save_all=True, append_images=rest, compression=comp,
               dpi=(pages[0][1], pages[0][1]))


# --------------------------------------------------------------------------
# Main workflow
# --------------------------------------------------------------------------
def unique_path(folder, name):
    """folder/name, or folder/name_2, _3 ... if that already exists (an older result is never overwritten)."""
    base, ext = os.path.splitext(name)
    out = os.path.join(folder, name)
    n = 2
    while os.path.exists(out):
        out = os.path.join(folder, f"{base}_{n}{ext}")
        n += 1
    return out


def fallback_folder():
    """Used only when the folder of the original cannot be written to (still on THIS computer)."""
    folder = os.path.join(os.path.expanduser("~"), "Documents", "Reduced Drawings")
    os.makedirs(folder, exist_ok=True)
    return folder


def process(path, out_path=None, out_format="pdf", target_mb=1.0, dpi=None,
            mode="auto", threshold=None, log=print):
    auto_name = out_path is None
    if auto_name:
        base, _ = os.path.splitext(path)
        folder = ol.output_folder(log)              # the common Reduced_Files folder
        out_path = unique_path(folder, os.path.basename(base) + f"_reduced.{out_format}")
    src_size = os.path.getsize(path)
    src_ext = os.path.splitext(path)[1].lower()
    same_format = (src_ext == ".pdf") if out_format == "pdf" else (src_ext in (".tif", ".tiff"))

    def copy_original(why):
        """Keep the original content as the 'reduced' file (same folder rules as a normal result)."""
        nonlocal out_path
        try:
            shutil.copy2(path, out_path)
        except OSError as e:
            if not auto_name:
                raise
            out_path = unique_path(fallback_folder(), os.path.basename(out_path))
            log(f"  The folder of the original cannot be written to ({e.strerror or e}); saving in: {os.path.dirname(out_path)}")
            shutil.copy2(path, out_path)
        log(f"  {why}  {src_size/1024/1024:.2f} MB, copied unchanged  saved: {out_path}")
        return out_path

    if same_format and src_size <= target_mb * 1024 * 1024:
        return copy_original("Already smaller than the target size - nothing to reduce.")
    pages_in = list(load_pages(path, dpi))
    budget = int(target_mb * 1024 * 1024 / max(1, len(pages_in)))

    pages_out = []
    for i, (img, d) in enumerate(pages_in, 1):
        im, desc, nd = compress_page(img, d, mode, threshold, budget)
        # remember the JPEG quality picked so the writer reproduces it
        if desc.startswith(("gray", "color")) and "q=" in desc:
            im._chosen_q = int(desc.split("q=")[1].split()[0].rstrip(",)"))
        pages_out.append((im, nd))
        log(f"  page {i}: {img.width}x{img.height}px @ {d} dpi -> {desc}")

    writer = save_pdf if out_format == "pdf" else save_tif
    try:
        writer(pages_out, out_path)
    except OSError as e:
        if not auto_name:
            raise
        try:
            os.remove(out_path)
        except OSError:
            pass
        out_path = unique_path(fallback_folder(), os.path.basename(out_path))
        log(f"  The folder of the original cannot be written to ({e.strerror or e}); saving in: {os.path.dirname(out_path)}")
        writer(pages_out, out_path)
    new_size = os.path.getsize(out_path)
    if same_format and new_size >= src_size:
        try:
            os.remove(out_path)
        except OSError:
            pass
        return copy_original("Re-compressing would make the file bigger, so the original was kept.")
    log(f"  {src_size/1024/1024:.2f} MB -> {new_size/1024/1024:.2f} MB "
        f"({100 - 100*new_size/src_size:.0f}% smaller)  saved: {out_path}")
    return out_path


def pick_files_gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox
    root = tk.Tk()
    root.withdraw()
    files = filedialog.askopenfilenames(
        title="Attach PDF / TIF files to reduce",
        filetypes=[("Drawings / scans", "*.pdf *.tif *.tiff *.png *.jpg *.jpeg"),
                   ("All files", "*.*")])
    return root, files, messagebox


def main():
    ap = argparse.ArgumentParser(description="Reduce PDF/TIF scan size without losing detail.")
    ap.add_argument("files", nargs="*", help="input PDF/TIF/PNG/JPG files")
    ap.add_argument("-o", "--output", help="output file (single input only)")
    ap.add_argument("--out-format", choices=["pdf", "tif"], default="pdf")
    ap.add_argument("--target-mb", type=float, default=1.0,
                    help="size goal in MB (only affects grey/colour pages)")
    ap.add_argument("--dpi", type=int, help="force render DPI for PDF input (default: native)")
    ap.add_argument("--mode", choices=["auto", "bw", "gray", "color"], default="auto")
    ap.add_argument("--threshold", type=int, help="manual black/white threshold 0-255")
    a = ap.parse_args()

    gui = None
    if not a.files:
        try:
            gui = pick_files_gui()
        except Exception:
            ap.error("no input files given (and no GUI available)")
        a.files = list(gui[1])
        if not a.files:
            return
    if a.output and len(a.files) > 1:
        ap.error("-o works with a single input file only")

    results = []
    for f in a.files:
        print(f"Processing {f}")
        results.append(process(f, a.output, a.out_format, a.target_mb,
                               a.dpi, a.mode, a.threshold))
    if gui:
        gui[2].showinfo("Done", "Saved:\n" + "\n".join(results))
        gui[0].destroy()


if __name__ == "__main__":
    main()
