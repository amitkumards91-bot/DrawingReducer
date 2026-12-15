"""
output_location.py  -  ONE output folder for both tools (Drawing Reducer and Drawing Cleaner).

Every result is saved in the folder  Reduced_Files  that sits next to the program.

Optional: to save in a shared network folder instead, create a text file  output_folder.txt  next to the program
containing one line, for example   \\\\HOSTNAME\\Reduced_Files   (when that folder cannot be reached, the local
Reduced_Files folder is used and the log says so).
"""
import os
import subprocess
import sys

if getattr(sys, "frozen", False):          # running as the packaged .exe
    HERE = os.path.dirname(os.path.abspath(sys.executable))
else:                                      # running as a normal Python script
    HERE = os.path.dirname(os.path.abspath(__file__))
LOCAL = os.path.join(HERE, "Reduced_Files")


def configured_folder():
    try:
        with open(os.path.join(HERE, "output_folder.txt"), encoding="utf-8-sig") as f:
            return f.readline().strip().strip('"') or None
    except OSError:
        return None


def output_folder(log=None):
    """The folder where results are written (created when missing)."""
    shared = configured_folder()
    if shared and os.path.isdir(shared):
        return shared
    if shared and log:
        log(f"  Shared folder not reachable ({shared}); saving in the local Reduced_Files folder instead.")
    try:
        os.makedirs(LOCAL, exist_ok=True)
        probe = os.path.join(LOCAL, ".write_test")
        with open(probe, "w") as f:
            f.write("")
        os.remove(probe)
        return LOCAL
    except OSError:
        # the program sits in a read-only place (for example Program Files)
        alt = os.path.join(os.path.expanduser("~"), "Documents", "Reduced_Files")
        os.makedirs(alt, exist_ok=True)
        if log:
            log(f"  Cannot write next to the program; saving in: {alt}")
        return alt


def reveal(path=None):
    """Open File Explorer on the saved file (selected) or, without a file, on the output folder."""
    if path and os.path.exists(path):
        path = os.path.normpath(path)
        if sys.platform.startswith("win"):
            subprocess.Popen(["explorer", "/select,", path])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", path])
        else:
            subprocess.Popen(["xdg-open", os.path.dirname(path)])
        return
    folder = output_folder()
    if sys.platform.startswith("win"):
        os.startfile(folder)                                   # noqa: B606 (Windows only)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", folder])
    else:
        subprocess.Popen(["xdg-open", folder])
