"""Export a bevelled brass pivot, without touching an interactive project."""

from pathlib import Path

import bpy

if not bpy.app.background:
    raise RuntimeError("Use a separate background process")
out = Path.cwd() / "pivot.glb"
if out.exists():
    raise FileExistsError(out)
bpy.ops.wm.read_factory_settings(use_empty=True)
mat = bpy.data.materials.new("Brass")
if bpy.app.version < (5, 0, 0):
    mat.use_nodes = True
node = mat.node_tree.nodes.get("Principled BSDF")
node.inputs["Base Color"].default_value = (0.52, 0.25, 0.085, 1)
node.inputs["Metallic"].default_value = 0.78
node.inputs["Roughness"].default_value = 0.31
for name, radius, depth, z in [
    ("Plate", 0.055, 0.01, 0),
    ("Pin", 0.016, 0.064, 0.027),
    ("Cap", 0.027, 0.01, 0.057),
]:
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=64, radius=radius, depth=depth, location=(0, 0, z)
    )
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    bevel = obj.modifiers.new("Edge", "BEVEL")
    bevel.width, bevel.segments = 0.002, 4
bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", export_apply=True)
