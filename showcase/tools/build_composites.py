# -*- coding: utf-8 -*-
"""Build one combined preview GLB per character (for the default full-character 3D view).

Reads data/characters.json preview flags, imports those parts in Blender, exports
showcase/composites/<Name>.glb.

Usage: py -3.13 build_composites.py [--only Skink,Munin]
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
COMPOSITES = SHOWCASE / "composites"
LOGS = SHOWCASE / "logs"
BLENDER_SCRIPT = Path(__file__).resolve().parent / "blender_export_composite.py"


def find_blender() -> str:
    for cand in (
        os.environ.get("BLENDER_EXE"),
        ROOT.parent / "tools" / "blender" / "blender-4.4.3-windows-x64" / "blender.exe",
        Path(r"E:\programs\vibe coding\tools\blender\blender-4.4.3-windows-x64\blender.exe"),
    ):
        if cand and Path(cand).is_file():
            return str(cand)
    raise SystemExit("找不到 blender.exe；请设置环境变量 BLENDER_EXE")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    data = json.loads((SHOWCASE / "data" / "characters.json").read_text(encoding="utf-8"))
    chars = data.get("characters") or []
    if only:
        chars = [c for c in chars if c["id"] in only]
    blender = find_blender()
    COMPOSITES.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    ok = fail = 0
    log = []
    for i, ch in enumerate(chars, 1):
        name = ch["id"]
        files = [str((SHOWCASE / p["glb"]).resolve()) for p in ch["parts"] if p.get("preview")]
        out = COMPOSITES / f"{name}.glb"
        spec = {"files": files, "out": str(out)}
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
            json.dump(spec, tf, ensure_ascii=False)
            spec_path = tf.name
        t0 = time.time()
        try:
            cp = subprocess.run([blender, "-b", "--factory-startup", "--python", str(BLENDER_SCRIPT), "--", spec_path],
                                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
            done = "COMPOSITE_WRITTEN" in (cp.stdout or "") and out.is_file()
            if done:
                ok += 1
                msg = f"[{i}/{len(chars)}] {name}: OK {time.time()-t0:.1f}s {out.stat().st_size/1024/1024:.1f} MB"
            else:
                fail += 1
                msg = f"[{i}/{len(chars)}] {name}: FAILED rc={cp.returncode} {cp.stderr[-500:]}"
            print(msg, flush=True)
            log.append(msg)
        except Exception as exc:  # noqa: BLE001
            fail += 1
            msg = f"[{i}/{len(chars)}] {name}: ERROR {exc}"
            print(msg, flush=True)
            log.append(msg)
        finally:
            try:
                os.unlink(spec_path)
            except OSError:
                pass
    (LOGS / "build_composites.log").write_text("\n".join(log) + "\n", encoding="utf-8")
    print(f"DONE ok={ok} fail={fail}")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
