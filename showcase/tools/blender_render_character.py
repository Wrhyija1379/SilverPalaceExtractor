# -*- coding: utf-8 -*-
"""Blender-side renderer: import a set of character GLBs and render a 3:4 portrait.

Usage (inside Blender):
  blender -b --factory-startup --python blender_render_character.py -- spec.json

spec.json = {"files": ["...glb", ...], "out": "...png", "resolution": [900, 1200]}
"""
import json
import sys

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
spec = json.load(open(args[0], "r", encoding="utf-8"))
files = spec["files"]
out_png = spec["out"]
res = spec.get("resolution", [900, 1200])

bpy.ops.wm.read_factory_settings(use_empty=True)

for glb in files:
    bpy.ops.import_scene.gltf(filepath=glb)

# The glTF importer creates tiny Icosphere helper meshes for bone display shapes.
for o in list(bpy.data.objects):
    if o.type == "MESH" and o.name.startswith("Icosphere"):
        o.hide_render = True

meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and len(o.data.vertices) > 0]
arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
if not meshes:
    raise SystemExit("no renderable meshes")

mins = Vector((1e18, 1e18, 1e18))
maxs = Vector((-1e18, -1e18, -1e18))
for o in meshes:
    for corner in o.bound_box:
        w = o.matrix_world @ Vector(corner)
        for i in range(3):
            mins[i] = min(mins[i], w[i])
            maxs[i] = max(maxs[i], w[i])
center = (mins + maxs) / 2
size = maxs - mins

verts = sum(len(o.data.vertices) for o in meshes)
tris = sum(len(o.data.polygons) for o in meshes)
print(f"CHAR_STATS meshes={len(meshes)} arms={len(arms)} verts={verts} polys={tris} bounds={tuple(round(v,2) for v in size)}")

scene = bpy.context.scene
cam_data = bpy.data.cameras.new("ShowcaseCam")
cam = bpy.data.objects.new("ShowcaseCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.lens = 60
dist = max(size) * 2.05
if dist <= 0:
    dist = 3
cam.location = center + Vector((0.3 * dist, -dist, 0.1 * dist))
cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()

for name, energy, rot in [("Key", 4.0, (0.7, 0.2, -0.5)), ("Fill", 1.5, (1.0, -0.4, 2.0)), ("Rim", 2.0, (-0.9, 0.2, 0.8))]:
    ld = bpy.data.lights.new(name, "SUN")
    ld.energy = energy
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = rot
    scene.collection.objects.link(lo)

scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = int(res[0])
scene.render.resolution_y = int(res[1])
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.film_transparent = False
scene.render.filepath = out_png
scene.world = bpy.data.worlds.new("World")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.06, 1)
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

bpy.ops.render.render(write_still=True)
print("CHAR_RENDERED", out_png)
