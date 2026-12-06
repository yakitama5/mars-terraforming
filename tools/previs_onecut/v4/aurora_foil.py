"""Baked folds and directional reflection for the AURORA thermal blankets."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .spec import resolve_texture
from .blender_common import add_light


FOIL_UV = "FoilWrap"
SILVER = (0.81, 0.855, 0.91, 1.0)
GOLD = (0.94, 0.585, 0.215, 1.0)


def normalize_wrap_uv(obj: Any) -> None:
    uv = obj.data.uv_layers.active
    coordinates = [loop.uv.copy() for loop in uv.data]
    u_min = min(uv.x for uv in coordinates)
    v_min = min(uv.y for uv in coordinates)
    width = max(uv.x for uv in coordinates) - u_min
    height = max(uv.y for uv in coordinates) - v_min
    if min(width, height) <= 0.0:
        raise ValueError(f"Invalid unwrap on {obj.name}")
    for loop, original in zip(uv.data, coordinates):
        loop.uv = ((original.x - u_min) / width, (original.y - v_min) / height)
    uv.name = FOIL_UV



def make_foil_material(
    bpy: Any,
    name: str,
    color: tuple[float, float, float, float],
    offset: float,
    *,
    previs_root: Path | None,
) -> Any:
    normal_path = resolve_texture("mli_fold_normal", previs_root)
    roughness_path = resolve_texture("mli_fold_roughness", previs_root)
    if normal_path is None or roughness_path is None:
        raise FileNotFoundError("Missing AURORA foil maps")
    normal_image = bpy.data.images.load(str(normal_path), check_existing=True)
    roughness_image = bpy.data.images.load(str(roughness_path), check_existing=True)
    normal_image.colorspace_settings.name = "Non-Color"
    roughness_image.colorspace_settings.name = "Non-Color"

    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    uv = tree.nodes.new("ShaderNodeUVMap")
    uv.uv_map = FOIL_UV
    uv.location = (-760, 80)
    mapping = tree.nodes.new("ShaderNodeVectorMath")
    mapping.operation = "ADD"
    mapping.inputs[1].default_value = (offset, 0.0, 0.0)
    mapping.location = (-570, 80)
    tree.links.new(uv.outputs["UV"], mapping.inputs[0])

    normal_texture = tree.nodes.new("ShaderNodeTexImage")
    normal_texture.label = "Folded foil normal"
    normal_texture.image = normal_image
    normal_texture.location = (-370, 220)
    roughness_texture = tree.nodes.new("ShaderNodeTexImage")
    roughness_texture.label = "Variation in foil roughness"
    roughness_texture.image = roughness_image
    roughness_texture.location = (-370, -110)
    tree.links.new(mapping.outputs["Vector"], normal_texture.inputs["Vector"])
    tree.links.new(mapping.outputs["Vector"], roughness_texture.inputs["Vector"])

    normal = tree.nodes.new("ShaderNodeNormalMap")
    normal.uv_map = FOIL_UV
    normal.inputs["Strength"].default_value = 0.930
    normal.location = (-70, 220)
    tree.links.new(normal_texture.outputs["Color"], normal.inputs["Color"])

    bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Coat Weight"].default_value = 0.08
    bsdf.inputs["Coat Roughness"].default_value = 0.23
    bsdf.location = (160, 160)
    rough = tree.nodes.new("ShaderNodeMath")
    rough.operation = "ADD"
    rough.inputs[1].default_value = 0.057
    rough.use_clamp = True
    rough.label = "Softer reflection from the foil backing"
    rough.location = (-90, -110)
    tree.links.new(roughness_texture.outputs["Color"], rough.inputs[0])
    tree.links.new(rough.outputs[0], bsdf.inputs["Roughness"])
    tree.links.new(normal.outputs["Normal"], bsdf.inputs["Normal"])
    tree.links.new(normal.outputs["Normal"], bsdf.inputs["Coat Normal"])

    output = tree.nodes.new("ShaderNodeOutputMaterial")
    output.location = (450, 160)
    tree.links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

    return material


def add_foil_reflection(bpy: Any, ship: Any) -> None:
    receivers = bpy.data.collections.new("AURORA Foil Surfaces")
    for obj in ship.children:
        if obj.name in {"AURORA_FacetedSilverMLI", "AURORA_FacetedGoldMLI"}:
            receivers.objects.link(obj)
    reflection = add_light(
        "Reflection_AURORA_Foil", "AREA", (11.0, 22.0, 15.0),
        energy=2190.0, color=(0.97, 0.98, 1.0), target=(0.0, -4.0, 0.0), size=21.0,
    )
    reflection.parent = ship
    reflection.light_linking.receiver_collection = receivers
    reflection.data.shape = "RECTANGLE"
    reflection.data.size_y = 11.0
    reflection.data.diffuse_factor = 0.0
    for frame, energy in ((1, 0.0), (68, 0.0), (76, 2190.0), (92, 2190.0), (110, 0.0)):
        reflection.data.energy = energy
        reflection.data.keyframe_insert("energy", frame=frame)
