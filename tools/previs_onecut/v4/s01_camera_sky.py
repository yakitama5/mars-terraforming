"""A camera-only Milky Way and irregular star density for the opening flyby."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from .spec import resolve_texture


def add_s01_camera_sky(
    bpy: Any, scene: Any, previs_root: Path | None, *, panorama_gain: float = .062,
    star_gain: float = .29,
) -> None:
    # Existing bundled panorama, adapted here by rotation, a soft tint and exposure.
    # "The Milky Way panorama" – ESO/S. Brunier, CC BY 4.0, eso.org/public/images/eso0932a/
    path = resolve_texture("milky_way", previs_root)
    if path is None:
        raise FileNotFoundError("Missing the bundled ESO Milky Way panorama")

    tree = scene.world.node_tree
    nodes, links = tree.nodes, tree.links
    output = next(node for node in nodes if node.type == "OUTPUT_WORLD" and node.is_active_output)
    original = output.inputs["Surface"].links[0].from_node
    original_color = original.inputs["Color"].links[0].from_socket

    def number(operation, first, second):
        node = nodes.new("ShaderNodeMath")
        node.operation = operation
        for socket, value in zip(node.inputs, (first, second)):
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                links.new(value, socket)
        return node.outputs[0]

    def remap(source, low, high, minimum, maximum):
        node = nodes.new("ShaderNodeMapRange")
        node.interpolation_type = "SMOOTHERSTEP"
        node.clamp = True
        for name, value in (("From Min", low), ("From Max", high), ("To Min", minimum), ("To Max", maximum)):
            node.inputs[name].default_value = value
        links.new(source, node.inputs["Value"])
        return node.outputs["Result"]

    def vector(operation, first, second):
        node = nodes.new("ShaderNodeVectorMath")
        node.operation = operation
        links.new(first, node.inputs[0])
        if isinstance(second, tuple):
            node.inputs[1].default_value = second
        else:
            links.new(second, node.inputs[1])
        return node

    coord = nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    from mathutils import Vector

    azimuth, elevation, incline = map(math.radians, (-24.0, 17.0, 18.0))
    along = Vector((math.sin(azimuth)*math.cos(elevation),
                    math.cos(azimuth)*math.cos(elevation), math.sin(elevation)))
    east = Vector((math.cos(azimuth), -math.sin(azimuth), 0))
    up = east.cross(along)
    tangent = east*math.cos(incline) + up*math.sin(incline)
    normal = tangent.cross(along)
    rotated = nodes.new("ShaderNodeCombineXYZ")
    for axis, basis in zip(("X", "Y", "Z"), (along, -tangent, normal)):
        projection = vector("DOT_PRODUCT", coord, tuple(basis))
        links.new(projection.outputs["Value"], rotated.inputs[axis])
    band_height = rotated.inputs["Z"].links[0].from_socket

    panorama = nodes.new("ShaderNodeTexEnvironment")
    panorama.label = "Faint galactic plane · ESO/S. Brunier"
    panorama.image = bpy.data.images.load(str(path), check_existing=True)
    panorama.projection = "EQUIRECTANGULAR"
    links.new(rotated.outputs["Vector"], panorama.inputs["Vector"])
    tint = nodes.new("ShaderNodeHueSaturation")
    tint.inputs["Saturation"].default_value = .53
    tint.inputs["Value"].default_value = 1.0
    links.new(panorama.outputs["Color"], tint.inputs["Color"])

    # Keep the brighter part of the fixed far sky near the opening, over the incoming ship.
    falloff = remap(rotated.inputs["X"].links[0].from_socket, .52, .94, .16, 1.0)
    photo_strength = number("MULTIPLY", falloff, panorama_gain)
    cooled = vector("MULTIPLY", tint.outputs["Color"], (.90, .97, 1.04))
    photo = nodes.new("ShaderNodeVectorMath")
    photo.operation = "SCALE"
    links.new(cooled.outputs["Vector"], photo.inputs["Vector"])
    links.new(photo_strength, photo.inputs["Scale"])

    # Reveal more faint stars near the galactic plane. Low-frequency noise breaks up the clusters.
    latitude = number("ABSOLUTE", band_height, 0)
    band = remap(latitude, .026, .43, .66, .10)
    blotches = nodes.new("ShaderNodeTexNoise")
    blotches.inputs["Scale"].default_value = 8.2
    blotches.inputs["Detail"].default_value = 1.8
    links.new(coord, blotches.inputs["Vector"])
    clusters = remap(blotches.outputs["Fac"], .24, .73, -.09, .14)
    density = number("ADD", band, clusters)

    points = nodes.new("ShaderNodeTexVoronoi")
    points.inputs["Scale"].default_value = 104.0
    links.new(coord, points.inputs["Vector"])
    chance = nodes.new("ShaderNodeSeparateColor")
    links.new(points.outputs["Color"], chance.inputs["Color"])
    keep = number("LESS_THAN", chance.outputs["Red"], density)
    core = remap(points.outputs["Distance"], 0.006, .060, star_gain, 0.0)
    stellar_gain = number("MULTIPLY", core, keep)
    stellar_color = nodes.new("ShaderNodeVectorMath")
    stellar_color.operation = "SCALE"
    stellar_color.inputs["Vector"].default_value = (.84, .92, 1.0)
    links.new(stellar_gain, stellar_color.inputs["Scale"])

    glow = vector("ADD", original_color, photo.outputs["Vector"]).outputs["Vector"]
    visible_sky = vector("ADD", glow, stellar_color.outputs["Vector"]).outputs["Vector"]
    camera_background = nodes.new("ShaderNodeBackground")
    camera_background.label = "Scene 1 camera-only sky"
    links.new(visible_sky, camera_background.inputs["Color"])
    camera_background.inputs["Strength"].default_value = original.inputs["Strength"].default_value
    if original.inputs["Strength"].is_linked:
        links.new(original.inputs["Strength"].links[0].from_socket, camera_background.inputs["Strength"])

    ray = nodes.new("ShaderNodeLightPath")
    select = nodes.new("ShaderNodeMixShader")
    links.new(ray.outputs["Is Camera Ray"], select.inputs[0])
    links.new(original.outputs["Background"], select.inputs[1])
    links.new(camera_background.outputs["Background"], select.inputs[2])
    links.new(select.outputs["Shader"], output.inputs["Surface"])
