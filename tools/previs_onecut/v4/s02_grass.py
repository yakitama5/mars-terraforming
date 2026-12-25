"""Geometric savanna grasses with curled leaves, seed bristles and layered density."""

from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector, noise

from .s02_skies import mix_colors, set_keys, socket_look_keys, vector_node
from .s02_terrain import (
    direction, height, map_texture, math_node, mesh_object, noise_texture, pbr, ramp_texture, smoothstep, stage, track,
)
from .s02_timing import GRASS_HOLD, MAMMOTH_CLEAR, motion_frame, scene_frame, screen_frame


def _foliage(name, base, blade, tip, translucency):
    material, nt, bsdf = pbr(name)
    bsdf.inputs["Roughness"].default_value = 0.43
    bsdf.inputs["Specular IOR Level"].default_value = 0.56
    bsdf.inputs["Sheen Weight"].default_value = 0.43
    growth = nt.nodes.new("ShaderNodeAttribute")
    growth.attribute_name = "leaf_growth"
    rgb = ramp_texture(nt, growth.outputs["Fac"], ((0.03, base), (0.62, blade), (0.97, tip)))
    # Patches of shaded green and bright seed heads continue into the valley.
    position = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    swaths = vector_node(nt, "MULTIPLY", position, (0.41, 0.11, 0.58))
    color_field = noise_texture(nt, swaths, 0.78, 2.8, 0.68)
    meadow = ramp_texture(nt, color_field.outputs["Fac"], (
        (0.17, (0.29, 0.33, 0.23)), (0.43, (0.51, 0.62, 0.42)),
        (0.62, (1.20, 1.01, 0.65)), (0.79, (1.66, 1.42, 0.93)),
    ))
    rgb = mix_colors(nt, "MULTIPLY", 0.80, rgb, meadow)
    late = nt.nodes.new("ShaderNodeValue")
    socket_look_keys(late.outputs[0], ((1, 0.0), (180, 0.20), (240, 0.38), (312, 0.65)))
    glints = ramp_texture(nt, color_field.outputs["Fac"], (
        (0.14, (0.66, 0.63, 0.49)), (0.41, (0.99, 0.90, 0.60)),
        (0.59, (1.49, 1.35, 0.84)), (0.82, (2.02, 1.92, 1.22)),
    ))
    rgb = mix_colors(nt, "MULTIPLY", late.outputs[0], rgb, glints)
    first_light = nt.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(first_light, ((1, 0.0), (100, 0.0), (119, 1.0), (146, 0.0)))
    rgb = mix_colors(nt, "MULTIPLY", first_light, rgb, (1.42, 1.20, 0.82, 1.0))
    under_the_coat = nt.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(under_the_coat, ((1, 0.0), (157, 0.0), (175, 0.68), (189, 0.80), (215, 0.0)))
    rgb = mix_colors(nt, "MULTIPLY", under_the_coat, rgb, (1.25, 1.04, 0.86, 1.0))
    wide = nt.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(wide, ((1, 0.0), (250, 0.0), (290, 0.81), (312, 1.0)))
    sheltered = math_node(nt, "SUBTRACT", 1.0,
                          map_texture(nt, color_field.outputs["Fac"], 0.36, 0.64))
    shade = math_node(nt, "MULTIPLY", wide, sheltered)
    rgb = mix_colors(nt, "MULTIPLY", shade, rgb, (0.74, 0.72, 0.49, 1.0))
    warm_swaths = math_node(nt,"MULTIPLY",wide,map_texture(nt,color_field.outputs["Fac"],0.45,0.71))
    rgb = mix_colors(nt,"MULTIPLY",warm_swaths,rgb,(1.02,0.85,0.49,1.0))
    windlit = nt.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(windlit, ((1,0.0),(215,0.0),(244,0.63),(286,1.0),(312,1.0)))
    rgb = mix_colors(nt, "MULTIPLY", windlit, rgb, (0.88,1.03,0.74,1.0))
    tips = math_node(nt, "MULTIPLY", windlit, map_texture(nt, growth.outputs["Fac"], 0.43, 0.93))
    rgb = mix_colors(nt, "MULTIPLY", tips, rgb, (1.22,1.06,0.54,1.0))
    nt.links.new(rgb, bsdf.inputs["Base Color"])
    fringe = nt.nodes.new("ShaderNodeFresnel")
    fringe.inputs["IOR"].default_value = 1.28
    seed_scatter = math_node(nt, "MULTIPLY", tips, fringe.outputs["Fac"])
    bsdf.inputs["Emission Color"].default_value = (1.0,0.67,0.18,1.0)
    nt.links.new(math_node(nt, "MULTIPLY", seed_scatter, 0.33), bsdf.inputs["Emission Strength"])
    back = nt.nodes.new("ShaderNodeBsdfTranslucent")
    nt.links.new(rgb, back.inputs["Color"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_node(nt, "ADD", translucency, math_node(nt, "MULTIPLY", windlit, 0.053)), mix.inputs[0])
    nt.links.new(bsdf.outputs[0], mix.inputs[1])
    nt.links.new(back.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes.get("Material Output").inputs["Surface"])
    return material


def _palette():
    return [
        _foliage("Grass • shaded olive and straw",
                 (0.035, 0.055, 0.010), (0.164, 0.177, 0.028), (0.52, 0.397, 0.089), 0.57),
        _foliage("Grass • dry butter-gold",
                 (0.093, 0.072, 0.019), (0.35, 0.249, 0.071), (0.83, 0.610, 0.234), 0.61),
        _foliage("Grass • greener new shoots",
                 (0.035, 0.072, 0.016), (0.114, 0.188, 0.039), (0.35, 0.40, 0.090), 0.57),
        _foliage("Grass • copper stems",
                 (0.080, 0.055, 0.014), (0.30, 0.176, 0.039), (0.68, 0.434, 0.17), 0.55),
        _foliage("Grass • sunlit seed heads and wirelike awns",
                 (0.31, 0.200, 0.057), (0.65, 0.47, 0.16), (0.94, 0.70, 0.32), 0.62),
    ]


class _Tuft:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.vertices = []
        self.faces = []
        self.growth = []
        self.slots = []

    def _points(self, points, growth):
        start = len(self.vertices)
        self.vertices.extend(points)
        self.growth.extend([growth] * len(points))
        return start

    def _face(self, indices, slot):
        self.faces.append(indices)
        self.slots.append(slot)

    def leaves(self, count, length, plume_count, richer, leanness, *, detailed_seeds=False, upright=0.0):
        rng = self.rng
        for i in range(count):
            direction = i * 2.399963 + rng.uniform(-0.34, 0.34)
            side = Vector((math.cos(direction), math.sin(direction), 0.0))
            perpendicular = Vector((-side.y, side.x, 0.0))
            root = side * rng.uniform(0.003, 0.080)
            taller = i % 8 == 0
            length_i = length * rng.uniform(0.31, 1.20) * (1.18 if taller else 1.0)
            spread = length_i * rng.uniform(0.27, 1.05) * (1.0 - 0.70 * upright)
            bend = length_i * rng.uniform(0.24, 0.54) * (1.0 - 0.79 * upright)
            width = rng.uniform(0.0025, 0.0081) * min(1.1, math.sqrt(length / 0.35))
            tint = rng.choices((0, 1, 2, 3), weights=richer)[0]
            twist = rng.uniform(-1.1, 1.4)
            wind = Vector((0.83, 0.44, 0.0)) * length_i * leanness * rng.uniform(0.73, 1.48)
            for j, frac in enumerate((0.0, 0.19, 0.40, 0.59, 0.76, 0.91, 1.0)):
                center = root + side * spread * frac**1.32 + wind * frac**1.55
                center.z = length_i * frac - bend * frac**3.25
                half = width * (0.51, 0.93, 1.0, 0.73, 0.48, 0.24, 0.015)[j]
                twist_side = (perpendicular * math.cos(twist * frac) +
                              Vector((0.0, 0.0, math.sin(twist * frac) * 0.72))) * half
                ridge = center + side * half * 0.24 + Vector((0, 0, half * 0.20))
                k = self._points((center - twist_side, ridge, center + twist_side), frac)
                if j:
                    self._face((k - 3, k - 2, k + 1, k), tint)
                    self._face((k - 2, k - 1, k + 2, k + 1), tint)
        for i in range(plume_count):
            self.seed_head(length, i, leanness, detailed_seeds=detailed_seeds)

    def seed_head(self, length, i, leanness, *, detailed_seeds):
        rng = self.rng
        a = i * 2.4 + rng.uniform(-0.48, 0.48)
        outward = Vector((math.cos(a), math.sin(a), 0))
        vector = (Vector((0.78, 0.49, 0)) * leanness +
                  outward * rng.uniform(0.23, 0.64)) * length
        axis_side = Vector((-outward.y, outward.x, 0))
        stem_height = length * rng.uniform(1.00, 1.41)
        stem_root = outward * rng.uniform(0.012, 0.053)
        stem_width = rng.uniform(0.0011, 0.0022)
        for j, frac in enumerate((0.0, 0.29, 0.58, 0.80, 1.0)):
            center = stem_root + vector * frac**1.65 + Vector((0.0, 0.0, stem_height * frac))
            w = stem_width * (1.0 - 0.65*frac)
            k = self._points((center - axis_side * w, center + axis_side * w), 0.65 + 0.34 * frac)
            if j:
                self._face((k - 2, k - 1, k + 1, k), 4)
        for j in range(13):
            frac = 0.71 + 0.28 * j / 13
            center = stem_root + vector * frac**1.65 + Vector((0.0, 0.0, stem_height * frac))
            angle = 2.40 * j + rng.uniform(-0.22, 0.24)
            side = Vector((math.cos(angle), math.sin(angle), 0))
            taper = (1.0 - j / 15.5) * length
            for branch in range(2):
                arm = center + side * taper * (0.045 + 0.045 * branch)
                arm.z += taper * (0.043 + 0.036 * branch)
                awn = arm + side * taper * 0.064 + Vector((0.0, 0.0, taper * 0.087))
                direction_across = Vector((-side.y, side.x, 0))
                wedge = direction_across * taper * 0.0085
                k = self._points((center, arm - wedge, arm + wedge, awn), 0.67 + 0.31 * rng.random())
                self._face((k, k + 1, k + 2), 4)
                self._face((k + 1, k + 3, k + 2), 4)
                if detailed_seeds:
                    grain_axis = awn - arm
                    seed = arm + grain_axis * 0.24
                    tip = arm + grain_axis * 0.71
                    normal = direction_across.cross(grain_axis).normalized()
                    rim = direction_across * taper * 0.013
                    height = normal * taper * 0.009
                    k = self._points((arm, seed - rim, seed + height, seed + rim,
                                      seed - height, tip), 0.78 + j * 0.014)
                    for face in ((0,2,1),(0,3,2),(0,4,3),(0,1,4),
                                 (5,1,2),(5,2,3),(5,3,4),(5,4,1)):
                        self._face(tuple(k + corner for corner in face), 4)
                # Beyond the seed bract, the pale awn tapers into a thin curved bristle.
                start = arm + (awn - arm) * 0.46
                curl = awn + side * taper * 0.076 + Vector((0, 0, taper * 0.018))
                thread = direction_across * taper * 0.0033
                k = self._points((start - thread, start + thread, awn - thread*0.36,
                                  awn + thread*0.36, curl), 0.85 + 0.14 * rng.random())
                self._face((k, k + 1, k + 3, k + 2), 4)
                self._face((k + 2, k + 3, k + 4), 4)

    def make(self, name, materials):
        result = mesh_object(name, self.vertices, self.faces)
        for material in materials:
            result.data.materials.append(material)
        data = result.data.attributes.new("leaf_growth", "FLOAT", "POINT")
        data.data.foreach_set("value", self.growth)
        result.data.polygons.foreach_set("material_index", self.slots)
        result.data.polygons.foreach_set("use_smooth", [True]*len(self.faces))
        result.hide_render = True
        result.hide_set(True)
        return result


def _tuft_transform(group, size, angles, near_hoof_frame):
    nodes, links = group.nodes, group.links
    contact = nodes.new("GeometryNodeInputNamedAttribute")
    contact.data_type = "FLOAT_VECTOR"
    contact.inputs["Name"].default_value = "hoof_contact"
    contact_fields = nodes.new("ShaderNodeSeparateXYZ")
    links.new(contact.outputs["Attribute"], contact_fields.inputs[0])
    impact, weight, outward = contact_fields.outputs
    clock = nodes.new("GeometryNodeInputSceneTime").outputs["Frame"]
    age = math_node(group, "SUBTRACT", clock, impact)
    press_age = age
    if near_hoof_frame is not None:
        # This low view shows the blade bending as the descending hoof
        # touches it, shortly before the sole reaches the surface.
        frame_offset = math_node(group, "SUBTRACT", impact, near_hoof_frame)
        separation = math_node(group, "ABSOLUTE", frame_offset, 0.0)
        near = math_node(group, "SUBTRACT", 1.0, map_texture(group, separation, 0.0, 0.75))
        press_age = math_node(group, "ADD", age, math_node(group, "MULTIPLY", near, 1.28))
    bend = math_node(group, "MULTIPLY", weight, map_texture(group, press_age, -0.35, 1.6))
    spring = math_node(group, "SUBTRACT", 1.0,
                       math_node(group, "MULTIPLY", map_texture(group, age, 4.0, 25.0), 0.29))
    bend = math_node(group, "MULTIPLY", bend, spring)

    compressed = nodes.new("ShaderNodeCombineXYZ")
    compressed.inputs["X"].default_value = 1.0
    compressed.inputs["Y"].default_value = 1.0
    flattened = math_node(group, "SUBTRACT", 1.0, math_node(group, "MULTIPLY", bend, 0.89))
    links.new(flattened, compressed.inputs["Z"])

    position = nodes.new("GeometryNodeInputPosition").outputs["Position"]
    standing = vector_node(group, "DOT_PRODUCT", position, (0.47, 0.29, 0.0))
    phase = math_node(group, "ADD", standing, math_node(group, "MULTIPLY", clock, 0.172))
    sway = math_node(group, "MULTIPLY", math_node(group, "SINE", phase, 0.0), 0.045)
    lean = nodes.new("ShaderNodeCombineXYZ")
    links.new(math_node(group, "ADD", sway, math_node(group, "MULTIPLY", bend, 0.92)), lean.inputs["X"])
    links.new(math_node(group, "MULTIPLY", outward, math_node(group, "MULTIPLY", bend, 0.37)), lean.inputs["Y"])
    return (vector_node(group, "MULTIPLY", size, compressed.outputs[0]),
            vector_node(group, "ADD", angles, lean.outputs[0]))


def _instance(name, data, attributes, prototype, *, animate, near_hoof_frame=None, recovery=(), eastern_meadow=False):
    field = mesh_object(name, data, [])
    points_data = field.data
    for key, values in zip(("tuft_size", "tuft_anim", "hoof_contact"), attributes):
        attribute = points_data.attributes.new(key, "FLOAT_VECTOR", "POINT")
        attribute.data.foreach_set("vector", values)
    if recovery:
        attribute = points_data.attributes.new("meadow_recovery", "FLOAT", "POINT")
        attribute.data.foreach_set("value", recovery)
    group = bpy.data.node_groups.new(name, "GeometryNodeTree")
    for io in ("INPUT", "OUTPUT"):
        group.interface.new_socket(name="Geometry", in_out=io, socket_type="NodeSocketGeometry")
    nodes, links = group.nodes, group.links
    source = nodes.new("NodeGroupInput")
    result = nodes.new("NodeGroupOutput")
    to_points = nodes.new("GeometryNodeMeshToPoints")
    info = nodes.new("GeometryNodeObjectInfo")
    info.inputs["Object"].default_value = prototype
    info.inputs["As Instance"].default_value = True
    inst = nodes.new("GeometryNodeInstanceOnPoints")
    rotation = nodes.new("FunctionNodeEulerToRotation")
    width = nodes.new("GeometryNodeInputNamedAttribute")
    width.data_type = "FLOAT_VECTOR"
    width.inputs["Name"].default_value = "tuft_size"
    angles = nodes.new("GeometryNodeInputNamedAttribute")
    angles.data_type = "FLOAT_VECTOR"
    angles.inputs["Name"].default_value = "tuft_anim"
    links.new(source.outputs[0], to_points.inputs["Mesh"])
    links.new(to_points.outputs["Points"], inst.inputs["Points"])
    links.new(info.outputs["Geometry"], inst.inputs["Instance"])
    size, turn = width.outputs["Attribute"], angles.outputs["Attribute"]
    if animate:
        size, turn = _tuft_transform(group, size, turn, near_hoof_frame)
    if recovery:
        clock = nodes.new("GeometryNodeInputSceneTime").outputs["Frame"]
        wind = map_texture(group, clock, scene_frame(214), scene_frame(249))
        height_gain = nodes.new("GeometryNodeInputNamedAttribute")
        height_gain.data_type = "FLOAT"
        height_gain.inputs["Name"].default_value = "meadow_recovery"
        recovered = nodes.new("ShaderNodeCombineXYZ")
        recovered.inputs["X"].default_value = 1.0
        recovered.inputs["Y"].default_value = 1.0
        height_extra = math_node(group, "MULTIPLY", wind, height_gain.outputs["Attribute"])
        position = nodes.new("GeometryNodeInputPosition").outputs["Position"]
        along = vector_node(group, "DOT_PRODUCT", position, direction(*track(1, 0), 0))
        across = vector_node(group, "DOT_PRODUCT", position, direction(*track(0, 1), 0))
        approach = map_texture(group, along, 7.0, 12.5)
        exit = math_node(group, "SUBTRACT", 1.0, map_texture(group, along, 28.0, 35.0))
        banks = map_texture(group, across, -11.9, -9.51)
        banks = math_node(group, "MULTIPLY", banks,
                          math_node(group, "SUBTRACT", 1.0, map_texture(group, across, 0.85, 2.75)))
        grazed = math_node(group, "MULTIPLY", math_node(group, "MULTIPLY", approach, exit), banks)
        late = map_texture(group, clock, scene_frame(254), scene_frame(287))
        grazing = math_node(group, "MULTIPLY", grazed, math_node(group, "MULTIPLY", late, 0.61))
        short_meadow = map_texture(group, along, 2.3, 6.1)
        short_meadow = math_node(group, "MULTIPLY", short_meadow,
                                 math_node(group, "SUBTRACT", 1.0, map_texture(group, along, 13.0, 19.0)))
        close_pursuit = math_node(group, "MULTIPLY", map_texture(group, clock, scene_frame(215), scene_frame(239)),
                                  math_node(group, "SUBTRACT", 1.0,
                                            map_texture(group, clock, scene_frame(251), scene_frame(270))))
        trodden = math_node(group, "MULTIPLY", short_meadow, banks)
        close_grazing = math_node(group, "MULTIPLY", trodden, math_node(group, "MULTIPLY", close_pursuit, 0.38))
        grazing = math_node(group, "MAXIMUM", grazing, close_grazing)
        stems = math_node(group, "MULTIPLY", math_node(group, "ADD", 1.0, height_extra),
                          math_node(group, "SUBTRACT", 1.0, grazing))
        links.new(stems, recovered.inputs["Z"])
        size = vector_node(group, "MULTIPLY", size, recovered.outputs[0])

        field_phase = vector_node(group, "DOT_PRODUCT", position, (0.28, 0.36, 0.0))
        gust = math_node(group, "ADD", field_phase, math_node(group, "MULTIPLY", clock, 0.39))
        gust = math_node(group, "MULTIPLY", math_node(group, "SINE", gust, 0.0), 0.16)
        wide_wind = map_texture(group, clock, scene_frame(255), scene_frame(294))
        bearing = math_node(group, "ADD", 0.46, math_node(group, "MULTIPLY", wide_wind, 0.60))
        gust = math_node(group, "MULTIPLY", wind, math_node(group, "ADD", bearing, gust))
        sweep = vector_node(group, "SCALE", (0.88, -0.61, 0.12), gust)
        turn = vector_node(group, "ADD", turn, sweep)
    else:
        clock = nodes.new("GeometryNodeInputSceneTime").outputs["Frame"]
        wind = map_texture(group, clock, scene_frame(217), scene_frame(274))
        position = nodes.new("GeometryNodeInputPosition").outputs["Position"]
        wave = vector_node(group, "DOT_PRODUCT", position, (0.13,0.19,0.0))
        wave = math_node(group, "ADD", wave, math_node(group,"MULTIPLY",clock,0.16))
        wide_wind = map_texture(group, clock, scene_frame(252), scene_frame(285))
        mean_lean = math_node(group,"ADD",0.37,math_node(group,"MULTIPLY",wide_wind,0.64))
        wave = math_node(group,"ADD",mean_lean,math_node(group,"MULTIPLY",math_node(group,"SINE",wave,0.0),0.23))
        lean = vector_node(group, "SCALE", (0.82,-0.59,0.05), math_node(group,"MULTIPLY",wind,wave))
        turn = vector_node(group, "ADD", turn, lean)
    output = inst.outputs["Instances"]
    if eastern_meadow:
        clock = nodes.new("GeometryNodeInputSceneTime").outputs["Frame"]
        size = vector_node(group, "SCALE", size, map_texture(group, clock, scene_frame(215), scene_frame(256)))
        growth = nodes.new("GeometryNodeSwitch")
        growth.input_type = "GEOMETRY"
        links.new(math_node(group, "GREATER_THAN", clock, scene_frame(214)), growth.inputs["Switch"])
        links.new(output, growth.inputs["True"])
        output = growth.outputs[0]
    links.new(size, inst.inputs["Scale"])
    links.new(turn, rotation.inputs["Euler"])
    links.new(rotation.outputs["Rotation"], inst.inputs["Rotation"])
    links.new(output, result.inputs[0])
    field.modifiers.new("Natural grass scatter", "NODES").node_group = group


def _coverage(x, y):
    along = 0.55 * x + y
    drift = 0.57 * math.sin(0.53 * along + 0.44 * math.sin(y * 0.29))
    plants = noise.fractal(Vector((x * 0.065, y * 0.070, 4.90)), 0.91, 2.1, 2)
    shade = noise.fractal(Vector((x * 0.13, y * 0.104, 1.31)), 0.86, 2.02, 2)
    return drift + plants * 0.61, shade


def _hoof_contact(x, y, impacts, near_hoof):
    strongest = (0.0, 0.0, 0.0)
    for impact in impacts:
        frame, hx, hy = impact
        dx, dy = x-hx, y-hy
        reach = 0.94 if impact == near_hoof else 0.77
        if abs(dx) >= reach or abs(dy) >= reach:
            continue
        distance = math.hypot(dx, dy)
        weight = 1.0-smoothstep(0.26, reach, distance)
        if weight > strongest[1]:
            strongest = (frame, weight, dx/max(distance, 0.12))
    return strongest


def _struck_seed_heads(impact, materials):
    frame, x, y = impact
    contact = motion_frame(frame)
    rng = random.Random(2207)
    # The low camera looks across the upright stalks into the actual footprint.
    footprint = (
        (0.32, -0.23, 0.36), (0.39, -0.31, 0.39), (0.49, -0.22, 0.37),
        (0.55, -0.15, 0.32), (0.45, 0.02, 0.39), (-0.19, -0.24, 0.29),
        (-0.25, 0.18, 0.44), (-0.30, 0.12, 0.34),
    )
    foreground = tuple((rng.uniform(-0.65, 0.22), rng.uniform(-0.98, -0.29), rng.uniform(0.24, 0.48))
                       for _ in range(34))
    under_sole = (
        (-0.14, -0.17, 0.29), (-0.03, -0.17, 0.31), (0.08, -0.16, 0.28), (0.20, -0.13, 0.34),
        (-0.16, -0.06, 0.26), (0.10, -0.06, 0.32), (0.23, 0.01, 0.27),
        (-0.15, 0.07, 0.25), (-0.02, 0.14, 0.31), (0.15, 0.15, 0.34),
    )
    for i, (dx, dy, stem_length) in enumerate((*footprint, *foreground, *under_sole)):
        sole_contact = i >= len(footprint) + len(foreground)
        tuft = _Tuft(8014 + i * 213)
        tuft.leaves(11, stem_length, 1 + (2 * i) % 3, (4, 8, 3, 3), 0.075,
                    detailed_seeds=True, upright=rng.uniform(0.73, 0.96))
        plant = tuft.make(f"Crushed grass • hoof rim {i + 1}", materials)
        plant.hide_render = False
        plant.hide_set(False)
        plant.location = stage(x + dx, y + dy, height(x + dx, y + dy) - 0.008)
        plant.rotation_euler.z = math.radians(-40.5)
        away = Vector((dx, dy, 0.0)).normalized()
        hinge = Vector((-away.y, away.x, 0.0))
        plant.shape_key_add(name="Upright")
        wind = plant.shape_key_add(name="Breeze in the grass")
        for point, rest in zip(wind.data, tuft.vertices):
            point.co = rest + Vector((0.084, 0.041, -0.006)) * (rest.z / stem_length) ** 2
        phase = rng.uniform(-math.pi, math.pi)
        set_keys(wind, "value", tuple(
            (f, 0.16 + 0.12 * math.sin(f * 0.112 + phase))
            for f in range(round(screen_frame(GRASS_HOLD - 20)), frame + 55, 7)
        ))
        # The sole folds its contact patch first. The low wake then pushes
        # the surrounding tall stalks outwards, following the burst of soil.
        reach = math.hypot(dx * 1.12, dy * 0.84)
        direct = i < len(footprint) or sole_contact
        pressure = 1.0 if direct else 1.0 - 0.90 * smoothstep(0.61, 1.09, reach)
        delay = 0.0 if direct else 1.7 + 2.1 * smoothstep(0.34, 1.09, reach)
        if not direct and dy < -0.38:
            # The approaching sole sweeps the taller stalks on the near side
            # into the gap, leaving the actual compression readable.
            delay *= 0.32 + 0.68 * smoothstep(0.62, 0.98, reach)
        near_edge = not direct and -0.76 < dy < -0.29 and -0.41 < dx < 0.18
        crossing_sole = not direct and dy < -0.26 and -0.57 < dx < 0.24
        down = plant.shape_key_add(name="Folded by the hoof")
        for point, rest in zip(down.data, tuft.vertices):
            fold = 1.55 * smoothstep(0.0, 0.11 if sole_contact else 0.16, rest.z)
            flat = rest.copy()
            flat.z *= math.cos(fold)
            if sole_contact:
                flat.z = min(flat.z * 0.24, 0.012)
            bend = away * (rest.z * math.sin(fold) + 0.021 * smoothstep(0.0, 0.23, rest.z))
            width = hinge * (0.035 * math.sin(i * 3.6 + rest.z * 12.3) * smoothstep(0.03, 0.27, rest.z))
            point.co = flat + bend + width
        fold_curve = ((-3.5, 0.0), (-1.65, 0.05), (-0.40, 0.56), (0.64, 1.0), (16, 0.96), (32, 0.90))
        if direct:
            # The tips bend as the approaching sole reaches them. Once the
            # pad bears weight, only the flattened stems remain underneath.
            keys = ((frame - 5, 0.0), (frame - 4, 0.11), (frame - 3, 0.25),
                    (frame - 2, 0.47), (frame - 1, 0.68), (frame, 0.85),
                    (frame + 1, 0.96), (frame + 2, 1.0),
                    (screen_frame(contact + 16), 0.96), (screen_frame(contact + 32), 0.90))
        elif near_edge or crossing_sole:
            # Tips brushed aside by the descending toe expose the stems
            # under it. The outer edges retain a matted silhouette.
            strength = 1.0 if near_edge else 0.88
            end_delay = 0.0 if near_edge else delay
            fold_curve = ((-3.8, 0.0), (-1.8, 0.36 * strength), (-0.45, 0.90 * strength),
                          (0.25, strength), (2.8, 0.93 * strength), (9.0, pressure * 0.98),
                          (16 + end_delay, pressure * 0.96), (32 + end_delay, pressure * 0.90))
            keys = tuple((screen_frame(contact + offset), weight) for offset, weight in fold_curve)
        else:
            keys = tuple((screen_frame(contact + delay + offset), pressure * weight) for offset, weight in fold_curve)
        set_keys(down, "value", ((1, 0.0), *keys))


def _taller_grass_on_the_bank(materials):
    rng = random.Random(8194)
    for i in range(17):
        x = rng.uniform(-0.68, 0.82)
        y = rng.uniform(3.94, 5.38)
        length = rng.uniform(0.57, 0.83)
        tuft = _Tuft(2331 + i * 297)
        tuft.leaves(14, length, 4, (4, 9, 1, 3), 0.57)
        plant = tuft.make(f"Tall oat grass • field layer at the bend {i + 1:02d}", materials)
        plant.hide_render = False
        plant.hide_set(False)
        plant.location = stage(x, y, height(x, y) - 0.013)
        plant.rotation_euler.z = rng.uniform(-2.0, 2.0)


def grassland(impacts=(), near_hoof=None):
    rng = random.Random(9107)
    mats = _palette()
    pursuit_hooves = [(x, y) for frame, x, y in impacts if frame >= round(screen_frame(MAMMOTH_CLEAR))]
    templates = (
        # Shade distribution and curvature represent mixed species, not one clone.
        ("Wet-hollow blades", (8, 3, 10, 1), 0.42, 0.52, 35, 2),
        ("Golden feather grass", (7, 15, 3, 3), 0.48, 1.16, 32, 4),
        ("Low grazed leaves", (9, 10, 8, 2), 0.28, 0.70, 35, 2),
        ("Burred red oat grass", (8, 8, 4, 9), 0.47, 0.66, 34, 3),
        ("Old straw", (7, 13, 3, 4), 0.41, 0.99, 32, 4),
    )
    ranges = (
        (109_000, (-24, 20), (-18, 28), 1.00, 1.00, 0),
        (97_000, (-49, 38), (-26, 83), 0.54, 1.06, 1),
        (354_000, (-264, 675), (-124, 498), 0.30, 1.21, 2),
        (171_000, (-50, 193), (32, 238), 0.36, 1.15, 3),
        (41_000, (23, 82), (34, 112), 0.40, 1.08, 4),
        (95_000, (43, 308), (-152, 92), 0.29, 1.03, 5),
    )
    for candidates, x_span, y_span, complexity, stretch, lod in ranges:
        scatter = [([], [], [], [], []) for _ in templates]
        for i in range(candidates):
            x, y = rng.uniform(*x_span), rng.uniform(*y_span)
            drift, shade = _coverage(x, y)
            radius = math.hypot(x * 0.86, (y-3.2) * 0.85)
            if lod == 0:
                density = 1.0 - 0.65 * smoothstep(10.0, 19.8, radius)
            elif lod == 1:
                density = 0.36 + 0.48 * smoothstep(7.0, 25.0, radius) - 0.25 * smoothstep(51, 80, radius)
            else:
                density = 0.38 + 0.48 * smoothstep(18.0, 128.0, radius)
            if lod == 4:
                edge_x = smoothstep(23.0, 37.0, x) * (1.0 - smoothstep(68.0, 82.0, x))
                edge_y = smoothstep(34.0, 53.0, y) * (1.0 - smoothstep(92.0, 112.0, y))
                density *= edge_x * edge_y
            if lod == 5:
                edge_x = smoothstep(43.0, 63.0, x) * (1.0-smoothstep(261.0, 308.0, x))
                edge_y = smoothstep(-152.0, -126.0, y) * (1.0-smoothstep(63.0, 92.0, y))
                density *= edge_x * edge_y
            if rng.random() > density * (0.83 + 0.18 * drift):
                continue
            variation = rng.random() + shade * 0.36
            impact = _hoof_contact(x, y, impacts, near_hoof) if lod == 0 else (0.0, 0.0, 0.0)
            fresh_stems = impact[1] if near_hoof and impact[0] == near_hoof[0] else 0.0
            k = min(len(templates)-1, max(0, int(variation * len(templates))))
            if fresh_stems > 0.57:
                k = 1 if variation < 0.72 else 4
            points, scale, yaw, contact, recovery = scatter[k]
            points.append(stage(x, y, height(x, y)-0.009))
            s = rng.uniform(0.65, 1.39) * stretch
            broad = 0.84 + drift * 0.20
            height_scale = 0.83 + 0.63*drift + 0.30*shade
            if lod >= 2:
                broad *= 1.0 + 2.22 * smoothstep(57, 224, radius)

            # Across the compact camera-to-hoof sightline, use short grazed leaves
            # with full ground coverage. The taller seed heads border the frame.
            mx, my = x+1.24, y+0.13
            axial = 0.78*mx - 0.626*my
            lateral = 0.626*mx + 0.78*my
            near_lens = math.hypot((axial-0.53)*0.53, lateral*0.84)
            clear = 0.22 + 0.78*smoothstep(0.16, 1.21,near_lens)
            worn_centre = math.hypot((x+1.12)*0.54, (y+0.65)*0.63)
            clear = min(clear, 0.15 + 0.85*smoothstep(0.12, 0.95, worn_centre))
            footfall = math.hypot((x+0.08)*0.98, (y+1.17)*1.21)
            clear = min(clear, 0.16 + 0.84*smoothstep(0.23, 1.04, footfall))
            feet_view = math.hypot((x+0.11)*0.77,(y+2.64)*0.94)
            clear = min(clear,0.13+0.87*smoothstep(0.20,1.18,feet_view))
            ground_view = math.hypot((x-1.03)*0.79,(y+1.46)*0.85)
            clear = min(clear,0.29+0.71*smoothstep(0.30,2.21,ground_view))
            hoof_view = math.hypot((x-1.87)*0.64,(y+0.99)*0.83)
            clear = min(clear,0.24+0.76*smoothstep(0.26,1.58,hoof_view))
            camera_run = math.hypot(x+1.97, y-max(-3.91, min(1.07, y)))
            clear = min(clear, 0.16 + 0.84*smoothstep(0.22, 1.03, camera_run))
            beneath_belly = math.hypot(x - 0.18, y + 0.15)
            clear = min(clear, 0.22 + 0.78*smoothstep(0.19, 0.74, beneath_belly))
            # The lens travels along this grazed strip while the taller grass
            # on the left remains in the supporting hoof's path.
            lens_strip = math.hypot((x + 0.35) * 1.12, (y - 0.44) * 0.79)
            clear = min(clear, 0.21 + 0.79*smoothstep(0.15, 0.78, lens_strip))
            underpass = math.hypot((x + 0.88) * 0.79, (y - 1.24) * 0.71)
            clear = min(clear, 0.24 + 0.76*smoothstep(0.42, 1.39, underpass))
            # Keep continuous ground cover along the view across the hoof,
            # with taller stems either side of the valley opening.
            window_x, window_y = x - 0.09, y - 0.28
            in_view = -0.64 * window_x + 0.77 * window_y
            off_axis = 0.77 * window_x + 0.64 * window_y
            ankle_view = math.hypot((in_view - 1.48) * 0.47, (off_axis - 0.39) * 1.14)
            clear = min(clear, 0.34 + 0.66 * smoothstep(0.23, 1.22, ankle_view))
            valley_view = math.hypot((in_view - 3.02) * 0.28, (off_axis - 0.47 * in_view) * 0.94)
            clear = min(clear, 0.41 + 0.59 * smoothstep(0.21, 1.44, valley_view))
            grazing = smoothstep(1.9, 3.4, y) * (1.0 - smoothstep(7.0, 10.9, y))
            grazing *= 1.0 - smoothstep(0.33, 1.48, abs(x+0.10))
            clear = min(clear, 1.0 - 0.54*grazing)
            if lod >= 2:
                clear = max(0.23, clear)
            clear += fresh_stems*(1.0-clear)*0.54

            along = x*(-0.48481) + y*0.87462
            side = x*0.87462 + y*0.48481
            third_lane = 4.35 - 7.0*smoothstep(-7.8,3.0,along) + 2.85*smoothstep(3.5,16.0,along)
            middle_lane = 2.7-1.35*smoothstep(7.0,21.0,along)
            tracks = min(abs(side-offset) for offset in (0.0,1.47,middle_lane,third_lane))
            laid = 1.0-0.66*(1.0-smoothstep(0.22,0.92,tracks))*smoothstep(-1.2,2.27,along)*(1-smoothstep(27,39,along))
            browse = smoothstep(5.5, 10.0, along) * (1.0-smoothstep(32.0, 43.0, along))
            browse_lateral = 1.0-smoothstep(0.89, 2.58, abs(side+0.50))
            laid *= 1.0 - 0.49*browse*browse_lateral
            if pursuit_hooves and lod < 2 and 7.0 < along < 34.0 and -3.0 < side < 1.4:
                # Reopen the lower legs at the measured tracks through the
                # tussocks. Nearby clumps keep their full height.
                print_distance = min(math.hypot(x-px, y-py) for px, py in pursuit_hooves)
                hoof_run = 1.0-smoothstep(0.33, 1.46, print_distance)
                laid *= 1.0 - 0.51*hoof_run
            laid += fresh_stems*(1.0-laid)
            if lod < 2:
                meadow = smoothstep(3.8, 11.0, along)
                recovery.append(0.70 * meadow * (1.0 / laid - 1.0))
            crown = s*broad*(1.0-0.24*fresh_stems)
            vertical = s*height_scale*clear*laid*(1.0+0.36*fresh_stems)
            # Hold the view across the near bank to the three distant runners.
            # The grass still covers the ground throughout this lower patch.
            low_bank = math.hypot((x + 0.19) * 1.06, (y - 1.43) * 0.88)
            vertical *= 0.24 + 0.76*smoothstep(0.25, 1.02, low_bank)
            scale.extend((crown, crown, vertical))
            yaw.extend((0.039*math.sin(x*0.32+y*0.16), 0.11*drift,
                        -1.37 + drift*0.59 + rng.uniform(-0.52,0.52)))
            if lod == 0:
                contact.extend(impact)
        for k,(name, palette, length, bend, blades, plumes) in enumerate(templates):
            tuft = _Tuft(2445 + k * 39 + lod * 31)
            tuft.leaves(max(6,int(blades*complexity)),length,max(1,int(plumes*complexity)),palette,bend)
            prototype = tuft.make(f"{name} template L{lod}",mats)
            data, scale, yaw, contact, recovery = scatter[k]
            attributes = (scale, yaw, contact) if lod == 0 else (scale, yaw)
            _instance(f"{name} • field layer {lod}", data, attributes, prototype, animate=lod == 0,
                      near_hoof_frame=near_hoof[0] if near_hoof is not None else None, recovery=recovery,
                      eastern_meadow=lod == 5)
    if near_hoof is not None:
        _struck_seed_heads(near_hoof, mats)
        _taller_grass_on_the_bank(mats)


def keep_below_lens(path, strike):
    """Use shorter grazed grass beside the lens and between the hoof and valley."""
    coordinates = tuple((p.x, p.y) for p in path)
    position, _rotation, lens, forward = strike
    front = forward.xy.normalized()
    right = Vector((front.y, -front.x))
    centre = position.xy
    sensor_scale = lens / 36.0
    for obj in bpy.data.objects:
        if obj.type != "MESH" or not obj.name.endswith("• field layer 0"):
            continue
        sizes = obj.data.attributes["tuft_size"].data
        for vertex, size in zip(obj.data.vertices, sizes):
            x, y = vertex.co.xy
            offset = vertex.co.xy - centre
            depth = offset.dot(front)
            if 0.07 < depth < 3.62:
                screen_right = sensor_scale * offset.dot(right) / depth
                in_window = smoothstep(0.075, 0.181, screen_right)
                in_window *= 1.0 - smoothstep(0.64, 0.87, screen_right)
                bank = (1.0 - smoothstep(1.68, 3.61, depth)) * in_window
                size.vector.x *= 1.0 - 0.46 * bank
                size.vector.y *= 1.0 - 0.46 * bank
                size.vector.z *= 1.0 - 0.86 * bank
            if abs(x - coordinates[0][0]) > 2.0 or abs(y - coordinates[0][1]) > 2.0:
                continue
            separation = min(math.hypot(x - px, y - py) for px, py in coordinates)
            if separation < 0.89:
                near = 1.0 - smoothstep(0.23, 0.89, separation)
                size.vector.x *= 1.0 - 0.45 * near
                size.vector.y *= 1.0 - 0.45 * near
                size.vector.z *= 1.0 - 0.85 * near
        obj.data.update()
