"""Windows game picker. Run from the extracted toolkit."""
from pathlib import Path
import subprocess
import sys
from tkinter import Tk, filedialog, messagebox, simpledialog

if __name__ == "__main__":
    root = Tk()
    root.withdraw()
    selected = filedialog.askopenfilename(title="Select the installed game, not the installer",
                                          filetypes=[("Game executable", "*.exe")])
    if selected:
        path = Path(selected)
        if "installer" in path.stem.lower() or "setup" in path.stem.lower():
            messagebox.showerror("ORTAIN", "Select the installed game executable.")
        else:
            choice = simpledialog.askinteger("ORTAIN-ROOT-INFINITE v4",
                                             "1   The Cube Infinite\n2   Nutty Sandbox",
                                             minvalue=1, maxvalue=2)
            if choice:
                game = ("infinite", "sandbox")[choice-1]
                result = subprocess.run([sys.executable, "-m", "ortain.launch", str(path.parent),
                                         "--game", game, "--entry", path.name, "--open"],
                                        cwd=Path(__file__).resolve().parent)
                if result.returncode:
                    messagebox.showerror("ORTAIN", "Launch failed. Check the console and game folder permissions.")
