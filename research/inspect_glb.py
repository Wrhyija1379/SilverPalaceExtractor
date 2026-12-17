import json
import struct
import sys
from pathlib import Path

path = Path(sys.argv[1])
with path.open("rb") as f:
    magic, version, total = struct.unpack("<4sII", f.read(12))
    chunk_len, chunk_type = struct.unpack("<II", f.read(8))
    data = json.loads(f.read(chunk_len))

print("file:", path.name)
print("magic:", magic, "version:", version, "bytes:", total, "actual:", path.stat().st_size)
print("asset:", data.get("asset"))
for key in ("scenes", "nodes", "meshes", "skins", "materials", "textures", "images", "animations"):
    print(f"{key}: {len(data.get(key, []))}")
for skin in data.get("skins", []):
    print("skin:", skin.get("name"), "joints:", len(skin.get("joints", [])))
for mesh in data.get("meshes", []):
    prims = mesh.get("primitives", [])
    print("mesh:", mesh.get("name"), "primitives:", len(prims), "attrs:", sorted(prims[0].get("attributes", {})) if prims else [])
    for i, p in enumerate(prims):
        idx = p.get("indices")
        accessor = data["accessors"][idx] if idx is not None else None
        print("   prim", i, "material:", p.get("material"), "indices:", accessor.get("count") if accessor else None)
print("materials:", [m.get("name") for m in data.get("materials", [])][:20])
print("images:", [(i.get("name"), i.get("mimeType"), i.get("bufferView")) for i in data.get("images", [])][:20])
print("extensionsUsed:", data.get("extensionsUsed"))
