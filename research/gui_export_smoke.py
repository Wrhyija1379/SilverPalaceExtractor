import importlib.util
import sys
import tkinter as tk
from pathlib import Path

gui_path = Path(sys.argv[1])
out_dir = Path(sys.argv[2])
spec = importlib.util.spec_from_file_location("sp_extract_gui", gui_path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

infos = []
warns = []
mod.messagebox.showinfo = lambda *a, **k: infos.append(a)
mod.messagebox.showwarning = lambda *a, **k: warns.append(a)
mod.messagebox.showerror = lambda *a, **k: infos.append(a)
mod.os.startfile = lambda *a, **k: None

root = tk.Tk()
app = mod.ExtractorApp(root)
state = {"phase": "wait-list"}


def poll_list():
    if app.busy or not app.characters:
        root.after(500, poll_list)
        return
    names = [app.listbox.get(i).split()[0] for i in range(app.listbox.size())]
    idx = names.index("Rex")
    app.out_var.set(str(out_dir))
    app.weapon_var.set(False)
    app.open_after_var.set(False)
    app.listbox.selection_clear(0, "end")
    app.listbox.selection_set(idx)
    app._update_count()
    state["phase"] = "exporting"
    state["name"] = names[idx]
    app.export_selected()
    root.after(800, poll_export)


def poll_export():
    if app.busy:
        root.after(500, poll_export)
        return
    state["phase"] = "done"
    state["status"] = app.status_var.get()
    state["infos"] = len(infos)
    state["warns"] = len(warns)
    log_text = app.log.get("1.0", "end")
    state["log_tail"] = log_text[-400:]
    root.after(200, app._on_close)


root.after(1000, poll_list)
root.after(90000, root.destroy)
root.mainloop()
print("GUI_EXPORT_SMOKE", state)
