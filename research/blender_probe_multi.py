import bpy
import sys
import glob
import os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
meshes_dir = argv[0]
out_png = argv[1]

bpy.ops.wm.read_factory_settings(use_empty=True)
for glb in sorted(glob.glob(os.path.join(meshes_dir, "*.glb"))):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type == "MESH":
            print("PROBE part", os.path.basename(glb), "mesh", o.name, "verts", len(o.data.vertices), "polys", len(o.data.polygons), "mats", len(o.data.materials))
        elif o.type == "ARMATURE":
            print("PROBE part", os.path.basename(glb), "armature", o.name, "bones", len(o.data.bones))

meshes = [o for o in bpy.data.objects if o.type == "MESH"]
arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
print("PROBE total meshes:", len(meshes), "armatures:", len(arms), "images:", len(bpy.data.images), "materials:", len(bpy.data.materials))
mins = Vector((1e18, 1e18, 1e18))
maxs = Vector((-1e18, -1e18, -1e18))
for o in meshes:
    if o.name.startswith("Icosphere"):
        continue
    for corner in o.bound_box:
        w = o.matrix_world @ Vector(corner)
        for i in range(3):
            mins[i] = min(mins[i], w[i])
            maxs[i] = max(maxs[i], w[i])
center = (mins + maxs) / 2
size = maxs - mins
print("PROBE bounds center", tuple(round(v, 3) for v in center), "size", tuple(round(v, 3) for v in size))

scene = bpy.context.scene
cam_data = bpy.data.cameras.new("ProbeCam")
cam = bpy.data.objects.new("ProbeCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.lens = 60
dist = max(size) * 1.7
cam.location = center + Vector((0.3 * dist, -dist, 0.1 * dist))
cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()

for name, energy, rot in [("Key", 4.0, (0.7, 0.2, -0.5)), ("Fill", 1.5, (1.0, -0.4, 2.0)), ("Rim", 2.0, (-0.9, 0.2, 0.8))]:
    ld = bpy.data.lights.new(name, "SUN")
    ld.energy = energy
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = rot
    scene.collection.objects.link(lo)

scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 900
scene.render.resolution_y = 1200
scene.world = bpy.data.worlds.new("World")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.06, 1)
scene.render.filepath = out_png
bpy.ops.render.render(write_still=True)
print("PROBE rendered", out_png)
