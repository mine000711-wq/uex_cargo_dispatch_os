"""Blender: render orthographic port-side view of a CTM ship model on black.

blender -b --factory-startup -P render_side.py -- in.ctm out.png [cam_x_sign]
cam_x_sign: -1 (default) places the camera on -X, i.e. port side when the
nose points +Y (Blender) / +Z (CTM). Use +1 for models whose nose points -Y.
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ctm import read_ctm  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst = argv[0], argv[1]
cam_sign = float(argv[2]) if len(argv) > 2 else -1.0
MARGIN = float(argv[3]) if len(argv) > 3 else 0.04
WIDTH = int(argv[4]) if len(argv) > 4 else 1920

v, t = read_ctm(src)
v = v / 100.0  # cm -> m
# CTM is Y-up; convert to Blender Z-up: (x, y, z) -> (x, -z, y)
v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], axis=1)
v -= (v.min(0) + v.max(0)) / 2

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

mesh = bpy.data.meshes.new("ship")
mesh.vertices.add(len(v))
mesh.vertices.foreach_set("co", v.astype(np.float32).ravel())
mesh.loops.add(t.size)
mesh.loops.foreach_set("vertex_index", t.astype(np.int32).ravel())
mesh.polygons.add(len(t))
mesh.polygons.foreach_set("loop_start", np.arange(0, t.size, 3, dtype=np.int32))
mesh.update(calc_edges=True)
mesh.validate()
obj = bpy.data.objects.new("ship", mesh)
scene.collection.objects.link(obj)

ext = v.max(0) - v.min(0)
length, height = ext[1], ext[2]
span = max(length, height * WIDTH / 1080.0)  # keep ortho scale on width
ortho = length * (1 + 2 * MARGIN)
res_y = int(math.ceil(WIDTH * (height * (1 + 2 * MARGIN) + 0.0) / ortho / 2) * 2)
res_y = max(res_y, 2)

cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = ortho
cam_data.clip_start = 0.1
cam_data.clip_end = ext.max() * 10
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (cam_sign * ext.max() * 3, 0, 0)
# look along -cam_sign*X with Z up
cam.rotation_euler = (math.radians(90), 0, math.radians(-90 if cam_sign < 0 else 90))
scene.camera = cam

world = bpy.data.worlds.new("w")
world.color = (0, 0, 0)
scene.world = world

scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light = "STUDIO"
sh.color_type = "SINGLE"
sh.single_color = (0.72, 0.74, 0.77)
sh.show_cavity = True
sh.cavity_type = "BOTH"
sh.show_specular_highlight = True
scene.display.render_aa = "16"
scene.view_settings.view_transform = "Standard"
scene.render.film_transparent = False
scene.render.resolution_x = WIDTH
scene.render.resolution_y = res_y
scene.render.resolution_percentage = 100
if dst.lower().endswith(".webp"):
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.quality = 85
else:
    scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = os.path.abspath(dst)
bpy.ops.render.render(write_still=True)
print(f"RENDERED {dst} {WIDTH}x{res_y} length={length:.1f}m height={height:.1f}m")
