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
    add(Shot("cu6", 404, "CU6 F18: coastal dunes, VAB and ocean (cropped from a 1080p render)", res=(1920, 1080), tags=["qa15", "cu"]))
    # Four extras: F14 camera work (rail camera) + the new face animation (close-up cameras of CU1 / CU2, frame numbers from s04_von_braun_v40)
    add(Shot("ex1", 40, "EX1 F14 camera work: pulling back from the window after the f=16 exit (rail camera, frame 40)", tags=["qa15", "ex"]))
    add(Shot("ex2", 80, "EX2 F14 camera work: just before the F14 arrival (rail camera, frame 80)", tags=["qa15", "ex"]))
    add(Shot("ex3", 114, "EX3 blink in progress (lid ~0.7 closing, blink starting f=112), face close-up from the front-left", face=(190.0, 0.64, 0.03, -0.005, 70.0), tags=["qa15", "ex"]))
    add(Shot("ex4", 124, "EX4 F14 -> F15 gaze shift in progress (iris moving down to the blueprint, head lowering), face close-up from the front-left", face=(190.0, 0.64, 0.03, -0.005, 70.0), tags=["qa15", "ex"]))
    # Blink evidence strip: the blink that starts at f14 + 20 = 112, frames 111..120 (lid 0 -> 1 -> 0), same face close-up camera as EX3
    for f in range(111, 121):
        add(Shot(f"bk{f}", f, f"blink strip frame {f}", face=(190.0, 0.64, 0.03, -0.005, 70.0), res=(960, 540), spp=48, tags=["blink"]))
    # Transition frames (F17 -> F18 match cut) at full 1280x720
    for f in (1, 16, 331, 332, 344, 351, 358):
        add(Shot(f"f{f:03d}", f, f"frame {f} (seam / match-cut check)", tags=["seam"]))
    # F14 -> F15 camera / head transition frames (verification only, not part of the 15 deliverables)
    for f in (120, 140, 160):
        add(Shot(f"f{f:03d}", f, f"frame {f} (F14 -> F15 camera and head transition check)", tags=["mid"]))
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
    if f in (172, 256):
        pm = pencil.matrix_world.to_3x3()
        shaft = (pm @ Vector((0.0, 0.0, 1.0))).normalized()
        rec["pencil_elevation_deg"] = round(math.degrees(math.asin(max(-1.0, min(1.0, shaft.z)))), 1)
        rec["pencil_origin_above_desk_m"] = round(pencil.matrix_world.translation.z - z0 - DESK_Z, 4)
    return rec


def _pose_metrics(info: dict[str, Any], frames: tuple[int, ...]) -> dict[str, Any]:
    return {str(f): _measure_frame(info, f) for f in frames}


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
    metrics["pose"] = _pose_metrics(info, (1, 92, 100, 120, 140, 160, 172, 256, 328))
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

    manifest: list[dict[str, Any]] = []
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
        path = out_dir / f"{name}.png"
        scene.render.filepath = str(path)
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t1
        _log(f"[QA RENDER] {name:10s} f={sh.frame:3d} {w}x{h} spp={sh.spp or args.spp} -> {dt:.1f}s  ({sh.purpose})")
        manifest.append({"name": name, "frame": sh.frame, "time_s": round((sh.frame - 1) / 24.0, 3), "res": [w, h], "purpose": sh.purpose, "render_s": round(dt, 1)})
    (out_dir / "qa_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    _log(f"[QA] done: {len(manifest)} stills in {time.time() - t0:.1f}s total")


if __name__ == "__main__":
    main()
