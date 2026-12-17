import json
import struct
import sys
from pathlib import Path

root = Path(sys.argv[1])
glbs = sorted(root.glob("*/meshes/*.glb"))
bad = []
total = 0
joints_max = 0
for p in glbs:
    try:
        with p.open("rb") as f:
            magic, version, total_len = struct.unpack("<4sII", f.read(12))
            chunk_len, chunk_type = struct.unpack("<II", f.read(8))
            j = json.loads(f.read(chunk_len))
        ok = magic == b"glTF" and version == 2 and total_len == p.stat().st_size
        meshes = j.get("meshes", [])
        skins = j.get("skins", [])
        joints = max((len(s.get("joints", [])) for s in skins), default=0)
        joints_max = max(joints_max, joints)
        if not ok or not meshes or not skins:
            bad.append((str(p.relative_to(root)), ok, len(meshes), len(skins)))
        total += 1
    except Exception as exc:
        bad.append((str(p.relative_to(root)), repr(exc)))

print(f"GLB files: {total}; bad: {len(bad)}; max joints: {joints_max}")
for b in bad[:20]:
    print("BAD", b)
print("characters:", sorted({p.parent.parent.name for p in glbs}))
