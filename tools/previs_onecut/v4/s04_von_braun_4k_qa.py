#!/usr/bin/env python3
"""Compare legacy 2K vs Tripo 4K PBR char_von_braun in Frame 15 & 16 workshop staging.

Uses world-space bone alignment and 2-bone analytic IK so the engineer is properly
seated at the drafting desk, leaning forward with left hand steadying the brass ruler
and right hand drafting with a pencil on the Saturn V blueprint (matching Frame 15 & 16).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path
from typing import Any

V4_DIR = Path(__file__).resolve().parent
PREVIS_ROOT = V4_DIR.parent
for p in (str(PREVIS_ROOT), str(PREVIS_ROOT.parent.parent)):
    if p not in sys.path:
        sys.path.insert(0, p)

from v4.blender_common import (  # noqa: E402
    add_light,
    aim_camera,
    create_camera,
    load_tripo_asset,
    reset_scene,
)
from v4.spec import resolve_texture  # noqa: E402


def _inspect_asset(asset: dict[str, Any], label: str) -> dict[str, Any]:
    info: dict[str, Any] = {
        "label": label,
        "bones": len(asset["armature"].data.bones) if asset["armature"] else 0,
        "meshes": [],
    }
    for m in asset["meshes"]:
        if m.name.startswith("Icosphere"):
            continue
        pos_h = hashlib.sha256()
        pos_buf = bytearray()
        for v in m.data.vertices:
            pos_buf.extend(struct.pack("<fff", float(v.co.x), float(v.co.y), float(v.co.z)))
        pos_h.update(pos_buf)
        pos_sha = pos_h.hexdigest()

        wt_h = hashlib.sha256()
        wt_buf = bytearray()
        for v in m.data.vertices:
            items = sorted((g.group, round(float(g.weight), 5)) for g in v.groups if g.weight > 1e-6)
            wt_buf.extend(struct.pack("<I", len(items)))
            for gi, gw in items:
                wt_buf.extend(struct.pack("<If", gi, gw))
        wt_h.update(wt_buf)
        weight_sha = wt_h.hexdigest()

        uv_sha = None
        if m.data.uv_layers:
            uv_data = m.data.uv_layers[0].data
            h = hashlib.sha256()
            buf = bytearray()
            for loop_uv in uv_data:
                buf.extend(struct.pack("<ff", float(loop_uv.uv.x), float(loop_uv.uv.y)))
            h.update(buf)
            uv_sha = h.hexdigest()
        unweighted = sum(1 for v in m.data.vertices if len(v.groups) == 0)
        mesh_rec: dict[str, Any] = {
            "name": m.name,
            "verts": len(m.data.vertices),
            "polys": len(m.data.polygons),
            "unweighted_verts": unweighted,
            "pos_sha256": pos_sha,
            "weight_sha256": weight_sha,
            "uv_layers": [uv.name for uv in m.data.uv_layers],
            "uv_sha256": uv_sha,
            "materials": [],
        }
        for mat in m.data.materials:
            if not mat or not mat.use_nodes:
                continue
            mat_rec: dict[str, Any] = {"name": mat.name, "textures": []}
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                mat_rec["base_color_linked"] = bsdf.inputs["Base Color"].is_linked
                mat_rec["roughness_linked"] = bsdf.inputs["Roughness"].is_linked
                mat_rec["metallic_linked"] = bsdf.inputs["Metallic"].is_linked
                mat_rec["normal_linked"] = bsdf.inputs["Normal"].is_linked
            for node in nt.nodes:
                if node.type == "TEX_IMAGE" and node.image is not None:
                    img = node.image
                    mat_rec["textures"].append({
                        "node": node.name,
                        "image": img.name,
                        "size": [int(img.size[0]), int(img.size[1])],
                        "colorspace": img.colorspace_settings.name,
                        "packed": img.packed_file is not None,
                    })
            mesh_rec["materials"].append(mat_rec)
        info["meshes"].append(mesh_rec)
    print(f"[INSPECT {label}] {json.dumps(info, ensure_ascii=False)}", flush=True)
    return info


def _solid_mat(bpy: Any, name: str, color: tuple[float, float, float], roughness: float = 0.65, metallic: float = 0.0) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def _world_delta_bone(arm: Any, bone_name: str, world_rot_quat: Any) -> None:
    """Apply a world-space incremental rotation quaternion to a pose bone."""
    import bpy  # type: ignore[import-not-found]
    pb = arm.pose.bones.get(bone_name)
    if pb is None:
        return
    bpy.context.view_layer.update()
    pb.rotation_mode = "QUATERNION"
    # Current bone world orientation
    cur_world_q = (arm.matrix_world @ pb.matrix).to_3x3().normalized().to_quaternion()
    # Convert world delta into bone-local space: R_new = R_cur * (R_cur^-1 * delta * R_cur)
    local_delta = cur_world_q.inverted() @ world_rot_quat @ cur_world_q
    pb.rotation_quaternion = pb.rotation_quaternion @ local_delta
    bpy.context.view_layer.update()


def _aim_bone_world(arm: Any, bone_name: str, target_world: Any, *, child_name: str | None = None) -> None:
    """Rotate a bone so its head->tail (or head->child_head) direction points to target_world."""
    import bpy  # type: ignore[import-not-found]
    pb = arm.pose.bones.get(bone_name)
    if pb is None:
        return
    bpy.context.view_layer.update()
    head_w = arm.matrix_world @ pb.head
    if child_name and child_name in arm.pose.bones:
        tip_w = arm.matrix_world @ arm.pose.bones[child_name].head
    else:
        tip_w = arm.matrix_world @ pb.tail
    cur_dir = (tip_w - head_w).normalized()
    want_dir = (target_world - head_w).normalized()
    if cur_dir.length < 1e-5 or want_dir.length < 1e-5:
        return
    delta_w = cur_dir.rotation_difference(want_dir)
    _world_delta_bone(arm, bone_name, delta_w)


def _solve_2bone_ik_world(arm: Any, upper_name: str, lower_name: str, hand_name: str, target_world: Any, pole_world: Any) -> None:
    """Clean analytic 2-bone IK in world space for arms/legs."""
    import bpy  # type: ignore[import-not-found]
    bpy.context.view_layer.update()
    u_pb = arm.pose.bones[upper_name]
    l_pb = arm.pose.bones[lower_name]
    h_pb = arm.pose.bones[hand_name]
    p0 = arm.matrix_world @ u_pb.head
    p1 = arm.matrix_world @ l_pb.head
    p2 = arm.matrix_world @ h_pb.head
    len1 = (p1 - p0).length
    len2 = (p2 - p1).length
    to_t = target_world - p0
    dist = max(abs(len1 - len2) + 0.01, min(to_t.length, len1 + len2 - 0.01))
    axis = to_t.normalized()
    pole_vec = pole_world - p0
    bend_dir = pole_vec - axis * pole_vec.dot(axis)
    if bend_dir.length < 1e-5:
        bend_dir = (p1 - p0) - axis * (p1 - p0).dot(axis)
    bend_dir.normalize()
    along = (len1 * len1 - len2 * len2 + dist * dist) / (2.0 * dist)
    perp = math.sqrt(max(0.0, len1 * len1 - along * along))
    elbow_w = p0 + axis * along + bend_dir * perp
    _aim_bone_world(arm, upper_name, elbow_w, child_name=lower_name)
    _aim_bone_world(arm, lower_name, target_world, child_name=hand_name)


def _build_drafting_stage(bpy: Any, tripo_dir: Path, previs_root: Path) -> dict[str, Any]:
    scene = bpy.context.scene
    wnt = scene.world.node_tree
    wnt.nodes.clear()
    out = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.010, 0.028, 0.068, 1.0)
    bg.inputs["Strength"].default_value = 0.40
    wnt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    mat_wood_dark = _solid_mat(bpy, "Mat_QA_WoodDark", (0.055, 0.026, 0.012), roughness=0.45)
    mat_desk = _solid_mat(bpy, "Mat_QA_Desk", (0.095, 0.044, 0.018), roughness=0.34)
    mat_brass = _solid_mat(bpy, "Mat_QA_Brass", (0.78, 0.56, 0.22), roughness=0.26, metallic=0.92)
    mat_pencil = _solid_mat(bpy, "Mat_QA_Pencil", (0.86, 0.56, 0.14), roughness=0.42)

    for wname, loc, scl in (
        ("Wall_Left", (-2.6, 1.85, 1.8), (1.45, 0.12, 1.8)),
        ("Wall_Right", (2.6, 1.85, 1.8), (1.45, 0.12, 1.8)),
        ("Wall_Below", (0.0, 1.85, 0.48), (1.3, 0.12, 0.48)),
        ("Wall_Above", (0.0, 1.85, 2.95), (1.3, 0.12, 0.55)),
        ("Floor_Wood", (0.0, 0.0, 0.0), (4.5, 4.0, 0.05)),
        ("Win_Sill", (0.0, 1.80, 0.96), (1.35, 0.16, 0.04)),
        ("Win_MullionL", (-0.58, 1.82, 1.70), (0.045, 0.06, 0.74)),
        ("Win_MullionR", (0.58, 1.82, 1.70), (0.045, 0.06, 0.74)),
    ):
        bpy.ops.mesh.primitive_cube_add(size=2.0, location=loc)
        o = bpy.context.active_object
        o.name = wname
        o.scale = scl
        o.data.materials.append(mat_wood_dark)

    # Drafting desk (top surface at Z = 0.75, right edge at X = +0.46 so seated engineer sits outside at X = +0.74!)
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(-0.34, 0.52, 0.72))
    desk = bpy.context.active_object
    desk.name = "Drafting_Desk"
    desk.scale = (0.80, 0.52, 0.03)
    desk.data.materials.append(mat_desk)

    # Monochrome Saturn V Blueprint sheet centered nicely in front of engineer
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(-0.02, 0.50, 0.753))
    bp = bpy.context.active_object
    bp.name = "Blueprint_Sheet"
    bp.scale = (0.74, 0.50, 1.0)
    mat_bp = bpy.data.materials.new("Mat_QA_Blueprint")
    mat_bp.use_nodes = True
    nt = mat_bp.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bp_path = resolve_texture("blueprint_2d", previs_root)
    if bp_path:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(bp_path), check_existing=True)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.88, 0.82, 0.70, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    bp.data.materials.append(mat_bp)

    # Brass drafting ruler on right side of blueprint
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.20, 0.44, 0.757))
    ruler = bpy.context.active_object
    ruler.scale = (0.042, 0.34, 0.004)
    ruler.rotation_euler = (0.0, 0.0, math.radians(-16.0))
    ruler.data.materials.append(mat_brass)

    # Wooden drafting pencil held by right hand touching ruler edge
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.0045, depth=0.17, location=(0.22, 0.54, 0.815))
    pencil = bpy.context.active_object
    pencil.rotation_euler = (math.radians(-22.0), math.radians(34.0), math.radians(-10.0))
    pencil.data.materials.append(mat_pencil)

    # Props
    for key, name, h, loc, rotz in (
        ("bankers_lamp", "QA_Lamp", 0.38, (-0.72, 0.62, 0.75), -25.0),
        ("workshop_books", "QA_Books", 0.13, (0.16, 0.86, 0.75), 14.0),
        ("workshop_chair", "QA_Chair", 0.90, (0.86, 0.50, 0.0), -90.0),
    ):
        try:
            asset = load_tripo_asset(key, name=name, target_height=h, tripo_dir=tripo_dir)
            asset["root"].location = loc
            asset["root"].rotation_euler = (0.0, 0.0, math.radians(rotz))
        except FileNotFoundError:
            pass

    # Warm amber banker's lamp key (warm directional pool, never blowing out skin!) + cool blue moonlight window rim
    add_light("Key_BankersLamp", "AREA", (-0.54, 0.44, 1.06), energy=22.0, color=(1.0, 0.62, 0.24), target=(0.45, 0.48, 1.02), size=0.34)
    add_light("Fill_DeskBounce", "AREA", (0.04, 0.46, 0.84), energy=7.5, color=(1.0, 0.72, 0.38), target=(0.50, 0.50, 1.14), size=0.60)
    add_light("Rim_WindowMoon", "AREA", (0.0, 2.25, 1.95), energy=85.0, color=(0.48, 0.74, 1.0), target=(0.60, 0.50, 1.24), size=1.40)
    add_light("Rim_HairEdge", "SPOT", (0.20, 1.65, 1.88), energy=42.0, color=(0.72, 0.88, 1.0), target=(0.56, 0.50, 1.26), size=0.25)
    return {"desk": desk, "bp": bp, "ruler": ruler, "pencil": pencil}


def _normalize_skinned_height(bpy: Any, eng: dict[str, Any], target_height: float = 1.78) -> None:
    """Scale character strictly from its skinned body mesh (ignoring glTF Icosphere bone shapes)."""
    from mathutils import Vector  # type: ignore[import-not-found]

    for obj in list(eng["meshes"]):
        if obj.name.startswith("Icosphere"):
            obj.hide_render = True
            obj.hide_viewport = True

    body_meshes = [o for o in eng["meshes"] if not o.name.startswith("Icosphere")]
    bpy.context.view_layer.update()
    zs = []
    xs = []
    ys = []
    for o in body_meshes:
        for corner in o.bound_box:
            wc = o.matrix_world @ Vector(corner)
            xs.append(wc.x)
            ys.append(wc.y)
            zs.append(wc.z)
    cur_h = max(zs) - min(zs)
    if cur_h > 1e-4:
        s = target_height / cur_h
        eng["root"].scale = tuple(c * s for c in eng["root"].scale)
        bpy.context.view_layer.update()
        zs = [(o.matrix_world @ Vector(c)).z for o in body_meshes for c in o.bound_box]
        eng["root"].location.z -= min(zs)
        bpy.context.view_layer.update()
        print(f"[SCALE] body_h {cur_h:.3f} -> {target_height:.3f} (scale factor {s:.3f})", flush=True)


def _pose_engineer_seated_drafting(bpy: Any, eng: dict[str, Any]) -> dict[str, Any]:
    """Seat 1.78m engineer in chair on right side (facing -X toward desk) and pose hands onto blueprint."""
    from mathutils import Quaternion, Vector  # type: ignore[import-not-found]

    arm = eng["armature"]
    _normalize_skinned_height(bpy, eng, 1.78)

    # Place engineer facing -X (Tripo +X forward -> rotate 180 deg around Z)
    eng["root"].rotation_euler = (0.0, 0.0, math.radians(180.0))
    eng["root"].location = (0.76, 0.50, 0.0)
    bpy.context.view_layer.update()

    hip_pb = arm.pose.bones.get("L_Thigh") or arm.pose.bones.get("Pelvis")
    head_pb = arm.pose.bones.get("Head")
    hip_z0 = (arm.matrix_world @ hip_pb.head).z
    head_z0 = (arm.matrix_world @ head_pb.head).z
    print(f"[POSE] True 1.78m standing hip_z={hip_z0:.3f} head_z={head_z0:.3f} torso_h={head_z0 - hip_z0:.3f}", flush=True)
    # Seat hips at Z = 0.54 (chair seat), putting standing Head at ~1.22 -> leaning forward Head at ~1.14 above Z=0.75 desk
    eng["root"].location.z += (0.54 - hip_z0)
    bpy.context.view_layer.update()

    pitch_fwd = lambda deg: Quaternion(Vector((0.0, 1.0, 0.0)), math.radians(-deg))

    # Seat legs cleanly underneath the desk
    _solve_2bone_ik_world(arm, "L_Thigh", "L_Calf", "L_Foot", Vector((0.40, 0.38, 0.06)), Vector((0.32, 0.36, 0.54)))
    _solve_2bone_ik_world(arm, "R_Thigh", "R_Calf", "R_Foot", Vector((0.40, 0.62, 0.06)), Vector((0.32, 0.64, 0.54)))

    # Lean torso forward over the drafting desk & tilt head down looking at blueprint (matches Frame 15!)
    _world_delta_bone(arm, "Spine01", pitch_fwd(18.0))
    _world_delta_bone(arm, "Spine02", pitch_fwd(16.0))
    _world_delta_bone(arm, "Neck", pitch_fwd(10.0))
    _world_delta_bone(arm, "Head", pitch_fwd(16.0))

    # Left arm (closer to camera at -Y side!): forearm resting on desk, left hand pressing brass ruler on blueprint
    _solve_2bone_ik_world(
        arm, "L_Upperarm", "L_Forearm", "L_Hand",
        target_world=Vector((0.28, 0.34, 0.795)),
        pole_world=Vector((0.64, 0.02, 0.88)),
    )
    # Right arm (farther +Y side): reaching forward to hold pencil against ruler on blueprint
    _solve_2bone_ik_world(
        arm, "R_Upperarm", "R_Forearm", "R_Hand",
        target_world=Vector((0.25, 0.54, 0.805)),
        pole_world=Vector((0.62, 0.94, 0.90)),
    )
    for finger in ("Index", "Mid", "Ring", "Pinky"):
        for seg in (1, 2):
            _world_delta_bone(arm, f"R_{finger}{seg}", Quaternion(Vector((0.0, 1.0, 0.0)), math.radians(28.0)))

    bpy.context.view_layer.update()
    head_w = arm.matrix_world @ arm.pose.bones["Head"].head
    lhand_w = arm.matrix_world @ arm.pose.bones["L_Hand"].head
    rhand_w = arm.matrix_world @ arm.pose.bones["R_Hand"].head
    print(f"[POSE] Head={tuple(round(c,3) for c in head_w)} L_Hand={tuple(round(c,3) for c in lhand_w)} R_Hand={tuple(round(c,3) for c in rhand_w)}", flush=True)
    return {"head": head_w, "lhand": lhand_w, "rhand": rhand_w}


def _calibrate_scene4_character_shader(bpy: Any, eng: dict[str, Any]) -> None:
    """Apply clean Scene 4 closeup shader polish equally to legacy & 4K variants:
    - Soften normal map strength (0.50) to prevent harsh micro-facet striping under warm raking lamp light
    - Clamp minimum roughness (0.46) to remove synthetic waxy/plastic sheen on skin & cotton shirt
    - Add subtle warm subsurface scattering (0.05) + gentle fabric sheen (0.22)
    """
    for obj in eng["meshes"]:
        if obj.name.startswith("Icosphere"):
            continue
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes:
                continue
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            # Soften normal map strength
            for node in nt.nodes:
                if node.type == "NORMAL_MAP":
                    node.inputs["Strength"].default_value = 0.50
            # Floor roughness smoothly at 0.46 so skin & linen shirt never look glossy/waxy
            r_in = bsdf.inputs["Roughness"]
            if r_in.is_linked:
                src = r_in.links[0].from_socket
                nt.links.remove(r_in.links[0])
                mx = nt.nodes.new("ShaderNodeMath")
                mx.operation = "MAXIMUM"
                mx.inputs[1].default_value = 0.46
                nt.links.new(src, mx.inputs[0])
                nt.links.new(mx.outputs[0], r_in)
            else:
                r_in.default_value = max(float(r_in.default_value), 0.46)
            # Subtle lifelike SSS + matte wool/linen sheen
            if "Subsurface Weight" in bsdf.inputs:
                bsdf.inputs["Subsurface Weight"].default_value = 0.05
            if "Subsurface Scale" in bsdf.inputs:
                bsdf.inputs["Subsurface Scale"].default_value = 0.012
            if "Sheen Weight" in bsdf.inputs:
                bsdf.inputs["Sheen Weight"].default_value = 0.22
            if "Sheen Roughness" in bsdf.inputs:
                bsdf.inputs["Sheen Roughness"].default_value = 0.65


def _render_variant(glb_name: str, tag: str, tripo_dir: Path, out_dir: Path) -> dict[str, Any]:
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]

    scene = reset_scene("previs_24fps")
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.cycles.samples = 48
    scene.cycles.adaptive_threshold = 0.015
    scene.view_settings.exposure = -0.15

    stage_objs = _build_drafting_stage(bpy, tripo_dir, PREVIS_ROOT)
    eng = load_tripo_asset(glb_name, name=f"Engineer_{tag}", target_height=None, ground_z=False, center_xy=True, tripo_dir=tripo_dir)
    pts = _pose_engineer_seated_drafting(bpy, eng)
    _calibrate_scene4_character_shader(bpy, eng)
    report = _inspect_asset(eng, tag)

    head = pts["head"]
    lhand = pts["lhand"]
    rhand = pts["rhand"]
    # Seat pencil cleanly into the curled right fingers touching the blueprint!
    pencil = stage_objs["pencil"]
    pencil.location = rhand + Vector((-0.045, -0.025, 0.015))
    pencil.rotation_euler = (math.radians(-18.0), math.radians(38.0), math.radians(-14.0))

    cam = create_camera("Cam_QA", lens=40.0)

    # 1. Frame 15 equivalent: drafting medium-closeup (face/hair/vest/sleeves/both hands/blueprint/lamp)
    aim_camera(cam, (-0.06, -0.78, 1.18), (0.18, 0.48, 0.98), lens=32.0)
    scene.render.filepath = str(out_dir / f"f15_{tag}.png")
    bpy.ops.render.render(write_still=True)

    # 2. Frame 16 equivalent: rising 45deg over-left-shoulder view
    aim_camera(cam, (0.94, -0.32, 1.72), (0.04, 0.50, 0.84), lens=32.0)
    scene.render.filepath = str(out_dir / f"f16_{tag}.png")
    bpy.ops.render.render(write_still=True)

    # 3. Tight face + eyes + hair + collar/tie/vest closeup
    aim_camera(cam, (head.x - 0.50, head.y - 0.52, head.z + 0.04), (head.x - 0.02, head.y, head.z + 0.04), lens=65.0)
    scene.render.filepath = str(out_dir / f"closeup_face_{tag}.png")
    bpy.ops.render.render(write_still=True)

    # 4. Tight hands + rolled shirt sleeve + vest + blueprint closeup
    mid_h = (lhand + rhand) * 0.5
    aim_camera(cam, (mid_h.x - 0.34, mid_h.y - 0.58, mid_h.z + 0.34), (mid_h.x + 0.12, mid_h.y, mid_h.z + 0.04), lens=50.0)
    scene.render.filepath = str(out_dir / f"closeup_hands_{tag}.png")
    bpy.ops.render.render(write_still=True)

    # 5. Deep elbow/wrist/finger rig deformation check (tight on bent left forearm + vest + right pencil grip)
    aim_camera(cam, (lhand.x - 0.14, lhand.y - 0.54, lhand.z + 0.24), (lhand.x + 0.16, lhand.y + 0.06, lhand.z + 0.05), lens=62.0)
    scene.render.filepath = str(out_dir / f"deform_arm_{tag}.png")
    bpy.ops.render.render(write_still=True)

    return report


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--tripo-dir", required=True)
    p.add_argument("--output-dir", required=True)
    args = p.parse_args(argv)

    tripo_dir = Path(args.tripo_dir).resolve()
    out_dir = Path(args.output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    rep_legacy = _render_variant("char_von_braun.glb", "legacy_2k", tripo_dir, out_dir)
    rep_4k = _render_variant("char_von_braun_4k.glb", "new_4k", tripo_dir, out_dir)
    (out_dir / "von_braun_qa_inspect.json").write_text(
        json.dumps({"legacy_2k": rep_legacy, "new_4k": rep_4k}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print("VON_BRAUN_QA_DONE", flush=True)


if __name__ == "__main__":
    main()
