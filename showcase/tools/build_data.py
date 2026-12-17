# -*- coding: utf-8 -*-
"""Scan ../output/*/manifest.json + GLB headers -> data/characters.json for the showcase page."""
from __future__ import annotations

import json
import re
import struct
from datetime import datetime
from pathlib import Path

SHOWCASE = Path(__file__).resolve().parents[1]
ROOT = SHOWCASE.parent
OUTPUT = ROOT / "output"
PREVIEWS = SHOWCASE / "previews"
DATA = SHOWCASE / "data" / "characters.json"

# Verified against the full mounted file list of game build 1.0.0.31:
# these three have only SK_<Name>Default_C_Body01 (no Face / Hair skeletal mesh exists).
MISSING_HEAD_NOTES = {
    name: f"资源说明：1.0.0.31 挂载资源中只有 SK_{name}Default_C_Body01，没有独立的面部 / 头发网格（全库文件名检索确认）——因此全貌模型没有头部。"
    for name in ("Bentham", "Guna", "Rex")
}


def read_glb_json(path: Path) -> dict:
    with path.open("rb") as f:
        magic, version, total = struct.unpack("<4sII", f.read(12))
        if magic != b"glTF":
            raise ValueError(f"not a GLB: {path}")
        chunk_len, chunk_type = struct.unpack("<II", f.read(8))
        if chunk_type != 0x4E4F534A:
            raise ValueError(f"first chunk is not JSON: {path}")
        return json.loads(f.read(chunk_len))


def glb_stats(path: Path) -> dict:
    g = read_glb_json(path)
    acc = g.get("accessors") or []
    verts = tris = 0
    for mesh in g.get("meshes") or []:
        for prim in mesh.get("primitives") or []:
            pos = (prim.get("attributes") or {}).get("POSITION")
            count = int(acc[pos].get("count", 0)) if pos is not None else 0
            verts += count
            idx = prim.get("indices")
            if idx is not None:
                tris += int(acc[idx].get("count", 0)) // 3
            elif count and prim.get("mode", 4) == 4:
                tris += count // 3
    skins = g.get("skins") or []
    joints = max((len(s.get("joints") or []) for s in skins), default=0)
    return {
        "vertices": verts,
        "triangles": tris,
        "joints": joints,
        "materials": len(g.get("materials") or []),
        "images": len(g.get("images") or []),
        "meshes": len(g.get("meshes") or []),
        "skins": len(skins),
    }


def short_label(name: str, character: str) -> str:
    rest = name
    if rest.lower().startswith("sk_"):
        rest = rest[3:]
    if rest.lower().startswith(character.lower()):
        rest = rest[len(character):]
    rest = re.sub(r"^Default\d*", "", rest, flags=re.IGNORECASE).lstrip("_")
    return rest or name


def sort_rank(part: dict) -> tuple:
    low = part["short"].lower()
    if part["kind"] == "role":
        if "body" in low and "state" not in low:
            return (0, low)
        if "face" in low:
            return (1, low)
        if "hair" in low:
            return (2, low)
        if "hat" in low:
            return (3, low)
        if "fur" in low:
            return (4, low)
        if "state" in low:
            return (6, low)
        return (5, low)
    if part["kind"] == "prop":
        return (7, low)
    if part["kind"] == "weapon":
        return (8, low)
    if part["kind"] == "pet":
        return (9, low)
    return (10, low)


def categorize(source: str) -> str:
    """Source path gives the real purpose: /Role/, /Weapon/, /Pet/, /Prop/."""
    s = source.replace("\\", "/")
    if "/Weapon/" in s:
        return "weapon"
    if "/Pet/" in s:
        return "pet"
    if "/Prop/" in s:
        return "prop"
    return "role"


KIND_LABELS = {"role": "角色", "weapon": "武器", "pet": "宠物", "prop": "道具"}


def kind_label(kind: str) -> str:
    return KIND_LABELS.get(kind, "其他")


def mark_preview(parts: list[dict]):
    """Pick a clean canonical portrait set: core role parts only.

    Excludes alternate State01 body, Hair02 / extra faces and pet / prop / weapon parts.
    """
    chosen = set()

    def add(p):
        if p is not None:
            chosen.add(p["name"])

    def first(cands, key):
        return sorted(cands, key=key)[0] if cands else None

    role = [p for p in parts if p["kind"] == "role" and "state" not in p["short"].lower()]
    add(first([p for p in role if "body" in p["short"].lower()],
              lambda p: (not p["short"].lower().endswith("body01"), p["short"].lower())))
    add(first([p for p in role if "face" in p["short"].lower()],
              lambda p: (not p["short"].lower().startswith("c_face01"),
                         not p["short"].lower().startswith("c_"), p["short"].lower())))
    add(first([p for p in role if "hair" in p["short"].lower()],
              lambda p: (not p["short"].lower().endswith("hair01"), p["short"].lower())))
    for p in role:
        low = p["short"].lower()
        if "hat" in low or "fur" in low:
            add(p)
    for p in parts:
        p["preview"] = p["name"] in chosen


def main() -> int:
    manifests = sorted(OUTPUT.glob("*/manifest.json"))
    chars = []
    totals = {"characters": 0, "parts": 0, "textures": 0, "materials": 0, "glbBytes": 0, "vertices": 0, "triangles": 0}
    for mf in manifests:
        m = json.loads(mf.read_text(encoding="utf-8"))
        char = m.get("character") or mf.parent.name
        chdir = mf.parent
        parts = []
        for p in m.get("parts") or []:
            name = p.get("Name") or p.get("name") or ""
            source = p.get("Source") or p.get("source") or ""
            kind = categorize(source)
            glb_rel = (p.get("Glb") or p.get("glb") or "").replace("\\", "/")
            glb = chdir.joinpath(*glb_rel.split("/"))
            if not glb.is_file():
                print("WARN missing", glb)
                continue
            st = glb_stats(glb)
            short = short_label(name, char)
            parts.append({
                "name": name,
                "short": short,
                "kind": kind,
                "kindLabel": kind_label(kind),
                "glb": "../output/%s/%s" % (char, glb_rel),
                "bytes": glb.stat().st_size,
                "source": source,
                **st,
            })
        parts.sort(key=sort_rank)
        mark_preview(parts)
        # default part: Body01 role part (if any) else first role part else first
        default_idx = 0
        for i, p in enumerate(parts):
            if p["kind"] == "role" and "body01" in p["short"].lower() and "state" not in p["short"].lower():
                default_idx = i
                break
        else:
            for i, p in enumerate(parts):
                if p["kind"] == "role":
                    default_idx = i
                    break

        preview = "previews/%s.png" % char
        has_preview = (SHOWCASE / preview).is_file()
        ch = {
            "id": char,
            "name": char,
            "preview": preview if has_preview else None,
            "partCount": len(parts),
            "roleCount": sum(1 for p in parts if p["kind"] == "role"),
            "weaponCount": sum(1 for p in parts if p["kind"] == "weapon"),
            "petCount": sum(1 for p in parts if p["kind"] == "pet"),
            "propCount": sum(1 for p in parts if p["kind"] == "prop"),
            "textures": m.get("textures") or 0,
            "materials": m.get("materials") or 0,
            "glbBytes": sum(p["bytes"] for p in parts),
            "vertices": sum(p["vertices"] for p in parts),
            "triangles": sum(p["triangles"] for p in parts),
            "defaultPart": default_idx,
            "parts": parts,
        }
        comp = SHOWCASE / "composites" / (char + ".glb")
        if comp.is_file():
            ch["composite"] = "composites/" + char + ".glb"
            ch["compositeBytes"] = comp.stat().st_size
        if char in MISSING_HEAD_NOTES:
            ch["resourceNote"] = MISSING_HEAD_NOTES[char]
        chars.append(ch)
        totals["characters"] += 1
        totals["parts"] += len(parts)
        totals["textures"] += ch["textures"]
        totals["materials"] += ch["materials"]
        totals["glbBytes"] += ch["glbBytes"]
        totals["vertices"] += ch["vertices"]
        totals["triangles"] += ch["triangles"]

    payload = {"generatedAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "totals": totals, "characters": chars}
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", DATA)
    print("totals:", totals)
    missing_prev = [c["id"] for c in chars if not c["preview"]]
    if missing_prev:
        print("missing previews:", missing_prev)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
