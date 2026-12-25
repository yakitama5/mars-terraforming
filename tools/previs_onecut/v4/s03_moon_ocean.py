"""Scene 3 celestial & ocean builders: NASA LRO 4K Full Moon, midnight starry cirrus sky,
and animated Blender Ocean Modifier moonlit sea (Frames 11-13, handoff to Scene 4 Frame 14).
"""

from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any

import bpy
from mathutils import Euler, Vector

from .blender_common import add_light, set_smooth_shading
from .s02_skies import mix_colors, render_window
from .s02_terrain import map_texture, math_node, noise_texture, ramp_texture
from .spec import resolve_texture


def _env_cache_dir() -> Path:
    return Path(os.environ.get("V4_ENV_CACHE", "/content/v4_env_cache"))


def _resolve_nasa_moon_maps() -> tuple[Path | None, Path | None]:
    nasa_dir = _env_cache_dir() / "nasa"
    color = nasa_dir / "lroc_color_poles_4k.tif"
    elev = nasa_dir / "ldem_4.tif"
    return (color if color.is_file() else None, elev if elev.is_file() else None)


def build_nasa_lro_moon(
    *,
    name: str = "S03_Full_Moon_LRO",
    radius: float = 22.6,
    azimuth_rad: float = math.radians(106.0),
    previs_root: Path | None = None,
) -> dict[str, Any]:
    """Build high-res NASA LRO 4K Color + 16-bit Elevation Full Moon with crisp mare/crater contrast
    and delicate silver-blue atmospheric rim glow.
    """
    color_path, elev_path = _resolve_nasa_moon_maps()
    print(f"[S03 MOON] NASA LRO color={color_path} elev={elev_path}", flush=True)

    root = bpy.data.objects.new(f"{name}_Root", None)
    bpy.context.collection.objects.link(root)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=radius, location=(0.0, 0.0, 0.0))
    moon = bpy.context.active_object
    moon.name = name
    moon.parent = root
    set_smooth_shading(moon, True)
    moon.visible_shadow = False
    # Prevent giant sharp mirror-cutout blobs of the physical Moon sphere in foreground ocean waves!
    # Ocean moonlight reflections are driven cleanly by the aligned S03_Ocean_MoonGlint directional light.
    moon.visible_glossy = False
    moon.visible_diffuse = False

    # Orient NASA LRO near-side prime meridian (Earth-facing maria: Mare Imbrium, Serenitatis,
    # Tranquillitatis, Crisium, Oceanus Procellarum + Tycho southern bright ray crater) dead-center!
    # Pass 4 confirmed +58 deg Z centers the dark near-side maria cleanly across upper-center/right
    # and Tycho lower-center-left (matching Storyboard Frames 12-13!).
    moon.rotation_euler = Euler((math.radians(-6.0), math.radians(8.0), -azimuth_rad + math.pi + math.radians(64.0)), "XYZ")

    mat = bpy.data.materials.new("Mat_S03_Moon_LRO")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.96
    bsdf.inputs["Specular IOR Level"].default_value = 0.02
    bsdf.inputs["Metallic"].default_value = 0.0

    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")

    if color_path is not None:
        tex_col = nt.nodes.new("ShaderNodeTexImage")
        tex_col.image = bpy.data.images.load(str(color_path), check_existing=True)
        tex_col.interpolation = "Cubic"
        nt.links.new(uv, tex_col.inputs["Vector"])
        raw_albedo = tex_col.outputs["Color"]
    else:
        n_maria = noise_texture(nt, geo.outputs["Position"], 0.06, 8.0, 0.65)
        raw_albedo = ramp_texture(nt, n_maria.outputs["Fac"], (
            (0.28, (0.14, 0.17, 0.24)),
            (0.55, (0.52, 0.56, 0.64)),
            (0.82, (0.88, 0.92, 0.98)),
        ))

    # Stretch genuine NASA LRO near-side reflectance range (dark basalt maria ~0.04-0.14 vs bright
    # highlands & Tycho ray ejecta ~0.22-0.44) for sculptural mare contrast & bright Tycho rays!
    rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(raw_albedo, rgb2bw.inputs["Color"])
    stretched = map_texture(nt, rgb2bw.outputs["Val"], 0.04, 0.32)

    lunar_palette = ramp_texture(nt, stretched, (
        (0.00, (0.014, 0.030, 0.072)),
        (0.28, (0.052, 0.090, 0.175)),
        (0.50, (0.20, 0.27, 0.40)),
        (0.70, (0.60, 0.70, 0.85)),
        (0.86, (1.02, 1.12, 1.26)),
        (1.00, (1.42, 1.50, 1.65)),
    ), "B_SPLINE")

    gamma = nt.nodes.new("ShaderNodeGamma")
    gamma.inputs["Gamma"].default_value = 1.75
    nt.links.new(raw_albedo, gamma.inputs["Color"])
    sat = nt.nodes.new("ShaderNodeHueSaturation")
    sat.inputs["Saturation"].default_value = 0.24
    sat.inputs["Value"].default_value = 1.40
    nt.links.new(gamma.outputs["Color"], sat.inputs["Color"])
    silver_albedo = mix_colors(nt, "MIX", 0.86, sat.outputs["Color"], lunar_palette)

    # Elevation map micro-relief bump + crisp crater rim & Tycho ray highlight accent
    if elev_path is not None:
        tex_el = nt.nodes.new("ShaderNodeTexImage")
        tex_el.image = bpy.data.images.load(str(elev_path), check_existing=True)
        tex_el.image.colorspace_settings.name = "Non-Color"
        tex_el.interpolation = "Cubic"
        nt.links.new(uv, tex_el.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 1.15
        bump.inputs["Distance"].default_value = 0.90
        nt.links.new(tex_el.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        rim_elev = map_texture(nt, tex_el.outputs["Color"], 0.34, 0.78)
        elev_mod = mix_colors(nt, "MIX", rim_elev, (0.76, 0.82, 0.92, 1.0), (1.30, 1.34, 1.40, 1.0))
        silver_albedo = mix_colors(nt, "MULTIPLY", 0.48, silver_albedo, elev_mod)

    nt.links.new(silver_albedo, bsdf.inputs["Base Color"])

    # Crisp bright silver-white atmospheric limb rim glow (matching Storyboard Frame 12 & 13!)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.46
    limb_pow = math_node(nt, "POWER", lw.outputs["Facing"], 3.8)
    limb_col = mix_colors(nt, "ADD", 1.0, silver_albedo,
                          vector_node_scale(nt, (1.85, 2.10, 2.50), limb_pow))

    emit_strength = nt.nodes.new("ShaderNodeValue")
    emit_strength.label = "Moon_Emit_Strength"
    emit_strength.outputs[0].default_value = 0.56
    nt.links.new(limb_col, bsdf.inputs["Emission Color"])
    nt.links.new(emit_strength.outputs[0], bsdf.inputs["Emission Strength"])

    moon_vis = nt.nodes.new("ShaderNodeValue")
    moon_vis.label = "Moon_Visibility"
    moon_vis.outputs[0].default_value = 1.0
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(moon_vis.outputs[0], mix_vis.inputs[0])
    nt.links.new(transp.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_vis.inputs[2])
    nt.links.new(mix_vis.outputs["Shader"], out.inputs["Surface"])
    moon.data.materials.append(mat)

    # Luminous silvery atmospheric rim glow around the Moon (matches Storyboard F12 & F13!)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=radius * 1.20, location=(0.0, 0.0, 0.0))
    halo = bpy.context.active_object
    halo.name = f"{name}_Halo"
    halo.parent = root
    set_smooth_shading(halo, True)
    halo.visible_shadow = False
    halo.visible_diffuse = False
    halo.visible_glossy = False

    mat_h = bpy.data.materials.new("Mat_S03_Moon_Halo")
    mat_h.use_nodes = True
    hnt = mat_h.node_tree
    hnt.nodes.clear()
    hout = hnt.nodes.new("ShaderNodeOutputMaterial")
    hlw = hnt.nodes.new("ShaderNodeLayerWeight")
    hlw.inputs["Blend"].default_value = 0.52
    inner = math_node(hnt, "SUBTRACT", 1.0, hlw.outputs["Facing"])
    ring = math_node(hnt, "POWER", inner, 3.6)
    halo_gain = hnt.nodes.new("ShaderNodeValue")
    halo_gain.label = "Moon_Halo_Gain"
    halo_gain.outputs[0].default_value = 0.30
    h_alpha = math_node(hnt, "MULTIPLY", ring, halo_gain.outputs[0])
    h_emit = hnt.nodes.new("ShaderNodeEmission")
    h_emit.inputs["Color"].default_value = (0.78, 0.90, 1.0, 1.0)
    h_emit.inputs["Strength"].default_value = 1.60
    h_transp = hnt.nodes.new("ShaderNodeBsdfTransparent")
    h_scale = hnt.nodes.new("ShaderNodeMixShader")
    hnt.links.new(h_alpha, h_scale.inputs[0])
    hnt.links.new(h_transp.outputs["BSDF"], h_scale.inputs[1])
    hnt.links.new(h_emit.outputs["Emission"], h_scale.inputs[2])
    hnt.links.new(h_scale.outputs["Shader"], hout.inputs["Surface"])
    halo.data.materials.append(mat_h)

    # Dedicated raking relief sun light strictly linked to the Moon mesh so crater rims pop crisply
    moon_col = bpy.data.collections.new("S03_Moon_LightReceivers")
    moon_col.objects.link(moon)
    moon_key = add_light(
        "S03_Moon_ReliefKey", "SUN", (0.0, 0.0, 100.0),
        energy=1.45, color=(0.88, 0.94, 1.0),
        target=(math.sin(azimuth_rad + 0.62), math.cos(azimuth_rad + 0.62), -0.22),
        angle_deg=0.5,
    )
    moon_key.light_linking.receiver_collection = moon_col

    return {
        "root": root,
        "moon": moon,
        "halo": halo,
        "emit_strength": emit_strength.outputs[0],
        "visibility": moon_vis.outputs[0],
        "halo_gain": halo_gain.outputs[0],
        "relief_key": moon_key,
    }


def vector_node_scale(tree: Any, rgb: tuple[float, float, float], scalar_socket: Any) -> Any:
    node = tree.nodes.new("ShaderNodeVectorMath")
    node.operation = "SCALE"
    node.inputs[0].default_value = rgb
    tree.links.new(scalar_socket, node.inputs["Scale"])
    return node.outputs[0]


def build_foreground_moon_cirrus(
    *,
    moon_root: Any,
    radius: float = 22.6,
    azimuth_rad: float = math.radians(106.0),
    previs_root: Path | None = None,
) -> dict[str, Any]:
    """Delicate translucent silver cirrus veil drifting across the lower Moon limb (Frames 12-13)."""
    cirrus_path = resolve_texture("s02_cirrus_density", previs_root)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, 0.0))
    veil = bpy.context.active_object
    veil.name = "S03_Moon_CirrusVeil"
    veil.parent = moon_root
    fwd = Vector((math.sin(azimuth_rad), math.cos(azimuth_rad), 0.0)).normalized()
    veil.location = -fwd * (radius * 1.45) + Vector((0.0, 0.0, -radius * 0.52))
    veil.scale = (radius * 6.5, radius * 1.8, 1.0)
    veil.rotation_mode = "QUATERNION"
    # Roll plane +22 deg around view axis so wispy veil sweeps strictly diagonally (ZERO horizontal striations!)
    base_q = (-fwd).to_track_quat("Z", "Y")
    roll_q = Euler((0.0, 0.0, math.radians(22.0)), "XYZ").to_quaternion()
    veil.rotation_quaternion = base_q @ roll_q
    veil.visible_shadow = False
    veil.visible_diffuse = False
    veil.visible_glossy = False

    mat = bpy.data.materials.new("Mat_S03_MoonCirrus")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep.inputs["Vector"])

    # Smooth wide elliptical vignette so plane edges are 100% invisible
    mx = math_node(nt, "MULTIPLY", map_texture(nt, sep.outputs["X"], 0.08, 0.34),
                   math_node(nt, "SUBTRACT", 1.0, map_texture(nt, sep.outputs["X"], 0.66, 0.92)))
    my = math_node(nt, "MULTIPLY", map_texture(nt, sep.outputs["Y"], 0.12, 0.42),
                   math_node(nt, "SUBTRACT", 1.0, map_texture(nt, sep.outputs["Y"], 0.58, 0.88)))
    edge_mask = math_node(nt, "POWER", math_node(nt, "MULTIPLY", mx, my), 1.4)

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value = (0.0, 0.0, 0.0)
    mapping.inputs["Scale"].default_value = (1.2, 3.6, 1.0)
    nt.links.new(uv, mapping.inputs["Vector"])

    n1 = noise_texture(nt, mapping.outputs["Vector"], 2.4, 6.0, 0.64)
    n1.inputs["Distortion"].default_value = 1.45
    n2 = noise_texture(nt, mapping.outputs["Vector"], 5.8, 5.0, 0.58)
    wisp = math_node(nt, "MULTIPLY", map_texture(nt, n1.outputs["Fac"], 0.52, 0.84),
                     map_texture(nt, n2.outputs["Fac"], 0.40, 0.80))
    # Do NOT mix equirectangular cirrus atlas here (it caused horizontal scanline banding in Frame 12!)

    gain = nt.nodes.new("ShaderNodeValue")
    gain.label = "Cirrus_Veil_Gain"
    gain.outputs[0].default_value = 0.0
    alpha = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", wisp, edge_mask), gain.outputs[0])

    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (0.64, 0.78, 1.0, 1.0)
    emit.inputs["Strength"].default_value = 0.58
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mix.inputs[0])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    veil.data.materials.append(mat)
    return {"object": veil, "gain": gain.outputs[0], "mapping": mapping}


def _build_ocean_material(*, is_skirt: bool = False) -> Any:
    """Deep midnight indigo water with crisp horizontal wave-crest sparkles across the ENTIRE sea
    and a seamless atmospheric fade into the exact midnight horizon color (ZERO hard horizon line!).
    """
    mat = bpy.data.materials.new("Mat_S03_MidnightOcean_Skirt" if is_skirt else "Mat_S03_MidnightOcean")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    if is_skirt:
        # Pure seamless dark midnight-navy horizon apron matching midnight_base(zenith=0) EXACTLY!
        # Receives ZERO direct glint_light so no flat white bar or bright grey line ever appears at horizon!
        haze = nt.nodes.new("ShaderNodeEmission")
        haze.inputs["Color"].default_value = (0.0022, 0.0075, 0.022, 1.0)
        haze.inputs["Strength"].default_value = 1.0
        nt.links.new(haze.outputs["Emission"], out.inputs["Surface"])
        return mat

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.0025, 0.0095, 0.030, 1.0)
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Specular IOR Level"].default_value = 0.75
    bsdf.inputs["Coat Weight"].default_value = 0.42
    bsdf.inputs["Coat Roughness"].default_value = 0.045

    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    # Strong anisotropic horizontal wavelets (stretched perpendicular to view -> crisp horizontal
    # silver-blue wave-crest lines across LEFT, CENTER, AND RIGHT, plus fine sparkling moon glitter!)
    c0 = nt.nodes.new("ShaderNodeVectorMath")
    c0.operation = "MULTIPLY"
    c0.inputs[1].default_value = (0.06, 0.24, 0.08)
    nt.links.new(pos, c0.inputs[0])

    c1 = nt.nodes.new("ShaderNodeVectorMath")
    c1.operation = "MULTIPLY"
    c1.inputs[1].default_value = (0.28, 1.65, 0.45)
    nt.links.new(pos, c1.inputs[0])

    c2 = nt.nodes.new("ShaderNodeVectorMath")
    c2.operation = "MULTIPLY"
    c2.inputs[1].default_value = (1.10, 4.80, 1.40)
    nt.links.new(pos, c2.inputs[0])

    n_rip0 = noise_texture(nt, c0.outputs["Vector"], 1.0, 5.0, 0.62)
    n_rip1 = noise_texture(nt, c1.outputs["Vector"], 1.0, 6.0, 0.66)
    n_rip2 = noise_texture(nt, c2.outputs["Vector"], 1.0, 5.0, 0.62)
    rip_h = math_node(nt, "ADD", math_node(nt, "MULTIPLY", n_rip0.outputs["Fac"], 0.34),
                      math_node(nt, "ADD", math_node(nt, "MULTIPLY", n_rip1.outputs["Fac"], 0.42),
                                math_node(nt, "MULTIPLY", n_rip2.outputs["Fac"], 0.24)))

    cam_dist = nt.nodes.new("ShaderNodeCameraData").outputs["View Distance"]
    dist_t = map_texture(nt, cam_dist, 30.0, 1100.0)
    # Crisp specular sparkle in foreground/midground, gently broadening toward far sea
    rough = math_node(nt, "ADD", 0.042, math_node(nt, "MULTIPLY", dist_t, 0.085))
    rough = math_node(nt, "ADD", rough, math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", n_rip2.outputs["Fac"], 0.5), 0.03))
    nt.links.new(rough, bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.72
    bump.inputs["Distance"].default_value = 0.28
    nt.links.new(rip_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Seamless horizon melt: fade the far edge of the 3D ocean (880m..1360m) directly into
    # Transparent BSDF so it blends PIXEL-FOR-PIXEL into the exact midnight world sky (including
    # the lunar horizon scatter glow) — ZERO dark band, ZERO bright grey line anywhere in f=144..192!
    horizon_fade = math_node(nt, "POWER", map_texture(nt, cam_dist, 860.0, 1340.0), 1.35)
    transp_haze = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_haze = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(horizon_fade, mix_haze.inputs[0])
    nt.links.new(bsdf.outputs["BSDF"], mix_haze.inputs[1])
    nt.links.new(transp_haze.outputs["BSDF"], mix_haze.inputs[2])
    nt.links.new(mix_haze.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_moonlit_ocean(
    *,
    center: tuple[float, float, float],
    azimuth_rad: float = math.radians(106.0),
    start_frame: int = 96,
    end_frame: int = 192,
) -> dict[str, Any]:
    """Build a properly centered animated Blender Ocean Modifier midnight sea spanning 100% of
    foreground-to-midground camera FOV plus a rippled distant horizon skirt out to 14 km.
    """
    ocean_col = bpy.data.collections.new("S03_Ocean_LightReceivers")
    fwd = Vector((math.sin(azimuth_rad), math.cos(azimuth_rad), 0.0)).normalized()
    right = Vector((math.cos(azimuth_rad), -math.sin(azimuth_rad), 0.0)).normalized()
    sea_z = center[2]

    mat_hero = _build_ocean_material(is_skirt=False)
    mat_skirt = _build_ocean_material(is_skirt=True)

    # IMPORTANT: Blender Ocean Modifier (GENERATE) with repeat_x=RX, repeat_y=RY and spatial_size=S
    # spans local X in [-S/2, (RX - 0.5)*S] and local Y in [-S/2, (RY - 0.5)*S]!
    # With rotation_z = -azimuth_rad, local +X = +right and local +Y = +fwd.
    # Offset origin so the generated wave field is centered horizontally on the camera and starts
    # 70m BEHIND the camera extending 650m AHEAD — 100% real 3D waves in foreground & midground!
    # Directional rolling open-ocean swells oriented with crests running left-to-right across view
    # (wave_direction=0 deg, wave_alignment=0.55, wave_scale=1.15, choppiness=1.65) so EVERY swell
    # across left, center, and right catches crisp horizontal silver-indigo moonlight lines!
    S = 95
    RX = 10  # 950m wide across view
    RY = 15  # 1,425m deep toward horizon!
    x_center_offset = (RX - 1) * S * 0.5
    hero_origin = Vector(center) - right * x_center_offset - fwd * 65.0

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=hero_origin)
    ocean = bpy.context.active_object
    ocean.name = "S03_Ocean_Hero"
    ocean.rotation_euler = (0.0, 0.0, -azimuth_rad)
    mod = ocean.modifiers.new(name="Ocean", type="OCEAN")
    mod.geometry_mode = "GENERATE"
    mod.resolution = 12
    mod.viewport_resolution = 6
    mod.spatial_size = S
    mod.repeat_x = RX
    mod.repeat_y = RY
    mod.wave_scale = 1.15
    mod.wave_scale_min = 0.02
    mod.choppiness = 1.65
    mod.wind_velocity = 15.0
    mod.wave_alignment = 0.55
    mod.wave_direction = math.radians(2.0)
    mod.damping = 0.38
    mod.depth = 140.0
    mod.random_seed = 42
    mod.time = 1.0
    mod.keyframe_insert("time", frame=start_frame)
    mod.time = 1.0 + max(1.0, (end_frame - start_frame) / 24.0)
    mod.keyframe_insert("time", frame=end_frame)
    set_smooth_shading(ocean, True)
    ocean.data.materials.append(mat_hero)
    ocean_col.objects.link(ocean)
    render_window(ocean, start_frame)

    # No separate HorizonSkirt mesh needed: S03_Ocean_Hero fades smoothly via Transparent BSDF
    # into the exact midnight world sky at 860m..1340m, eliminating 100% of dark/bright horizon seams!
    skirt = None

    # Crisp Moon glint key light aligned with MOON_AZIMUTH (angle=1.55 deg -> focused glittering
    # silver moonlight column broken cleanly into wave-crest sparks across the center of the sea!)
    glint_dir = Vector((math.sin(azimuth_rad) * math.cos(math.radians(7.6)),
                        math.cos(azimuth_rad) * math.cos(math.radians(7.6)),
                        math.sin(math.radians(7.6)))).normalized()
    moon_glint = add_light(
        "S03_Ocean_MoonGlint", "SUN", Vector(center) + glint_dir * 500.0,
        energy=0.0, color=(0.86, 0.93, 1.0), target=center, angle_deg=1.55,
    )
    moon_glint.light_linking.receiver_collection = ocean_col

    # Subtle nocturnal indigo sky-crest fill (el=32 deg, restrained energy -> dark midnight navy water
    # with crisp readable steel-indigo horizontal wave crests across left & right edges, NEVER bright ice!)
    fill_dir = Vector((math.sin(azimuth_rad) * math.cos(math.radians(32.0)),
                       math.cos(azimuth_rad) * math.cos(math.radians(32.0)),
                       math.sin(math.radians(32.0)))).normalized()
    sea_fill = add_light(
        "S03_Ocean_SkyFill", "SUN", Vector(center) + fill_dir * 400.0,
        energy=0.0, color=(0.14, 0.30, 0.72), target=center, angle_deg=38.0,
    )
    sea_fill.light_linking.receiver_collection = ocean_col

    # Very subtle side fills so outer left & right wave crests stay dark midnight-indigo yet clearly textured
    sea_side_l = add_light(
        "S03_Ocean_SideFillL", "SUN", Vector(center) + (fwd * 0.70 - right * 0.50 + Vector((0, 0, 0.50))) * 400.0,
        energy=0.0, color=(0.14, 0.28, 0.68), target=center, angle_deg=34.0,
    )
    sea_side_l.light_linking.receiver_collection = ocean_col

    sea_side_r = add_light(
        "S03_Ocean_SideFillR", "SUN", Vector(center) + (fwd * 0.70 + right * 0.50 + Vector((0, 0, 0.50))) * 400.0,
        energy=0.0, color=(0.14, 0.28, 0.68), target=center, angle_deg=34.0,
    )
    sea_side_r.light_linking.receiver_collection = ocean_col

    return {
        "ocean": ocean,
        "skirt": skirt,
        "glint_light": moon_glint,
        "sky_fill": sea_fill,
        "side_fills": (sea_side_l, sea_side_r),
        "collection": ocean_col,
    }
