"""Satin ceramic, metallic foil and glass finishes for the AURORA flyby."""

from __future__ import annotations

from typing import Any

from .blender_common import add_light


def _scale(tree: Any, source: Any, lo: float, hi: float) -> Any:
    node = tree.nodes.new("ShaderNodeMapRange")
    node.inputs["To Min"].default_value = lo
    node.inputs["To Max"].default_value = hi
    tree.links.new(source, node.inputs["Value"])
    return node.outputs["Result"]


def _mix(tree: Any, factor: Any, base: Any, tint: tuple[float, ...]) -> Any:
    node = tree.nodes.new("ShaderNodeMixRGB")
    tree.links.new(factor, node.inputs[0])
    tree.links.new(base, node.inputs[1])
    node.inputs[2].default_value = tint
    return node.outputs["Color"]


def _noise(
    tree: Any, coordinates: Any, label: str, scale: float, detail: float = 2.0,
) -> Any:
    node = tree.nodes.new("ShaderNodeTexNoise")
    node.label = label
    node.inputs["Scale"].default_value = scale
    node.inputs["Detail"].default_value = detail
    tree.links.new(coordinates, node.inputs["Vector"])
    return node.outputs["Fac"]


def _finish_engine(material: Any) -> None:
    tree = material.node_tree
    sockets = tree.nodes["Principled BSDF"].inputs
    rough_mix = sockets["Roughness"].links[0].from_node
    aft = rough_mix.inputs[0].links[0].from_node
    axial_position = aft.inputs["Value"].links[0].from_socket
    axis = axial_position.name
    coordinates = axial_position.node.inputs["Vector"].links[0].from_socket

    machining = tree.nodes.new("ShaderNodeTexWave")
    machining.label = "Turned metal bands on the engine bells"
    machining.wave_type = "BANDS"
    machining.bands_direction = axis
    machining.inputs["Scale"].default_value = 16.0
    machining.inputs["Distortion"].default_value = 1.4
    machining.inputs["Detail Scale"].default_value = 2.6
    tree.links.new(coordinates, machining.inputs["Vector"])
    tree.links.new(_scale(tree, machining.outputs["Fac"], 0.36, 0.50), rough_mix.inputs[3])

    color_mix = sockets["Base Color"].links[0].from_node
    desaturated = color_mix.inputs[7].links[0].from_socket
    desaturated.node.inputs["Value"].default_value = 0.30
    heat = _noise(tree, coordinates, "Variation in heat tint", 11.0, 2.5)
    tinted = _mix(tree, _scale(tree, heat, 0.02, 0.25), desaturated, (0.109, 0.075, 0.047, 1.0))
    tree.links.new(tinted, color_mix.inputs[7])


def _finish_rim(material: Any) -> None:
    tree = material.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    coordinates = tree.nodes.new("ShaderNodeTexCoord")
    heat = _noise(tree, coordinates.outputs["Object"], "Darkened machined titanium", 4.0, 2.5)
    bsdf.inputs["Base Color"].default_value = (0.31, 0.257, 0.213, 1.0)
    tree.links.new(_scale(tree, heat, 0.30, 0.45), bsdf.inputs["Roughness"])


def finish_aurora(bpy: Any, aurora: dict[str, Any]) -> None:
    """Refine the original propulsion material and the machined nozzle rims."""
    _finish_rim(bpy.data.materials["Mat_AURORA_NozzleRim"])
    for material in {
        slot.material for mesh in aurora["meshes"] for slot in mesh.material_slots if slot.material
    }:
        _finish_engine(material)


def add_aurora_reflection(bpy: Any, ship: Any) -> Any:
    """Expose a broad specular reflection on the close-up ceramic and glass."""
    receivers = bpy.data.collections.new("AURORA Reflective Surfaces")
    for obj in ship.children:
        if obj.name.startswith(("AURORA_CleanCeramic", "AURORA_CockpitShell")):
            receivers.objects.link(obj)
    # The forward source reflects toward the rear camera across the radial hull normals.
    light = add_light(
        "Reflection_AURORA_Flyby", "AREA", (9.0, 29.0, 12.0),
        energy=3900.0, color=(1.0, 0.95, 0.88), target=(0.0, 3.0, 0.0), size=11.0,
    )
    light.parent = ship
    light.light_linking.receiver_collection = receivers
    light.data.shape = "RECTANGLE"
    light.data.size_y = 4.4
    light.data.diffuse_factor = 0.0
    for frame, energy in ((1, 0.0), (69, 0.0), (76, 3900.0), (92, 3900.0), (107, 0.0)):
        light.data.energy = energy
        light.data.keyframe_insert("energy", frame=frame)
    return light
