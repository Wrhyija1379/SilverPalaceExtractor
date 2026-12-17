# -*- coding: utf-8 -*-
"""Batch-render character previews with Blender (headless).

For each character under ../output/<Name>/manifest.json:
  import all ROLE parts (Body/Face/Hair/Hat/...) and render previews/<Name>.png

Usage:
  py -3.13 render_previews.py [--only Skink,Munin] [--weapons] [--resolution 900x1200]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SHOWCASE = Path(__file__).resolve().parents[1]
ROOT = SHOWCASE.parent
OUTPUT = ROOT / "output"
PREVIEWS = SHOWCASE / "previews"
LOGS = SHOWCASE / "logs"
BLENDER_SCRIPT = Path(__file__).resolve().parent / "blender_render_character.py"


def find_blender() -> str:
    for cand in (
        os.environ.get("BLENDER_EXE"),
        ROOT.parent / "tools" / "blender" / "blender-4.4.3-windows-x64" / "blender.exe",
        Path(r"E:\programs\vibe coding\tools\blender\blender-4.4.3-windows-x64\blender.exe"),
        Path(r"C:\Program Files\Blender Foundation\Blender 4.4\blender.exe"),
    ):
        if cand and Path(cand).is_file():
            return str(cand)
    raise SystemExit("找不到 blender.exe；请设置环境变量 BLENDER_EXE")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--weapons", action="store_true", help="include weapon parts in the portrait (default: role parts only)")
    ap.add_argument("--resolution", default="900x1200")
    args = ap.parse_args()
    w, h = (int(x) for x in args.resolution.lower().split("x"))
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    blender = find_blender()
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)

    # build_data.py marks the canonical portrait parts with "preview": true
    # (core role Body/Face/Hair01/Hat/Fur; no State01, Hair02, alternate Face, pet or prop).
    data = json.loads((SHOWCASE / "data" / "characters.json").read_text(encoding="utf-8"))
    chars = data.get("characters") or []
    if only:
        chars = [c for c in chars if c["id"] in only]

    ok = fail = 0
    log_lines = []
    for i, ch in enumerate(chars, 1):
        name = ch["id"]
        parts = ch.get("parts") or []
        use = [p for p in parts if (args.weapons and p.get("kind") == "role") or p.get("preview")]
        files = []
        for p in use:
            f = Path(p["glb"]).resolve() if Path(p["glb"]).is_absolute() else (SHOWCASE / p["glb"]).resolve()
            if f.is_file():
                files.append(str(f))
        if not files:
            print(f"[{i}/{len(chars)}] {name}: no files, skip", flush=True)
            fail += 1
            continue
        out_png = PREVIEWS / f"{name}.png"
        spec = {"files": files, "out": str(out_png), "resolution": [w, h]}
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
            json.dump(spec, tf, ensure_ascii=False)
            spec_path = tf.name
        t0 = time.time()
        try:
            cp = subprocess.run([blender, "-b", "--factory-startup", "--python", str(BLENDER_SCRIPT), "--", spec_path],
                                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
            lines = (cp.stdout or "").splitlines()
            stat = next((l for l in lines if l.startswith("CHAR_STATS")), "")
            done = "CHAR_RENDERED" in (cp.stdout or "")
            if done and out_png.is_file():
                ok += 1
                msg = f"[{i}/{len(chars)}] {name}: OK {time.time()-t0:.1f}s {stat}"
            else:
                fail += 1
                msg = f"[{i}/{len(chars)}] {name}: FAILED rc={cp.returncode} {cp.stderr[-500:]}"
            print(msg, flush=True)
            log_lines.append(msg + "\n" + "\n".join(lines[-12:]) + "\n")
        except Exception as exc:  # noqa: BLE001
            fail += 1
            msg = f"[{i}/{len(chars)}] {name}: ERROR {exc}"
            print(msg, flush=True)
            log_lines.append(msg + "\n")
        finally:
            try:
                os.unlink(spec_path)
            except OSError:
                pass

    (LOGS / "render_previews.log").write_text("\n".join(log_lines), encoding="utf-8")
    print(f"DONE ok={ok} fail={fail} previews={PREVIEWS}")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
