#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""白银之城 · 人物模型提取器 — Tkinter 图形界面。

用法: py -3.13 sp_extract_gui.py
界面只负责选择与调度，真正的解包/导出由同一目录的 spe-cli.dll 完成。
"""

from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import tkinter as tk
from tkinter import filedialog, font, messagebox, ttk

try:
    import tkinter.scrolledtext as scrolledtext
except Exception:  # pragma: no cover
    scrolledtext = None

APP_TITLE = "白银之城 · 人物模型提取器"
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


# --------------------------------------------------------------------------- paths


def app_root() -> Path:
    here = Path(__file__).resolve()
    for p in (here.parent, *here.parents):
        if (p / "dist" / "spe-cli.dll").is_file() or (p / "src" / "SilverPalaceExtractor").is_dir():
            return p
    return here.parent


def find_cli_dll() -> Path:
    here = Path(__file__).resolve()
    candidates: list[Path | None] = [os.environ.get("SPE_CLI_DLL") and Path(os.environ["SPE_CLI_DLL"])]
    candidates += [here.parent / "spe-cli.dll", here.parent / "dist" / "spe-cli.dll"]
    for p in here.parents:
        candidates += [
            p / "dist" / "spe-cli.dll",
            p / "spe-cli.dll",
            p / "src" / "SilverPalaceExtractor" / "bin" / "Release" / "net10.0" / "spe-cli.dll",
        ]
    for c in candidates:
        if c and c.is_file():
            return c
    raise FileNotFoundError("找不到 spe-cli.dll。请先运行 scripts/build.ps1 并打包，或用 SPE_CLI_DLL 指定。")


def find_dotnet() -> str:
    found = shutil.which("dotnet")
    if found:
        return found
    for p in (r"C:\Program Files\dotnet\dotnet.exe", r"C:\Program Files (x86)\dotnet\dotnet.exe"):
        if os.path.isfile(p):
            return p
    raise FileNotFoundError("找不到 dotnet 运行时（需要 .NET 10）。")


def settings_file() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / "SilverPalaceExtractor" / "settings.json"


def load_settings() -> dict:
    try:
        return json.loads(settings_file().read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_settings(data: dict) -> None:
    try:
        settings_file().parent.mkdir(parents=True, exist_ok=True)
        settings_file().write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


# --------------------------------------------------------------------------- app


class ExtractorApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1020x760")
        self.root.minsize(880, 620)

        self.cli = find_cli_dll()
        self.dotnet = find_dotnet()
        self.characters: list[dict] = []
        self.busy = False
        self.q: queue.Queue = queue.Queue()
        self._settings = load_settings()

        default_out = self._settings.get("outputDir") or str(app_root() / "output")
        self.game_var = tk.StringVar(value=self._settings.get("gameRoot", ""))
        self.out_var = tk.StringVar(value=default_out)
        self.weapon_var = tk.BooleanVar(value=True)
        self.open_after_var = tk.BooleanVar(value=True)
        self.status_var = tk.StringVar(value="就绪")
        self.count_var = tk.StringVar(value="尚未读取角色列表")

        self._configure_style()
        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(120, self._poll_queue)
        self.root.after(350, self.refresh_characters)

    # ------------------------------------------------------------------ styling
    def _configure_style(self) -> None:
        try:
            font.nametofont("TkDefaultFont").configure(family="Microsoft YaHei UI", size=10)
            font.nametofont("TkTextFont").configure(family="Microsoft YaHei UI", size=10)
            font.nametofont("TkHeadingFont").configure(family="Microsoft YaHei UI", size=10, weight="bold")
        except Exception:
            pass
        style = ttk.Style(self.root)
        try:
            style.theme_use("vista")
        except Exception:
            pass
        style.configure("Title.TLabel", font=("Microsoft YaHei UI", 18, "bold"))
        style.configure("Sub.TLabel", foreground="#5a6473")
        style.configure("Accent.TButton", font=("Microsoft YaHei UI", 11, "bold"))

    # ------------------------------------------------------------------ layout
    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text=APP_TITLE, style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            outer,
            text="从本机已安装的《白银之城》中导出可编辑的角色 glTF 模型（含骨骼、权重、材质和内嵌贴图）",
            style="Sub.TLabel",
        ).pack(anchor="w", pady=(2, 12))

        # --- paths -----------------------------------------------------------
        paths = ttk.LabelFrame(outer, text="目录", padding=10)
        paths.pack(fill="x")
        paths.columnconfigure(1, weight=1)
        ttk.Label(paths, text="游戏目录").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(paths, textvariable=self.game_var).grid(row=0, column=1, sticky="ew", pady=4)
        ttk.Button(paths, text="浏览…", command=self._browse_game).grid(row=0, column=2, padx=(8, 0), pady=4)
        ttk.Label(paths, text="输出目录").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(paths, textvariable=self.out_var).grid(row=1, column=1, sticky="ew", pady=4)
        ttk.Button(paths, text="浏览…", command=self._browse_out).grid(row=1, column=2, padx=(8, 0), pady=4)
        ttk.Label(
            paths,
            text="游戏目录留空会自动探测；一般指向 …\\Silver Palace\\SilverPalace（含 Content 与 Saved）。",
            style="Sub.TLabel",
        ).grid(row=2, column=0, columnspan=3, sticky="w", pady=(4, 0))

        # --- toolbar ---------------------------------------------------------
        bar = ttk.Frame(outer)
        bar.pack(fill="x", pady=(12, 6))
        self.refresh_btn = ttk.Button(bar, text="① 读取角色列表", command=self.refresh_characters)
        self.refresh_btn.pack(side="left")
        ttk.Button(bar, text="全选", command=self._select_all).pack(side="left", padx=(10, 0))
        ttk.Button(bar, text="清除选择", command=self._clear_selection).pack(side="left", padx=(6, 0))
        ttk.Label(bar, textvariable=self.count_var, style="Sub.TLabel").pack(side="left", padx=(14, 0))

        # --- character list --------------------------------------------------
        list_frame = ttk.LabelFrame(outer, text="角色（可按住 Ctrl / Shift 多选）", padding=8)
        list_frame.pack(fill="both", expand=True)
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        self.listbox = tk.Listbox(
            list_frame,
            selectmode=tk.EXTENDED,
            exportselection=False,
            activestyle="none",
            font=("Microsoft YaHei UI", 11),
            height=12,
        )
        self.listbox.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.listbox.configure(yscrollcommand=sb.set)
        self.listbox.bind("<<ListboxSelect>>", lambda _e: self._update_count())

        # --- export controls --------------------------------------------------
        ctrl = ttk.Frame(outer)
        ctrl.pack(fill="x", pady=(10, 6))
        ttk.Checkbutton(ctrl, text="同时导出武器 / 手套等 Weapon 部件", variable=self.weapon_var).pack(side="left")
        ttk.Checkbutton(ctrl, text="导出完成后打开输出目录", variable=self.open_after_var).pack(side="left", padx=(16, 0))
        self.export_btn = ttk.Button(ctrl, text="② 导出所选角色", style="Accent.TButton", command=self.export_selected)
        self.export_btn.pack(side="right")
        self.export_btn.configure(state="disabled")

        # --- log -------------------------------------------------------------
        log_frame = ttk.LabelFrame(outer, text="日志", padding=6)
        log_frame.pack(fill="both", expand=True)
        self.log = tk.Text(log_frame, height=10, wrap="word", state="disabled", font=("Consolas", 9))
        self.log.pack(side="left", fill="both", expand=True)
        lsb = ttk.Scrollbar(log_frame, orient="vertical", command=self.log.yview)
        lsb.pack(side="right", fill="y")
        self.log.configure(yscrollcommand=lsb.set)
        self.log.tag_configure("err", foreground="#b3261e")

        # --- bottom bar ------------------------------------------------------
        bottom = ttk.Frame(outer)
        bottom.pack(fill="x", pady=(8, 0))
        self.progress = ttk.Progressbar(bottom, mode="indeterminate", length=180)
        self.progress.pack(side="left")
        ttk.Label(bottom, textvariable=self.status_var, style="Sub.TLabel").pack(side="left", padx=(12, 0))
        ttk.Button(bottom, text="打开输出目录", command=self._open_output).pack(side="right")

    # ------------------------------------------------------------------ helpers
    def _append_log(self, text: str, err: bool = False) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", text.rstrip("\n") + "\n", ("err",) if err else ())
        self.log.see("end")
        self.log.configure(state="disabled")

    def _set_busy(self, busy: bool, status: str | None = None) -> None:
        self.busy = busy
        state = "disabled" if busy else "normal"
        self.refresh_btn.configure(state=state)
        self.export_btn.configure(state=state if self.characters else "disabled")
        if busy:
            self.progress.start(12)
        else:
            self.progress.stop()
        if status is not None:
            self.status_var.set(status)

    def _poll_queue(self) -> None:
        try:
            while True:
                kind, data = self.q.get_nowait()
                if kind == "log":
                    self._append_log(data)
                elif kind == "log_err":
                    self._append_log(data, err=True)
                elif kind == "list_ok":
                    self._on_list_ok(data)
                elif kind == "list_fail":
                    self._on_list_fail(data)
                elif kind == "export_finished":
                    self._on_export_finished(*data)
        except queue.Empty:
            pass
        self.root.after(100, self._poll_queue)

    def _base_args(self) -> list[str]:
        args: list[str] = []
        game = self.game_var.get().strip().strip('"')
        if game:
            args += ["--game", game]
        return args

    # ------------------------------------------------------------------ paths UI
    def _browse_game(self) -> None:
        d = filedialog.askdirectory(title="选择 SilverPalace 资源根目录（含 Content 与 Saved）")
        if d:
            self.game_var.set(os.path.normpath(d))
            self.refresh_characters()

    def _browse_out(self) -> None:
        d = filedialog.askdirectory(title="选择输出目录")
        if d:
            self.out_var.set(os.path.normpath(d))

    def _open_output(self) -> None:
        out = self.out_var.get().strip()
        if not out:
            return
        Path(out).mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(out)  # type: ignore[attr-defined]
        except Exception as exc:
            messagebox.showerror("无法打开目录", str(exc))

    def _save_current_settings(self) -> None:
        self._settings["gameRoot"] = self.game_var.get().strip()
        self._settings["outputDir"] = self.out_var.get().strip()
        save_settings(self._settings)

    def _on_close(self) -> None:
        self._save_current_settings()
        self.root.destroy()

    # ------------------------------------------------------------------ list
    def refresh_characters(self) -> None:
        if self.busy:
            return
        self._save_current_settings()
        self._set_busy(True, "正在扫描游戏资源并读取角色列表…")
        self._append_log("正在读取角色列表（首次扫描约需 3–8 秒）…")
        args = ["list", "--json"] + self._base_args()

        def work() -> None:
            try:
                p = subprocess.run(
                    [self.dotnet, str(self.cli)] + args,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    creationflags=CREATE_NO_WINDOW,
                )
                if p.returncode != 0:
                    msg = (p.stderr or p.stdout or "").strip() or f"退出码 {p.returncode}"
                    self.q.put(("list_fail", msg))
                    return
                self.q.put(("list_ok", json.loads(p.stdout)))
            except Exception as exc:  # noqa: BLE001
                self.q.put(("list_fail", str(exc)))

        threading.Thread(target=work, daemon=True).start()

    def _on_list_ok(self, payload: dict) -> None:
        self.characters = payload.get("characters", [])
        if payload.get("game"):
            self.game_var.set(payload["game"])
        self.listbox.delete(0, "end")
        for c in self.characters:
            role = len(c.get("roleParts", []))
            weapon = len(c.get("weaponParts", []))
            self.listbox.insert("end", f"  {c['name']:<10} 角色部件 {role} 个 · 武器部件 {weapon} 个")
        self._set_busy(False, f"已读取 {len(self.characters)} 个角色 · {payload.get('files', '?')} 个游戏资源文件")
        self.count_var.set(f"共 {len(self.characters)} 个角色；请选择后点击「② 导出所选角色」")
        self._append_log(f"发现 {len(self.characters)} 个可导出角色：{', '.join(c['name'] for c in self.characters)}")
        if self.characters:
            self._select_all()

    def _on_list_fail(self, msg: str) -> None:
        self._set_busy(False, "读取角色列表失败")
        self._append_log("读取失败：" + msg, err=True)
        messagebox.showerror(
            "读取角色列表失败",
            msg + "\n\n请确认「游戏目录」指向：…\\Silver Palace\\SilverPalace（含 Content 与 Saved），"
            "并且游戏文件未被移动。",
        )

    # ------------------------------------------------------------------ selection
    def _select_all(self) -> None:
        self.listbox.selection_set(0, "end")
        self._update_count()

    def _clear_selection(self) -> None:
        self.listbox.selection_clear(0, "end")
        self._update_count()

    def _update_count(self) -> None:
        n = len(self.listbox.curselection())
        if self.characters:
            self.count_var.set(f"已选择 {n} / {len(self.characters)} 个角色")
            if not self.busy:
                self.export_btn.configure(state="normal" if n else "disabled")

    # ------------------------------------------------------------------ export
    def export_selected(self) -> None:
        if self.busy:
            return
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showinfo("未选择角色", "请先在上面的列表中选择至少一个角色。")
            return
        out = self.out_var.get().strip().strip('"')
        if not out:
            messagebox.showinfo("缺少输出目录", "请先选择输出目录。")
            return
        Path(out).mkdir(parents=True, exist_ok=True)
        self._save_current_settings()

        names = [self.characters[i]["name"] for i in sel]
        kind = "all" if self.weapon_var.get() else "role"
        self._set_busy(True, f"正在导出 {len(names)} 个角色…")
        self._append_log(f"\n开始导出 {len(names)} 个角色 → {out}（kind={kind}）")
        base = self._base_args()

        def work() -> None:
            ok = 0
            failed: list[str] = []
            for idx, name in enumerate(names, 1):
                self.q.put(("log", f"\n===== [{idx}/{len(names)}] {name} ====="))
                args = ["export", name, "--out", out, "--kind", kind] + base
                try:
                    p = subprocess.Popen(
                        [self.dotnet, str(self.cli)] + args,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        creationflags=CREATE_NO_WINDOW,
                    )
                    assert p.stdout is not None
                    for line in p.stdout:
                        self.q.put(("log", line.rstrip("\n")))
                    rc = p.wait()
                    if rc == 0:
                        ok += 1
                    else:
                        failed.append(name)
                except Exception as exc:  # noqa: BLE001
                    self.q.put(("log_err", "  [异常] " + str(exc)))
                    failed.append(name)
            self.q.put(("export_finished", (ok, failed, out)))

        threading.Thread(target=work, daemon=True).start()

    def _on_export_finished(self, ok: int, failed: list[str], out: str) -> None:
        self._set_busy(False, f"导出完成：成功 {ok} 个" + (f"，失败 {len(failed)} 个" if failed else ""))
        text = f"导出完成：成功 {ok} 个角色" + (f"，失败 {len(failed)} 个（{', '.join(failed)}）" if failed else "")
        self._append_log("\n" + text + f"\n输出目录：{out}")
        if self.open_after_var.get():
            try:
                os.startfile(out)  # type: ignore[attr-defined]
            except Exception:
                pass
        if failed:
            messagebox.showwarning("部分导出失败", text + "\n\n详情见日志。")
        else:
            messagebox.showinfo("导出完成", text + f"\n\n输出目录：\n{out}")


def main() -> int:
    try:
        if os.name == "nt":
            import ctypes

            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                pass
        root = tk.Tk()
        ExtractorApp(root)
        root.mainloop()
        return 0
    except Exception as exc:  # show a dialog when launched from a shortcut without a console
        try:
            from tkinter import Tk

            r = Tk()
            r.withdraw()
            messagebox.showerror(APP_TITLE, str(exc))
            r.destroy()
        except Exception:
            print(exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
