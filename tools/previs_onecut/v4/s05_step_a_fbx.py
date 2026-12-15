"""Step A 用の FBX 正規化とリンク配置。Blender 4.5 で使用。"""
import json
from pathlib import Path

import bpy
from mathutils import Vector


def prototype(key, path, height, rotation=(0, 0, 0)):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path), use_anim=False, use_image_search=True)
    objects = set(bpy.data.objects) - before
    meshes = [o for o in objects if o.type == "MESH"]
    if not meshes or height <= 0:
        raise ValueError(key)
    root = bpy.data.objects.new(key, None)
    bpy.context.scene.collection.objects.link(root)
    for obj in objects:
        if obj.parent is None:
            obj.parent = root
    root.rotation_euler = rotation
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(v) for o in meshes for v in o.bound_box]
    low, high = (Vector(func(axis) for axis in zip(*corners)) for func in (min, max))
    pivot = (low + high) / 2
    pivot.z = low.z
    scale = height / (high.z - low.z)
    root.scale = (scale,) * 3
    root.location = -pivot * scale
    group = bpy.data.collections.new(key)
    for obj in [root, *objects]:
        group.objects.link(obj)
        for coll in list(obj.users_collection):
            if coll != group:
                coll.objects.unlink(obj)
    materials = {m for o in meshes for m in o.data.materials if m}
    print(json.dumps(dict(asset=key, path=str(path), scale=scale, meshes=len(meshes),
                          size=list((high-low)*scale), materials=len(materials))))
    for mat in materials:
        nodes = list(mat.node_tree.nodes) if mat.use_nodes else []
        pbr = [{k: n.inputs[k].is_linked for k in
                ("Base Color", "Roughness", "Metallic", "Normal")}
               for n in nodes if n.type == "BSDF_PRINCIPLED"]
        maps = []
        for n in nodes:
            if n.type == "TEX_IMAGE":
                if not n.image:
                    raise ValueError(mat.name)
                image = Path(bpy.path.abspath(n.image.filepath)).resolve()
                if not n.image.packed_file and (not image.is_file() or
                                                Path(path).resolve().parent not in image.parents):
                    raise ValueError(image)
                maps.append(str(image))
        print(json.dumps(dict(asset=key, material=mat.name, pbr=pbr, maps=maps)))
    return group


def place(group, xyz, rotation=(0, 0, 0)):
    obj = bpy.data.objects.new(group.name + "_instance", None)
    obj.instance_type = "COLLECTION"
    obj.instance_collection = group
    obj.location, obj.rotation_euler = xyz, rotation
    bpy.context.scene.collection.objects.link(obj)
    return obj
