#!/usr/bin/env python3
"""Scene 4 (s04_workshop_to_pad) still-frame QA renderer for Blender 4.5 LTS (headless, Colab GPU).

Renders the fixed "qa15" still set (5 storyboard keyframes + 6 close-ups + 4 extra beat frames) plus the F17 -> F18 match-cut
transition frames, and writes a metrics JSON (wrist bend, hand contact minZ, pencil elevation, elbow clearance, match-cut error).
NO motion sequence is rendered: every output is one still, selected by frame number.

  blender -b --factory-startup --python tools/previs_onecut/v4/s04_stills_qa.py -- \
      --tripo-dir /content/tripo_blender --out /content/s04_stills/run --res 1280x720 --spp 96 --set qa15
  blender ... -- --shots kf14,cu1 --res 960x540 --spp 32 --probe        (quick look-dev)

Shot cameras flagged "local" are defined in Workshop_Root space (+Y window, +X engineer side, -X shelf side, Z up) and converted
to world space with the same Workshop_Root matrix the rail camera uses, so they stay valid when the rail camera is re-timed.
The companion driver is run_s04_stills_colab.sh, the board / SSIM builder is s04_stills_boards.py.

Diagnosis switches (env, off by default; used to find why the hand-over sea glint of f=1 changed with the tower swap, review.md 10-10):
  S04_QA_DEBUG=1          log the evaluated lights / hidden state / Cycles sampling settings before the first render
  S04_QA_STATE_DUMP=1     write state_<S04_LUT>.json (scene, world, lights, objects, collections, materials) to diff two builds
  S04_QA_EXPERIMENT=a,b   extra renders (exp<i>_<step>.png) of the first shot BEFORE its normal render, after runtime mutations: rm_mesh / rm_mat / rm_img (Tripo tower datablocks),
                          rm:<name prefix>, rmcol:<collection>, ll_pad_off, pad_emis_none, cy:<cycles prop>=<value> (that render only),
                          recreate:<light name prefix> (copy object + light data, delete the originals: new memory addresses, same scene),
                          ptrlog (nothing but a render). Every experiment render logs "[QA EXP] ... glint=" and the light objects in address order.
  S04_QA_REQUIRE_GLINT=L  after the first shot (frame <= 16) measure the mean luma of the moon-road glint column (x 520..800, y 440..720 of a
                          1280x720 frame) and exit 3 when it is below L (use 0.47: "bright" state 0.509, "dim" state 0.437). The state is a
                          per-process latch of Cycles' light selection (review.md 10-10); the driver call then simply has to be repeated.
Every run also logs "[QA PROC]" (hash randomisation probe) and "[QA GLINT]" (the measurement) to correlate the latch with the process.

Pose look-dev (env, off by default; qa_v40_3 arm placement):
  S04_QA_VARIANTS=<json | file>  {"shot": "kf_16", "mode": "drafting_f16", "frames": [256], "dict": "F16_ARMS", "cands": [{...}, ...]}  (or a list of such specs)
                          before the normal render of that shot, re-pose `frames` once per candidate (the candidate overrides keys of s04_workshop.<dict>:
                          F14_RIGHT_ARM / F16_ARMS), re-key the pencil / ruler to the new grip (drafting_f16) and render <shot>__v<i>.png;
                          qa_variants_<shot>.json carries the pose metrics (spread, wrist bend, contact) of every candidate. The default pose is restored afterwards.

Paper look-dev (env, off by default; qa_v40_3 paper colour and f=331 -> f=332 match):
  S04_QA_LOOK=<json | file>      {"shot": "f332", "cands": [{"ov_gain": [1.1, 1.06, 1.04], "ov_lift": 0.25, ...}, ...]}  (or a list of such specs)
                          before the normal render of that shot, render <shot>__l<i>.png once per candidate with material knobs applied (the defaults are restored afterwards):
                          bp_gain [r,g,b]  x the 3D blueprint tint (node BP_TINT)        ov_gain [r,g,b]  x the f=332 overlay tint (node OV_TINT)
                          ov_lift k        x the overlay additive lift (OV_LIFT)         ov_grad k        x the overlay golden corner wash (OV_GRAD)
                          ov_contrast c / ov_bright b   overlay BrightContrast values    ov_strength k    x the overlay emission strength (OV_EMIT)
                          fill_gain g / glint_gain g    x the desk-props fill light (DESK_FILL_GAIN) / the prop glint kicker (DESK_GLINT_GAIN); 0 switches the light off
                          qa_looks_<shot>.json lists the candidates; compare the stills offline (s04_stills_boards.py / scratchpad SSIM).
"""

from __future__ import annotations

import argparse
import importlib
import json
import math
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

V4_DIR = Path(__file__).resolve().parent
PREVIS_ROOT = V4_DIR.parent
REPO_ROOT = PREVIS_ROOT.parent.parent
for _p in (str(PREVIS_ROOT), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

from v4.blender_common import reset_scene  # noqa: E402
from v4.spec import resolve_tripo_dir  # noqa: E402


# ---------------------------------------------------------------------------------------------------------------------
# Shot registry
# ---------------------------------------------------------------------------------------------------------------------

DESK_Z = 0.78


@dataclass
class Shot:
    name: str
    frame: int
    purpose: str
    cam: tuple[tuple[float, float, float], tuple[float, float, float], float] | None = None  # (pos, target, lens) in Workshop_Root space
    res: tuple[int, int] | None = None
    spp: int | None = None
    tags: list[str] = field(default_factory=list)
    # face-relative camera (heading deg in Workshop_Root XY from the left eye, distance m, camera dz m, target dz m, lens mm): follows the
    # evaluated head at the shot's frame, so the framing does not depend on how far the pose moved the head
    face: tuple[float, float, float, float, float] | None = None


def default_shots() -> dict[str, Shot]:
    """Frame numbers follow spec.py / s04_workshop_to_pad.py (F14 f=92, F15 f=172, F16 f=256, F17 f=328, F18 f=404)."""
    s: dict[str, Shot] = {}

    def add(shot: Shot) -> None:
        s[shot.name] = shot

    add(Shot("kf_14", 92, "F14 arrival: window pullback composition, elbow/fist framing", tags=["qa15", "kf"]))
    add(Shot("kf_15", 172, "F15 drafting: hair / face / hands at medium close-up", tags=["qa15", "kf"]))
    add(Shot("kf_16", 256, "F16 shoulder orbit: hair crown, hands, blueprint", tags=["qa15", "kf"]))
    add(Shot("kf_17", 328, "F17 overhead blueprint", tags=["qa15", "kf"]))
    add(Shot("kf_18", 404, "F18 sunrise pad hero", tags=["qa15", "kf"]))
    # Close-ups (Workshop_Root space; same cameras as the qa_v40_1 closeup board)
    add(Shot("cu1", 92, "CU1 F14 profile: sideburn / hair-skin boundary / gaze / chin fist", cam=((-0.08, -0.28, 1.24), (0.48, 0.44, 1.22), 48.0), tags=["qa15", "cu"]))
    add(Shot("cu2", 172, "CU2 F15: brow, eyes, hairline and sideburn from the front-left", cam=((-0.34, -0.30, 1.24), (0.44, 0.46, 1.22), 40.0), tags=["qa15", "cu"]))
    add(Shot("cu3", 172, "CU3 F15: tripod pencil grip and desk contact", cam=((-0.22, -0.02, 0.92), (0.17, 0.44, DESK_Z + 0.02), 66.0), tags=["qa15", "cu"]))
    add(Shot("cu4", 256, "CU4 F16: hands, ruler and blueprint ink", cam=((0.46, -0.10, 1.24), (0.10, 0.40, DESK_Z + 0.02), 52.0), tags=["qa15", "cu"]))
    add(Shot("cu5", 172, "CU5 F15: eye iris, skin and hairline 88 mm", face=(205.0, 0.55, 0.05, 0.03, 88.0), tags=["qa15", "cu"]))
    add(Shot("rh14", 92, "F14 relaxed right fist and paper contact", cam=((-0.04, 0.04, 1.07), (0.28, 0.71, 0.83), 60.0), tags=["hands"]))
    # qa_v40_3 arm layout checks (not part of the 15 deliverables): near-overhead cameras over the desk show how far apart the elbows / hands sit
    add(Shot("ov14", 92, "OV14 F14 arm layout from above (elbow / hand spread vs shoulder width)", cam=((0.28, 0.02, 2.30), (0.28, 0.54, 0.80), 36.0), tags=["ov"]))
    add(Shot("ov16", 256, "OV16 F16 arm layout from above (elbow / hand spread vs shoulder width)", cam=((0.28, 0.02, 2.30), (0.28, 0.54, 0.80), 36.0), tags=["ov"]))
    add(Shot("ov15", 172, "OV15 F15 arm layout from above (unchanged pose, reference)", cam=((0.28, 0.02, 2.30), (0.28, 0.54, 0.80), 36.0), tags=["ov"]))
    # qa_v40_3 desk props (not part of the 15 deliverables): the far band seen from the front-left, the front-left corner seen from above-right, and the whole prop area from straight above
    add(Shot("pr_back", 92, "PR_BACK desk props, far band (pencil cup, ink, technical pen, spectacles, magnifier) from the front-left", cam=((-0.05, 0.10, 1.18), (-0.50, 0.98, 0.83), 40.0), tags=["pr"]))
    add(Shot("pr_front", 256, "PR_FRONT desk props, front-left (compass, slide rule, mug, protractor, set squares)", cam=((0.05, -0.20, 1.10), (-0.55, 0.25, 0.80), 36.0), tags=["pr"]))
    add(Shot("pr_top", 92, "PR_TOP desk props from straight above (placement vs the F17 sheet frame)", cam=((-0.50, 0.66, 2.62), (-0.50, 0.665, 0.80), 36.0), tags=["pr"]))
    add(Shot("cu6", 404, "CU6 F18: coastal dunes, VAB and ocean (cropped from a 1080p render)", res=(1920, 1080), tags=["qa15", "cu"]))
    # Four extras: F14 camera work (rail camera) + the new face animation (close-up cameras of CU1 / CU2, frame numbers from s04_von_braun_v40)
    add(Shot("ex1", 40, "EX1 F14 camera work: pulling back from the window after the f=16 exit (rail camera, frame 40)", tags=["qa15", "ex"]))
    add(Shot("ex2", 80, "EX2 F14 camera work: just before the F14 arrival (rail camera, frame 80)", tags=["qa15", "ex"]))
    add(Shot("ex3", 114, "EX3 blink in progress (lid ~0.7 closing, blink starting f=112), face close-up from the front-left", face=(190.0, 0.64, 0.03, -0.005, 70.0), tags=["qa15", "ex"]))
    add(Shot("ex4", 106, "EX4 F14 -> F15 gaze shift in progress (iris moving down to the blueprint, head lowering), face close-up from the front-left", face=(190.0, 0.64, 0.03, -0.005, 70.0), tags=["qa15", "ex"]))
    # Blink evidence strip: the blink that starts at f14 + 20 = 112, frames 111..120 (lid 0 -> 1 -> 0), same face close-up camera as EX3
    for f in range(111, 121):
        add(Shot(f"bk{f}", f, f"blink strip frame {f}", face=(190.0, 0.64, 0.03, -0.005, 70.0), res=(960, 540), spp=48, tags=["blink"]))
    # Transition frames (F17 -> F18 match cut) at full 1280x720
    for f in (1, 16, 331, 332, 344, 351, 358):
        add(Shot(f"f{f:03d}", f, f"frame {f} (seam / match-cut check)", tags=["seam"]))
    # F14 -> F15 camera / head transition frames (verification only, not part of the 15 deliverables)
    for f in (46, 60, 72, 105, 110, 115, 120, 130, 138, 140, 143, 145, 147, 150, 154, 155, 160, 200, 230, 270, 272, 280, 290, 300, 304, 312):
        add(Shot(f"f{f:03d}", f, f"frame {f} (camera transition check)", tags=["mid"]))
    return s


# ---------------------------------------------------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------------------------------------------------

def _log(msg: str) -> None:
    print(msg, flush=True)


def _configure_render(scene: Any, res: tuple[int, int], spp: int) -> None:
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.cycles.samples = spp
    scene.cycles.adaptive_threshold = 0.01
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(scene.cycles, "denoising_prefilter"):
        scene.cycles.denoising_prefilter = "ACCURATE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"


def _qa_camera(scene: Any, ws_matrix: Matrix, spec: tuple[Any, Any, float], rail_cam: Any) -> Any:
    pos, tgt, lens = spec
    cam_data = bpy.data.cameras.get("Cam_S04_QA") or bpy.data.cameras.new("Cam_S04_QA")
    cam_data.lens = lens
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.02
    cam_data.clip_end = 100.0
    cam_data.shift_x = 0.0
    cam_data.shift_y = 0.0
    cam_data.dof.use_dof = False
    cam = bpy.data.objects.get("Cam_S04_QA")
    if cam is None:
        cam = bpy.data.objects.new("Cam_S04_QA", cam_data)
        scene.collection.objects.link(cam)
    p_w = ws_matrix @ Vector(pos)
    t_w = ws_matrix @ Vector(tgt)
    cam.rotation_mode = "QUATERNION"
    cam.location = p_w
    cam.rotation_quaternion = (t_w - p_w).to_track_quat("-Z", "Y")
    cam_data.lens = lens
    return cam


def _measure_frame(info: dict[str, Any], f: int, *, set_frame: bool = True) -> dict[str, Any]:
    """Wrist bend, hand contact minZ, elbow clearance, head / shoulder / wrist positions at frame `f` (evaluated mesh).
    Every z is reported relative to the desk top (Workshop_Root local z - 0.780) so the numbers are camera independent;
    xyz triples are Workshop_Root local (+Y window, +X engineer side, -X shelf side)."""
    from v4.s04_workshop import _min_hand_mesh_z

    scene = bpy.context.scene
    ws = info["workshop"]
    eng = ws["engineer"]
    arm, body = eng["armature"], eng["body"]
    pencil = ws["pencil"]
    root_inv = ws["root"].matrix_world.inverted()
    z0 = ws["root"].matrix_world.translation.z  # Workshop_Root is only yawed: local z = world z - z0

    if set_frame:
        scene.frame_set(f)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    arm_e = arm.evaluated_get(deps)

    def bone_head(name: str) -> Vector:
        return arm_e.matrix_world @ arm_e.pose.bones[name].head

    def loc(v: Vector) -> list[float]:
        return [round(c, 4) for c in (root_inv @ v)]

    def wrist_bend(side: str) -> float:
        v_fore = (bone_head(f"{side}_Hand") - bone_head(f"{side}_Forearm")).normalized()
        v_hand = (bone_head(f"{side}_Mid1") - bone_head(f"{side}_Hand")).normalized()
        return math.degrees(math.acos(max(-1.0, min(1.0, v_fore.dot(v_hand)))))

    rec: dict[str, Any] = {
        "wrist_bend_deg": {"L": round(wrist_bend("L"), 1), "R": round(wrist_bend("R"), 1)},
        # local z of the lowest hand-mesh vertex minus the desk top (paper top is +0.0035 -> expect 0.0000..0.0035 for hands on the paper)
        "hand_minZ_above_desk_m": {s: round(_min_hand_mesh_z(body, s) - z0 - DESK_Z, 4) for s in ("L", "R")},
    }
    # elbow clearance: lowest evaluated vertex of the left upper arm / forearm within 8 cm of the elbow joint
    elbow = bone_head("L_Forearm")
    eo = body.evaluated_get(deps)
    me = eo.to_mesh()
    try:
        mw = eo.matrix_world
        vg_ids = {body.vertex_groups[n].index for n in ("L_Upperarm", "L_Forearm") if n in body.vertex_groups}
        zs = []
        for v in body.data.vertices:
            if any(g.group in vg_ids and g.weight > 0.30 for g in v.groups):
                p = mw @ me.vertices[v.index].co
                if (p - elbow).length < 0.08:
                    zs.append(p.z)
        rec["elbow_joint_local"] = loc(elbow)
        rec["elbow_mesh_minZ_above_desk_m"] = round(min(zs) - z0 - DESK_Z, 4) if zs else None
    finally:
        eo.to_mesh_clear()
    # lowest evaluated vertex of each whole arm (upper arm + forearm groups, weight > 0.30), relative to the desk top: < 0 = the sleeve sinks into the desk
    eo3 = body.evaluated_get(deps)
    me3 = eo3.to_mesh()
    try:
        mw3 = eo3.matrix_world
        arm_min: dict[str, float | None] = {}
        arm_where: dict[str, Any] = {}
        arm_in_desk: dict[str, Any] = {}
        mwl = root_inv @ mw3   # evaluated body -> Workshop_Root local
        for side in ("L", "R"):
            ids = {body.vertex_groups[n].index for n in (f"{side}_Upperarm", f"{side}_Forearm") if n in body.vertex_groups}
            pts3 = [mwl @ me3.vertices[v.index].co for v in body.data.vertices if any(g.group in ids and g.weight > 0.30 for g in v.groups)]
            if not pts3:
                arm_min[side] = None
                continue
            low = min(pts3, key=lambda q: q.z)
            arm_min[side] = round(low.z - DESK_Z, 4)
            arm_where[side] = [round(c, 3) for c in low]
            # arm vertices inside the desk-top footprint (x -1.38..0.52, y 0..1.24) below the desk top: the only sinking a camera could ever see
            inside = [q for q in pts3 if -1.38 <= q.x <= 0.52 and 0.0 <= q.y <= 1.24 and q.z < DESK_Z - 0.0005]
            arm_in_desk[side] = {"verts": len(inside), "deepest_m": round(max((DESK_Z - q.z for q in inside), default=0.0), 4)}
        rec["arm_mesh_minZ_above_desk_m"] = arm_min
        rec["arm_mesh_lowest_local_xyz"] = arm_where
        rec["arm_verts_inside_desk_top"] = arm_in_desk
    finally:
        eo3.to_mesh_clear()
    # desk penetration of the whole evaluated body: vertices inside the desk-top slab (x -1.38..0.52, y 0..1.24, z 0.724..0.78) or the
    # apron (x -1.33..0.47, y 0.06..1.18, z 0.59..0.724). Workshop_Root-local numbers of s04_workshop (WS_Desk_Top / WS_Desk_Apron).
    eo2 = body.evaluated_get(deps)
    me2 = eo2.to_mesh()
    try:
        mw2 = root_inv @ eo2.matrix_world
        n_slab = n_apron = 0
        deepest = 0.0
        worst = None
        for v in me2.vertices:
            q = mw2 @ v.co
            if -1.38 <= q.x <= 0.52 and 0.0 <= q.y <= 1.24 and 0.724 <= q.z <= DESK_Z - 0.0005:
                n_slab += 1
                if DESK_Z - q.z > deepest:
                    deepest, worst = DESK_Z - q.z, (round(q.x, 3), round(q.y, 3), round(q.z, 3))
            elif -1.33 <= q.x <= 0.47 and 0.06 <= q.y <= 1.18 and 0.59 <= q.z < 0.724:
                n_apron += 1
        rec["desk_penetration"] = {"slab_verts": n_slab, "apron_verts": n_apron, "deepest_into_top_m": round(deepest, 4), "at_local_xyz": worst}
    finally:
        eo2.to_mesh_clear()
    rec["shoulder_L_local"] = loc(bone_head("L_Upperarm"))
    rec["wrist_L_local"] = loc(bone_head("L_Hand"))
    rec["head_local"] = loc(bone_head("Head"))
    # Right side + left/right spread (qa_v40_3: the user wants both arms "about shoulder width" apart in F14 / F16).
    # lateral = distance along the shoulder axis (L_Upperarm -> R_Upperarm, flattened to the desk plane); the ratio is span / shoulder span.
    rec["shoulder_R_local"] = loc(bone_head("R_Upperarm"))
    rec["elbow_R_local"] = loc(bone_head("R_Forearm"))
    rec["wrist_R_local"] = loc(bone_head("R_Hand"))
    sh_l, sh_r = root_inv @ bone_head("L_Upperarm"), root_inv @ bone_head("R_Upperarm")
    el_l, el_r = root_inv @ bone_head("L_Forearm"), root_inv @ bone_head("R_Forearm")
    wr_l, wr_r = root_inv @ bone_head("L_Hand"), root_inv @ bone_head("R_Hand")
    axis = Vector((sh_r.x - sh_l.x, sh_r.y - sh_l.y, 0.0))
    shoulder_span = axis.length
    if shoulder_span > 1e-6:
        axis /= shoulder_span
        rec["spread_m"] = {
            "shoulder": round(shoulder_span, 4),
            "elbow_lateral": round((el_r - el_l).dot(axis), 4),
            "wrist_lateral": round((wr_r - wr_l).dot(axis), 4),
            "elbow_dist": round((el_r - el_l).length, 4),
            "wrist_dist": round((wr_r - wr_l).length, 4),
        }
        rec["spread_over_shoulder"] = {
            "elbow_lateral": round((el_r - el_l).dot(axis) / shoulder_span, 3),
            "wrist_lateral": round((wr_r - wr_l).dot(axis) / shoulder_span, 3),
        }
    if f in (172, 256):
        pm = pencil.matrix_world.to_3x3()
        shaft = (pm @ Vector((0.0, 0.0, 1.0))).normalized()
        rec["pencil_elevation_deg"] = round(math.degrees(math.asin(max(-1.0, min(1.0, shaft.z)))), 1)
        rec["pencil_origin_above_desk_m"] = round(pencil.matrix_world.translation.z - z0 - DESK_Z, 4)
    return rec


def _pose_metrics(info: dict[str, Any], frames: tuple[int, ...]) -> dict[str, Any]:
    return {str(f): _measure_frame(info, f) for f in frames}


def _arm_desk_scan(info: dict[str, Any]) -> dict[str, Any]:
    """Find the deepest evaluated arm/hand vertex inside the desktop at every motion frame."""
    ws = info["workshop"]
    body = ws["engineer"]["body"]
    scene = bpy.context.scene
    groups = {}
    for side in ("L", "R"):
        ids = {g.index for g in body.vertex_groups if g.name.startswith(side + "_") and
               any(part in g.name for part in ("Upperarm", "Forearm", "Hand", "Index", "Mid", "Ring", "Pinky", "Thumb"))}
        groups[side] = np.array([v.index for v in body.data.vertices if any(g.group in ids and g.weight > 0.30 for g in v.groups)], dtype=np.int32)
    result = {}
    for start, end in ((92, 160), (161, 255), (256, 316)):
        worst = {side: {"depth_m": 0.0, "frame": None, "local_xyz": None} for side in groups}
        for f in range(start, end + 1):
            scene.frame_set(f)
            bpy.context.view_layer.update()
            evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = evaluated.to_mesh()
            try:
                co = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
                mesh.vertices.foreach_get("co", co)
                co = co.reshape(-1, 3)
                mat = np.asarray(ws["root"].matrix_world.inverted() @ evaluated.matrix_world, dtype=np.float64)
                for side, indices in groups.items():
                    pts = co[indices] @ mat[:3, :3].T + mat[:3, 3]
                    inside = pts[(pts[:, 0] >= -1.38) & (pts[:, 0] <= .52) & (pts[:, 1] >= 0.0) & (pts[:, 1] <= 1.24)]
                    if len(inside):
                        p = inside[np.argmin(inside[:, 2])]
                        depth = max(0.0, DESK_Z - float(p[2]))
                        if depth > worst[side]["depth_m"]:
                            worst[side] = {"depth_m": round(depth, 5), "frame": f, "local_xyz": [round(float(x), 5) for x in p]}
            finally:
                evaluated.to_mesh_clear()
        result[f"{start}-{end}"] = worst
    return result


def _drafting_sequence_metrics(info: dict[str, Any]) -> dict[str, Any]:
    """Trace the actual tool poses and the nearest fingertip-to-surface distances."""
    ws = info["workshop"]
    arm = ws["engineer"]["armature"]
    ruler, pencil, root = ws["ruler"], ws["pencil"], ws["root"]
    def meshes(obj: Any) -> list[Any]:
        return [x for x in [obj, *obj.children_recursive] if x.type == "MESH"]
    def nearest(point: Vector, objects: list[Any]) -> float | None:
        ds = []
        for obj in objects:
            hit, co, _normal, _index = obj.closest_point_on_mesh(obj.matrix_world.inverted() @ point)
            if hit:
                ds.append((obj.matrix_world @ co - point).length)
        return round(min(ds), 5) if ds else None
    results = {}
    frames = sorted(set((100, 110, 120, 130, 140, 160, 172, 200, 230, 208, 212, 216, 220, 224, 228, 232, 236, 240, 244, 246, 247, 248, 250, 252, 256, 260, 270, 280, 290, 300, 312)) | set(range(141, 160)) | set(range(176, 256, 4)))
    for f in frames:
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        inv = root.matrix_world.inverted()
        fingertips = {}
        individual_fingertips = {}
        for side, target in (("L", meshes(ruler)), ("R", meshes(pencil))):
            vals = []
            per_finger = {}
            for finger in ("Index", "Mid", "Ring", "Pinky", "Thumb"):
                pb = arm.pose.bones.get(f"{side}_{finger}3")
                if pb:
                    finger_vals = []
                    for pt in (pb.head, pb.tail):
                        dist = nearest(arm.matrix_world @ pt, target)
                        if dist is not None:
                            vals.append(dist)
                            finger_vals.append(dist)
                    per_finger[finger] = round(min(finger_vals), 5) if finger_vals else None
            fingertips[side] = round(min(vals), 5) if vals else None
            individual_fingertips[side] = per_finger
        results[str(f)] = {
            "ruler_xyz": [round(c, 5) for c in inv @ ruler.matrix_world.translation],
            "ruler_yaw_deg": round(math.degrees(ruler.rotation_euler.z), 3),
            "pencil_tip_xyz": [round(c, 5) for c in inv @ pencil.matrix_world.translation],
            "pencil_tip_above_sheet_m": round((inv @ pencil.matrix_world.translation).z - (inv @ ws["blueprint"].matrix_world.translation).z, 5),
            "pencil_tip_to_ruler_m": nearest(pencil.matrix_world.translation, meshes(ruler)),
            "left_finger_to_ruler_m": fingertips["L"], "right_finger_to_pencil_m": fingertips["R"],
            "finger_distances_m": individual_fingertips,
        }
    return results


def _object_vertices_local(root: Any, root_inv: Matrix) -> np.ndarray:
    """All mesh vertices below `root` (itself included), as an (n, 3) array in Workshop_Root-local coordinates."""
    pts = []
    stack = [root]
    while stack:
        o = stack.pop()
        stack.extend(o.children)
        if o.type != "MESH":
            continue
        n = len(o.data.vertices)
        co = np.empty(n * 3, dtype=np.float32)
        o.data.vertices.foreach_get("co", co)
        m = np.array(root_inv @ o.matrix_world, dtype=np.float64)
        pts.append(co.reshape(n, 3).astype(np.float64) @ m[:3, :3].T + m[:3, 3])
    return np.concatenate(pts) if pts else np.zeros((0, 3))


def _props_metrics(info: dict[str, Any], pose: dict[str, Any]) -> dict[str, Any]:
    """Desk props: bounding boxes, clearance to the actual rotated F17 sheet frame, distance to the hands (wrist joints at the
    keyframes) and the compass <-> slide-rule contact. All numbers Workshop_Root local, metres."""
    from v4.s04_workshop import BP_HEIGHT, BP_WIDTH, DESK_TOP_Z

    ws = info["workshop"]
    props = ws.get("desk_props", {})
    root_inv = ws["root"].matrix_world.inverted()
    sheet = ws["blueprint"]
    corners = np.array([tuple(root_inv @ sheet.matrix_world @ v.co) for v in sheet.data.vertices])
    x0, y0 = corners[:, :2].min(axis=0)
    x1, y1 = corners[:, :2].max(axis=0)
    out: dict[str, Any] = {"f17_sheet_frame_xy": [round(x0, 4), round(x1, 4), round(y0, 4), round(y1, 4)], "props": {}}
    verts = {name: _object_vertices_local(root, root_inv) for name, root in props.items()}
    for name, v in verts.items():
        if not len(v):
            continue
        dx = np.maximum(np.maximum(x0 - v[:, 0], v[:, 0] - x1), 0.0)
        dy = np.maximum(np.maximum(y0 - v[:, 1], v[:, 1] - y1), 0.0)
        rec = {
            "bbox_min": [round(float(c), 4) for c in v.min(axis=0)], "bbox_max": [round(float(c), 4) for c in v.max(axis=0)],
            "base_above_desk_m": round(float(v[:, 2].min()) - DESK_TOP_Z, 4),
            "size_m": [round(float(c), 4) for c in (v.max(axis=0) - v.min(axis=0))],
            "f17_sheet_clearance_m": round(float(np.sqrt(dx * dx + dy * dy).min()), 4),
        }
        hand = {}
        for f, pm in pose.items():
            for side in ("L", "R"):
                w = np.array(pm[f"wrist_{side}_local"][:2])
                hand[f"{f}{side}"] = round(float(np.sqrt(((v[:, :2] - w) ** 2).sum(axis=1)).min()), 3)
        rec["nearest_wrist_xy_m"] = hand
        out["props"][name] = rec
    # clearance to the drafting pencil and the brass ruler (vertex to vertex, 3D) at the keyframes: the props are far from every hand / pencil path
    scene = bpy.context.scene
    try:
        from mathutils.kdtree import KDTree

        def kd_of(pts: np.ndarray, step: int) -> Any:
            sub = pts[::step]
            kd_ = KDTree(len(sub))
            for i, p in enumerate(sub):
                kd_.insert(Vector((float(p[0]), float(p[1]), float(p[2]))), i)
            kd_.balance()
            return kd_

        far: dict[str, Any] = {}
        for f in (92, 172, 256, 328):
            scene.frame_set(f)
            bpy.context.view_layer.update()
            inv_f = ws["root"].matrix_world.inverted()
            for label, obj in (("pencil", ws.get("pencil")), ("ruler", ws.get("ruler"))):
                if obj is None:
                    continue
                kd_ = kd_of(_object_vertices_local(obj, inv_f), 8)
                far[f"{label}_f{f}"] = round(min(
                    kd_.find(Vector((float(p[0]), float(p[1]), float(p[2]))))[2]
                    for v in verts.values() for p in v[:: max(1, len(v) // 4000)]
                ), 3)
        out["min_dist_to_pencil_ruler_m"] = far
        contact = {}
        for f in (172, 256):
            scene.frame_set(f)
            bpy.context.view_layer.update()
            pencil, ruler = ws["pencil"], ws["ruler"]
            tip = pencil.matrix_world.translation
            p = sheet.matrix_world.inverted() @ tip
            ruler_pts = _object_vertices_local(ruler, ws["root"].matrix_world.inverted())
            tip_ws = ws["root"].matrix_world.inverted() @ tip
            distance = np.linalg.norm(ruler_pts - np.array(tuple(tip_ws)), axis=1).min()
            surface_distances = []
            stack = [ruler]
            while stack:
                obj = stack.pop()
                stack.extend(obj.children)
                if obj.type == "MESH":
                    hit, nearest, _normal, _face = obj.closest_point_on_mesh(obj.matrix_world.inverted() @ tip)
                    if hit:
                        surface_distances.append((obj.matrix_world @ nearest - tip).length)
            contact[str(f)] = {"pencil_tip_uv": [round(p.x / BP_WIDTH + 0.5, 4), round(p.y / BP_HEIGHT + 0.5, 4)],
                               "pencil_tip_above_sheet_m": round(p.z, 5), "tip_to_ruler_vertex_m": round(float(distance), 5),
                               "tip_to_ruler_surface_m": round(min(surface_distances), 5) if surface_distances else None}
        out["drafting_contact"] = contact
    except Exception as exc:  # metrics only
        _log(f"[QA] pencil / ruler clearance skipped: {exc}")
    # compass <-> slide rule: the closest pair of vertices (3D)
    slide = bpy.data.objects.get("WS_Forma_SlideRule")
    comp = verts.get("WS_Tripo_DraftingCompass")
    if slide is not None and comp is not None and len(comp):
        sv = _object_vertices_local(slide, root_inv)
        if len(sv):
            from mathutils.kdtree import KDTree

            kd = KDTree(len(sv))
            for i, p in enumerate(sv):
                kd.insert(Vector((float(p[0]), float(p[1]), float(p[2]))), i)
            kd.balance()
            best = min(
                ((kd.find(Vector((float(p[0]), float(p[1]), float(p[2]))))[2], j) for j, p in enumerate(comp[:: max(1, len(comp) // 20000)])),
                key=lambda t: t[0],
            )
            out["compass_to_slide_rule_min_dist_m"] = round(float(best[0]), 4)
    return out


def _debug_scene_state(scene: Any, name: str, frame: int) -> None:
    """S04_QA_DEBUG=1: dump what Cycles will actually see at this frame (evaluated light energies, hidden state, sampling settings)."""
    dg = bpy.context.evaluated_depsgraph_get()
    lights = []
    for ob in bpy.data.objects:
        if ob.type != "LIGHT":
            continue
        ev = ob.evaluated_get(dg)
        d = ev.data
        lights.append({
            "name": ob.name, "type": d.type, "energy": round(float(d.energy), 4),
            "angle_deg": round(math.degrees(getattr(d, "angle", 0.0)), 3) if d.type == "SUN" else None,
            "hide_render": bool(ev.hide_render), "recv": getattr(ob.light_linking.receiver_collection, "name", None),
        })
    shown = [l for l in lights if not l["hide_render"]]
    _log(f"[QA DEBUG] {name} f={frame}: lights total={len(lights)} rendered={len(shown)}")
    for l in shown:
        _log("[QA DEBUG]   " + json.dumps(l))
    n_vis = {}
    for ob in bpy.data.objects:
        if ob.type == "MESH" and not ob.evaluated_get(dg).hide_render:
            n_vis[ob.name.split(".")[0][:18]] = n_vis.get(ob.name.split(".")[0][:18], 0) + 1
    lut = [ob for ob in bpy.data.objects if ob.type == "MESH" and (ob.parent is not None) and ("LUT" in ob.name or "Tripo_LUT" in (ob.parent.name if ob.parent else ""))]
    _log(f"[QA DEBUG]   LUT-like meshes={len(lut)} hidden={[bool(ob.evaluated_get(dg).hide_render) for ob in lut][:8]} names={[ob.name for ob in lut][:6]}")
    cyc = scene.cycles
    _log("[QA DEBUG]   cycles: " + json.dumps({k: getattr(cyc, k, None) for k in (
        "samples", "use_adaptive_sampling", "adaptive_threshold", "light_sampling_threshold", "sample_clamp_direct", "sample_clamp_indirect",
        "max_bounces", "diffuse_bounces", "glossy_bounces", "transmission_bounces", "caustics_reflective", "caustics_refractive", "blur_glossy",
        "use_denoising", "denoiser", "film_exposure", "seed", "use_animated_seed")}, default=str))
    _log(f"[QA DEBUG]   light_tree={getattr(cyc, 'use_light_tree', None)} objects={len(bpy.data.objects)} meshes_rendered={sum(n_vis.values())} images={len(bpy.data.images)} materials={len(bpy.data.materials)}")


def _rna_scalar(val: Any) -> Any:
    if val is None or isinstance(val, (bool, int, str)):
        return val
    if isinstance(val, float):
        return round(val, 6)
    if isinstance(val, set):
        return sorted(str(v) for v in val)
    if hasattr(val, "__len__"):
        return [_rna_scalar(v) for v in val]
    return str(val)


def _rna_dump(obj: Any, depth: int = 0, maxdepth: int = 2) -> dict[str, Any]:
    """Generic RNA property dump (scalars + ID names + nested structs up to maxdepth) for diagnosing state differences between builds."""
    out: dict[str, Any] = {}
    for prop in obj.bl_rna.properties:
        pid = prop.identifier
        if pid == "rna_type":
            continue
        try:
            val = getattr(obj, pid)
        except Exception:
            continue
        if prop.type in ("FLOAT", "INT", "BOOLEAN", "STRING", "ENUM"):
            out[pid] = _rna_scalar(val)
        elif prop.type == "POINTER" and val is not None:
            if isinstance(val, bpy.types.ID):
                out[pid] = "ID:" + val.name
            elif depth < maxdepth:
                out[pid] = _rna_dump(val, depth + 1, maxdepth)
    return out


def _state_dump(scene: Any, out_dir: Path, tag: str) -> None:
    """S04_QA_STATE_DUMP=1 (diagnosis): write state_<tag>.json with scene / world / light / object / collection / material properties."""
    dump: dict[str, Any] = {"scene": _rna_dump(scene, 0, 2)}
    world = scene.world
    if world is not None and world.node_tree is not None:
        nodes = {}
        for nd in world.node_tree.nodes:
            ins = {}
            for i, sk in enumerate(nd.inputs):
                dv = getattr(sk, "default_value", None)
                if dv is not None:
                    ins[f"{i}:{sk.name}"] = _rna_scalar(dv)
            nodes[nd.name] = {"type": nd.type, "inputs": ins}
        dump["world_nodes"] = nodes
    dump["lights"] = {l.name: _rna_dump(l, 0, 2) for l in bpy.data.lights}
    dump["cameras"] = {c.name: _rna_dump(c, 0, 1) for c in bpy.data.cameras}
    objs = {}
    for ob in bpy.data.objects:
        rec = {
            "type": ob.type, "parent": ob.parent.name if ob.parent else None, "data": ob.data.name if ob.data else None,
            "hide_render": ob.hide_render, "hide_viewport": ob.hide_viewport, "colls": sorted(c.name for c in ob.users_collection),
            "vis": [ob.visible_camera, ob.visible_diffuse, ob.visible_glossy, ob.visible_transmission, ob.visible_volume_scatter, ob.visible_shadow],
            "holdout": ob.is_holdout, "shadow_catcher": ob.is_shadow_catcher,
            "mods": [(m.name, m.type) for m in ob.modifiers],
            "matrix": _rna_scalar([list(r) for r in ob.matrix_world]),
        }
        try:
            ll = ob.light_linking
            rec["ll"] = [getattr(ll.receiver_collection, "name", None), getattr(ll.blocker_collection, "name", None)]
        except Exception:
            pass
        objs[ob.name] = rec
    dump["objects"] = objs
    dump["collections"] = {c.name: {"hide_render": c.hide_render, "hide_viewport": c.hide_viewport, "n_objects": len(c.objects), "children": [x.name for x in c.children]} for c in bpy.data.collections}
    dump["materials"] = {m.name: {"users": m.users, "cycles": _rna_dump(m.cycles, 0, 1) if hasattr(m, "cycles") else None} for m in bpy.data.materials}
    dump["counts"] = {k: len(getattr(bpy.data, k)) for k in ("objects", "meshes", "materials", "images", "lights", "cameras", "node_groups", "actions", "textures", "collections", "worlds", "curves")}
    dump["node_groups"] = sorted(g.name for g in bpy.data.node_groups)
    dump["actions"] = sorted(a.name for a in bpy.data.actions)
    (out_dir / f"state_{tag}.json").write_text(json.dumps(dump, indent=1, sort_keys=True, default=str), encoding="utf-8")
    _log(f"[QA STATE] wrote state_{tag}.json")


def _light_address_order() -> str:
    """Light objects sorted by the address of their datablock (names only)."""
    return ", ".join(n for _, n in sorted((o.as_pointer(), o.name) for o in bpy.data.objects if o.type == "LIGHT"))


def _recreate_lights(prefix: str) -> int:
    """Replace every light object whose name starts with `prefix` by a copy (object + light data) of the same name: identical scene,
    new memory addresses. Used to test whether the light-selection latch follows the address order of the lights."""
    n = 0
    for old in [o for o in bpy.data.objects if o.type == "LIGHT" and o.name.startswith(prefix)]:
        old_name, old_data = old.name, old.data
        old_data_name = old_data.name
        new = old.copy()
        new.data = old_data.copy()
        for col in old.users_collection:
            col.objects.link(new)
        bpy.data.objects.remove(old, do_unlink=True)
        if old_data.users == 0:
            bpy.data.lights.remove(old_data)
        new.name = old_name
        new.data.name = old_data_name
        n += 1
    return n


def _run_experiment(scene: Any, shot: str, out_dir: Path) -> None:
    """S04_QA_EXPERIMENT=<step>,<step>,... (diagnosis only): render the current frame once per step as exp_<step>.png.
    Steps: none | rm_mesh | rm_mat | rm_img (cumulative LUT datablock removal) | cy:<prop>=<value> (one Cycles property for that render only).
    The files are exp<index>_<step>.png, so a step may be repeated (none,none,... = repeatability of the light-selection state)."""
    root = bpy.data.objects.get("S04_Tripo_LUT")
    lut_meshes = [ob for ob in bpy.data.objects if ob.type == "MESH" and ob.parent is not None and any(a is root for a in _ancestors(ob))] if root else []
    lut_mats = {slot.material for ob in lut_meshes for slot in ob.material_slots if slot.material is not None}
    lut_imgs = {n.image for m in lut_mats if m.use_nodes for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image is not None}
    for idx, step in enumerate(s.strip() for s in os.environ.get("S04_QA_EXPERIMENT", "").split(",") if s.strip()):
        restore: tuple[Any, str, Any] | None = None
        if step == "rm_mesh":
            for ob in lut_meshes:
                bpy.data.objects.remove(ob, do_unlink=True)
        elif step == "rm_mat":
            for m in lut_mats:
                bpy.data.materials.remove(m)
        elif step == "rm_img":
            for im in lut_imgs:
                bpy.data.images.remove(im)
        elif step == "ll_pad_off":
            for lt in [o for o in bpy.data.objects if o.type == "LIGHT" and o.name.startswith("Pad_Sun_")]:
                lt.light_linking.receiver_collection = None
        elif step == "pad_emis_none":
            col = bpy.data.collections.get("S04_Launchpad_LightReceivers")
            n_mat = 0
            for ob in list(col.objects) if col else []:
                for slot in ob.material_slots:
                    if slot.material is not None and slot.material.cycles.emission_sampling != "NONE":
                        slot.material.cycles.emission_sampling = "NONE"
                        n_mat += 1
            _log(f"[QA EXP] pad_emis_none: {n_mat} material slots switched to emission_sampling NONE")
        elif step.startswith("rm:"):
            for ob in [o for o in bpy.data.objects if o.name.startswith(step[3:])]:
                bpy.data.objects.remove(ob, do_unlink=True)
        elif step.startswith("rmcol:"):
            col = bpy.data.collections.get(step[6:])
            for ob in list(col.objects) if col else []:
                bpy.data.objects.remove(ob, do_unlink=True)
        elif step.startswith("recreate:"):
            _log(f"[QA EXP] recreate {step[9:]!r}: {_recreate_lights(step[9:])} light objects replaced")
        elif step.startswith("cy:"):
            prop, _, raw = step[3:].partition("=")
            old = getattr(scene.cycles, prop)
            new: Any = (raw.lower() in ("1", "true", "yes")) if isinstance(old, bool) else type(old)(float(raw)) if isinstance(old, (int, float)) else raw
            setattr(scene.cycles, prop, new)
            restore = (scene.cycles, prop, old)
        bpy.context.view_layer.update()
        scene.render.filepath = str(out_dir / f"exp{idx}_{step.replace(':', '_').replace('=', '_')}.png")
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        exp_glint = _glint_luma(Path(scene.render.filepath)) if scene.frame_current <= 16 else None
        _log(f"[QA EXP] step={step} {shot} -> {time.time() - t1:.1f}s glint={exp_glint} order={_light_address_order()}")
        if restore is not None:
            setattr(restore[0], restore[1], restore[2])


def _glint_luma(path: Path) -> float | None:
    """Mean Rec.709 luma (sRGB-encoded values, 0..1) of the f<=72 moon-road glint column of a 1280x720 still; None for other sizes."""
    img = bpy.data.images.load(str(path), check_existing=False)
    try:
        img.colorspace_settings.name = "Non-Color"
        w, h = img.size
        if (w, h) != (1280, 720):
            return None
        px = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(h, w, 4)[::-1]  # Blender stores rows bottom-up
        reg = px[440:720, 520:800, :3].astype(np.float64)
        return float((0.2126 * reg[..., 0] + 0.7152 * reg[..., 1] + 0.0722 * reg[..., 2]).mean())
    finally:
        bpy.data.images.remove(img)


def _ancestors(ob: Any):
    p = ob.parent
    while p is not None:
        yield p
        p = p.parent


def _pencil_dims(info: dict[str, Any]) -> dict[str, Any]:
    """Measured size of the built pencil in its own space (tip at the origin, shaft +Z): length and OUTER barrel diameter.
    The diameter is 2 x the 95th-percentile radius around the mid-section axis (the rule used to scale it); `barrel_max_over_p95`
    close to 1 means no bump / protrusion on the barrel (a hexagonal barrel gives about 1.08)."""
    pencil = info["workshop"]["pencil"]
    inv = pencil.matrix_world.inverted()
    chunks = []
    n_tris = 0
    for m in pencil.children_recursive:
        if m.type != "MESH":
            continue
        n = len(m.data.vertices)
        co = np.empty(n * 3, dtype=np.float64)
        m.data.vertices.foreach_get("co", co)
        mat = np.array(inv @ m.matrix_world, dtype=np.float64)
        chunks.append(co.reshape(n, 3) @ mat[:3, :3].T + mat[:3, 3])
        n_tris += sum(len(poly.vertices) - 2 for poly in m.data.polygons)
    pts = np.vstack(chunks)
    z_lo, z_hi = float(pts[:, 2].min()), float(pts[:, 2].max())
    length = z_hi - z_lo
    mid = pts[(pts[:, 2] >= z_lo + 0.25 * length) & (pts[:, 2] <= z_lo + 0.75 * length)]
    cx = 0.5 * (mid[:, 0].min() + mid[:, 0].max())
    cy = 0.5 * (mid[:, 1].min() + mid[:, 1].max())
    r_mid = np.hypot(mid[:, 0] - cx, mid[:, 1] - cy)
    barrel = pts[(pts[:, 2] >= z_lo + 0.25 * length) & (pts[:, 2] <= z_lo + 0.85 * length)]
    r_barrel = np.hypot(barrel[:, 0] - cx, barrel[:, 1] - cy)
    tip = pts[pts[:, 2] <= z_lo + 0.001]
    return {
        "asset": "prop_drafting_pencil_v3_4k.glb",
        "length_mm": round(length * 1000.0, 1),
        "tip_z_mm": round(z_lo * 1000.0, 2),
        "outer_diameter_2xp95_mm": round(2.0 * float(np.percentile(r_mid, 95)) * 1000.0, 2),
        "outer_diameter_2xmax_mm": round(2.0 * float(r_mid.max()) * 1000.0, 2),
        "barrel_max_over_p95": round(float(r_barrel.max() / np.percentile(r_barrel, 95)), 3),
        "tip_radius_mm_last_1mm": round(float(np.hypot(tip[:, 0] - cx, tip[:, 1] - cy).max()) * 1000.0, 2) if len(tip) else None,
        "vertices": int(len(pts)),
        "triangles": int(n_tris),
    }


_EYE_VERT_CACHE: dict[str, Any] = {}


def _eye_center_local(info: dict[str, Any], f: int) -> Vector:
    """Centre of the character's LEFT eye (the one facing the F14 camera) in Workshop_Root space at frame `f`: mean of the evaluated
    body vertices inside twice the painted aperture (UV space)."""
    import numpy as np
    from v4.s04_von_braun_v40 import V40_EYE_RADII_UV, V40_EYE_UV

    ws = info["workshop"]
    body = ws["engineer"]["body"]
    me = body.data
    if "sel" not in _EYE_VERT_CACHE:
        uvd = me.uv_layers.active.data
        n = len(me.loops)
        uv = np.empty(n * 2, dtype=np.float32)
        uvd.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
        lv = np.empty(n, dtype=np.int32)
        me.loops.foreach_get("vertex_index", lv)
        cu, cv = V40_EYE_UV["L"]
        rx, ry = V40_EYE_RADII_UV
        d = np.hypot((uv[:, 0] - cu) / rx, (uv[:, 1] - cv) / ry)
        _EYE_VERT_CACHE["sel"] = [int(i) for i in np.unique(lv[d < 2.0])]
    bpy.context.scene.frame_set(f)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    eo = body.evaluated_get(deps)
    me_e = eo.to_mesh()
    try:
        mw = eo.matrix_world
        pts = [mw @ me_e.vertices[i].co for i in _EYE_VERT_CACHE["sel"]]
    finally:
        eo.to_mesh_clear()
    c = Vector((0.0, 0.0, 0.0))
    for q in pts:
        c += q
    c /= max(1, len(pts))
    return ws["root"].matrix_world.inverted() @ c


def _face_camera_spec(info: dict[str, Any], f: int, face: tuple[float, float, float, float, float]) -> tuple[Any, Any, float]:
    heading, dist, dz, tdz, lens = face
    eye = _eye_center_local(info, f)
    a = math.radians(heading)
    pos = (eye.x + dist * math.cos(a), eye.y + dist * math.sin(a), eye.z + dz)
    return pos, (eye.x, eye.y, eye.z + tdz), lens


def _pose_sweep(info: dict[str, Any], candidates: list[dict[str, Any]], frame: int = 100) -> list[dict[str, Any]]:
    """Pose the F14 chin-rest with different lean knobs (s04_workshop.F14_POSE) and report the elbow clearance. No rendering.
    The pose solvers take their targets in Workshop_Root-local numbers (they run before the root is yawed / placed in the build),
    so the sweep temporarily puts Workshop_Root at the identity transform, exactly like the build does."""
    from v4 import s04_workshop as w

    ws = info["workshop"]
    eng = ws["engineer"]
    arm, body = eng["armature"], eng["body"]
    ws_root = ws["root"]
    saved_basis = ws_root.matrix_basis.copy()
    moon = Vector((0.0, 480.0 * math.cos(math.radians(7.6)), 1.62 + 480.0 * math.sin(math.radians(7.6))))
    base = {k: (tuple(v) if isinstance(v, (list, tuple)) else v) for k, v in w.F14_POSE.items()}
    out: list[dict[str, Any]] = []
    ws_root.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    try:
        for cand in candidates:
            w.F14_POSE.update(base)
            for k, v in cand.items():
                if k in base:
                    w.F14_POSE[k] = tuple(v) if isinstance(v, (list, tuple)) else v
            w._pose_engineer_frame(arm, body, mode="contemplating", frame=frame, moon_target_local=moon)
            rec = _measure_frame(info, frame, set_frame=False)
            rec["candidate"] = cand
            out.append(rec)
            _log("[SWEEP] " + json.dumps(rec))
    finally:
        ws_root.matrix_basis = saved_basis
        w.F14_POSE.update(base)
        bpy.context.view_layer.update()
    return out


def _load_variants() -> dict[str, dict[str, Any]]:
    """S04_QA_VARIANTS: one spec object or a list of them (one per shot) -> {shot: spec}."""
    raw = os.environ.get("S04_QA_VARIANTS", "").strip()
    if not raw:
        return {}
    data = json.loads(raw if raw.lstrip().startswith(("{", "[")) else Path(raw).read_text(encoding="utf-8"))
    specs = data if isinstance(data, list) else [data]
    return {sp["shot"]: sp for sp in specs}


def _render_variants(scene: Any, info: dict[str, Any], name: str, sh: "Shot", spec: dict[str, Any], out_dir: Path) -> list[dict[str, Any]]:
    """Render `name` once per pose candidate (see the module docstring), then restore the default pose + prop keys."""
    from v4 import s04_workshop as w

    ws = info["workshop"]
    eng = ws["engineer"]
    arm, body = eng["armature"], eng["body"]
    ws_root = ws["root"]
    pencil, ruler = ws["pencil"], ws["ruler"]
    knobs = getattr(w, spec["dict"])
    base = {k: (tuple(v) if isinstance(v, (list, tuple)) else v) for k, v in knobs.items()}
    moon = Vector((0.0, 480.0 * math.cos(math.radians(7.6)), 1.62 + 480.0 * math.sin(math.radians(7.6))))
    saved_basis = ws_root.matrix_basis.copy()
    frames = [int(f) for f in spec["frames"]]
    bp_top = w.BP_CENTER[2] + 0.0015

    def pose(cand: dict[str, Any] | None) -> None:
        knobs.update(base)
        for k, v in (cand or {}).items():
            knobs[k] = tuple(v) if isinstance(v, (list, tuple)) else v
        scene.frame_set(frames[0])
        ws_root.matrix_basis = Matrix.Identity(4)   # the pose solvers take Workshop_Root-local numbers (they run before the root is yawed in the build)
        bpy.context.view_layer.update()
        last: dict[str, Any] | None = None
        try:
            for f in frames:
                last = w._pose_engineer_frame(arm, body, mode=spec["mode"], frame=f, moon_target_local=moon)
        finally:
            ws_root.matrix_basis = saved_basis
            bpy.context.view_layer.update()
        if spec["mode"] == "drafting_f16" and last and "pencil_tip" in last:
            tip, rot = last["pencil_tip"], last["pencil_rot"]
            pencil.location, pencil.rotation_euler = tip, rot
            pencil.keyframe_insert("location", frame=frames[-1])
            pencil.keyframe_insert("rotation_euler", frame=frames[-1])
            ruler.location = (tip.x + 0.018, tip.y + 0.025, bp_top + 0.0002)
            ruler.keyframe_insert("location", frame=frames[-1])

    out: list[dict[str, Any]] = []
    cands = list(spec.get("cands", []))
    try:
        for i, cand in enumerate(cands):
            pose(cand)
            scene.frame_set(sh.frame)
            bpy.context.view_layer.update()
            rec = _measure_frame(info, sh.frame, set_frame=False)
            rec["candidate"] = cand
            rec["image"] = f"{name}__v{i}.png"
            scene.render.filepath = str(out_dir / rec["image"])
            t1 = time.time()
            bpy.ops.render.render(write_still=True)
            rec["render_s"] = round(time.time() - t1, 1)
            out.append(rec)
            _log("[QA VARIANT] " + json.dumps(rec))
    finally:
        pose(None)
        scene.frame_set(sh.frame)
        bpy.context.view_layer.update()
    (out_dir / f"qa_variants_{name}.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


def _load_looks() -> dict[str, dict[str, Any]]:
    """S04_QA_LOOK: one spec object or a list of them (one per shot) -> {shot: spec}."""
    raw = os.environ.get("S04_QA_LOOK", "").strip()
    if not raw:
        return {}
    data = json.loads(raw if raw.lstrip().startswith(("{", "[")) else Path(raw).read_text(encoding="utf-8"))
    specs = data if isinstance(data, list) else [data]
    return {sp["shot"]: sp for sp in specs}


def _render_look_variants(scene: Any, name: str, sh: "Shot", spec: dict[str, Any], out_dir: Path) -> list[dict[str, Any]]:
    """Render `name` once per paper look candidate (see the module docstring), then restore the material defaults."""
    node_map = {
        "BP_TINT": "Mat_S04_SaturnV_Blueprint", "OV_TINT": "Mat_S04_MaterializeOverlay", "OV_LIFT": "Mat_S04_MaterializeOverlay",
        "OV_GRAD": "Mat_S04_MaterializeOverlay", "OV_BC": "Mat_S04_MaterializeOverlay", "OV_EMIT": "Mat_S04_MaterializeOverlay",
    }
    nodes: dict[str, Any] = {}
    for nname, mname in node_map.items():
        mat = bpy.data.materials.get(mname)
        node = mat.node_tree.nodes.get(nname) if mat is not None and mat.node_tree is not None else None
        if node is not None:
            nodes[nname] = node
    # qa_v40_3: the two desk-props lights carry a QA gain (an Emission node in the light's node tree, Strength 1.0 in production)
    for nname, lname in (("DESK_FILL_GAIN", "WS_Light_DeskFill"), ("DESK_GLINT_GAIN", "WS_Light_DeskGlint")):
        node_map[nname] = lname
        lo = bpy.data.objects.get(lname)
        node = lo.data.node_tree.nodes.get(nname) if lo is not None and lo.data.node_tree is not None else None
        if node is not None:
            nodes[nname] = node
    saved: dict[tuple[str, Any], Any] = {}

    def snap(nname: str, key: Any) -> Any:
        node = nodes.get(nname)
        if node is None:
            raise RuntimeError(f"look-dev node {nname} not found (material {node_map[nname]})")
        if (nname, key) not in saved:
            v = node.inputs[key].default_value
            saved[(nname, key)] = tuple(v) if hasattr(v, "__len__") else v
        return node

    def scale(nname: str, key: Any, gain: Any) -> None:
        node = snap(nname, key)
        base = saved[(nname, key)]
        if isinstance(base, tuple):
            g = [float(gain)] * 3 if not isinstance(gain, (list, tuple)) else [float(x) for x in gain]
            node.inputs[key].default_value = tuple(base[i] * g[i] if i < 3 else base[i] for i in range(len(base)))
        else:
            node.inputs[key].default_value = base * float(gain)

    def restore() -> None:
        for (nname, key), v in saved.items():
            nodes[nname].inputs[key].default_value = v

    def apply(c: dict[str, Any]) -> None:
        restore()
        if "bp_gain" in c:
            scale("BP_TINT", 2, c["bp_gain"])
        if "ov_gain" in c:
            scale("OV_TINT", 2, c["ov_gain"])
        if "ov_lift" in c:
            scale("OV_LIFT", 2, c["ov_lift"])
        if "ov_grad" in c:
            scale("OV_GRAD", 0, c["ov_grad"])
        if "ov_strength" in c:
            scale("OV_EMIT", "Strength", c["ov_strength"])
        if "ov_contrast" in c:
            snap("OV_BC", "Contrast")
            nodes["OV_BC"].inputs["Contrast"].default_value = float(c["ov_contrast"])
        if "ov_bright" in c:
            snap("OV_BC", "Bright")
            nodes["OV_BC"].inputs["Bright"].default_value = float(c["ov_bright"])
        if "fill_gain" in c:
            snap("DESK_FILL_GAIN", "Strength")
            nodes["DESK_FILL_GAIN"].inputs["Strength"].default_value = float(c["fill_gain"])
        if "glint_gain" in c:
            snap("DESK_GLINT_GAIN", "Strength")
            nodes["DESK_GLINT_GAIN"].inputs["Strength"].default_value = float(c["glint_gain"])

    out: list[dict[str, Any]] = []
    try:
        for i, cand in enumerate(spec.get("cands", [])):
            apply(cand)
            scene.frame_set(sh.frame)
            bpy.context.view_layer.update()
            rec = {"candidate": cand, "image": f"{name}__l{i}.png"}
            scene.render.filepath = str(out_dir / rec["image"])
            t1 = time.time()
            bpy.ops.render.render(write_still=True)
            rec["render_s"] = round(time.time() - t1, 1)
            out.append(rec)
            _log("[QA LOOK] " + json.dumps(rec))
    finally:
        restore()
        bpy.context.view_layer.update()
    (out_dir / f"qa_looks_{name}.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


def _probe_fbx_facts(info: dict[str, Any]) -> dict[str, Any]:
    ws = info["workshop"]
    eng = ws["engineer"]
    body, arm = eng["body"], eng["armature"]
    me = body.data
    facts: dict[str, Any] = {
        "shape_keys": [k.name for k in me.shape_keys.key_blocks] if me.shape_keys else None,
        "n_verts": len(me.vertices),
        "n_polys": len(me.polygons),
        "n_vgroups": len(body.vertex_groups),
        "vgroup_names": sorted(g.name for g in body.vertex_groups),
        "n_bones": len(arm.data.bones),
        "bone_names": sorted(b.name for b in arm.data.bones),
        "modifiers": [m.name + ":" + m.type for m in body.modifiers],
        "materials": [m.name for m in me.materials],
        "color_attributes": [a.name for a in me.color_attributes],
        "attributes": [a.name for a in me.attributes],
        "uv_layers": [u.name for u in me.uv_layers],
    }
    return facts


# ---------------------------------------------------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------------------------------------------------

def parse_args(argv: list[str]) -> argparse.Namespace:
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    p = argparse.ArgumentParser(description="Scene 4 still-frame QA renderer")
    p.add_argument("--tripo-dir", default=None)
    p.add_argument("--out", required=True)
    p.add_argument("--res", default="1280x720")
    p.add_argument("--spp", type=int, default=96)
    p.add_argument("--set", default="", help="Comma-separated shot tags (qa15, kf, cu, seam)")
    p.add_argument("--shots", default="", help="Comma-separated shot names (overrides --set when given)")
    p.add_argument("--shots-json", default="", help="JSON file with extra / overriding shots {name: {frame, cam, purpose, res, spp}}")
    p.add_argument("--probe", action="store_true", help="Dump FBX facts + pose metrics before rendering")
    p.add_argument("--metrics-only", action="store_true", help="Build the scene, write metrics and exit without rendering")
    p.add_argument("--pose-sweep", default="", help="JSON file: list of F14_POSE overrides; poses frame 100 per candidate, writes pose_sweep.json, exits")
    p.add_argument("--profile", default="keyframe_qa")
    return p.parse_args(argv)


def main() -> None:
    args = parse_args(sys.argv[1:])
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    res_w, res_h = (int(v) for v in args.res.lower().split("x"))
    tripo_dir = resolve_tripo_dir(args.tripo_dir)

    shots = default_shots()
    if args.shots_json:
        extra = json.loads(Path(args.shots_json).read_text(encoding="utf-8"))
        for name, d in extra.items():
            cam = d.get("cam")
            shots[name] = Shot(
                name=name, frame=int(d["frame"]), purpose=d.get("purpose", ""),
                cam=(tuple(cam[0]), tuple(cam[1]), float(cam[2])) if cam else None,
                res=tuple(d["res"]) if d.get("res") else None, spp=d.get("spp"), tags=list(d.get("tags", [])),
            )
    if args.shots:
        wanted = [n.strip() for n in args.shots.split(",") if n.strip()]
    else:
        tags = {t.strip() for t in args.set.split(",") if t.strip()}
        wanted = [n for n, sh in shots.items() if tags & set(sh.tags)]
    unknown = [n for n in wanted if n not in shots]
    if unknown:
        raise SystemExit(f"unknown shots: {unknown}; known: {sorted(shots)}")

    t0 = time.time()
    scene = reset_scene(args.profile)
    mod = importlib.import_module("v4.scenes.s04_workshop_to_pad")
    info = mod.build_scene(scene, tripo_dir=tripo_dir, previs_root=PREVIS_ROOT)
    _log(f"[QA] scene built in {time.time() - t0:.1f}s")
    rail_cam = info["camera"]
    ws_matrix = info["workshop"]["root"].matrix_world.copy()

    metrics: dict[str, Any] = {"match_cut": info["match_metrics"], "endpoint": info["endpoint"], "resolution": [res_w, res_h], "spp": args.spp}
    if os.environ.get("S04_QA_MOTION_SCAN") == "1":
        from v4.s04_motion_scan import scan
        motion = scan(info)
        (out_dir / "motion_scan.json").write_text(json.dumps(motion, indent=2), encoding="utf-8")
        _log("[QA] evaluated body motion scan saved")
    if args.probe:
        metrics["fbx_facts"] = _probe_fbx_facts(info)
        _log("[PROBE] fbx facts: " + json.dumps({k: v for k, v in metrics["fbx_facts"].items() if k not in ("vgroup_names", "bone_names")}))
        _log("[PROBE] vertex groups: " + ", ".join(metrics["fbx_facts"]["vgroup_names"]))
        _log("[PROBE] bones: " + ", ".join(metrics["fbx_facts"]["bone_names"]))
    if args.pose_sweep:
        raw = args.pose_sweep
        cands = json.loads(raw if raw.lstrip().startswith("[") else Path(raw).read_text(encoding="utf-8"))
        (out_dir / "pose_sweep.json").write_text(json.dumps(_pose_sweep(info, cands), indent=2), encoding="utf-8")
        return
    pose_frames = sorted(set((1, 92, 100, 110, 120, 130, 140, 150, 160, 172, 200, 230, 256, 270, 280, 290, 300, 312, 328))
                         | set(range(119, 122)) | set(range(139, 142)) | set(range(149, 152))
                         | set(range(255, 258)) | set(range(269, 272)) | set(range(289, 302)))
    metrics["pose"] = _pose_metrics(info, tuple(pose_frames))
    metrics["arm_desk_scan"] = _arm_desk_scan(info)
    metrics["drafting_sequence"] = _drafting_sequence_metrics(info)
    try:
        metrics["props"] = _props_metrics(info, {f: metrics["pose"][f] for f in ("92", "172", "256", "328")})
        _log("[QA PROPS] " + json.dumps(metrics["props"]))
    except Exception as exc:  # metrics only, never fatal
        _log(f"[QA] props metrics skipped: {exc}")
    try:
        metrics["pencil"] = _pencil_dims(info)
        _log("[QA PENCIL] " + json.dumps(metrics["pencil"]))
    except Exception as exc:  # metrics only, never fatal
        _log(f"[QA] pencil metrics skipped: {exc}")
    lut_info = info.get("pad", {}).get("lut_info") if isinstance(info.get("pad"), dict) else None
    if lut_info:
        metrics["lut"] = lut_info
        _log("[QA LUT] " + json.dumps(lut_info))
    try:
        from v4 import s04_workshop as _w
        from v4 import s04_von_braun_v40 as _v40
        from v4.scenes import s04_workshop_to_pad as _sc

        fr = {"f14": _sc.S04_F_14, "f15": _sc.S04_F_15, "f16": _sc.S04_F_16, "f17": _sc.S04_F_17, "f_end": _sc.S04_F_END}
        metrics["f14_framing"] = {
            "pose_lean_deg": {k: v for k, v in _w.F14_POSE.items() if k != "pole"},
            "elbow_pole_local": list(_w.F14_POSE["pole"]),
            "pelvis_slouch_dz_m": _v40.V40_F14_SLOUCH_DZ,
            "camera_aim_shift_local_m": list(_sc.F14_AIM_SHIFT),
            "camera_reaim_ramp_frames": [_sc.F14_REAIM_START, _sc.S04_F_14],
        }
        metrics["face_animation"] = {
            "blink_start_frames": list(_v40.v40_blink_starts(fr)),
            "blink_pulse_lid": list(_v40.BLINK_PULSE),
            "gaze_shift_frames": list(_v40.v40_gaze_shift(fr)),
            "keys_per_frame": True,
        }
    except Exception as exc:  # metrics only, never fatal
        _log(f"[QA] framing / face metrics skipped: {exc}")
    for f, rec in metrics["pose"].items():
        _log(f"[QA POSE] f={f} {json.dumps(rec)}")
    (out_dir / "qa_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    if args.metrics_only:
        return

    _log(f"[QA PROC] pid={os.getpid()} hash(abc)={hash('abc')} set_order={list({'alpha', 'bravo', 'charlie', 'delta', 'echo', 'foxtrot'})}")
    lights_by_ptr = sorted((o.as_pointer(), o.name) for o in bpy.data.objects if o.type == "LIGHT")
    _log("[QA PROC] light objects in pointer order: " + ", ".join(n for _, n in lights_by_ptr))
    manifest: list[dict[str, Any]] = []
    variants = _load_variants()
    looks = _load_looks()
    for name in wanted:
        sh = shots[name]
        w, h = sh.res or (res_w, res_h)
        _configure_render(scene, (w, h), sh.spp or args.spp)
        scene.frame_set(sh.frame)
        cam_spec = sh.cam
        if sh.face is not None:
            cam_spec = _face_camera_spec(info, sh.frame, sh.face)
            _log(f"[QA CAM] {name}: face camera pos={tuple(round(c, 3) for c in cam_spec[0])} target={tuple(round(c, 3) for c in cam_spec[1])} lens={cam_spec[2]}")
        scene.frame_set(sh.frame)
        scene.camera = rail_cam if cam_spec is None else _qa_camera(scene, ws_matrix, cam_spec, rail_cam)
        bpy.context.view_layer.update()
        if os.environ.get("S04_QA_DEBUG", "") == "1":
            _debug_scene_state(scene, name, sh.frame)
        if os.environ.get("S04_QA_STATE_DUMP", "") == "1" and name == wanted[0]:
            _state_dump(scene, out_dir, os.environ.get("S04_LUT", "tripo"))
        if os.environ.get("S04_QA_EXPERIMENT", "") and name == wanted[0]:
            _run_experiment(scene, name, out_dir)
        if name in variants:
            _render_variants(scene, info, name, sh, variants[name], out_dir)
        if name in looks:
            _render_look_variants(scene, name, sh, looks[name], out_dir)
        path = out_dir / f"{name}.png"
        scene.render.filepath = str(path)
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t1
        _log(f"[QA RENDER] {name:10s} f={sh.frame:3d} {w}x{h} spp={sh.spp or args.spp} -> {dt:.1f}s  ({sh.purpose})")
        manifest.append({"name": name, "frame": sh.frame, "time_s": round((sh.frame - 1) / 24.0, 3), "res": [w, h], "purpose": sh.purpose, "render_s": round(dt, 1)})
        if sh.frame <= 16 and (w, h) == (1280, 720) and name == wanted[0]:
            glint = _glint_luma(path)
            _log(f"[QA GLINT] {name} f={sh.frame} glint-column luma={glint}")
            need = os.environ.get("S04_QA_REQUIRE_GLINT", "").strip()
            if need and glint is not None and glint < float(need):
                _log(f"[QA GLINT] below S04_QA_REQUIRE_GLINT={need}: this process latched the dim light-selection state, exiting with 3")
                raise SystemExit(3)
    (out_dir / "qa_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    _log(f"[QA] done: {len(manifest)} stills in {time.time() - t0:.1f}s total")


if __name__ == "__main__":
    main()
