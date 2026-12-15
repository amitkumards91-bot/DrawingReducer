#!/usr/bin/env python3
"""Drawing Reducer: attach PDF/TIF -> click Reduce -> smaller file in the Reduced_Files folder."""
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import reduce_drawing as rd


class ReducerFrame(ttk.Frame):
    """The Drawing Reducer screen. It sits in a tab of drawing_tools.py, or alone in a window (App below)."""

    def __init__(self, master):
        super().__init__(master)
        self.files = []
        self.outputs = []
        self.q = queue.Queue()
        self.busy = False

        pad = {"padx": 12, "pady": 6}
        ttk.Label(self, text="Drawing Size Reducer", font=("Segoe UI", 16, "bold")).pack(anchor="w", **pad)
        ttk.Label(self, text="Attach PDF / TIF files. Lines and dimensions are kept; only the file size is reduced.",
                  wraplength=640).pack(anchor="w", padx=12)

        row = ttk.Frame(self); row.pack(fill="x", **pad)
        self.attach_btn = ttk.Button(row, text="1. Attach file(s)...", command=self.attach)
        self.attach_btn.pack(side="left")
        self.remove_btn = ttk.Button(row, text="Remove selected", command=self.remove_selected, state="disabled")
        self.remove_btn.pack(side="left", padx=(10, 0))
        self.clear_btn = ttk.Button(row, text="Remove all", command=self.remove_all, state="disabled")
        self.clear_btn.pack(side="left", padx=(6, 0))
        self.lbl = ttk.Label(row, text="No file selected", foreground="#666")
        self.lbl.pack(side="left", padx=10)

        box = ttk.Frame(self); box.pack(fill="x", padx=12)
        self.listbox = tk.Listbox(box, height=5, selectmode="extended", activestyle="none", exportselection=False)
        sb = ttk.Scrollbar(box, orient="vertical", command=self.listbox.yview)
        self.listbox.config(yscrollcommand=sb.set)
        self.listbox.pack(side="left", fill="x", expand=True)
        sb.pack(side="left", fill="y")
        self.listbox.bind("<<ListboxSelect>>", lambda e: self.refresh())
        self.listbox.bind("<Delete>", lambda e: self.remove_selected())
        ttk.Label(self, text="Tip: click a file to select it (Ctrl or Shift for several), then press Remove selected or the Delete key.",
                  foreground="#666").pack(anchor="w", padx=12)

        opt = ttk.Frame(self); opt.pack(fill="x", padx=12)
        ttk.Label(opt, text="Target size (MB):").pack(side="left")
        self.target = tk.StringVar(value="1")
        ttk.Spinbox(opt, from_=0.1, to=50, increment=0.1, width=6, textvariable=self.target).pack(side="left", padx=6)
        ttk.Label(opt, text="Output:").pack(side="left", padx=(20, 0))
        self.fmt = tk.StringVar(value="pdf")
        ttk.Combobox(opt, textvariable=self.fmt, values=["pdf", "tif"], width=5, state="readonly").pack(side="left", padx=6)

        self.btn = ttk.Button(self, text="2. Reduce size", command=self.start, state="disabled")
        self.btn.pack(anchor="w", **pad)
        self.bar = ttk.Progressbar(self, mode="indeterminate"); self.bar.pack(fill="x", padx=12)

        self.log = tk.Text(self, height=12, state="disabled", wrap="word", bg="#fafafa")
        self.log.pack(fill="both", expand=True, **pad)

        bot = ttk.Frame(self); bot.pack(fill="x", **pad)
        self.openbtn = ttk.Button(bot, text="Output Folder Location", command=self.open_folder, state="disabled")
        self.openbtn.pack(side="left")
        self.after(100, self.poll)

    def write(self, msg):
        self.log.config(state="normal"); self.log.insert("end", msg + "\n")
        self.log.see("end"); self.log.config(state="disabled")

    def attach(self):
        f = filedialog.askopenfilenames(title="Select PDF / TIF",
            filetypes=[("Drawings / scans", "*.pdf *.tif *.tiff *.png *.jpg *.jpeg"), ("All files", "*.*")])
        if f:
            known = {os.path.normcase(os.path.abspath(x)) for x in self.files}
            for x in f:
                key = os.path.normcase(os.path.abspath(x))
                if key not in known:          # the same file is not added twice
                    self.files.append(x)
                    known.add(key)
            self.refresh()

    def remove_selected(self):
        if self.busy:
            return
        picked = set(self.listbox.curselection())
        if not picked:
            return
        self.files = [x for i, x in enumerate(self.files) if i not in picked]
        self.listbox.selection_clear(0, "end")     # nothing stays selected, so a second click cannot remove another file
        self.refresh()

    def remove_all(self):
        if self.busy:
            return
        self.files = []
        self.refresh()

    def refresh(self):
        """Show the attached files and switch the buttons on or off."""
        keep = set(self.listbox.curselection())
        self.listbox.delete(0, "end")
        for x in self.files:
            self.listbox.insert("end", os.path.basename(x) + "    (" + os.path.dirname(x) + ")")
        for i in keep:
            if i < len(self.files):
                self.listbox.selection_set(i)
        n = len(self.files)
        self.lbl.config(text=("No file selected" if n == 0 else f"{n} file(s) attached"),
                        foreground="#666" if n == 0 else "#000")
        idle = "disabled" if self.busy else "normal"
        self.btn.config(state="normal" if (n and not self.busy) else "disabled")
        self.attach_btn.config(state=idle)
        self.remove_btn.config(state="normal" if (n and self.listbox.curselection() and not self.busy) else "disabled")
        self.clear_btn.config(state="normal" if (n and not self.busy) else "disabled")

    def start(self):
        try:
            target = float(self.target.get())
        except ValueError:
            return messagebox.showerror("Error", "Target size must be a number.")
        self.busy = True
        self.refresh()
        self.openbtn.config(state="disabled")
        self.outputs = []; self.bar.start(12)
        threading.Thread(target=self.work, args=(list(self.files), target, self.fmt.get()), daemon=True).start()

    def work(self, files, target, fmt):
        for f in files:
            self.q.put(("log", f"Processing: {os.path.basename(f)}"))
            try:
                out = rd.process(f, None, fmt, target, log=lambda m: self.q.put(("log", m)))
                self.outputs.append(out)
            except (Exception, SystemExit) as e:
                self.q.put(("log", f"  ERROR: {e}"))
        self.q.put(("done", None))

    def poll(self):
        try:
            while True:
                kind, msg = self.q.get_nowait()
                if kind == "log":
                    self.write(msg)
                else:
                    self.bar.stop(); self.busy = False; self.refresh()
                    if self.outputs:
                        self.openbtn.config(state="normal")
                        self.write("\nDone. Your original files were not changed.")
        except queue.Empty:
            pass
        self.after(100, self.poll)

    def open_folder(self):
        if not self.outputs:
            return
        seen = set()
        for out in self.outputs:                      # one window per folder (at most 5), file selected
            path = os.path.normpath(out)
            folder = os.path.dirname(path)
            if folder in seen or not os.path.exists(path):
                continue
            seen.add(folder)
            if len(seen) > 5:
                break
            if sys.platform.startswith("win"):
                subprocess.Popen(["explorer", "/select,", path])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-R", path])
            else:
                subprocess.Popen(["xdg-open", folder])


class App(tk.Tk):
    """Drawing Reducer on its own (without the Drawing Cleaner tab)."""

    def __init__(self):
        super().__init__()
        self.title("Drawing Size Reducer")
        self.geometry("700x600")
        self.minsize(620, 520)
        ReducerFrame(self).pack(fill="both", expand=True)


if __name__ == "__main__":
    App().mainloop()
