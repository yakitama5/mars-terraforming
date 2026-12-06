"""Match the adopted Scene 1 endpoint, then move one luminous body into daylight."""

from __future__ import annotations

import math

import bpy
from mathutils import Vector

from .s02_timing import look_keys, scene_frame
from .spec import resolve_texture
from .s02_terrain import direction, map_texture, math_node, noise_texture, ramp_texture, stage


MARS_RADIUS = 15167.0
SUN_AZIMUTH = math.radians(32.0)
SUN_ELEVATION = math.radians(23.0)
SUN_DIRECTION = direction(
    math.sin(SUN_AZIMUTH) * math.cos(SUN_ELEVATION),
    math.cos(SUN_AZIMUTH) * math.cos(SUN_ELEVATION),
    math.sin(SUN_ELEVATION),
).normalized()


def set_keys(owner, property_name, keys):
    for frame, value in keys:
        setattr(owner, property_name, value)
        owner.keyframe_insert(property_name, frame=frame)


def set_look_keys(owner, property_name, keys):
    set_keys(owner, property_name, look_keys(keys))


def socket_look_keys(socket, keys):
    set_look_keys(socket, "default_value", keys)


def render_window(obj, visible_from, visible_until=None):
    keys = [(1, True), (visible_from, False)] if visible_from > 1 else [(1, False)]
    if visible_until is not None:
        keys.append((visible_until + 1, True))
    set_keys(obj, "hide_render", keys)


def frozen_endpoint(scene, build_scene1, tripo_dir, previs_root):
    base = build_scene1(scene, tripo_dir=tripo_dir, previs_root=previs_root)
    scene.frame_set(scene.frame_end)
    bpy.context.view_layer.update()
    # Clear animation at the evaluated sample, including the title alpha and sun glint.
    data = [*bpy.data.objects, *bpy.data.cameras, *bpy.data.lights]
    data += [mat.node_tree for mat in bpy.data.materials if mat.node_tree is not None]
    data += [scene.node_tree, scene.world.node_tree]
    for item in data:
        if item is not None and item.animation_data is not None:
            item.animation_data_clear()
    camera = base["camera"]
    start = (camera.location.copy(), camera.rotation_quaternion.copy(), camera.data.lens)
    socket_look_keys(base["title"]["alpha_socket"], ((1, 1.0), (10, 1.0), (23, 0.0)))
    socket_look_keys(base["title"]["shadow_alpha_socket"], ((1, 0.065), (10, 0.065), (23, 0.0)))
    for obj in [base["title"]["object"], *base["title"]["shadows"]]:
        render_window(obj, 1, round(scene_frame(23)))

    glint = bpy.data.materials.get("Mat_AURORA_F04_SunGlint")
    if glint:
        socket = next(n for n in glint.node_tree.nodes if n.type == "MIX_SHADER").inputs[0]
        socket_look_keys(socket, ((1, 1.0), (14, 0.94), (34, 0.0)))
    for obj in base["aurora"]["root"].children_recursive:
        if obj.type in ("MESH", "CURVE", "LIGHT") and not obj.hide_render:
            render_window(obj, 1, round(scene_frame(36)))
    sun = bpy.data.lights["Sun_SolarKey"]
    set_look_keys(sun, "energy", ((1, sun.energy), (13, sun.energy), (26, 2.74), (43, 2.8), (76, 0.0)))
    fill = bpy.data.lights["Fill_Mars_DarkSide_Local"]
    set_look_keys(fill, "energy", ((1, fill.energy), (14, fill.energy), (27, 6.0e9), (42, 2.24e9), (76, 0.0)))
    set_look_keys(fill, "color", ((1, fill.color.copy()), (12, fill.color.copy()), (27, (0.87, 0.76, 0.71))))
    for name in ("Key_AURORA_UpperRight", "Rim_AURORA_NozzleLips"):
        light = bpy.data.lights[name]
        set_look_keys(light, "energy", ((1, light.energy), (19, light.energy), (46, 0.0)))

    galaxy = next((node for node in scene.world.node_tree.nodes
                   if node.label=="Faint galactic plane · ESO/S. Brunier"),None)
    if galaxy is not None:
        photo_grade = galaxy.outputs["Color"].links[0].to_node
        socket_look_keys(photo_grade.inputs["Value"], ((1, 1.0), (12, 1.0), (26, 0.13), (46, 0.07), (68, 0.025), (99, 0.0)))

    # Preserve Scene 1's undenoised star contribution until the sky transition.
    for node in scene.node_tree.nodes:
        if node.bl_idname == "CompositorNodeLensdist" and "Dispersion" in node.inputs:
            dispersion = node.inputs["Dispersion"]
            socket_look_keys(dispersion, ((1, dispersion.default_value), (69, dispersion.default_value), (145, 0.002)))
        if node.type != "MIX_RGB":
            continue
        factor = node.inputs[0]
        if node.blend_type == "ADD":
            socket_look_keys(factor, ((1, factor.default_value), (22, factor.default_value),
                                 (59, 0.33), (69, 0.19), (91, 0.0)))
        if node.blend_type == "MIX" and node.inputs[2].is_linked:
            source = node.inputs[2].links[0].from_node
            if source.bl_idname == "CompositorNodeKuwahara":
                socket_look_keys(factor, ((1,factor.default_value),(70,0.26),(137,0.12),(214,0.12),
                                     (244,0.055),(298,0.034),(312,0.034)))
    nt = scene.node_tree
    # The solar shader supplies the daylight halation. Fade the wide space
    # bloom as the disc takes over; adding both blooms veils the whole sky.
    for glare in tuple(node for node in nt.nodes if node.type == "GLARE"):
        incoming = glare.inputs["Image"].links[0].from_socket
        outgoing = tuple(link.to_socket for link in glare.outputs["Image"].links)
        if not outgoing:
            continue
        mix = nt.nodes.new("CompositorNodeMixRGB")
        mix.label = "Fade the Scene 1 bloom during the solar transition"
        socket_look_keys(mix.inputs[0], ((1, 1.0), (34, 1.0), (63, 0.0), (312, 0.0)))
        nt.links.new(incoming, mix.inputs[1])
        nt.links.new(glare.outputs["Image"], mix.inputs[2])
        for destination in outgoing:
            nt.links.new(mix.outputs[0], destination)
    composite = next(node for node in nt.nodes if node.type == "COMPOSITE")
    cinema = composite.inputs["Image"].links[0].from_socket
    grade = nt.nodes.new("CompositorNodeHueSat")
    grade.label = "Daylight exposure and color"
    socket_look_keys(grade.inputs["Saturation"], ((1, 1.0), (69, 1.0), (119, 1.05), (175, 1.06), (242, 1.04), (312, 1.05)))
    socket_look_keys(grade.inputs["Value"], ((1, 1.0), (69, 1.0), (119, 1.04), (175, 1.08), (312, 1.10)))
    nt.links.new(cinema, grade.inputs["Image"])
    balance = nt.nodes.new("CompositorNodeColorBalance")
    balance.label = "Cool open shade and neutral gold highlights"
    balance.correction_method = "LIFT_GAMMA_GAIN"
    balance.lift = (0.986, 0.993, 1.003)
    balance.gamma = (0.984, 1.006, 1.045)
    balance.gain = (1.180, 1.135, 1.065)
    socket_look_keys(balance.inputs["Fac"], ((1, 0.0), (69, 0.0), (119, 0.42), (175, 0.72), (312, 0.77)))
    nt.links.new(grade.outputs["Image"], balance.inputs["Image"])
    diffusion = nt.nodes.new("CompositorNodeGlare")
    diffusion.label = "Subtle warm diffusion on daylight highlights"
    diffusion.glare_type = "FOG_GLOW"
    diffusion.quality = "HIGH"
    diffusion.inputs["Threshold"].default_value = 1.45
    diffusion.inputs["Size"].default_value = 0.27
    diffusion.inputs["Tint"].default_value = (1.0, 0.87, 0.68, 1.0)
    nt.links.new(balance.outputs["Image"], diffusion.inputs["Image"])
    diffusion_mix = nt.nodes.new("CompositorNodeMixRGB")
    diffusion_mix.blend_type = "ADD"
    socket_look_keys(diffusion_mix.inputs[0], (
        (1, 0.0), (96, 0.0), (119, 0.11), (166, 0.077), (181, 0.13), (240, 0.16), (312, 0.17),
    ))
    nt.links.new(balance.outputs["Image"], diffusion_mix.inputs[1])
    nt.links.new(diffusion.outputs["Glare"], diffusion_mix.inputs[2])
    morning_glow = nt.nodes.new("CompositorNodeColorBalance")
    morning_glow.label = "Sunlight catches dust and straw during the pursuit"
    morning_glow.correction_method = "LIFT_GAMMA_GAIN"
    morning_glow.lift = (1.007, 1.003, 0.991)
    morning_glow.gamma = (1.019, 1.006, 0.972)
    morning_glow.gain = (1.102, 1.074, 1.014)
    socket_look_keys(morning_glow.inputs["Fac"], ((1,0.0),(214,0.0),(246,0.37),(289,0.61),(312,0.61)))
    nt.links.new(diffusion_mix.outputs["Image"], morning_glow.inputs["Image"])
    pursuit = _foreground_motion(scene, morning_glow.outputs["Image"])
    nt.links.new(pursuit, composite.inputs["Image"])
    return base, start


def _foreground_motion(scene, image):
    tree = scene.node_tree
    scene.view_layers[0].use_pass_z = True
    render = next(node for node in tree.nodes if node.type == "R_LAYERS")

    depth = tree.nodes.new("CompositorNodeMapRange")
    depth.label = "Near grass only"
    depth.use_clamp = True
    depth.inputs["To Min"].default_value = 1.0
    depth.inputs["To Max"].default_value = 0.0
    socket_look_keys(depth.inputs["From Min"], ((1,1.5),(246,1.5),(277,4.1),(302,5.6),(312,5.6)))
    socket_look_keys(depth.inputs["From Max"], ((1,4.0),(246,4.0),(277,8.8),(302,11.7),(312,11.7)))
    tree.links.new(render.outputs["Depth"], depth.inputs["Value"])

    meadow = tree.nodes.new("CompositorNodeBoxMask")
    meadow.label = "Low foreground during the chase"
    socket_look_keys(meadow.inputs["Position"], ((1,(0.36,0.0)),(246,(0.36,0.0)),(302,(0.5,0.0)),(312,(0.5,0.0))))
    socket_look_keys(meadow.inputs["Size"], ((1,(0.72,0.47)),(246,(0.72,0.47)),(302,(0.97,0.51)),(312,(0.97,0.51))))
    edge = tree.nodes.new("CompositorNodeBlur")
    edge.inputs["Size"].default_value = (25.0, 29.0)
    tree.links.new(meadow.outputs["Mask"], edge.inputs["Image"])
    mask = tree.nodes.new("CompositorNodeMath")
    mask.operation = "MULTIPLY"
    tree.links.new(depth.outputs["Value"], mask.inputs[0])
    tree.links.new(edge.outputs["Image"], mask.inputs[1])
    strength = tree.nodes.new("CompositorNodeMath")
    strength.operation = "MULTIPLY"
    socket_look_keys(strength.inputs[0], ((1,0.0),(215,0.0),(246,0.56),(278,0.62),(302,0.84),(312,0.84)))
    tree.links.new(mask.outputs[0], strength.inputs[1])

    streaks = tree.nodes.new("CompositorNodeDBlur")
    streaks.label = "Lateral travel in the near grass"
    streaks.inputs["Samples"].default_value = 12
    socket_look_keys(streaks.inputs["Amount"], ((1,0.0),(215,0.0),(246,0.033),(276,0.041),(312,0.041)))
    socket_look_keys(streaks.inputs["Direction"], ((1,-0.26),(246,-0.26),(281,-0.11),(312,-0.11)))
    tree.links.new(image, streaks.inputs["Image"])

    finish = tree.nodes.new("CompositorNodeMixRGB")
    tree.links.new(strength.outputs[0], finish.inputs[0])
    tree.links.new(image, finish.inputs[1])
    tree.links.new(streaks.outputs["Image"], finish.inputs[2])
    return finish.outputs[0]


def vector_node(tree, operation, a, b):
    node = tree.nodes.new("ShaderNodeVectorMath")
    node.operation = operation
    inputs = (0, "Scale") if operation == "SCALE" else (0, 1)
    for i, value in zip(inputs, (a, b)):
        if isinstance(value, (int, float, tuple, list, Vector)):
            node.inputs[i].default_value = value
        else:
            tree.links.new(value, node.inputs[i])
    return node.outputs["Value"] if operation in ("DOT_PRODUCT", "DISTANCE") else node.outputs[0]


def mix_colors(tree, mode, fac, a, b):
    node = tree.nodes.new("ShaderNodeMixRGB")
    node.blend_type = mode
    for index, value in enumerate((fac, a, b)):
        if isinstance(value, (float, int, tuple)):
            node.inputs[index].default_value = value
        else:
            tree.links.new(value, node.inputs[index])
    return node.outputs[0]


def emission(tree, color, energy):
    node = tree.nodes.new("ShaderNodeEmission")
    for i, val in enumerate((color, energy)):
        if isinstance(val, (tuple, int, float)):
            node.inputs[i].default_value = val
        else:
            tree.links.new(val, node.inputs[i])
    return node.outputs[0]


def _dot(tree, first, second):
    return vector_node(tree, "DOT_PRODUCT", first, second)


def _aureole_color(tree, radius):
    # These profiles add light to the sky. The aureole leaves the existing
    # blue channel and cloud structure in place as the golden scatter fades.
    reference_white = 8.0

    def normalized_profile(stops):
        normalized = tuple((position, tuple(channel / reference_white for channel in color))
                           for position, color in stops)
        return ramp_texture(tree, radius, normalized, "B_SPLINE")

    dawn = normalized_profile((
        (0.0, (7.50, 7.16, 6.95)), (0.281, (7.20, 7.02, 6.87)),
        (0.307, (7.00, 6.51, 2.85)), (0.333, (5.18, 3.42, 0.17)),
        (0.36, (3.50, 1.92, 0.038)), (0.40, (2.28, 1.10, 0.024)),
        (0.45, (1.14, 0.54, 0.012)), (0.52, (0.48, 0.214, 0.006)),
        (0.60, (0.183, 0.093, 0.004)), (0.69, (0.077, 0.049, 0.003)),
        (0.80, (0.033, 0.023, 0.003)), (0.90, (0.010, 0.009, 0.001)),
        (1.0, (0.0, 0.0, 0.0)),
    ))
    day = normalized_profile((
        (0.0, (7.10, 6.75, 6.34)), (0.074, (6.58, 6.12, 5.67)),
        (0.108, (5.92, 5.34, 3.58)), (0.137, (4.41, 3.48, 0.90)),
        (0.171, (3.20, 2.12, 0.24)), (0.21, (2.04, 1.22, 0.07)),
        (0.255, (1.28, 0.72, 0.035)), (0.31, (0.69, 0.41, 0.023)),
        (0.38, (0.35, 0.23, 0.017)), (0.47, (0.14, 0.106, 0.013)),
        (0.59, (0.046, 0.036, 0.007)), (0.73, (0.012, 0.009, 0.002)),
        (1.0, (0.0, 0.0, 0.0)),
    ))
    phase = tree.nodes.new("ShaderNodeValue")
    socket_look_keys(phase.outputs[0], ((1, 0.0), (69, 0.0), (115, 1.0), (312, 1.0)))
    color = mix_colors(tree, "MIX", phase.outputs[0], dawn, day)
    return vector_node(tree, "SCALE", color, reference_white)


def _solar_image(tree, ray, is_camera):
    # The disc is an angular light source on the celestial sphere. Camera
    # translation can never change its position or light direction.
    bearing = tree.nodes.new("ShaderNodeCombineXYZ")
    bearing.label = "Fixed world bearing of the Sun"
    for socket, value in zip(bearing.inputs, SUN_DIRECTION):
        socket.default_value = value
    sky_ray = vector_node(tree, "NORMALIZE", ray, (0.0, 0.0, 0.0))
    distance = vector_node(tree, "DISTANCE", sky_ray, bearing.outputs[0])
    corona_span = tree.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(corona_span, (
        (1, 0.32), (46, 0.32), (68, 0.30), (91, 0.23), (119, 0.152),
    ))
    radius = math_node(tree, "DIVIDE", distance, corona_span)
    scatter = math_node(tree, "EXPONENT",
                        math_node(tree, "MULTIPLY", math_node(tree, "MULTIPLY", radius, radius), -2.05), 0.0)
    aureole_gain = tree.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(aureole_gain, (
        (1, 0.0), (50, 0.0), (52, 0.055), (57, 0.36), (63, 0.80), (69, 1.0),
    ))
    visible = math_node(tree, "MULTIPLY", aureole_gain, is_camera)
    # The disc retains a constant angular diameter after it becomes visible.
    def chord(degrees):
        return 2.0 * math.sin(math.radians(degrees) / 2.0)

    disk = math_node(tree, "SUBTRACT", 1.0, map_texture(tree, distance, chord(0.45), chord(0.57)))
    tail = vector_node(tree, "SCALE", (0.23, 0.128, 0.047), scatter)
    glow = vector_node(tree, "ADD", _aureole_color(tree, radius), tail)
    glow = vector_node(tree, "ADD", glow, vector_node(tree, "SCALE", (8.8, 7.47, 5.07), disk))
    result = tree.nodes.new("ShaderNodeBackground")
    tree.links.new(glow, result.inputs["Color"])
    tree.links.new(visible, result.inputs["Strength"])
    return result.outputs[0], math_node(tree, "MULTIPLY", scatter, visible)


def _dawn_axes(tree):
    # Use a fixed atmospheric sector, independent of the moving lens.
    heading = direction(0.27, 0.93, 0.262).to_track_quat("-Z", "Y")
    axes = tuple(tree.nodes.new("ShaderNodeCombineXYZ") for _ in range(3))
    for node, label, vector in zip(
        axes, ("Dawn east", "Dawn zenith", "Dawn bearing"),
        ((1, 0, 0), (0, 1, 0), (0, 0, -1)),
    ):
        node.label = label
        for socket, component in zip(node.inputs, heading @ Vector(vector)):
            socket.default_value = component
    zoom = tree.nodes.new("ShaderNodeValue")
    zoom.label = "Dawn angular scale"
    zoom.outputs[0].default_value = 1.53
    return axes, zoom.outputs[0]


def _cirrus_density(tree, ray, previs_root):
    # The atlas only supplies fine high cloud density. The sky and light
    # are shaded separately, and the lower cloud banks are volumes. Separate
    # bearings and altitudes keep high filaments irregular across the basin.
    path = resolve_texture("s02_cirrus_density", previs_root)
    if path is None:
        raise FileNotFoundError("Missing Scene 2 cirrus density atlas")
    density_image = bpy.data.images.load(str(path), check_existing=True)
    density_image.colorspace_settings.name = "Non-Color"
    latitude = vector_node(tree, "MULTIPLY", ray, (1.0, 1.0, 2.23))

    def clouds(label, azimuth, height):
        offset = tree.nodes.new("ShaderNodeVectorMath")
        offset.operation = "ADD"
        tree.links.new(latitude, offset.inputs[0])
        offset.inputs[1].default_value = (0, 0, 1.27 * height)
        bearing = tree.nodes.new("ShaderNodeVectorRotate")
        bearing.label = f"Fixed cirrus • {label}"
        bearing.rotation_type = "Z_AXIS"
        bearing.inputs["Angle"].default_value = math.radians(azimuth)
        tree.links.new(offset.outputs["Vector"], bearing.inputs["Vector"])
        atlas = tree.nodes.new("ShaderNodeTexEnvironment")
        atlas.image = density_image
        atlas.projection = "EQUIRECTANGULAR"
        tree.links.new(bearing.outputs[0], atlas.inputs[0])
        return map_texture(tree, atlas.outputs["Color"], 0.052, 0.80)

    low = clouds("lower layer", -111, 0.138)
    middle = clouds("middle layer", -94, 0.302)
    upper = clouds("upper layer", -143, -0.055)
    western = clouds("west", -150, 0.113)
    high_wisps = clouds("high wisps", -133, -0.24)
    together = math_node(tree, "ADD", math_node(tree, "MULTIPLY", low, 0.42),
                         math_node(tree, "MULTIPLY", middle, 0.47))
    fine = math_node(tree, "ADD", math_node(tree, "MULTIPLY", upper, 0.29),
                     math_node(tree, "MULTIPLY", western, 0.48))
    density = math_node(tree, "ADD", together, fine)
    density = math_node(tree, "ADD", density, math_node(tree, "MULTIPLY", high_wisps, 0.23))
    wind = vector_node(tree, "MULTIPLY", ray, (3.4, 4.8, 6.4))
    broken = noise_texture(tree, wind, 3.1, 3.7, 0.62)
    gap = math_node(tree, "ADD", 0.36,
                    math_node(tree, "MULTIPLY", map_texture(tree, broken.outputs["Fac"], 0.28, 0.65), 0.77))
    return math_node(tree, "MULTIPLY", density, gap)


def _fading_stars(tree, ray, east, is_camera):
    points = tree.nodes.new("ShaderNodeTexVoronoi")
    points.inputs["Scale"].default_value = 57.0
    tree.links.new(ray, points.inputs["Vector"])
    variation = tree.nodes.new("ShaderNodeSeparateColor")
    tree.links.new(points.outputs["Color"], variation.inputs[0])
    sparse = math_node(tree, "LESS_THAN", variation.outputs["Red"], 0.39)
    spot = math_node(tree, "SUBTRACT", 1.0, map_texture(tree, points.outputs["Distance"], 0.008, 0.056))
    west = math_node(tree, "SUBTRACT", 1.0, map_texture(tree, east, 0.08, 0.52))
    stars = tree.nodes.new("ShaderNodeValue")
    socket_look_keys(stars.outputs[0], ((1, 0.0), (19, 0.0), (26, 0.28), (59, 0.70), (69, 0.63), (91, 0.0)))
    strength = math_node(tree, "MULTIPLY", stars.outputs[0], math_node(tree, "MULTIPLY", sparse, spot))
    strength = math_node(tree, "MULTIPLY", strength, math_node(tree, "MULTIPLY", is_camera, west))
    background = tree.nodes.new("ShaderNodeBackground")
    background.inputs["Color"].default_value = (0.73, 0.84, 1.0, 1.0)
    tree.links.new(strength, background.inputs["Strength"])
    return background.outputs[0]


def _dawn_gradient(tree, ray, optics):
    axes, zoom = optics
    front = math_node(tree, "MAXIMUM", 0.001, _dot(tree, ray, axes[2].outputs[0]))
    relative_focal = math_node(tree, "DIVIDE", zoom, front)
    x = math_node(tree, "MULTIPLY", relative_focal, _dot(tree, ray, axes[0].outputs[0]))
    y = math_node(tree, "MULTIPLY", relative_focal, _dot(tree, ray, axes[1].outputs[0]))
    across = math_node(tree, "ADD", 0.5, math_node(tree, "MULTIPLY", x, 9.0/16.0))
    down = map_texture(tree, y, 0.5, -0.5, "LINEAR")
    horizon = math_node(tree, "POWER", down, 1.8)
    upper = ramp_texture(tree, across, (
        (0.0, (0.002, 0.007, 0.019)), (0.35, (0.007, 0.021, 0.058)),
        (0.62, (0.027, 0.050, 0.139)), (1.0, (0.026, 0.061, 0.205)),
    ), "LINEAR")
    lower = ramp_texture(tree, across, (
        (0.0, (0.006, 0.010, 0.034)), (0.18, (0.009, 0.026, 0.084)),
        (0.35, (0.017, 0.051, 0.158)), (0.61, (0.011, 0.102, 0.374)),
        (1.0, (0.003, 0.184, 0.77)),
    ), "LINEAR")
    return mix_colors(tree, "MIX", horizon, upper, vector_node(tree, "SCALE", lower, 2.0))


def sky_transition(scene, previs_root):
    tree = scene.world.node_tree
    output = next(node for node in tree.nodes if node.type == "OUTPUT_WORLD" and node.is_active_output)
    previous = output.inputs["Surface"].links[0].from_socket
    ray = tree.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    camera = tree.nodes.new("ShaderNodeLightPath").outputs["Is Camera Ray"]
    daylight = tree.nodes.new("ShaderNodeValue")
    socket_look_keys(daylight.outputs[0], ((1,0.0),(26,0.0015),(46,0.19),(66,0.94),(87,0.99),(106,1.0)))
    zenith = _dot(tree, ray, (0,0,1))
    east = _dot(tree, ray, direction(1,0,0))
    dawn = tree.nodes.new("ShaderNodeValue")
    dawn.label = "Warm dawn gives way to daylight"
    socket_look_keys(dawn.outputs[0], ((1, 0.0), (70, 0.0), (114, 1.0), (312, 1.0)))

    height = map_texture(tree, zenith, -0.13, 0.83, "LINEAR")
    solar_glow, scattering = _solar_image(tree, ray, camera)
    twilight = _dawn_gradient(tree, ray, _dawn_axes(tree))
    blue_sky = ramp_texture(tree, height, (
        (0.00, (0.39, 0.91, 2.03)), (0.22, (0.197, 0.585, 1.476)),
        (0.48, (0.059, 0.216, 0.759)), (0.74, (0.021, 0.076, 0.33)),
        (1.00, (0.006, 0.038, 0.20)),
    ), "B_SPLINE")
    lit_east = map_texture(tree, east, 0.35, 0.97)
    aerial_light = mix_colors(tree, "MIX", lit_east, (0.69, 0.74, 0.81, 1.0), (1.10, 1.14, 1.25, 1.0))
    blue_sky = mix_colors(tree, "MULTIPLY", 1.0, blue_sky, aerial_light)
    sky_exposure = tree.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(sky_exposure, ((1,1.0),(87,1.0),(111,0.71),(122,0.71),(159,0.91),(179,1.0)))
    blue_sky = vector_node(tree, "SCALE", blue_sky, sky_exposure)
    chase_sky = tree.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(chase_sky, ((1, 0.0), (192, 0.0), (220, 0.38), (246, 0.91), (296, 1.0), (312, 1.0)))
    blue_sky = mix_colors(tree, "MULTIPLY", chase_sky, blue_sky, (0.27, 0.65, 1.04, 1.0))
    pursuit_air = tree.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(pursuit_air, ((1,0.0),(214,0.0),(246,0.60),(289,1.0),(312,1.0)))
    low_sky = math_node(tree, "SUBTRACT", 1.0, map_texture(tree, zenith, 0.01, 0.29))
    sunlit_horizon = math_node(tree, "MULTIPLY", low_sky, map_texture(tree, east, -0.12, 0.93))
    warm_air = math_node(tree, "MULTIPLY", pursuit_air, math_node(tree, "MULTIPLY", sunlit_horizon, 0.33))
    blue_sky = mix_colors(tree, "MIX", warm_air, blue_sky, (0.73,0.65,0.46,1.0))
    palette = mix_colors(tree, "MIX", dawn.outputs[0], twilight, blue_sky)

    sky = tree.nodes.new("ShaderNodeBackground")
    cirrus = tree.nodes.new("ShaderNodeValue")
    socket_look_keys(cirrus.outputs[0], ((1, 0.0), (39, 0.0), (55, 0.17), (76, 0.30), (104, 0.33), (129, 0.30), (312, 0.30)))
    morning_cloud = math_node(tree, "MULTIPLY", map_texture(tree, east, -0.26, 0.45),
                             math_node(tree, "SUBTRACT", 1.0, map_texture(tree, zenith, 0.149, 0.406)))
    phase = mix_colors(tree, "MIX", dawn.outputs[0], morning_cloud, (1.0, 1.0, 1.0, 1.0))
    density = math_node(tree, "MULTIPLY", phase, _cirrus_density(tree, ray, previs_root))
    upper_air = math_node(tree, "MULTIPLY", map_texture(tree, zenith, 0.40, 0.72), 0.55)
    coverage = math_node(tree, "POWER", density, 1.22)
    coverage = math_node(tree, "MULTIPLY", coverage, math_node(tree, "SUBTRACT", 1.0, upper_air))
    coverage = math_node(tree, "MULTIPLY", cirrus.outputs[0], coverage)
    sunward_clouds = map_texture(tree, east, 0.14, 0.84)
    cloud_tint = mix_colors(tree, "MIX", sunward_clouds, (1.06, 0.98, 0.77, 1.0), (3.95, 2.52, 0.88, 1.0))
    cloud_tint = mix_colors(tree, "MIX", scattering, cloud_tint, (4.11, 2.65, 0.82, 1.0))
    dawn_illumination = math_node(tree, "MULTIPLY", morning_cloud,
                                 math_node(tree, "SUBTRACT", 1.0, dawn.outputs[0]))
    cloud_tint = mix_colors(tree, "MIX", dawn_illumination, cloud_tint, (2.43, 1.56, 0.63, 1.0))
    clear = mix_colors(tree, "MIX", coverage, palette, cloud_tint)
    cloud_glint = math_node(tree, "MULTIPLY", coverage, math_node(tree, "ADD", sunward_clouds, scattering))
    clear = vector_node(tree, "ADD", clear, vector_node(tree, "SCALE", (1.12, 0.58, 0.14), cloud_glint))
    # The blue background loses some short wavelengths in the sunward air.
    blue_absorption = mix_colors(tree, "MIX", dawn.outputs[0], (1.03, 0.98, 0.45, 1.0),
                                 (1.07, 0.93, 0.61, 1.0))
    clear = mix_colors(tree, "MULTIPLY", scattering, clear, blue_absorption)
    tree.links.new(clear, sky.inputs["Color"])

    # Cool light from the dome and warm, weaker bounce from the valley floor.
    angle = map_texture(tree, zenith, -0.62, 0.85)
    sky_light = ramp_texture(tree, angle, (
        (0.00, (0.24, 0.15, 0.075)), (0.40, (0.265, 0.327, 0.41)),
        (0.68, (0.27, 0.43, 0.69)), (1.00, (0.24, 0.42, 0.84)),
    ))
    ambient = tree.nodes.new("ShaderNodeBackground")
    socket_look_keys(ambient.inputs["Strength"], ((1, 0.62), (148, 0.60), (240, 0.57), (312, 0.57)))
    tree.links.new(sky_light, ambient.inputs["Color"])
    day = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(camera, day.inputs[0])
    tree.links.new(ambient.outputs[0], day.inputs[1])
    tree.links.new(sky.outputs[0], day.inputs[2])

    sweep = map_texture(tree, east, -0.70, 0.61)
    west = tree.nodes.new("ShaderNodeValue")
    socket_look_keys(west.outputs[0], ((1, 0.0), (54, 0.0), (69, 0.070), (82, 0.35), (95, 0.94), (111, 1.0)))
    remainder = math_node(tree, "SUBTRACT", 1.0, west.outputs[0])
    visible = math_node(tree, "ADD", west.outputs[0], math_node(tree, "MULTIPLY", remainder, sweep))
    visible = mix_colors(tree, "MIX", camera, visible, (1.0, 1.0, 1.0, 1.0))
    amount = math_node(tree, "MULTIPLY", daylight.outputs[0], visible)
    mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(amount, mix.inputs[0])
    tree.links.new(previous, mix.inputs[1])
    tree.links.new(day.outputs[0], mix.inputs[2])
    aerial_scatter = tree.nodes.new("ShaderNodeAddShader")
    tree.links.new(mix.outputs[0], aerial_scatter.inputs[0])
    tree.links.new(solar_glow, aerial_scatter.inputs[1])
    final_sky = tree.nodes.new("ShaderNodeAddShader")
    tree.links.new(aerial_scatter.outputs[0], final_sky.inputs[0])
    tree.links.new(_fading_stars(tree, ray, east, camera), final_sky.inputs[1])
    tree.links.new(final_sky.outputs[0], output.inputs["Surface"])


def load_volume_grid(previs_root,key,material,step_size):
    path = resolve_texture(key,previs_root)
    if path is None:
        raise FileNotFoundError(f"Missing Scene 2 volume texture {key}")
    data = bpy.data.volumes.new(material.name)
    data.filepath = str(path)
    data.render.step_size = step_size
    data.render.clipping = 0.0019
    if not data.grids.load() or "density" not in data.grids:
        raise ValueError(f"The volume {key} has no density grid")
    data.materials.append(material)
    reference = bpy.data.objects.new(material.name,data)
    bpy.context.collection.objects.link(reference)
    bpy.context.view_layer.update()
    limits = [Vector(pt) for pt in reference.bound_box]
    bottom = Vector(tuple(min(v[i] for v in limits) for i in range(3)))
    top = Vector(tuple(max(v[i] for v in limits) for i in range(3)))
    bpy.data.objects.remove(reference,do_unlink=True)
    size = top-bottom
    if min(size) <= 0:
        raise RuntimeError(f"No usable volume bounds in {key}")
    return data,(bottom+top)*0.5,size


def place_volume(obj, center, bounds, origin, extent):
    scale = Vector(tuple(a/b for a,b in zip(extent,bounds)))
    obj.scale = scale
    scaled_center = Vector(tuple(a*b for a,b in zip(center,scale)))
    obj.location = origin-obj.rotation_euler.to_matrix()@scaled_center


def _cloud_shader(label,density):
    material = bpy.data.materials.new(label)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.remove(tree.nodes.get("Principled BSDF"))
    volume = tree.nodes.new("ShaderNodeVolumePrincipled")
    thickness = tree.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(thickness, (
        (1, 0.0), (44, 0.0), (62, density * 0.065), (81, density * 0.28),
        (103, density * 0.68), (125, density * 0.93), (151, density), (312, density * 0.87),
    ))
    pursuit = tree.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(pursuit, ((1,0.0),(214,0.0),(248,0.41),(284,1.0),(312,1.0)))
    thinning = math_node(tree, "SUBTRACT", 1.0, math_node(tree, "MULTIPLY", pursuit, 0.31))
    tree.links.new(math_node(tree, "MULTIPLY", thickness, thinning), volume.inputs["Density"])
    socket_look_keys(volume.inputs["Color"], ((1,(1.0,0.93,0.81,1.0)),(214,(1.0,0.93,0.81,1.0)),
                                        (290,(0.97,0.98,1.0,1.0)),(312,(0.97,0.98,1.0,1.0))))
    volume.inputs["Anisotropy"].default_value = 0.54
    # Approximate the diffuse sunlight that has already bounced through the
    # cloud. Weight it with the density grid to preserve the air between puffs.
    grid = tree.nodes.new("ShaderNodeVolumeInfo").outputs["Density"]
    fill = tree.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(fill, (
        (1, 0.0), (48, 0.0), (67, density * 0.002), (88, density * 0.009),
        (112, density * 0.020), (137, density * 0.025), (312, density * 0.021),
    ))
    socket_look_keys(volume.inputs["Emission Color"], ((1,(1.0,0.82,0.63,1.0)),(214,(1.0,0.82,0.63,1.0)),
                                                 (290,(0.96,0.96,1.0,1.0)),(312,(0.96,0.96,1.0,1.0))))
    cloud_light = math_node(tree, "ADD", 1.0, math_node(tree, "MULTIPLY", pursuit, 1.92))
    reflected = math_node(tree, "MULTIPLY", fill, cloud_light)
    tree.links.new(math_node(tree,"MULTIPLY",grid,reflected),volume.inputs["Emission Strength"])
    tree.links.new(volume.outputs[0],tree.nodes.get("Material Output").inputs["Volume"])
    return material


def build_clouds(previs_root):
    # Two distinct fluid density fields provide irregular shapes, self-shadow
    # and several layers of genuine air between the distant landscape and sky.
    banks = (
        load_volume_grid(previs_root,"s02_cloud_bank",_cloud_shader("Low cumulus • split cloud bank",0.171),2.15),
        load_volume_grid(previs_root,"s02_cloud_scattered",_cloud_shader("Low cumulus • scattered cloud bank",0.155),2.15),
    )
    near = load_volume_grid(
        previs_root,"s02_cloud_bank",_cloud_shader("Cumulus • nearest to the descending camera",0.197),1.81,
    )
    receivers = bpy.data.collections.new("Morning clouds • directional light receivers")
    def cloud(name, profile, placement, extent, rotation):
        data, mid, bounds = profile
        obj = bpy.data.objects.new(name,data)
        bpy.context.collection.objects.link(obj)
        receivers.objects.link(obj)
        obj.rotation_euler = rotation
        obj.visible_glossy = False
        place_volume(obj,mid,bounds,stage(*placement),extent)
        # Each bank stays over its part of the basin throughout the shot.

    # Morning mist and shaded lower cloud layers share the valley's depth cues.
    # These banks occupy three depths along the opening into the basin.
    for index, (x,y,z,extent) in enumerate((
        (-512,1377,185,(189,335,92)),
        (-271,1500,246,(171,302,94)),
        (203,1180,167,(152,236,78)),
        (358,1359,235,(122,224,86)),
        (724,1105,199,(118,216,81)),
        (1287,421,235,(149,289,82)),
        (1110,805,178,(172,235,62)),
        (-400,1457,228,(159,233,91)),
        (-86,1394,181,(138,264,94)),
        (67,1344,210,(121,214,79)),
    )):
        roll = math.radians((index % 3 - 1) * 7.0)
        pitch = math.radians((index % 4 - 1.5) * 5.0)
        spread = (1.19, 1.32, 1.16, 1.10, 1.32, 1.22, 1.14, 1.03, 1.16, 1.25)[index]
        depth = (0.93, 0.82, 1.02, 0.80, 1.15, 0.82, 0.90, 1.11, 0.87, 0.88)[index]
        extent = (extent[0] * 1.27, extent[1] * spread, extent[2] * 0.91 * depth)
        cloud(f"Basin cloud {index+1}",near if index%2==0 else banks[1],(x,y,z-18.0),extent,
              (pitch,roll,math.radians(-31.3+index*15.0)))

    for sector,azimuth in enumerate((20.0,76.0,139.0,195.0,-27.0)):
        alpha = math.radians(azimuth)
        sn,cs = math.sin(alpha),math.cos(alpha)
        for index,(distance,lateral,altitude,extent,profile) in enumerate((
            (2450,-245,267,(634,291,138),banks[0]),
            (2530,679,236,(585,177,111),banks[1]),
            (2600,-481,232,(525,149,120),banks[1]),
            (2240,130,169,(486,178,97),banks[0]),
            (2740,-1020,188,(462,191,89),banks[1]),
        ), start=3):
            lateral += ((sector*73+index*23)%160)-80
            x,y = lateral*cs+distance*sn,-lateral*sn+distance*cs
            turn = math.radians(49.5-azimuth+(-14 if index%2 else 16))
            cloud(f"Cloud {sector}.{index}",profile,(x,y,altitude),
                  (extent[1],extent[0],extent[2]),(0.0,0.0,turn))
    return receivers


def ignite_surface(mars, camera_start):
    nt = mars["material"].node_tree
    out = nt.nodes.get("Material Output")
    rock = out.inputs["Surface"].links[0].from_socket
    coords = nt.nodes.new("ShaderNodeTexCoord")
    local = coords.outputs["Generated"]
    surface = nt.nodes.new("ShaderNodeNewGeometry")
    normal = surface.outputs["Normal"]
    rot = camera_start.to_matrix()
    x = vector_node(nt, "DOT_PRODUCT", normal, rot @ Vector((1.0, 0.0, 0.0)))
    up = vector_node(nt, "DOT_PRODUCT", normal, rot @ Vector((0.0, 1.0, 0.0)))
    facing = vector_node(nt, "DOT_PRODUCT", normal, rot @ Vector((0.0, 0.0, 1.0)))

    lava = noise_texture(nt, local, 32.5, 4.5, 0.72)
    rifts = noise_texture(nt, local, 8.3, 3.3, 0.69)
    fast = noise_texture(nt, local, 63.0, 3.8, 0.78)
    fast.inputs["Distortion"].default_value = 0.95
    shift = math_node(nt, "ADD", math_node(nt, "MULTIPLY", lava.outputs["Fac"], 0.62),
                      math_node(nt, "MULTIPLY", rifts.outputs["Fac"], 0.38))
    frontier = math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", shift, 0.53), 0.34)
    canyon_slope = math_node(nt, "ADD", up, math_node(nt, "MULTIPLY", x, 0.32))
    bend = math_node(nt, "MULTIPLY", 0.12, math_node(nt, "MULTIPLY", x, x))
    mean = math_node(nt, "ADD", math_node(nt, "ADD", canyon_slope, bend), frontier)
    mean = math_node(nt, "SUBTRACT", mean, 0.066)
    dist = math_node(nt, "ABSOLUTE", mean, 0.0)
    valley = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, dist, 0.009, 0.077))
    recess = math_node(nt, "ADD", 0.075, math_node(nt, "MULTIPLY", map_texture(nt, dist, 0.006, 0.021), 0.925))
    valley = math_node(nt, "MULTIPLY", valley, recess)
    western = map_texture(nt, x, -0.76, -0.32)
    eastern = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, x, 0.64, 0.84))
    chasm = math_node(nt, "MULTIPLY", western, eastern)
    chasm = math_node(nt, "MULTIPLY", chasm, map_texture(nt, facing, 0.22, 0.50))
    flow = math_node(nt, "MULTIPLY", valley, chasm)

    hot_side = vector_node(nt, "DOT_PRODUCT", normal, rot @ Vector((0.49, 0.77, 0.16)))
    rim = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, facing, 0.14, 0.62))
    rim = math_node(nt, "MULTIPLY", rim, map_texture(nt, hot_side, 0.29, 0.87))
    unrest = math_node(nt, "MULTIPLY", rim, map_texture(nt, rifts.outputs[0], 0.31, 0.79))
    incandescent_limb = math_node(nt, "MULTIPLY", rim, rim)
    unrest = math_node(nt, "ADD", math_node(nt,"MULTIPLY",unrest,0.78),
                      math_node(nt, "MULTIPLY", incandescent_limb, 0.075))
    hot = map_texture(nt, fast.outputs["Fac"], 0.33, 0.79)
    fissures = math_node(nt, "MULTIPLY", flow, math_node(nt, "ADD", 0.12, math_node(nt,"MULTIPLY",hot,0.78)))
    crack_coords = vector_node(nt,"MULTIPLY",local,(1.83,1.01,1.23))
    cracks = nt.nodes.new("ShaderNodeTexVoronoi")
    cracks.feature = "DISTANCE_TO_EDGE"
    cracks.inputs["Scale"].default_value = 9.1
    nt.links.new(crack_coords,cracks.inputs["Vector"])
    hairlines = math_node(nt,"SUBTRACT",1.0,map_texture(nt,cracks.outputs["Distance"],0.005,0.083))
    branch = math_node(nt,"SUBTRACT",1.0,map_texture(nt,dist,0.012,0.27))
    branch = math_node(nt,"MULTIPLY",branch,map_texture(nt,lava.outputs["Fac"],0.41,0.77))
    branch = math_node(nt,"MULTIPLY",branch,math_node(nt,"ADD",hairlines,0.19))
    directed = math_node(nt,"MULTIPLY",branch,map_texture(nt,x,-0.39,0.67))
    ridge_heat = math_node(nt,"MULTIPLY",directed,map_texture(nt,facing,0.21,0.61))
    temperature = math_node(nt,"ADD",math_node(nt,"ADD",fissures,unrest),
                            math_node(nt,"MULTIPLY",ridge_heat,1.12))
    energy = nt.nodes.new("ShaderNodeValue")
    socket_look_keys(energy.outputs[0], ((1, 0.0), (31, 0.0), (35, 0.70), (41, 3.65), (49, 10.6), (61, 15.0)))
    hot_walls = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, dist, 0.02, 0.109))
    reflected_heat = math_node(nt, "MULTIPLY", chasm, hot_walls)
    heat = math_node(nt, "ADD", temperature, math_node(nt, "MULTIPLY", reflected_heat, 0.16))
    heat = math_node(nt, "MULTIPLY", heat, energy.outputs[0])
    glaze = nt.nodes.new("ShaderNodeValue")
    socket_look_keys(glaze.outputs[0], ((1, 0.0), (31, 0.0), (38, 0.53), (49, 0.92)))
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is not None and bsdf.inputs["Base Color"].is_linked:
        rim = bsdf.inputs["Emission Strength"]
        original_rim = nt.nodes.new("ShaderNodeValue")
        socket_look_keys(original_rim.outputs[0], ((1, 1.0), (12, 1.0), (26, 0.11), (56, 0.12)))
        nt.links.new(math_node(nt, "MULTIPLY", rim.links[0].from_socket, original_rim.outputs[0]), rim)
        normal_map = bsdf.inputs["Normal"].links[0].from_node if bsdf.inputs["Normal"].is_linked else None
        if normal_map is not None and normal_map.type == "NORMAL_MAP":
            relief = normal_map.inputs["Strength"]
            socket_look_keys(relief, ((1, relief.default_value), (13, relief.default_value), (26, 1.15), (56, 0.91)))
        base = bsdf.inputs["Base Color"].links[0].from_socket
        weathered = noise_texture(nt,local,18.3,4.0,0.73)
        regolith = ramp_texture(nt,weathered.outputs["Fac"],(
            (0.13, (0.39, 0.28, 0.24)), (0.39, (0.64, 0.42, 0.36)),
            (0.56, (0.96, 0.465, 0.400)), (0.81, (1.10, 0.56, 0.491)),
        ))
        pigment = mix_colors(nt,"MULTIPLY",glaze.outputs[0],base,regolith)
        bank = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, dist, 0.038, 0.121))
        bank = math_node(nt, "MULTIPLY", bank, chasm)
        rim_of_chasm = math_node(nt, "MULTIPLY", bank, glaze.outputs[0])
        pigment = mix_colors(nt, "MULTIPLY", rim_of_chasm, pigment, (0.40, 0.35, 0.40, 1.0))
        nt.links.new(pigment,bsdf.inputs["Base Color"])

        # Faint light from the luminous air reveals the rusty surface on the
        # side facing away from the Sun as the canyon begins to glow.
        light_side = vector_node(nt, "DOT_PRODUCT", normal, rot @ Vector((0.52, 0.74, 0.42)))
        shadow = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, light_side, -0.13, 0.52))
        surface_falloff = map_texture(nt, facing, 0.13, 0.57)
        bounce = math_node(nt, "MULTIPLY", shadow, surface_falloff)
        bounce = math_node(nt, "MULTIPLY", bounce, glaze.outputs[0])
        bounce = math_node(nt, "MULTIPLY", bounce, 0.52)
        neutral_rock = nt.nodes.new("ShaderNodeHueSaturation")
        neutral_rock.inputs["Saturation"].default_value = 0.32
        nt.links.new(pigment, neutral_rock.inputs["Color"])
        bounce_color = mix_colors(nt, "MULTIPLY", 1.0, neutral_rock.outputs[0], (1.03, 0.69, 0.58, 1.0))
        lit_rock = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(rock, lit_rock.inputs[0])
        nt.links.new(emission(nt, bounce_color, bounce), lit_rock.inputs[1])
        rock = lit_rock.outputs[0]
    tint = ramp_texture(nt, temperature, (
        (0.00, (0.75, 0.024, 0.001)), (0.23, (1.0, 0.17, 0.006)),
        (0.61, (1.0, 0.35, 0.018)), (1.00, (1.0, 0.52, 0.075)),
    ))
    incandescent = emission(nt, tint, heat)
    combined = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(rock, combined.inputs[0])
    nt.links.new(incandescent, combined.inputs[1])

    sun = nt.nodes.new("ShaderNodeEmission")
    sun.inputs[0].default_value = (1.0, 0.893, 0.638, 1.0)
    socket_look_keys(sun.inputs[1], ((1, 6.2), (69, 8.8), (131, 12.0), (312, 14.0)))
    transition = nt.nodes.new("ShaderNodeMixShader")
    transition_clock = nt.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(transition_clock, (
        (1, 0.0), (42, 0.0), (46, 0.050), (50, 0.18),
        (55, 0.42), (61, 0.91), (65, 1.0), (69, 1.0),
    ))
    # The glowing face grows from the exposed limb and the heated canyon.
    # Use the rock's geography until the expanding light merges with the sky.
    heated = math_node(nt, "ADD",
                       math_node(nt, "MULTIPLY", map_texture(nt, hot_side, -0.13, 0.66), 0.61),
                       math_node(nt, "MULTIPLY", map_texture(nt, temperature, 0.0, 0.43), 0.38))
    cool = math_node(nt, "SUBTRACT", 1.0, heated)
    unfinished = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, transition_clock, 0.29, 0.93))
    light_variance = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", cool, unfinished), 0.82)
    face = math_node(nt, "SUBTRACT", 1.0, light_variance)
    nt.links.new(math_node(nt, "MULTIPLY", face, transition_clock), transition.inputs[0])
    nt.links.new(combined.outputs[0], transition.inputs[1])
    nt.links.new(sun.outputs[0], transition.inputs[2])
    reveal = nt.nodes.new("ShaderNodeMixShader")
    reveal_clock = nt.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(reveal_clock, ((1, 0.0), (51, 0.0), (55, 0.13), (60, 0.56), (65, 0.96), (68, 1.0)))
    near_edge = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, facing, 0.03, 0.62))
    overlap = math_node(nt, "MULTIPLY", reveal_clock, math_node(nt, "SUBTRACT", 1.0, reveal_clock))
    edge_reveal = math_node(nt, "MULTIPLY", near_edge, overlap)
    nt.links.new(math_node(nt, "ADD", reveal_clock, edge_reveal), reveal.inputs[0])
    nt.links.new(transition.outputs[0], reveal.inputs[1])
    nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], reveal.inputs[2])
    nt.links.new(reveal.outputs[0], out.inputs[0])


def ignition_corona(mars, start_rotation):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64, radius=MARS_RADIUS * 1.205)
    corona = bpy.context.object
    corona.name = "Valles ignition • charged filament corona"
    corona.parent = mars
    corona.location = (0.0, 0.0, 0.0)
    corona.visible_diffuse = False
    corona.visible_glossy = False
    corona.visible_shadow = False
    render_window(corona, round(scene_frame(32)), round(scene_frame(60)))
    mat = bpy.data.materials.new("Mars corona • tangled emissive gas")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.remove(nt.nodes.get("Principled BSDF"))
    gen = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    xyz = vector_node(nt, "SUBTRACT", gen, (0.5, 0.5, 0.5))
    radius = vector_node(nt, "DISTANCE", gen, (0.5, 0.5, 0.5))
    filament_cut = noise_texture(nt, gen, 9.8, 3.4, 0.67)
    filament_cut.inputs["Distortion"].default_value = 1.79
    plume_height = math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", filament_cut.outputs["Fac"], 0.5), 0.19)
    displaced_radius = math_node(nt, "ADD", radius, plume_height)
    shoulder = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, displaced_radius, 0.435, 0.501))
    shell = math_node(nt, "MULTIPLY", shoulder, map_texture(nt, radius, 0.397, 0.431))
    hot_axis = mars.rotation_euler.to_matrix().inverted() @ (
        start_rotation.to_matrix() @ Vector((0.55, 0.84, 0.01)))
    side = vector_node(nt, "DOT_PRODUCT", xyz, hot_axis)
    side = map_texture(nt, side, 0.20, 0.454)
    ripples = noise_texture(nt, gen, 7.9, 4.2, 0.73)
    ripples.inputs["Distortion"].default_value = 4.7
    whorls = noise_texture(nt, gen, 26.0, 3.0)
    flame = math_node(nt, "MULTIPLY", map_texture(nt, ripples.outputs["Fac"], 0.45, 0.77),
                      map_texture(nt, whorls.outputs["Fac"], 0.25, 0.68))
    local_axes = mars.rotation_euler.to_matrix().inverted() @ start_rotation.to_matrix()
    azimuth = math_node(nt, "ARCTAN2", vector_node(nt, "DOT_PRODUCT", xyz, local_axes.col[1]),
                        vector_node(nt, "DOT_PRODUCT", xyz, local_axes.col[0]))
    angular_warp = math_node(nt, "ADD", math_node(nt, "MULTIPLY", ripples.outputs["Fac"], 7.9),
                             math_node(nt, "MULTIPLY", displaced_radius, 42.0))
    twist = math_node(nt, "ADD", math_node(nt, "MULTIPLY", azimuth, 35.0), angular_warp)
    filament = map_texture(nt, math_node(nt, "SINE", twist, 0.0), -0.13, 0.81)
    flame = math_node(nt, "MULTIPLY", flame, math_node(nt, "ADD", 0.22, math_node(nt, "MULTIPLY", filament, 0.98)))
    front_axis = mars.rotation_euler.to_matrix().inverted() @ (
        start_rotation.to_matrix() @ Vector((0.0, 0.0, 1.0)))
    depth = math_node(nt, "ABSOLUTE", vector_node(nt, "DOT_PRODUCT", xyz, front_axis), 0.0)
    near_limb = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, depth, 0.12, 0.31))
    shape = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", shell, side), flame)
    shape = math_node(nt, "MULTIPLY", shape, near_limb)
    intensity = nt.nodes.new("ShaderNodeValue")
    socket_look_keys(intensity.outputs[0], (
        (1, 0.0), (33, 0.0), (37, 0.0014), (43, 0.0050), (51, 0.0054), (60, 0.0),
    ))

    fog = nt.nodes.new("ShaderNodeVolumePrincipled")
    fog.inputs["Density"].default_value = 0.0
    fog.inputs["Temperature"].default_value = 1800
    tint = ramp_texture(nt, flame, ((0.06, (1.0, 0.099, 0.002)), (0.61, (1.0, 0.31, 0.009)),
                                    (0.91, (1.0, 0.53, 0.030))))
    hot_base = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, radius, 0.422, 0.457))
    tint = mix_colors(nt, "MIX", hot_base, tint, (1.0, 0.45, 0.036, 1.0))
    shape = math_node(nt, "MULTIPLY", shape,
                      math_node(nt, "ADD", 1.0, math_node(nt, "MULTIPLY", hot_base, 0.37)))
    hot_air = math_node(nt, "MULTIPLY", shell, math_node(nt, "MULTIPLY", side, near_limb))
    root = math_node(nt, "MULTIPLY", map_texture(nt, radius, 0.412, 0.417),
                     math_node(nt, "SUBTRACT", 1.0, map_texture(nt, radius, 0.420, 0.435)))
    rim_roots = math_node(nt, "MULTIPLY", root, math_node(nt, "MULTIPLY", side, near_limb))
    tint = mix_colors(nt, "MIX", math_node(nt,"MULTIPLY",rim_roots,0.83), tint, (1.0, 0.68, 0.14, 1.0))
    outer = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, radius, 0.428, 0.495))
    outer = math_node(nt, "MULTIPLY", outer, math_node(nt, "MULTIPLY", side, near_limb))
    shape = math_node(nt, "ADD", shape, math_node(nt, "MULTIPLY", hot_air, 0.079))
    shape = math_node(nt, "ADD", shape, math_node(nt, "MULTIPLY", rim_roots, 0.15))
    shape = math_node(nt, "ADD", shape, math_node(nt, "MULTIPLY", outer, 0.13))
    nt.links.new(tint, fog.inputs["Emission Color"])
    nt.links.new(math_node(nt, "MULTIPLY", shape, intensity.outputs[0]), fog.inputs["Emission Strength"])
    nt.links.new(fog.outputs[0], nt.nodes.get("Material Output").inputs["Volume"])
    corona.data.materials.append(mat)
    return corona
