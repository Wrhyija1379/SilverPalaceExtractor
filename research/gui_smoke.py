import importlib.util
import sys
import tkinter as tk
from pathlib import Path

gui_path = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("sp_extract_gui", gui_path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

root = tk.Tk()
root.geometry("1020x760+40+40")
app = mod.ExtractorApp(root)
result = {}


def inspect():
    result["chars"] = len(app.characters)
    result["listbox"] = app.listbox.size()
    result["game"] = app.game_var.get()
    result["status"] = app.status_var.get()
    result["busy"] = app.busy
    result["selected"] = list(app.listbox.curselection())
    if app.listbox.size() > 0:
        app.listbox.selection_clear(0, "end")
        app.listbox.selection_set(0)
        app._update_count()
        result["after_select_status"] = app.count_var.get()
    root.after(300, finish)


def finish():
    app._on_close()


root.after(11000, inspect)
root.mainloop()
print("GUI_SMOKE", result)
