"""The continuous Scene 2 valley, from ridge-scale erosion to the grass under the lens."""

from __future__ import annotations

import bisect
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector, noise

from .blender_common import load_tripo_asset


ORIGIN = Vector((0.0, 0.0, -24.0))
STAGE_ROTATION = Matrix.Rotation(math.radians(-40.5), 3, "Z")
TRAVEL_YAW = -29.0


def stage(x, y, z):
    return ORIGIN + STAGE_ROTATION @ Vector((x, y, z))


def direction(x, y, z):
    return STAGE_ROTATION @ Vector((x, y, z))


def track(distance, lateral):
    yaw = math.radians(TRAVEL_YAW)
    return (
        math.sin(yaw) * distance + math.cos(yaw) * lateral,
        math.cos(yaw) * distance - math.sin(yaw) * lateral,
    )


def smoothstep(low, high, value):
    t = max(0.0, min(1.0, (value - low) / (high - low)))
    return t * t * (3.0 - 2.0 * t)


def interpolate_rail(keys, frame, *, end_slope=0.0):
    """Interpolate a rail with a stationary start and an optional exit tangent."""
    frames = [key[0] for key in keys]
    i = min(len(keys) - 2, max(0, bisect.bisect_right(frames, frame) - 1))
    f0, a = keys[i]
    f1, b = keys[i + 1]
    u = max(0.0, min(1.0, (frame - f0) / (f1 - f0)))

    def slope(j):
        if j == 0:
            return 0.0
        if j == len(keys) - 1:
            return end_slope
        x0, p = keys[j - 1]
        x1, q = keys[j]
        x2, r = keys[j + 1]
        one, two = x1 - x0, x2 - x1
        d0, d1 = (q - p) / one, (r - q) / two
        if d0 * d1 <= 0.0:
            return 0.0
        w0, w1 = 2 * two + one, two + 2 * one
        return (w0 + w1) / (w0 / d0 + w1 / d1)

    return (
        a * (1 + 2 * u) * (1 - u) ** 2 + b * u * u * (3 - 2 * u)
        + (f1 - f0) * (slope(i) * u * (1 - u) ** 2 + slope(i + 1) * u * u * (u - 1))
    )


def height(x, y):
    radius = math.hypot(x, y * 0.78)
    flats = 0.038 * math.sin(x * 0.33 + y * 0.21) + 0.031 * math.cos(y * 0.48 - x * 0.19)
    swales = 0.98 * math.sin(x * 0.064 + y * 0.054 + 0.75*math.sin(y*0.018))
    swales += 0.76 * math.cos(y * 0.088 - x * 0.048)
    foothills = noise.fractal(Vector((x * 0.012, y * 0.012, 3.0)), 1.05, 2.0, 3.0) * 15.4
    far_relief = 1.0 - 0.25 * smoothstep(160.0, 410.0, radius)
    bench = 7.1 * math.exp(-((x - 121.0) / 172.0)**2 - ((y - 301.0) / 86.0)**2)
    bench *= smoothstep(158.0, 220.0, radius)
    # A grassy rise enters the bottom of the frame as the camera descends.
    # It sits past the running lane, where the valley rolls into the foothills.
    meadow_rise = 1.68 * math.exp(-((x - 46.0) / 71.0)**2 - ((y - 102.0) / 29.0)**2)
    meadow_rise *= smoothstep(57.0, 77.0, y) * (0.89 + 0.11 * math.sin(0.16*x + 0.19*y))
    return (flats + swales * smoothstep(13.0, 57.0, radius) +
            foothills * smoothstep(43.0, 302.0, radius) * far_relief + bench + meadow_rise)


def mesh_object(name, vertices, faces, material=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if material is not None:
        mesh.materials.append(material)
    return obj


def noise_texture(tree, vector, scale, detail, roughness=0.6):
    node = tree.nodes.new("ShaderNodeTexNoise")
    node.inputs["Scale"].default_value = scale
    node.inputs["Detail"].default_value = detail
    node.inputs["Roughness"].default_value = roughness
    tree.links.new(vector, node.inputs["Vector"])
    return node


def math_node(tree, operation, a, b):
    node = tree.nodes.new("ShaderNodeMath")
    node.operation = operation
    for i, value in enumerate((a, b)):
        if isinstance(value, (int, float)):
            node.inputs[i].default_value = value
        else:
            tree.links.new(value, node.inputs[i])
    return node.outputs[0]


def ramp_texture(tree, source, stops, interpolation="EASE"):
    node = tree.nodes.new("ShaderNodeValToRGB")
    node.color_ramp.interpolation = interpolation
    for i, (position, color) in enumerate(stops):
        element = node.color_ramp.elements[i] if i < 2 else node.color_ramp.elements.new(position)
        element.position = position
        element.color = (*color, 1.0)
    tree.links.new(source, node.inputs[0])
    return node.outputs[0]


def map_texture(tree, source, low, high, interpolation="SMOOTHERSTEP"):
    node = tree.nodes.new("ShaderNodeMapRange")
    node.interpolation_type = interpolation
    node.inputs["From Min"].default_value = low
    node.inputs["From Max"].default_value = high
    tree.links.new(source, node.inputs["Value"])
    return node.outputs["Result"]


def pbr(name):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    return material, tree, tree.nodes.get("Principled BSDF")


def distance_haze(tree, shader, start, end, color, strength):
    view = tree.nodes.new("ShaderNodeCameraData").outputs["View Distance"]
    factor = math_node(tree, "MULTIPLY", strength, map_texture(tree, view, start, end))
    haze = tree.nodes.new("ShaderNodeEmission")
    haze.inputs[0].default_value = (*color, 1.0)
    mix = tree.nodes.new("ShaderNodeMixShader")
    for source, socket in zip((factor, shader, haze.outputs[0]), mix.inputs):
        tree.links.new(source, socket)
    tree.links.new(mix.outputs[0], tree.nodes.get("Material Output").inputs["Surface"])


def soil_material(near_hoof):
    from .s02_skies import mix_colors, socket_look_keys, vector_node

    material, nt, bsdf = pbr("Savanna • dry loam, quartz and dead grass")
    bsdf.inputs["Roughness"].default_value = 0.91
    world = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    broad = noise_texture(nt, world, 0.082, 4)
    aggregate = noise_texture(nt, world, 7.0, 3, 0.76)
    mixed = math_node(nt, "ADD", math_node(nt, "MULTIPLY", broad.outputs["Fac"], 0.61),
                      math_node(nt, "MULTIPLY", aggregate.outputs["Fac"], 0.39))
    color = ramp_texture(nt, mixed, (
        (0.16, (0.048, 0.047, 0.015)), (0.41, (0.134, 0.112, 0.039)),
        (0.59, (0.253, 0.181, 0.065)), (0.86, (0.42, 0.273, 0.10)),
    ))
    basin = noise_texture(nt, world, 0.021, 3.5, 0.71)
    meadow_field = math_node(nt, "ADD", math_node(nt, "MULTIPLY", basin.outputs["Fac"], 0.64),
                            math_node(nt, "MULTIPLY", mixed, 0.36))
    meadow = ramp_texture(nt, meadow_field, (
        (0.19, (0.042, 0.064, 0.028)), (0.39, (0.123, 0.119, 0.047)),
        (0.51, (0.294, 0.176, 0.039)), (0.65, (0.536, 0.276, 0.049)),
        (0.81, (0.73, 0.382, 0.078)),
    ))
    # The distant grass is below pixel scale. Shade its continuous cover on
    # the underlying ground, with actual tufts casting shadows in the valley.
    distance = nt.nodes.new("ShaderNodeCameraData").outputs["View Distance"]
    transition = math_node(nt, "MULTIPLY", map_texture(nt, distance, 24, 131),
                           math_node(nt, "SUBTRACT", 1.0, map_texture(nt, distance, 660, 1460)))
    carpet = nt.nodes.new("ShaderNodeMixRGB")
    nt.links.new(transition, carpet.inputs[0])
    nt.links.new(color, carpet.inputs[1])
    nt.links.new(meadow, carpet.inputs[2])
    position = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    bank_axes = []
    for axis, near, inner_near, inner_far, far in (
        ((1, 0, 0), 17.0, 32.0, 72.0, 91.0),
        ((0, 1, 0), 25.0, 43.0, 92.0, 124.0),
    ):
        location = nt.nodes.new("ShaderNodeVectorMath")
        location.operation = "DOT_PRODUCT"
        nt.links.new(position, location.inputs[0])
        location.inputs[1].default_value = direction(*axis)
        value = location.outputs["Value"]
        entry = map_texture(nt, value, near, inner_near)
        exit = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, value, inner_far, far))
        bank_axes.append(math_node(nt, "MULTIPLY", entry, exit))
    bank = math_node(nt, "MULTIPLY", *bank_axes)
    sunbaked = nt.nodes.new("ShaderNodeMixRGB")
    sunbaked.blend_type = "MULTIPLY"
    nt.links.new(bank, sunbaked.inputs[0])
    nt.links.new(carpet.outputs[0], sunbaked.inputs[1])
    sunbaked.inputs[2].default_value = (0.88, 0.57, 0.31, 1.0)
    ground_color = sunbaked.outputs[0]
    if near_hoof is not None:
        frame, x, y = near_hoof
        position = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
        offset = nt.nodes.new("ShaderNodeVectorMath")
        offset.operation = "SUBTRACT"
        nt.links.new(position, offset.inputs[0])
        offset.inputs[1].default_value = stage(x, y, height(x, y))
        distance_squared = []
        for axis, extent in ((track(1, 0), 0.43), (track(0, 1), 0.33)):
            component = nt.nodes.new("ShaderNodeVectorMath")
            component.operation = "DOT_PRODUCT"
            nt.links.new(offset.outputs[0], component.inputs[0])
            component.inputs[1].default_value = direction(*axis, 0.0) / extent
            axis_offset = component.outputs["Value"]
            distance_squared.append(math_node(nt, "MULTIPLY", axis_offset, axis_offset))
        radius = math_node(nt, "SQRT", math_node(nt, "ADD", *distance_squared), 0.0)
        debris = math_node(nt, "MULTIPLY", aggregate.outputs["Fac"], 0.095)
        edge = math_node(nt, "ADD", radius, debris)
        mark = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, edge, 0.72, 1.08))
        pressure = nt.nodes.new("ShaderNodeValue").outputs[0]
        for time, value in ((1, 0.0), (frame-1, 0.0), (frame, 0.71), (frame+2, 1.0)):
            pressure.default_value = value
            pressure.keyframe_insert("default_value", frame=time)
        exposed = nt.nodes.new("ShaderNodeMixRGB")
        nt.links.new(math_node(nt, "MULTIPLY", mark, pressure), exposed.inputs[0])
        nt.links.new(ground_color, exposed.inputs[1])
        exposed.inputs[2].default_value = (0.073, 0.034, 0.012, 1.0)
        ground_color = exposed.outputs[0]
    pursuit = nt.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(pursuit, ((1,0.0),(214,0.0),(244,0.45),(283,0.74),(312,0.74)))
    in_view = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, distance, 23.0, 76.0))
    dry_straw = mix_colors(nt, "MIX", 0.48, meadow, color)
    cover = math_node(nt, "MULTIPLY", pursuit, in_view)
    ground_color = mix_colors(nt, "MIX", cover, ground_color, dry_straw)
    midlands = math_node(nt, "MULTIPLY", map_texture(nt, distance, 37, 85),
                         math_node(nt, "SUBTRACT", 1.0, map_texture(nt, distance, 360, 710)))
    meadow_patch = noise_texture(nt, world, 0.24, 4.2, 0.72)
    dry_cover = math_node(nt, "ADD", math_node(nt, "MULTIPLY", meadow_field, 0.53),
                          math_node(nt, "MULTIPLY", meadow_patch.outputs["Fac"], 0.47))
    ochre_meadow = ramp_texture(nt, dry_cover, (
        (0.21,(0.041,0.064,0.022)),(0.40,(0.086,0.097,0.037)),
        (0.62,(0.216,0.158,0.058)),(0.83,(0.385,0.284,0.091)),
    ))
    open_field = math_node(nt, "MULTIPLY", pursuit, midlands)
    ground_color = mix_colors(nt, "MIX", open_field, ground_color, ochre_meadow)
    east = []
    for axis, limits in (((1,0,0), (35.0,62.0,380.0,510.0)),
                         ((0,1,0), (-200.0,-146.0,137.0,214.0))):
        offset = vector_node(nt, "DOT_PRODUCT", position, direction(*axis))
        first, first_inner, last_inner, last = limits
        entered = map_texture(nt, offset, first, first_inner)
        left = map_texture(nt, offset, last_inner, last)
        east.append(math_node(nt, "MULTIPLY", entered, math_node(nt,"SUBTRACT",1.0,left)))
    dry_basin = math_node(nt, "MULTIPLY", pursuit, math_node(nt, "MULTIPLY", *east))
    continuous_sward = math_node(nt,"MINIMUM",1.0,math_node(nt,"MULTIPLY",dry_basin,1.34))
    field_shade = ramp_texture(nt, dry_cover, (
        (0.15,(0.028,0.034,0.010)),(0.40,(0.064,0.060,0.018)),
        (0.62,(0.136,0.103,0.030)),(0.86,(0.247,0.169,0.049)),
    ))
    ground_color = mix_colors(nt, "MIX", continuous_sward, ground_color, field_shade)
    nt.links.new(ground_color, bsdf.inputs["Base Color"])
    nt.links.new(math_node(nt, "SUBTRACT", 0.50, math_node(nt,"MULTIPLY",continuous_sward,0.48)),
                 bsdf.inputs["Specular IOR Level"])
    meadow_bounce = math_node(nt, "MULTIPLY", transition, 0.157)
    returning_light = math_node(nt, "SUBTRACT", 1.0, math_node(nt, "MULTIPLY", open_field, 0.77))
    returning_light = math_node(nt, "MULTIPLY", returning_light,
                               math_node(nt,"SUBTRACT",1.0,math_node(nt,"MULTIPLY",continuous_sward,0.96)))
    meadow_bounce = math_node(nt, "MULTIPLY", meadow_bounce, returning_light)
    bounce_color = mix_colors(nt, "MIX", open_field, sunbaked.outputs[0], ground_color)
    nt.links.new(bounce_color, bsdf.inputs["Emission Color"])
    nt.links.new(meadow_bounce, bsdf.inputs["Emission Strength"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.034
    bump.inputs["Strength"].default_value = 0.46
    grain = noise_texture(nt, world, 87.0, 2)
    texture = math_node(nt, "MULTIPLY", aggregate.outputs["Fac"], grain.outputs["Fac"])
    nt.links.new(texture, bump.inputs["Height"])
    nt.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    distance_haze(nt, bsdf.outputs[0], 230.0, 1320.0, (0.32, 0.39, 0.46), 0.44)
    return material


def valley_floor(near_hoof):
    # Keep the grass and tree contact surface finely tessellated through the
    # oblique descent, including the middle distance beneath the escarpments.
    near = [i * 0.59 for i in range(-96, 97)]
    mid = [58.0 + 3.35 * i for i in range(85)]
    far = [345.0 + 7.25 * i for i in range(53)]
    outer = [770.0, 900.0, 1050.0, 1320.0, 1800.0]
    wings = [*mid, *far, *outer]
    axes = [*(-x for x in reversed(wings)), *near, *wings]
    width = len(axes)
    vertices = [stage(x, y, height(x, y)) for y in axes for x in axes]
    faces = [
        (i, i + 1, i + 1 + width, i + width)
        for i in range(width * (width - 1)) if i % width != width - 1
    ]
    floor = mesh_object("Serengeti basin • continuous eroded floor", vertices, faces, soil_material(near_hoof))
    floor.data.polygons.foreach_set("use_smooth", [True] * len(faces))


def _naturalize_tree_material(mesh):
    for material in mesh.data.materials:
        if material is None or not material.use_nodes:
            continue
        nt = material.node_tree
        bsdf = next((node for node in nt.nodes if node.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None or not bsdf.inputs["Base Color"].is_linked:
            continue
        color = bsdf.inputs["Base Color"].links[0].from_socket
        hue = nt.nodes.new("ShaderNodeHueSaturation")
        hue.inputs["Hue"].default_value = 0.489
        hue.inputs["Saturation"].default_value = 0.74
        hue.inputs["Value"].default_value = 1.08
        nt.links.new(color, hue.inputs["Color"])
        nt.links.new(hue.outputs[0], bsdf.inputs["Base Color"])
        # Warm light scattered beneath the canopy reveals individual leaves.
        uvw = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
        axes = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(uvw, axes.inputs[0])
        canopy = map_texture(nt, axes.outputs["Z"], 0.41, 0.87)
        nt.links.new(hue.outputs[0], bsdf.inputs["Emission Color"])
        nt.links.new(math_node(nt, "MULTIPLY", canopy, 0.13), bsdf.inputs["Emission Strength"])
        distance_haze(nt, bsdf.outputs[0], 87, 340, (0.40, 0.42, 0.32), 0.57)


def acacias(tripo_dir):
    rng = random.Random(77520)
    # Leave the run's central basin open, with older trees guiding both flanks.
    groves = [
        (-42, 26, 9.8), (-33, 88, 6.7), (55, 67, 6.2), (74, 80, 7.4),
        (-48, 88, 6.3), (69, 104, 8.3), (29, 124, 6.4), (112, 55, 7.0),
        (-49, -46, 8.4), (42, -65, 8.2), (78, -57, 8.0), (31, -81, 7.9),
        (86, -56, 10.6), (-32, -121, 8.1), (9, -107, 6.62), (94, -190, 7.0),
    ]
    # Broad wooded shelves and smaller staggered clusters in the far basin.
    centers = ((-123,90), (107,126), (19,183), (-195,169), (192,208), (22,319),
               (-131,-79), (88,-94), (129,-171), (-110,-222), (62,-243), (141,-303),
               (238,101),(286,162),(263,14),(360,95),
               (91,82), (118,103), (164,69), (213,61), (158,-46),
               (-21,150), (52,164), (36,225), (-101,192), (72,-149), (156,-122))
    for idx, (cx, cy) in enumerate(centers):
        for _ in range(7):
            x, y = cx+rng.gauss(0,23.1), cy+rng.gauss(0,18.6)
            groves.append((x,y,rng.uniform(3.7,8.6)))
        if idx % 2 == 0:
            for _ in range(6):
                x,y = cx+rng.gauss(0,10.6), cy+rng.gauss(0,10.5)
                groves.append((x,y,rng.uniform(1.5,3.4)))
    # Smaller acacias cluster in the rocky drainages and soften the horizon.
    for cx, cy in ((177,117), (235,84), (305,42), (-31,217), (38,257), (144,-183)):
        for _ in range(18):
            x, y = cx+rng.gauss(0,16.4), cy+rng.gauss(0,11.7)
            groves.append((x,y,rng.uniform(2.1,5.8)))
    # A few older acacias crest the grassy rise during the descent.
    groves.extend((
        (18, 290, 8.4), (47, 301, 10.2), (82, 302, 7.1), (100, 333, 5.1),
        (128, 285, 7.5), (151, 298, 6.0), (174, 317, 10.1), (224, 313, 7.2), (263, 321, 11.4),
        (-34, 41, 5.8), (-41, 67, 5.1), (-2, 57, 5.6), (14, 84, 5.0),
    ))
    for index, key in enumerate(("acacia_a", "acacia_b")):
        source = load_tripo_asset(f"s02_{key}_hero", name=f"Savanna prototype {key}",
                                  target_height=1.0, tripo_dir=tripo_dir)
        bpy.context.view_layer.update()
        matrices = [(mesh, mesh.matrix_world.copy()) for mesh in source["meshes"]]
        for mesh, _ in matrices:
            _naturalize_tree_material(mesh)
        for j, (x, y, h) in enumerate(groves[index::2]):
            h *= 1.0 - 0.19 * smoothstep(131, 365, math.hypot(x, y))
            # Saplings on the exposed east-facing rise retain the view across
            # the valley. Older groves on either side mark the scale.
            clearing = math.hypot((x - 42.0)*0.76, (y - 116.0)*0.69)
            h *= 0.49 + 0.51 * smoothstep(27.0, 105.0, clearing)
            angle = rng.uniform(-math.pi, math.pi)
            turn = Euler((rng.uniform(-0.065,0.065), rng.uniform(-0.085,0.085), angle)).to_matrix()
            xy_scale = rng.uniform(0.86,1.26)
            transform = Matrix.Translation(stage(x,y,height(x,y)-0.17)) @ turn.to_4x4()
            transform @= Matrix.Diagonal((h*xy_scale,h*xy_scale,h,1.0))
            for mesh, matrix in matrices:
                tree = bpy.data.objects.new(f"Acacia {index + 1}.{j + 1:02}", mesh.data)
                bpy.context.collection.objects.link(tree)
                tree.matrix_world = transform @ matrix
        for obj in (*source["objects"], source["root"]):
            bpy.data.objects.remove(obj, do_unlink=True)


def basin_mist():
    """Diffuse ground haze in the distant saddles behind the actors."""
    from .s02_skies import set_look_keys

    material = bpy.data.materials.new("Savanna • low mist across the far basin")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.remove(tree.nodes.get("Principled BSDF"))
    coords = tree.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    xyz = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(coords, xyz.inputs[0])
    z = xyz.outputs["Z"]
    shaping = tree.nodes.new("ShaderNodeVectorMath")
    shaping.operation = "MULTIPLY"
    shaping.inputs[1].default_value = (4.2, 5.8, 5.9)
    tree.links.new(coords, shaping.inputs[0])
    weave = noise_texture(tree, shaping.outputs[0], 2.71, 3.1, 0.61)
    uneven_top = math_node(tree, "ADD", z, math_node(tree, "MULTIPLY",
        math_node(tree, "SUBTRACT", weave.outputs["Fac"], 0.5), 0.55))
    falloff = math_node(tree, "MULTIPLY", map_texture(tree, z, 0.03, 0.28),
                        math_node(tree, "SUBTRACT", 1.0, map_texture(tree, uneven_top, 0.29, 0.92)))
    gaps = map_texture(tree, weave.outputs["Fac"], 0.37, 0.68)
    amounts = math_node(tree, "ADD", 0.07, math_node(tree, "MULTIPLY", gaps, 0.93))
    for axis in "XY":
        inboard = math_node(tree, "MULTIPLY", map_texture(tree, xyz.outputs[axis], 0.011, 0.31),
                            math_node(tree, "SUBTRACT", 1.0, map_texture(tree, xyz.outputs[axis], 0.69, 0.99)))
        falloff = math_node(tree, "MULTIPLY", falloff, inboard)
    pocket = tree.nodes.new("ShaderNodeVectorMath")
    pocket.operation = "DISTANCE"
    pocket.inputs[1].default_value = (0.51, 0.47, 0.39)
    tree.links.new(coords, pocket.inputs[0])
    boundary = math_node(tree, "SUBTRACT", 1.0, map_texture(tree, pocket.outputs["Value"], 0.23, 0.61))
    falloff = math_node(tree, "MULTIPLY", falloff, boundary)
    fog = tree.nodes.new("ShaderNodeVolumePrincipled")
    fog.inputs["Color"].default_value = (0.99, 0.89, 0.74, 1.0)
    fog.inputs["Anisotropy"].default_value = 0.63
    mist_depth = tree.nodes.new("ShaderNodeObjectInfo").outputs["Alpha"]
    density = math_node(tree, "MULTIPLY", math_node(tree, "MULTIPLY", falloff, amounts), 0.0078)
    density = math_node(tree, "MULTIPLY", density, mist_depth)
    pursuit = tree.nodes.new("ShaderNodeValue").outputs[0]
    set_look_keys(pursuit, "default_value", ((1,0.0),(214,0.0),(248,0.48),(286,1.0),(312,1.0)))
    density = math_node(tree, "MULTIPLY", density,
                        math_node(tree, "SUBTRACT", 1.0, math_node(tree, "MULTIPLY", pursuit, 0.39)))
    tree.links.new(density, fog.inputs["Density"])
    set_look_keys(fog.inputs["Emission Color"], "default_value", (
        (1,(0.91,0.83,0.73,1.0)),(214,(0.91,0.83,0.73,1.0)),(289,(0.69,0.76,0.83,1.0)),(312,(0.69,0.76,0.83,1.0)),
    ))
    light_in_mist = math_node(tree, "ADD", 0.60, math_node(tree, "MULTIPLY", amounts, 0.54))
    light_in_mist = math_node(tree,"MULTIPLY",light_in_mist,
                             math_node(tree,"SUBTRACT",1.0,math_node(tree,"MULTIPLY",pursuit,0.53)))
    tree.links.new(math_node(tree, "MULTIPLY", density, light_in_mist), fog.inputs["Emission Strength"])
    tree.links.new(fog.outputs[0], tree.nodes.get("Material Output").inputs["Volume"])

    for name, x, y, elevation, breadth, depth, thickness, amount, azimuth in (
        ("North basin", -6, 372, 9.1, 181, 102, 11.5, 0.27, -44.0),
        ("Morning air between the two western saddles", -354, 404, 18.2, 142, 71, 9.8, 1.33, -37.0),
        ("Blue air below the high western spur", -464, 532, 29.0, 217, 89, 13.3, 1.36, -37.0),
        ("Mist in the western gullies", -93, 392, 11.2, 104, 61, 8.1, 0.73, -31.0),
        ("Warm breaks beneath the eastern spur", 149, 528, 15.6, 151, 68, 10.3, 0.78, -41.0),
        ("Eastern breaks", 370, 111, 9.6, 146, 119, 9.8, 0.47, -18.5),
        ("Sunlight caught above the low acacias", 42, 207, 7.6, 196, 48, 4.9, 0.42, -31.0),
        ("Shallow folds at the foot of the eastern range", 104, 348, 9.8, 194, 43, 6.3, 0.65, -39.0),
        ("South saddle", 59, -261, 12.0, 193, 104, 15.0, 0.60, -52.0),
        ("Western drainage", -58, 476, 14.8, 210, 65, 7.5, 0.94, -24.0),
        ("Mist past the low western meadow", -112, 317, 11.2, 153, 42, 6.8, 0.88, -23.0),
        ("Air over the east valley floor", 163, 441, 13.5, 144, 63, 8.3, 1.06, -38.0),
        ("Shallow hollow between western ridges", 45, 575, 17.2, 291, 119, 11.5, 1.14, -54.0),
        ("Air along the middle western terrace", -84, 725, 24.1, 300, 78, 15.0, 1.64, -20.5),
        ("Hollows below the central sandstone walls", 237, 728, 26.7, 245, 89, 14.7, 1.57, -48.0),
        ("Blue veil below the last northern crest", 57, 1049, 39.0, 499, 105, 15.9, 1.14, -26.5),
        ("Saddle under the tableland", 466, 858, 34.8, 284, 98, 15.8, 1.38, -58.0),
        ("Pursuit • drifting mist beyond the acacias", 213, 86, 5.1, 122, 48, 4.4, 0.18, -3.0),
        ("Pursuit • light under the eastern shelves", 412, 179, 14.5, 203, 67, 8.0, 0.47, -19.5),
        ("Pursuit • morning air in the first eastern hollow", 492, 32, 19.5, 83, 193, 12.1, 0.30, -12.0),
        ("Pursuit • morning air below the sandstone escarpment", 820, -36, 30.1, 94, 256, 17.3, 0.68, 7.0),
        ("Pursuit • high blue air behind the eastern foothills", 1071, 26, 49.0, 124, 296, 20.5, 0.77, 4.0),
    ):
        bpy.ops.mesh.primitive_cube_add(size=2, location=stage(x, y, elevation))
        mist = bpy.context.object
        mist.name = f"{name} • low broken morning haze"
        mist.rotation_euler.z = math.radians(azimuth)
        mist.scale = (breadth, depth, thickness)
        mist.color = (1.0, 1.0, 1.0, amount)
        if name.startswith("Pursuit"):
            set_look_keys(mist, "color", (
                (1,(1.0,1.0,1.0,0.0)),(214,(1.0,1.0,1.0,0.0)),
                (246,(1.0,1.0,1.0,0.64*amount)),(283,(1.0,1.0,1.0,amount)),
                (312,(1.0,1.0,1.0,amount)),
            ))
        elif name == "Eastern breaks":
            set_look_keys(mist,"color",((1,(1.0,1.0,1.0,amount)),(216,(1.0,1.0,1.0,amount)),
                                   (290,(1.0,1.0,1.0,0.21)),(312,(1.0,1.0,1.0,0.21))))
        mist.data.materials.append(material)
        mist.visible_shadow = False


def build_landscape(tripo_dir, previs_root, *, hoof_impacts=(), near_hoof=None):
    from .s02_grass import grassland
    from .s02_ridges import escarpments

    floor_objects = set(bpy.data.objects)
    valley_floor(near_hoof)
    ridge_receivers = escarpments(previs_root, tripo_dir)
    grassland(hoof_impacts, near_hoof)
    acacias(tripo_dir)
    basin_mist()
    return [obj for obj in bpy.data.objects if obj not in floor_objects and not obj.hide_render], ridge_receivers
