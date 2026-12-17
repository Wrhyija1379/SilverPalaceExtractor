# -*- coding: utf-8 -*-
"""Blender-side: combine a character's preview parts into one GLB for the 3D viewer.

Usage (inside Blender):
  blender -b --factory-startup --python blender_export_composite.py -- spec.json

spec.json = {"files": ["...glb", ...], "out": "...glb"}
"""
import json
import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
spec = json.load(open(args[0], "r", encoding="utf-8"))

bpy.ops.wm.read_factory_settings(use_empty=True)
for glb in spec["files"]:
    bpy.ops.import_scene.gltf(filepath=glb)

# Remove bone-shape helper meshes so they are not exported.
for o in list(bpy.data.objects):
    if o.type == "MESH" and o.name.startswith("Icosphere"):
        bpy.data.objects.remove(o, do_unlink=True)

meshes = [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.vertices) > 0]
verts = sum(len(o.data.vertices) for o in meshes)
polys = sum(len(o.data.polygons) for o in meshes)
print(f"COMPOSITE_STATS meshes={len(meshes)} verts={verts} polys={polys}")

bpy.ops.export_scene.gltf(
    filepath=spec["out"],
    export_format="GLB",
    export_animations=False,
    export_skins=True,
    use_selection=False,
)
print("COMPOSITE_WRITTEN", spec["out"])
