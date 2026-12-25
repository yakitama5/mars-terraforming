#!/usr/bin/env python3
"""Blender 4.5 LTS core rendering, Cycles OPTIX/OIDN, Tripo GLB loader,
0-credit asset polish, world-space biped posing, and celestial builders
for Dear Mars Opening Movie v4.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Sequence

from .spec import RENDER_PROFILES, TRIPO_ASSETS, resolve_texture, resolve_tripo_dir


def _bpy():
    import bpy  # type: ignore[import-not-found]
    return bpy


def _mathutils():
    import mathutils  # type: ignore[import-not-found]
    return mathutils


# ---------------------------------------------------------------------------
# Scene Reset & Cycles OPTIX + GPU OIDN Configuration
# ---------------------------------------------------------------------------

def reset_scene(profile_name: str = "keyframe_qa", fps: int = 24) -> Any:
    """Reset Blender to an empty scene configured for Cycles OPTIX + GPU OIDN + AgX."""
    bpy = _bpy()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene
    prof = RENDER_PROFILES[profile_name]

    scene.render.engine = "CYCLES"
    scene.render.resolution_x = int(prof["width"])
    scene.render.resolution_y = int(prof["height"])
    scene.render.resolution_percentage = 100
    scene.render.fps = int(prof.get("fps", fps))
    scene.frame_step = int(prof.get("frame_step", 1))
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    # Cycles GPU backend (OPTIX preferred on T4/L4/A100, fallback CUDA -> CPU)
    cprefs = bpy.context.preferences.addons["cycles"].preferences
    gpu_ready = False
    for backend in ("OPTIX", "CUDA"):
        try:
            cprefs.compute_device_type = backend
            cprefs.refresh_devices()
            devs = [d for d in cprefs.devices if d.type == backend]
            if devs:
                for d in cprefs.devices:
                    d.use = d.type == backend
                scene.cycles.device = "GPU"
                gpu_ready = True
                print(f"[CYCLES] Active GPU backend: {backend} ({[d.name for d in devs]})")
                break
        except Exception:
            continue
    if not gpu_ready:
        scene.cycles.device = "CPU"
        print("[CYCLES] Fallback to CPU")

    scene.cycles.samples = int(prof["samples"])
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = float(prof["adaptive_threshold"])
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(scene.cycles, "denoising_prefilter"):
        scene.cycles.denoising_prefilter = "FAST"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = gpu_ready

    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 4
    scene.cycles.volume_bounces = 1
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.sample_clamp_direct = 10.0
    scene.cycles.sample_clamp_indirect = 5.0

    # Color management: AgX chiaroscuro look (Civ VI dramatic contrast)
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
        scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    # Ensure World exists
    world = bpy.data.worlds.new("World_V4")
    world.use_nodes = True
    scene.world = world

    return scene


def set_smooth_shading(mesh_obj: Any, smooth: bool = True) -> None:
    if mesh_obj.type != "MESH" or not mesh_obj.data.polygons:
        return
    mesh_obj.data.polygons.foreach_set("use_smooth", [smooth] * len(mesh_obj.data.polygons))
    mesh_obj.data.update()


def create_camera(name: str = "MainCam", lens: float = 35.0, clip_start: float = 0.05, clip_end: float = 50000.0) -> Any:
    bpy = _bpy()
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.sensor_width = 36.0
    cam_data.clip_start = clip_start
    cam_data.clip_end = clip_end
    cam_obj = bpy.data.objects.new(name, cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    return cam_obj


def aim_camera(cam_obj: Any, location: Sequence[float], target: Sequence[float], roll_deg: float = 0.0, lens: float | None = None) -> None:
    mathutils = _mathutils()
    loc = mathutils.Vector(location)
    tgt = mathutils.Vector(target)
    direction = tgt - loc
    if direction.length < 1e-6:
        direction = mathutils.Vector((0.0, 1.0, 0.0))
    quat = direction.to_track_quat("-Z", "Y")
    if abs(roll_deg) > 1e-4:
        roll_q = mathutils.Quaternion(direction.normalized(), math.radians(roll_deg))
        quat = roll_q @ quat
    cam_obj.location = loc
    cam_obj.rotation_mode = "QUATERNION"
    cam_obj.rotation_quaternion = quat
    if lens is not None:
        cam_obj.data.lens = lens


def keyframe_camera(
    cam_obj: Any,
    frame: int,
    location: Sequence[float],
    target: Sequence[float],
    lens: float = 35.0,
    roll_deg: float = 0.0,
) -> None:
    aim_camera(cam_obj, location, target, roll_deg=roll_deg, lens=lens)
    cam_obj.keyframe_insert(data_path="location", frame=frame)
    cam_obj.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    cam_obj.data.keyframe_insert(data_path="lens", frame=frame)


def smooth_all_fcurves(obj: Any) -> None:
    for data_block in (obj, getattr(obj, "data", None)):
        ad = getattr(data_block, "animation_data", None)
        if not ad or not ad.action:
            continue
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"


def add_light(
    name: str,
    light_type: str,
    location: Sequence[float],
    energy: float,
    color: tuple[float, float, float] = (1.0, 1.0, 1.0),
    target: Sequence[float] | None = None,
    size: float = 1.0,
    angle_deg: float = 1.0,
) -> Any:
    bpy = _bpy()
    mathutils = _mathutils()
    ldata = bpy.data.lights.new(name=name, type=light_type)
    ldata.energy = energy
    ldata.color = color
    if light_type == "SUN":
        ldata.angle = math.radians(angle_deg)
    elif light_type == "AREA":
        ldata.size = size
    elif light_type in ("POINT", "SPOT"):
        ldata.shadow_soft_size = size
    lobj = bpy.data.objects.new(name, ldata)
    bpy.context.scene.collection.objects.link(lobj)
    lobj.location = location
    if target is not None:
        direction = mathutils.Vector(target) - mathutils.Vector(location)
        if direction.length > 1e-6:
            lobj.rotation_mode = "QUATERNION"
            lobj.rotation_quaternion = direction.to_track_quat("-Z", "Y")
    return lobj


# ---------------------------------------------------------------------------
# Tripo GLB Importer, Normalizer & Animation Attacher
# ---------------------------------------------------------------------------

def _world_bbox(objs: list[Any]) -> tuple[Any, Any]:
    mathutils = _mathutils()
    bpy = _bpy()
    bpy.context.view_layer.update()
    xs, ys, zs = [], [], []
    for o in objs:
        if o.type != "MESH":
            continue
        for corner in o.bound_box:
            wc = o.matrix_world @ mathutils.Vector(corner)
            xs.append(wc.x)
            ys.append(wc.y)
            zs.append(wc.z)
    if not xs:
        return mathutils.Vector((0, 0, 0)), mathutils.Vector((0, 0, 0))
    return mathutils.Vector((min(xs), min(ys), min(zs))), mathutils.Vector((max(xs), max(ys), max(zs)))


def load_tripo_asset(
    asset_key: str,
    *,
    name: str | None = None,
    target_height: float | None = None,
    target_length: float | None = None,
    ground_z: bool = True,
    center_xy: bool = True,
    tripo_dir: Path | None = None,
) -> dict[str, Any]:
    """Import a Blender-ready vanilla Tripo GLB and wrap it under a normalized root Empty.

    Returns dict with keys: 'root', 'armature', 'meshes', 'objects', 'bbox_min', 'bbox_max'.
    """
    bpy = _bpy()
    mathutils = _mathutils()
    tdir = resolve_tripo_dir(tripo_dir)
    fname = TRIPO_ASSETS.get(asset_key, asset_key)
    glb_path = (tdir / fname).resolve()
    if not glb_path.exists():
        raise FileNotFoundError(f"Tripo Blender GLB missing: {glb_path}")

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    imported = [o for o in bpy.data.objects if o not in before]

    root = bpy.data.objects.new(name or f"Asset_{asset_key}", None)
    bpy.context.scene.collection.objects.link(root)

    if bpy.context.scene.get("s05_audit"):
        root["s05_import"] = str(glb_path)
    top_imported = [o for o in imported if o.parent is None]
    for o in top_imported:
        o.parent = root

    meshes = [o for o in imported if o.type == "MESH"]
    armatures = [o for o in imported if o.type == "ARMATURE"]
    armature = armatures[0] if armatures else None

    for m in meshes:
        set_smooth_shading(m, True)

    bmin, bmax = _world_bbox(meshes)
    size = bmax - bmin

    scale = 1.0
    if target_height is not None and size.z > 1e-5:
        scale = target_height / size.z
    elif target_length is not None and max(size.x, size.y, size.z) > 1e-5:
        scale = target_length / max(size.x, size.y, size.z)

    if abs(scale - 1.0) > 1e-5:
        for o in top_imported:
            o.scale = tuple(c * scale for c in o.scale)
            o.location = tuple(c * scale for c in o.location)

    bmin, bmax = _world_bbox(meshes)
    cx = 0.5 * (bmin.x + bmax.x) if center_xy else 0.0
    cy = 0.5 * (bmin.y + bmax.y) if center_xy else 0.0
    cz = bmin.z if ground_z else 0.5 * (bmin.z + bmax.z)
    offset = mathutils.Vector((-cx, -cy, -cz))
    for o in top_imported:
        o.location = o.location + offset

    bmin, bmax = _world_bbox(meshes)
    return {
        "root": root,
        "armature": armature,
        "meshes": meshes,
        "objects": imported,
        "bbox_min": bmin,
        "bbox_max": bmax,
    }


def attach_glb_action(
    armature_obj: Any,
    clip_key: str,
    *,
    cyclic: bool = True,
    speed: float = 1.0,
    frame_offset: float = 0.0,
    strip_location: bool = False,
    tripo_dir: Path | None = None,
) -> Any:
    """Import a lightweight animation-only GLB and bind its Action to `armature_obj`."""
    bpy = _bpy()
    tdir = resolve_tripo_dir(tripo_dir)
    fname = TRIPO_ASSETS.get(clip_key, clip_key)
    clip_path = (tdir / fname).resolve()
    if not clip_path.exists():
        raise FileNotFoundError(f"Animation clip GLB missing: {clip_path}")

    before_objs = set(bpy.data.objects)
    before_actions = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(clip_path))
    new_objs = [o for o in bpy.data.objects if o not in before_objs]
    new_actions = [a for a in bpy.data.actions if a not in before_actions]

    action = None
    for a in new_actions:
        if a.fcurves:
            action = a
            break
    if action is None:
        raise RuntimeError(f"No animation action found in {clip_path}")

    # Copy action so each instance can have its own speed/offset
    act_copy = action.copy()
    act_copy.name = f"{armature_obj.name}_{clip_key}"

    if strip_location:
        for fc in list(act_copy.fcurves):
            if fc.data_path.endswith(".location"):
                act_copy.fcurves.remove(fc)

    if abs(speed - 1.0) > 1e-4 or abs(frame_offset) > 1e-4:
        for fc in act_copy.fcurves:
            for kp in fc.keyframe_points:
                kp.co.x = kp.co.x / speed + frame_offset
                kp.handle_left.x = kp.handle_left.x / speed + frame_offset
                kp.handle_right.x = kp.handle_right.x / speed + frame_offset
            fc.update()

    if cyclic:
        for fc in act_copy.fcurves:
            mod = fc.modifiers.new(type="CYCLES")
            mod.mode_before = "REPEAT"
            mod.mode_after = "REPEAT"

    if armature_obj.animation_data is None:
        armature_obj.animation_data_create()
    armature_obj.animation_data.action = act_copy

    # Clean up temporary imported objects from clip GLB
    for o in new_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    return act_copy


# ---------------------------------------------------------------------------
# 4 Automatic 0-Credit Asset Polish Helpers (Step 4-2)
# ---------------------------------------------------------------------------

def apply_mammoth_eyes(asset: dict[str, Any]) -> list[Any]:
    """Add glossy dark-mahogany iris + black pupil spheres cleanly nested in the mammoth eye sockets."""
    bpy = _bpy()
    mathutils = _mathutils()
    arm = asset["armature"]
    bmin, bmax = asset["bbox_min"], asset["bbox_max"]
    height = max(0.1, bmax.z - bmin.z)
    length = max(0.1, bmax.x - bmin.x)
    width = max(0.1, bmax.y - bmin.y)
    cx = 0.5 * (bmin.x + bmax.x)
    cy = 0.5 * (bmin.y + bmax.y)

    head_bone = arm.pose.bones.get("tripo::Head_2") if arm else None
    if head_bone is None and arm:
        for b in arm.pose.bones:
            if "Head" in b.name:
                head_bone = b
                break

    # Glossy dark mahogany/black eye with crisp specular catchlight
    mat_eye = bpy.data.materials.new("Mat_Mammoth_Eye")
    mat_eye.use_nodes = True
    bsdf = mat_eye.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.012, 0.006, 0.003, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.02
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.01

    # Measured mammoth skull eye-socket coordinates in normalized Blender space (+X is forward):
    # Forehead/brow sits around x=+0.175*length, z=0.695*height, lateral y=±0.245*width
    eye_r = 0.015 * height
    eye_x = cx + 0.165 * length
    eye_z = bmin.z + 0.695 * height
    eye_lat = 0.245 * width

    bpy.context.view_layer.update()
    eyes = []
    for side_name, sgn in (("L", 1.0), ("R", -1.0)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=eye_r)
        eye = bpy.context.active_object
        eye.name = f"Mammoth_Eye_{side_name}"
        eye.data.materials.append(mat_eye)
        set_smooth_shading(eye, True)
        world_pos = mathutils.Vector((eye_x, cy + sgn * eye_lat, eye_z))
        eye.location = world_pos
        if arm is not None and head_bone is not None:
            # Use CHILD_OF constraint with exact inverse matrix (zero floating offset!)
            con = eye.constraints.new(type="CHILD_OF")
            con.target = arm
            con.subtarget = head_bone.name
            bpy.context.view_layer.update()
            bone_world = arm.matrix_world @ head_bone.matrix
            con.inverse_matrix = bone_world.inverted()
        else:
            eye.parent = asset["root"]
        eyes.append(eye)
    return eyes


def apply_mirror_gold_visor(asset: dict[str, Any], *, include_dark_visor: bool = False) -> None:
    """Upgrade astronaut Principled BSDF with a pixel-sharp helmet-front x gold-hue mirror visor mask.

    Masks strictly to the front gold glass visor (Generated Z > 0.835 AND Generated X > 0.48
    AND warm gold chroma), leaving the white ceramic helmet, collar, and rear PLSS backpack matte.
    """
    bpy = _bpy()

    for mesh_obj in asset["meshes"]:
        for slot in mesh_obj.material_slots:
            mat = slot.material
            if not mat or not mat.use_nodes:
                continue
            nt = mat.node_tree
            nodes = nt.nodes
            links = nt.links
            bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue

            base_in = bsdf.inputs["Base Color"]
            if not base_in.is_linked:
                continue
            orig_color_socket = base_in.links[0].from_socket

            texcoord = nodes.new("ShaderNodeTexCoord")
            sep_gen = nodes.new("ShaderNodeSeparateXYZ")
            links.new(texcoord.outputs["Generated"], sep_gen.inputs["Vector"])

            # 1. Height mask: strictly helmet glass zone (above neck ring at Z=0.835)
            z_mask = nodes.new("ShaderNodeMapRange")
            z_mask.clamp = True
            z_mask.inputs["From Min"].default_value = 0.835
            z_mask.inputs["From Max"].default_value = 0.860
            links.new(sep_gen.outputs["Z"], z_mask.inputs["Value"])

            # 2. Front-face mask: Tripo astronauts face +X in Blender; exclude rear PLSS backpack (X < 0.48)
            x_mask = nodes.new("ShaderNodeMapRange")
            x_mask.clamp = True
            x_mask.inputs["From Min"].default_value = 0.48
            x_mask.inputs["From Max"].default_value = 0.56
            links.new(sep_gen.outputs["X"], x_mask.inputs["Value"])

            spatial_mask = nodes.new("ShaderNodeMath")
            spatial_mask.operation = "MULTIPLY"
            spatial_mask.use_clamp = True
            links.new(z_mask.outputs["Result"], spatial_mask.inputs[0])
            links.new(x_mask.outputs["Result"], spatial_mask.inputs[1])

            # 3. Color mask: gold/amber visor pixels (High Saturation vs white helmet shell)
            sep_hsv = nodes.new("ShaderNodeSeparateColor")
            sep_hsv.mode = "HSV"
            links.new(orig_color_socket, sep_hsv.inputs["Color"])

            sat_mask = nodes.new("ShaderNodeMapRange")
            sat_mask.clamp = True
            sat_mask.inputs["From Min"].default_value = 0.34
            sat_mask.inputs["From Max"].default_value = 0.52
            links.new(sep_hsv.outputs["Green"], sat_mask.inputs["Value"])

            visor_mask = nodes.new("ShaderNodeMath")
            visor_mask.operation = "MULTIPLY"
            visor_mask.use_clamp = True
            links.new(spatial_mask.outputs["Value"], visor_mask.inputs[0])
            if include_dark_visor:
                dark = nodes.new("ShaderNodeMapRange")
                dark.clamp = True
                dark.inputs["From Min"].default_value = 0.08
                dark.inputs["From Max"].default_value = 0.35
                dark.inputs["To Min"].default_value = 1.0
                dark.inputs["To Max"].default_value = 0.0
                links.new(sep_hsv.outputs["Blue"], dark.inputs["Value"])
                union = nodes.new("ShaderNodeMath")
                union.operation = "MAXIMUM"
                links.new(sat_mask.outputs["Result"], union.inputs[0])
                links.new(dark.outputs["Result"], union.inputs[1])
                links.new(union.outputs["Value"], visor_mask.inputs[1])
            else:
                links.new(sat_mask.outputs["Result"], visor_mask.inputs[1])

            # 4. Mix Base Color -> crisp gold mirror tint on visor
            mix_col = nodes.new("ShaderNodeMix")
            mix_col.data_type = "RGBA"
            mix_col.inputs[7].default_value = (1.0, 0.74, 0.24, 1.0)
            links.new(visor_mask.outputs["Value"], mix_col.inputs[0])
            links.new(orig_color_socket, mix_col.inputs[6])
            links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

            # 5. Metallic -> 1.0 strictly on visor
            met_in = bsdf.inputs["Metallic"]
            orig_met_socket = met_in.links[0].from_socket if met_in.is_linked else None
            mix_met = nodes.new("ShaderNodeMix")
            mix_met.data_type = "FLOAT"
            mix_met.inputs[2].default_value = 0.04
            mix_met.inputs[3].default_value = 1.0
            links.new(visor_mask.outputs["Value"], mix_met.inputs[0])
            if orig_met_socket is not None:
                links.new(orig_met_socket, mix_met.inputs[2])
            links.new(mix_met.outputs[0], met_in)

            # 6. Roughness -> 0.018 mirror finish strictly on visor
            rough_in = bsdf.inputs["Roughness"]
            orig_rough_socket = rough_in.links[0].from_socket if rough_in.is_linked else None
            mix_rough = nodes.new("ShaderNodeMix")
            mix_rough.data_type = "FLOAT"
            mix_rough.inputs[2].default_value = 0.58
            mix_rough.inputs[3].default_value = 0.018
            links.new(visor_mask.outputs["Value"], mix_rough.inputs[0])
            if orig_rough_socket is not None:
                links.new(orig_rough_socket, mix_rough.inputs[2])
            links.new(mix_rough.outputs[0], rough_in)

            if "Coat Weight" in bsdf.inputs:
                links.new(visor_mask.outputs["Value"], bsdf.inputs["Coat Weight"])
                bsdf.inputs["Coat Roughness"].default_value = 0.01


def build_clean_prehistoric_spear(length: float = 2.15, tripo_dir: Path | None = None) -> Any:
    """Build a crisp single-shaft prehistoric spear with carved stone flint tip & rawhide wrap."""
    bpy = _bpy()
    root = bpy.data.objects.new("Spear_Root", None)
    bpy.context.scene.collection.objects.link(root)

    # Hand-carved wooden shaft along +X (length = 2.15m, tip at +X)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.016, depth=length * 0.88, location=(0.0, 0.0, 0.0))
    shaft = bpy.context.active_object
    shaft.name = "Spear_WoodShaft"
    shaft.rotation_euler = (0.0, math.radians(90.0), 0.0)
    set_smooth_shading(shaft, True)

    mat_wood = bpy.data.materials.new("Mat_Spear_Wood")
    mat_wood.use_nodes = True
    nt = mat_wood.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 8.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.14, 0.08, 0.04, 1.0)
    ramp.color_ramp.elements[1].color = (0.32, 0.19, 0.09, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.72
    shaft.data.materials.append(mat_wood)
    shaft.parent = root

    # Rawhide leather lashing collar at tip junction
    tip_base_x = length * 0.44
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.025, depth=0.11, location=(tip_base_x, 0.0, 0.0))
    wrap = bpy.context.active_object
    wrap.name = "Spear_LeatherWrap"
    wrap.rotation_euler = (0.0, math.radians(90.0), 0.0)
    set_smooth_shading(wrap, True)
    mat_wrap = bpy.data.materials.new("Mat_Spear_Wrap")
    mat_wrap.use_nodes = True
    wbsdf = mat_wrap.node_tree.nodes.get("Principled BSDF")
    wbsdf.inputs["Base Color"].default_value = (0.45, 0.30, 0.16, 1.0)
    wbsdf.inputs["Roughness"].default_value = 0.85
    wrap.data.materials.append(mat_wrap)
    wrap.parent = root

    # Knapped obsidian/flint leaf spearhead at +X tip
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.044, radius2=0.002, depth=0.24, location=(tip_base_x + 0.14, 0.0, 0.0))
    blade = bpy.context.active_object
    blade.name = "Spear_FlintTip"
    blade.rotation_euler = (0.0, math.radians(90.0), 0.0)
    blade.scale = (0.45, 1.0, 1.0)  # flattened leaf blade profile!
    mat_flint = bpy.data.materials.new("Mat_Spear_Flint")
    mat_flint.use_nodes = True
    fbsdf = mat_flint.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.12, 0.11, 0.10, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.42
    blade.data.materials.append(mat_flint)
    blade.parent = root

    return {"root": root, "meshes": [shaft, wrap, blade], "armature": None}


def transfer_mars_astronaut_rig(mars_asset: dict[str, Any], donor_apollo_male: dict[str, Any]) -> Any:
    """Transfer Apollo Male's 78-bone Tripo armature & skin weights onto Mars Future astronaut in world space (0 credits)."""
    bpy = _bpy()
    bpy.context.view_layer.update()

    donor_arm = donor_apollo_male["armature"]
    donor_mesh = donor_apollo_male["meshes"][0]
    target_mesh = mars_asset["meshes"][0]

    # Duplicate donor armature cleanly aligned in world space
    new_arm_data = donor_arm.data.copy()
    new_arm_data.name = "Armature_AstroMars_78"
    new_arm = bpy.data.objects.new("Armature_AstroMars", new_arm_data)
    bpy.context.scene.collection.objects.link(new_arm)
    new_arm.matrix_world = donor_arm.matrix_world.copy()
    new_arm.parent = mars_asset["root"]
    new_arm.matrix_parent_inverse = mars_asset["root"].matrix_world.inverted()

    # Create matching vertex groups on target_mesh
    target_mesh.vertex_groups.clear()
    for vg in donor_mesh.vertex_groups:
        target_mesh.vertex_groups.new(name=vg.name)

    # Copy weights deterministically in WORLD SPACE via DATA_TRANSFER modifier!
    bpy.context.view_layer.update()
    dt = target_mesh.modifiers.new(name="TransferWeights", type="DATA_TRANSFER")
    dt.object = donor_mesh
    dt.use_object_transform = True
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"

    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = target_mesh
    target_mesh.select_set(True)
    bpy.ops.object.modifier_apply(modifier=dt.name)

    # Bind Armature modifier preserving world transform
    arm_mod = target_mesh.modifiers.new(name="Armature", type="ARMATURE")
    arm_mod.object = new_arm
    target_mesh.parent = new_arm
    target_mesh.matrix_parent_inverse = new_arm.matrix_world.inverted()

    mars_asset["armature"] = new_arm
    return new_arm


# ---------------------------------------------------------------------------
# World-Space Biped Posing (Immune to Tripo Local Rest Bone-Roll Variance!)
# ---------------------------------------------------------------------------

def pose_tripo_biped(armature_obj: Any, bone_char_euler_deg: dict[str, tuple[float, float, float]]) -> None:
    """Apply clean character-space Euler (deg) rotations to any 78-bone Tripo biped.

    Character axes (independent of root world rotation!):
      +X = Forward, +Y = Left, +Z = Up.
      - Seated thigh forward: (0, -82, 0)
      - Seated calf back:     (0, +82, 0)
      - Left arm down & fwd:  (-52, 0, -42)
      - Right arm down & fwd: (+52, 0, +42)
    Projects delta cleanly into each bone's rest frame, immune to Tripo local bone-roll variance.
    """
    mathutils = _mathutils()
    if armature_obj is None:
        return
    for bname, (rx, ry, rz) in bone_char_euler_deg.items():
        pb = armature_obj.pose.bones.get(bname)
        if pb is None:
            continue
        pb.rotation_mode = "QUATERNION"
        delta_char = mathutils.Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_quaternion()
        bone_rest_char = pb.bone.matrix_local.to_3x3().to_quaternion()
        pb.rotation_quaternion = bone_rest_char.inverted() @ delta_char @ bone_rest_char


# ---------------------------------------------------------------------------
# Shared Celestial & Civ VI Typography Builders
# ---------------------------------------------------------------------------

def build_starfield_world(
    scene: Any,
    *,
    milky_way_strength: float = 0.0,
    star_density: float = 190.0,
    star_size: float = 0.022,
    sky_blend: float = 0.0,
    sky_horizon_color: tuple[float, float, float] = (0.65, 0.80, 0.98),
    sky_zenith_color: tuple[float, float, float] = (0.12, 0.32, 0.72),
    previs_root: Path | None = None,
) -> dict[str, Any]:
    """Configure a velvety deep-space cosmos with multi-scale realistic colored stars and whisper-faint nebula depth."""
    bpy = _bpy()
    world = scene.world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    texcoord = nt.nodes.new("ShaderNodeTexCoord")

    # Whisper-faint cosmic background depth (never sterile flat #000000; rich velvety obsidian-indigo)
    neb_noise = nt.nodes.new("ShaderNodeTexNoise")
    neb_noise.inputs["Scale"].default_value = 2.8
    neb_noise.inputs["Detail"].default_value = 5.0
    neb_noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(texcoord.outputs["Generated"], neb_noise.inputs["Vector"])

    neb_ramp = nt.nodes.new("ShaderNodeValToRGB")
    neb_ramp.color_ramp.elements[0].position = 0.35
    neb_ramp.color_ramp.elements[0].color = (0.0008, 0.0010, 0.0018, 1.0)
    neb_ramp.color_ramp.elements[1].position = 0.78
    neb_ramp.color_ramp.elements[1].color = (0.0045, 0.0042, 0.0068, 1.0)
    nt.links.new(neb_noise.outputs["Fac"], neb_ramp.inputs["Fac"])

    # Layer 1: Rare bright hero gems (natural blackbody color via Voronoi Color!)
    vor_hero = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_hero.inputs["Scale"].default_value = star_density * 0.42
    nt.links.new(texcoord.outputs["Generated"], vor_hero.inputs["Vector"])

    ramp_hero = nt.nodes.new("ShaderNodeValToRGB")
    ramp_hero.color_ramp.elements[0].position = 0.0
    ramp_hero.color_ramp.elements[0].color = (2.35, 2.22, 2.05, 1.0)
    ramp_hero.color_ramp.elements[1].position = star_size * 0.95
    ramp_hero.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor_hero.outputs["Distance"], ramp_hero.inputs["Fac"])

    # Blackbody tint variation (cool icy blue -> warm ivory -> pale amber)
    sep_hero = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vor_hero.outputs["Color"], sep_hero.inputs["Color"])
    tint_hero = nt.nodes.new("ShaderNodeValToRGB")
    tint_hero.color_ramp.elements[0].position = 0.15
    tint_hero.color_ramp.elements[0].color = (0.72, 0.86, 1.0, 1.0)
    e_mid = tint_hero.color_ramp.elements.new(0.55)
    e_mid.color = (1.0, 0.97, 0.92, 1.0)
    tint_hero.color_ramp.elements[2].position = 0.88
    tint_hero.color_ramp.elements[2].color = (1.0, 0.82, 0.58, 1.0)
    nt.links.new(sep_hero.outputs["Red"], tint_hero.inputs["Fac"])

    hero_col = nt.nodes.new("ShaderNodeMix")
    hero_col.data_type = "RGBA"
    hero_col.blend_type = "MULTIPLY"
    hero_col.inputs[0].default_value = 1.0
    nt.links.new(ramp_hero.outputs["Color"], hero_col.inputs[6])
    nt.links.new(tint_hero.outputs["Color"], hero_col.inputs[7])

    # Layer 2: Medium crisp field stars
    vor_mid = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_mid.inputs["Scale"].default_value = star_density * 1.08
    nt.links.new(texcoord.outputs["Generated"], vor_mid.inputs["Vector"])

    ramp_mid = nt.nodes.new("ShaderNodeValToRGB")
    ramp_mid.color_ramp.elements[0].position = 0.0
    ramp_mid.color_ramp.elements[0].color = (1.20, 1.28, 1.45, 1.0)
    ramp_mid.color_ramp.elements[1].position = star_size * 0.85
    ramp_mid.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor_mid.outputs["Distance"], ramp_mid.inputs["Fac"])

    # Layer 3: Ultra-fine distant pinpoint star dust (gives immense cosmic depth)
    vor_dust = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_dust.inputs["Scale"].default_value = star_density * 2.35
    nt.links.new(texcoord.outputs["Generated"], vor_dust.inputs["Vector"])

    ramp_dust = nt.nodes.new("ShaderNodeValToRGB")
    ramp_dust.color_ramp.elements[0].position = 0.0
    ramp_dust.color_ramp.elements[0].color = (0.58, 0.64, 0.78, 1.0)
    ramp_dust.color_ramp.elements[1].position = star_size * 0.78
    ramp_dust.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor_dust.outputs["Distance"], ramp_dust.inputs["Fac"])

    add1 = nt.nodes.new("ShaderNodeMix")
    add1.data_type = "RGBA"
    add1.blend_type = "ADD"
    add1.inputs[0].default_value = 1.0
    nt.links.new(neb_ramp.outputs["Color"], add1.inputs[6])
    nt.links.new(hero_col.outputs[2], add1.inputs[7])

    add2 = nt.nodes.new("ShaderNodeMix")
    add2.data_type = "RGBA"
    add2.blend_type = "ADD"
    add2.inputs[0].default_value = 1.0
    nt.links.new(add1.outputs[2], add2.inputs[6])
    nt.links.new(ramp_mid.outputs["Color"], add2.inputs[7])

    add3 = nt.nodes.new("ShaderNodeMix")
    add3.data_type = "RGBA"
    add3.blend_type = "ADD"
    add3.inputs[0].default_value = 1.0
    nt.links.new(add2.outputs[2], add3.inputs[6])
    nt.links.new(ramp_dust.outputs["Color"], add3.inputs[7])
    space_col_node = add3.outputs[2]

    mw_path = resolve_texture("milky_way", previs_root)
    if mw_path is not None and milky_way_strength > 0.0:
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(mw_path), check_existing=True)
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "ADD"
        mul.inputs[0].default_value = milky_way_strength
        nt.links.new(space_col_node, mul.inputs[6])
        nt.links.new(env.outputs["Color"], mul.inputs[7])
        space_col_node = mul.outputs[2]

    # Sky gradient for day/dusk blend
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(texcoord.outputs["Generated"], sep.inputs["Vector"])
    sky_grad = nt.nodes.new("ShaderNodeMix")
    sky_grad.data_type = "RGBA"
    sky_grad.inputs[6].default_value = (*sky_horizon_color, 1.0)
    sky_grad.inputs[7].default_value = (*sky_zenith_color, 1.0)
    z_clamp = nt.nodes.new("ShaderNodeMapRange")
    z_clamp.clamp = True
    z_clamp.inputs["From Min"].default_value = 0.0
    z_clamp.inputs["From Max"].default_value = 0.65
    nt.links.new(sep.outputs["Z"], z_clamp.inputs["Value"])
    nt.links.new(z_clamp.outputs["Result"], sky_grad.inputs[0])

    mix_world = nt.nodes.new("ShaderNodeMix")
    mix_world.data_type = "RGBA"
    mix_world.inputs[0].default_value = sky_blend
    nt.links.new(space_col_node, mix_world.inputs[6])
    nt.links.new(sky_grad.outputs[2], mix_world.inputs[7])
    nt.links.new(mix_world.outputs[2], bg.inputs["Color"])

    return {"world": world, "mix_sky": mix_world, "sky_grad": sky_grad, "bg": bg}


def build_mars_planet(
    name: str = "Mars",
    location: Sequence[float] = (0.0, 0.0, 0.0),
    radius: float = 12.0,
    sun_dir: tuple[float, float, float] = (0.68, -0.35, 0.64),
    previs_root: Path | None = None,
) -> dict[str, Any]:
    """Create cinema-grade Mars: high-contrast 4K Viking albedo (properly gamma-mapped for dramatic dark basalt
    maria & Valles Marineris), crisp 2K MOLA relief + fine surface micro-bump, and a dedicated translucent 3D
    atmospheric limb halo shell that glows warmly along the sunlit horizon!
    """
    bpy = _bpy()
    mathutils = _mathutils()
    sdir = mathutils.Vector(sun_dir).normalized()

    bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=96, radius=radius, location=location)
    mars = bpy.context.active_object
    mars.name = name
    set_smooth_shading(mars, True)

    mat = bpy.data.materials.new(f"Mat_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")

    painterly_path = resolve_texture("mars_painterly", previs_root)
    albedo_path = painterly_path or resolve_texture("mars_albedo", previs_root)
    if albedo_path:
        tex_col = nodes.new("ShaderNodeTexImage")
        tex_col.image = bpy.data.images.load(str(albedo_path), check_existing=True)
        if painterly_path is not None:
            # Hand-crafted Civ VI oil-painting rust-red Mars albedo (zero white crater-rim embossing,
            # bold dark equatorial Valles Marineris & rich mottled southern-hemisphere brushwork!)
            links.new(tex_col.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            rgb2bw = nodes.new("ShaderNodeRGBToBW")
            links.new(tex_col.outputs["Color"], rgb2bw.inputs["Color"])
            lum_stretch = nodes.new("ShaderNodeMapRange")
            lum_stretch.clamp = True
            lum_stretch.interpolation_type = "SMOOTHSTEP"
            lum_stretch.inputs["From Min"].default_value = 0.045
            lum_stretch.inputs["From Max"].default_value = 0.54
            links.new(rgb2bw.outputs["Val"], lum_stretch.inputs["Value"])
            mars_ramp = nodes.new("ShaderNodeValToRGB")
            mars_ramp.color_ramp.interpolation = "B_SPLINE"
            mars_ramp.color_ramp.elements[0].position = 0.06
            mars_ramp.color_ramp.elements[0].color = (0.11, 0.028, 0.016, 1.0)
            mars_ramp.color_ramp.elements[1].position = 0.99
            mars_ramp.color_ramp.elements[1].color = (0.76, 0.350, 0.185, 1.0)
            links.new(lum_stretch.outputs["Result"], mars_ramp.inputs["Fac"])
            links.new(mars_ramp.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.62, 0.22, 0.09, 1.0)

    # Real NASA MOLA 2K topographic normal map (Strength=0.72 -> crisp real 3D dual-walled Valles Marineris,
    # real eroded Martian craters & rocky highlands lit physically by Sun_SolarKey, ZERO fake synthetic lines!)
    normal_path = resolve_texture("mars_normal", previs_root)
    if normal_path is not None:
        tex_n = nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(str(normal_path), check_existing=True)
        tex_n.image.colorspace_settings.name = "Non-Color"
        nmap = nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.72
        links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    # Velvety matte rocky planetary surface
    bsdf.inputs["Roughness"].default_value = 0.965
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.020

    # Luminous sun-masked golden atmospheric limb strictly on Mars's sunlit 12->4 o'clock edge (matches Storyboard F03/F04!)
    geom = nodes.new("ShaderNodeNewGeometry")
    sun_vec = nodes.new("ShaderNodeCombineXYZ")
    sun_vec.inputs["X"].default_value = sdir.x
    sun_vec.inputs["Y"].default_value = sdir.y
    sun_vec.inputs["Z"].default_value = sdir.z

    ndotl = nodes.new("ShaderNodeVectorMath")
    ndotl.operation = "DOT_PRODUCT"
    links.new(geom.outputs["Normal"], ndotl.inputs[0])
    links.new(sun_vec.outputs["Vector"], ndotl.inputs[1])

    sun_mask = nodes.new("ShaderNodeMapRange")
    sun_mask.clamp = True
    sun_mask.inputs["From Min"].default_value = 0.08
    sun_mask.inputs["From Max"].default_value = 0.80
    links.new(ndotl.outputs["Value"], sun_mask.inputs["Value"])

    lw = nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.30
    rim_pow = nodes.new("ShaderNodeMath")
    rim_pow.operation = "POWER"
    rim_pow.inputs[1].default_value = 4.6
    links.new(lw.outputs["Facing"], rim_pow.inputs[0])

    sun_rim = nodes.new("ShaderNodeMath")
    sun_rim.operation = "MULTIPLY"
    links.new(rim_pow.outputs["Value"], sun_rim.inputs[0])
    links.new(sun_mask.outputs["Result"], sun_rim.inputs[1])

    rim_mix = nodes.new("ShaderNodeMix")
    rim_mix.data_type = "RGBA"
    rim_mix.inputs[6].default_value = (1.0, 0.56, 0.18, 1.0)
    rim_mix.inputs[7].default_value = (1.0, 0.90, 0.58, 1.0)
    rim_mix.inputs[0].default_value = 0.0
    links.new(rim_mix.outputs[2], bsdf.inputs["Emission Color"])

    ign_val = nodes.new("ShaderNodeValue")
    ign_val.name = "IgnitionAmount"
    ign_val.outputs[0].default_value = 0.0

    rim_mul = nodes.new("ShaderNodeMath")
    rim_mul.operation = "MULTIPLY"
    rim_mul.inputs[1].default_value = 4.6
    links.new(sun_rim.outputs["Value"], rim_mul.inputs[0])

    ign_mul = nodes.new("ShaderNodeMath")
    ign_mul.operation = "MULTIPLY"
    ign_mul.inputs[1].default_value = 26.0
    links.new(ign_val.outputs[0], ign_mul.inputs[0])

    em_add = nodes.new("ShaderNodeMath")
    em_add.operation = "ADD"
    links.new(rim_mul.outputs["Value"], em_add.inputs[0])
    links.new(ign_mul.outputs["Value"], em_add.inputs[1])
    links.new(em_add.outputs["Value"], bsdf.inputs["Emission Strength"])
    mars.data.materials.append(mat)

    return {"object": mars, "material": mat, "ignition_node": ign_val, "rim_mix": rim_mix}


def enable_compositor_bloom(
    scene: Any,
    threshold: float = 1.35,
    size: int = 8,
    mix: float = -0.25,
    kuwahara_mix: float = 0.28,
    kuwahara_size: int = 3,
    vignette_strength: float = 0.22,
    preserve_stars_env: bool = False,
) -> None:
    """Build a theatrical Civilization VI-style Blender 4.5 Compositor pipeline:
    1. Subtle Anisotropic Kuwahara painterly filter (softens CG harshness into painterly brushwork)
    2. Dual-stage Cinema Bloom (tight golden halation + wide soft atmospheric glow)
    3. 3-Way Filmic Color Balance (deep velvety shadows, warm terracotta/gold mids & highlights)
    4. Subtle optical lens vignette & delicate film grain (kills sterile raw-CG look)
    Optionally re-injects raw un-denoised Environment pass so 1-2px pinpoint stars stay razor-sharp!
    """
    scene.use_nodes = True
    view_layer = scene.view_layers[0]
    if preserve_stars_env:
        view_layer.use_pass_environment = True

    nt = scene.node_tree
    nt.nodes.clear()
    nodes = nt.nodes
    links = nt.links

    rl = nodes.new("CompositorNodeRLayers")
    cur_socket = rl.outputs["Image"]

    # Optional: restore razor-sharp pinpoint stars from undenoised Environment pass (OIDN eats 1px stars!)
    if preserve_stars_env and "Env" in rl.outputs:
        env_gain = nodes.new("CompositorNodeMixRGB")
        env_gain.blend_type = "ADD"
        env_gain.inputs["Fac"].default_value = 0.85
        links.new(cur_socket, env_gain.inputs[1])
        links.new(rl.outputs["Env"], env_gain.inputs[2])
        cur_socket = env_gain.outputs["Image"]

    # 1. Subtle Anisotropic Kuwahara Painterly Filter (Civ VI oil-paint brushwork while preserving hard edges!)
    if kuwahara_mix > 0.0:
        try:
            kuw = nodes.new("CompositorNodeKuwahara")
            if hasattr(kuw, "variation"):
                kuw.variation = "ANISOTROPIC"
            if hasattr(kuw, "size"):
                kuw.size = kuwahara_size
            elif "Size" in kuw.inputs:
                kuw.inputs["Size"].default_value = float(kuwahara_size)
            if hasattr(kuw, "uniformity"):
                kuw.uniformity = 4
            if hasattr(kuw, "sharpness"):
                kuw.sharpness = 0.72
            if hasattr(kuw, "eccentricity"):
                kuw.eccentricity = 1.4
            links.new(cur_socket, kuw.inputs["Image"])

            mix_kuw = nodes.new("CompositorNodeMixRGB")
            mix_kuw.blend_type = "MIX"
            mix_kuw.inputs["Fac"].default_value = kuwahara_mix
            links.new(cur_socket, mix_kuw.inputs[1])
            links.new(kuw.outputs["Image"], mix_kuw.inputs[2])
            cur_socket = mix_kuw.outputs["Image"]
        except Exception as exc:
            print(f"[WARN] CompositorNodeKuwahara skipped: {exc}")

    # 2a. Tight Golden Cinema Halation Glow
    glare_tight = nodes.new("CompositorNodeGlare")
    glare_tight.glare_type = "FOG_GLOW"
    glare_tight.quality = "HIGH"
    glare_tight.threshold = threshold
    glare_tight.size = max(5, size - 2)
    glare_tight.mix = mix
    links.new(cur_socket, glare_tight.inputs["Image"])

    # 2b. Wide Soft Atmospheric Corona Bloom
    glare_wide = nodes.new("CompositorNodeGlare")
    glare_wide.glare_type = "FOG_GLOW"
    glare_wide.quality = "HIGH"
    glare_wide.threshold = threshold * 1.15
    glare_wide.size = min(9, size + 1)
    glare_wide.mix = min(-0.45, mix - 0.25)
    links.new(glare_tight.outputs["Image"], glare_wide.inputs["Image"])
    cur_socket = glare_wide.outputs["Image"]

    # 3. 3-Way Filmic Color Balance (Lift/Gamma/Gain — Civ VI chiaroscuro warmth + deep navy-charcoal blacks)
    cb = nodes.new("CompositorNodeColorBalance")
    cb.correction_method = "LIFT_GAMMA_GAIN"
    cb.lift = (0.985, 0.990, 1.015)   # velvety cool-navy shadow tint
    cb.gamma = (1.02, 1.00, 0.975)    # lush warm painterly midtones
    cb.gain = (1.04, 1.01, 0.95)      # golden-champagne highlights
    links.new(cur_socket, cb.inputs["Image"])
    cur_socket = cb.outputs["Image"]

    # 4. Subtle optical lens dispersion (tiny chromatic edge gives authentic 35mm cinema optics)
    # Note: EllipseMask vignette intentionally omitted in Blender 4.5 to prevent unblurred central oval artifacts.
    try:
        lens = nodes.new("CompositorNodeLensdist")
        if hasattr(lens, "use_fit"):
            lens.use_fit = True
        elif "Fit" in lens.inputs:
            lens.inputs["Fit"].default_value = True
        for k in ("Distortion", "Distort"):
            if k in lens.inputs:
                lens.inputs[k].default_value = -0.003
                break
        if "Dispersion" in lens.inputs:
            lens.inputs["Dispersion"].default_value = 0.0014
        links.new(cur_socket, lens.inputs["Image"])
        cur_socket = lens.outputs["Image"]
    except Exception as exc:
        print(f"[WARN] Lensdist skipped: {exc}")

    comp = nodes.new("CompositorNodeComposite")
    links.new(cur_socket, comp.inputs["Image"])


def build_moon_planet(
    name: str = "Moon",
    location: Sequence[float] = (0.0, 0.0, 0.0),
    radius: float = 10.0,
    emission_strength: float = 0.55,
    previs_root: Path | None = None,
) -> Any:
    """Create a 100% spherical, cratered silver Moon with procedural maria & micro-craters (zero black borders!)."""
    bpy = _bpy()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64, radius=radius, location=location)
    moon = bpy.context.active_object
    moon.name = name
    set_smooth_shading(moon, True)

    mat = bpy.data.materials.new(f"Mat_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")

    tc = nodes.new("ShaderNodeTexCoord")

    # Large dark lunar maria (seas)
    maria_noise = nodes.new("ShaderNodeTexNoise")
    maria_noise.inputs["Scale"].default_value = 2.6
    maria_noise.inputs["Detail"].default_value = 8.0
    maria_noise.inputs["Roughness"].default_value = 0.62
    links.new(tc.outputs["Object"], maria_noise.inputs["Vector"])

    maria_ramp = nodes.new("ShaderNodeValToRGB")
    maria_ramp.color_ramp.elements[0].position = 0.34
    maria_ramp.color_ramp.elements[0].color = (0.28, 0.30, 0.33, 1.0)
    maria_ramp.color_ramp.elements[1].position = 0.66
    maria_ramp.color_ramp.elements[1].color = (0.78, 0.80, 0.84, 1.0)
    links.new(maria_noise.outputs["Fac"], maria_ramp.inputs["Fac"])

    # Medium & small Voronoi craters
    crater_med = nodes.new("ShaderNodeTexVoronoi")
    crater_med.inputs["Scale"].default_value = 9.0
    links.new(tc.outputs["Object"], crater_med.inputs["Vector"])

    crater_fine = nodes.new("ShaderNodeTexVoronoi")
    crater_fine.inputs["Scale"].default_value = 26.0
    links.new(tc.outputs["Object"], crater_fine.inputs["Vector"])

    # Combine crater heights for crisp relief bump
    c_mix = nodes.new("ShaderNodeMix")
    c_mix.data_type = "FLOAT"
    c_mix.inputs[0].default_value = 0.38
    links.new(crater_med.outputs["Distance"], c_mix.inputs[2])
    links.new(crater_fine.outputs["Distance"], c_mix.inputs[3])

    # Subtle crater rim brightening
    col_mix = nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.blend_type = "OVERLAY"
    col_mix.inputs[0].default_value = 0.28
    links.new(maria_ramp.outputs["Color"], col_mix.inputs[6])
    links.new(c_mix.outputs[0], col_mix.inputs[7])

    links.new(col_mix.outputs[2], bsdf.inputs["Base Color"])
    links.new(col_mix.outputs[2], bsdf.inputs["Emission Color"])
    bsdf.inputs["Roughness"].default_value = 0.94
    bsdf.inputs["Emission Strength"].default_value = emission_strength

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.35
    links.new(c_mix.outputs[0], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    moon.data.materials.append(mat)
    return moon


def build_earth_planet(
    name: str = "Earth",
    location: Sequence[float] = (0.0, 0.0, 0.0),
    radius: float = 30.0,
    previs_root: Path | None = None,
) -> Any:
    bpy = _bpy()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64, radius=radius, location=location)
    earth = bpy.context.active_object
    earth.name = name
    set_smooth_shading(earth, True)

    mat = bpy.data.materials.new(f"Mat_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")

    day_p = resolve_texture("earth_day", previs_root)
    cloud_p = resolve_texture("earth_clouds", previs_root)
    if day_p:
        tex_day = nt.nodes.new("ShaderNodeTexImage")
        tex_day.image = bpy.data.images.load(str(day_p), check_existing=True)
        col_out = tex_day.outputs["Color"]
        if cloud_p:
            tex_c = nt.nodes.new("ShaderNodeTexImage")
            tex_c.image = bpy.data.images.load(str(cloud_p), check_existing=True)
            mix_c = nt.nodes.new("ShaderNodeMix")
            mix_c.data_type = "RGBA"
            mix_c.blend_type = "SCREEN"
            mix_c.inputs[0].default_value = 0.75
            nt.links.new(col_out, mix_c.inputs[6])
            nt.links.new(tex_c.outputs["Color"], mix_c.inputs[7])
            col_out = mix_c.outputs[2]
        nt.links.new(col_out, bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.12, 0.34, 0.72, 1.0)

    bsdf.inputs["Roughness"].default_value = 0.55
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.30
    bsdf.inputs["Emission Color"].default_value = (0.28, 0.62, 1.0, 1.0)
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 1.6
    nt.links.new(lw.outputs["Facing"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], bsdf.inputs["Emission Strength"])

    earth.data.materials.append(mat)
    return earth


def _find_classical_serif_font() -> Path | None:
    """Locate an installed classical serif TTF font (EB Garamond / Liberation Serif / DejaVu Serif)."""
    candidates = [
        "/usr/share/fonts/truetype/ebgaramond/EBGaramond12-Regular.ttf",
        "/usr/share/fonts/truetype/ebgaramond/EBGaramond-Regular.ttf",
        "/usr/share/fonts/opentype/ebgaramond/EBGaramond12-Regular.otf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSerif-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/System/Library/Fonts/Supplemental/Baskerville.ttc",
        "/System/Library/Fonts/Supplemental/Georgia.ttf",
    ]
    for c in candidates:
        p = Path(c)
        if p.exists():
            return p
    for root in (Path("/usr/share/fonts"), Path("/content/v4_env_cache/fonts")):
        if root.exists():
            for pat in ("*EBGaramond*Regular*.*", "*LiberationSerif-Regular.*", "*DejaVuSerif.ttf"):
                matches = list(root.rglob(pat))
                if matches:
                    return matches[0]
    return None


def build_title_overlay(
    camera_obj: Any,
    text: str = "Dear Mars",
    distance: float = 5.0,
    scale: float = 0.44,
) -> dict[str, Any]:
    """Create refined Civ VI classical champagne-ivory serif 'Dear Mars' title with crisp dark drop-shadow."""
    bpy = _bpy()
    bpy.ops.object.text_add(location=(0.0, 0.0, -distance))
    txt = bpy.context.active_object
    txt.name = "Title_DearMars"
    txt.data.body = text
    txt.data.align_x = "CENTER"
    txt.data.align_y = "CENTER"
    txt.data.space_character = 1.06
    txt.data.extrude = 0.002
    txt.data.bevel_depth = 0.0008
    txt.scale = (scale, scale, scale)
    txt.parent = camera_obj
    if hasattr(txt, "visible_shadow"):
        txt.visible_shadow = False

    loaded_font = None
    serif = _find_classical_serif_font()
    if serif is not None:
        try:
            loaded_font = bpy.data.fonts.load(str(serif), check_existing=True)
            txt.data.font = loaded_font
            print(f"[FONT] Loaded classical serif font: {serif.name}")
        except Exception as exc:
            print(f"[WARN] Could not load serif font {serif}: {exc}")

    # Emission Strength 1.08 stays BELOW bloom threshold (1.35) so serif strokes stay razor-sharp & refined!
    mat = bpy.data.materials.new("Mat_Title_DearMars")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.905, 0.74, 1.0)
    em.inputs["Strength"].default_value = 1.08
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.0
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    txt.data.materials.append(mat)

    # Soft multi-layer feathered dark-umber atmospheric drop-shadow (ZERO hard offset outline edge!)
    mat_sh = bpy.data.materials.new("Mat_Title_DearMars_Shadow")
    mat_sh.use_nodes = True
    snt = mat_sh.node_tree
    snt.nodes.clear()
    sout = snt.nodes.new("ShaderNodeOutputMaterial")
    sem = snt.nodes.new("ShaderNodeEmission")
    sem.inputs["Color"].default_value = (0.04, 0.010, 0.004, 1.0)
    sem.inputs["Strength"].default_value = 1.0
    strans = snt.nodes.new("ShaderNodeBsdfTransparent")
    smix = snt.nodes.new("ShaderNodeMixShader")
    smix.inputs["Fac"].default_value = 0.0
    snt.links.new(strans.outputs["BSDF"], smix.inputs[1])
    snt.links.new(sem.outputs["Emission"], smix.inputs[2])
    snt.links.new(smix.outputs["Shader"], sout.inputs["Surface"])

    # 3 concentric micro-feathered shadow layers sharing one alpha socket -> true soft Gaussian-like halo!
    shadow_layers = []
    for idx, (ox, oy, oz, bev) in enumerate((
        (0.006, -0.008, -0.030, 0.010),
        (0.011, -0.014, -0.042, 0.022),
        (0.016, -0.020, -0.054, 0.036),
    )):
        bpy.ops.object.text_add(location=(ox, oy, oz))
        sh = bpy.context.active_object
        sh.name = f"Title_DearMars_Shadow_{idx}"
        sh.data.body = text
        sh.data.align_x = "CENTER"
        sh.data.align_y = "CENTER"
        sh.data.space_character = 1.06
        sh.data.extrude = 0.001
        sh.data.bevel_depth = bev
        if loaded_font is not None:
            sh.data.font = loaded_font
        sh.parent = txt
        if hasattr(sh, "visible_shadow"):
            sh.visible_shadow = False
        sh.data.materials.append(mat_sh)
        shadow_layers.append(sh)

    return {"object": txt, "shadow": shadow_layers[0], "shadows": shadow_layers, "alpha_socket": mix.inputs["Fac"], "shadow_alpha_socket": smix.inputs["Fac"]}
