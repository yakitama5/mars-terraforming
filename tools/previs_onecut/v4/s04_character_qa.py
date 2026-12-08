"""Stage-1 look-dev harness for the MPFB researcher (no workshop): desk + paper + stand-in pencil + Civ6-style lights.

blender -b --factory-startup --python s04_character_qa.py -- (env: OUT, SPP, SHOTS, HAIR_SCALE)
"""
import math, os, sys, time, faulthandler
faulthandler.dump_traceback_later(int(os.environ.get("FH_SECS", "150")), repeat=True)
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bpy
from mathutils import Euler, Vector

from v4.mpfb_env import ensure_mpfb
ensure_mpfb()
from v4.s04_character import PoseContext, build_engineer, place_engineer, pose_engineer_frame, log

T0 = time.time()
sc = bpy.context.scene
DESK_Z = 0.78
BP_TOP = 0.7835
er = build_engineer(hair_count_scale=float(os.environ.get("HAIR_SCALE", "1.0")))
place_engineer(er, location=(0.64, 0.44, 0.0), yaw_deg=254.0)
ctx = PoseContext()
p14 = pose_engineer_frame(er, mode="contemplating", frame=[1, 92], ctx=ctx)
p15 = pose_engineer_frame(er, mode="drafting_f15", frame=172, ctx=ctx)
p16 = pose_engineer_frame(er, mode="drafting_f16", frame=256, ctx=ctx)
p17 = pose_engineer_frame(er, mode="retract_f17", frame=328, ctx=ctx)
log(f"scene poses ready {time.time()-T0:.1f}s")
for fr_ in (92, 172):
    sc.frame_set(fr_); bpy.context.view_layer.update(); dg_ = bpy.context.evaluated_depsgraph_get()
    hp_ = er.rig.matrix_world @ er.rig.pose.bones["neck01"].head
    for o_ in er.meshes:
        if o_.type != "MESH": continue
        saved_ = [(m_, m_.show_viewport) for m_ in o_.modifiers]
        for m_, _ in saved_: m_.show_viewport = True
        bpy.context.view_layer.update(); ev_ = o_.evaluated_get(bpy.context.evaluated_depsgraph_get()); me_ = ev_.to_mesh()
        dmax = max(((ev_.matrix_world @ v_.co) - hp_).length for v_ in me_.vertices) if len(me_.vertices) else 0
        ev_.to_mesh_clear()
        for m_, s_ in saved_: m_.show_viewport = s_
        log(f"EXTENT f={fr_} {o_.name:28s} max_dist_from_neck={dmax:.3f}m")

def mat(name, col, rough, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = col; b.inputs["Roughness"].default_value = rough
    return m
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.6, DESK_Z)); desk = bpy.context.active_object; desk.scale = (2.4, 1.4, 1)
desk.data.materials.append(mat("Desk", (0.10, 0.045, 0.02, 1), 0.35))
bpy.ops.mesh.primitive_plane_add(size=1, location=(-0.02, 0.54, 0.7825)); paper = bpy.context.active_object; paper.scale = (1.0, 0.5625, 1)
paper.data.materials.append(mat("Paper", (0.62, 0.52, 0.36, 1), 0.8))
# stand-in pencil: tip at origin, +Z shaft
bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.0002, radius2=0.0043, depth=0.03, location=(0, 0, 0.015)); cone = bpy.context.active_object
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.0043, depth=0.155, location=(0, 0, 0.1075)); cyl = bpy.context.active_object
pm = mat("Pencil", (0.85, 0.55, 0.06, 1), 0.35)
for o in (cone, cyl): o.data.materials.append(pm)
bpy.ops.object.select_all(action="DESELECT"); cone.select_set(True); cyl.select_set(True); bpy.context.view_layer.objects.active = cyl; bpy.ops.object.join()
pen = bpy.context.active_object; pen.name = "QA_Pencil"

sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"; prefs.get_devices()
for d in prefs.devices: d.use = d.type != "CPU"
sc.cycles.device = "GPU"; sc.cycles.samples = int(os.environ.get("SPP", "96")); sc.cycles.use_denoising = True
sc.cycles.max_bounces = 10; sc.cycles.volume_bounces = 1
sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Base Contrast"
except Exception: pass
try: sc.cycles_curves.shape = "THICK"
except Exception: pass
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.007, 0.016, 1)

def light(name, typ, loc, tgt, energy, col, size, spot=None):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = col
    if typ == "AREA": ld.size = size
    else: ld.shadow_soft_size = size
    if spot: ld.spot_size = math.radians(spot); ld.spot_blend = 0.6
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o
light("WS_Light_LampFaceKey", "AREA", (-0.52, 0.42, 1.28), (0.50, 0.44, 1.18), 8.5, (1.0, 0.66, 0.34), 0.18)
light("WS_Light_LampPool", "SPOT", (-0.66, 0.60, 1.05), (-0.22, 0.46, DESK_Z), 22, (1.0, 0.62, 0.22), 0.14, spot=136)
light("WS_Light_PaperBounce", "AREA", (0.04, 0.50, DESK_Z + 0.05), (0.50, 0.44, 1.20), 2.2, (1.0, 0.68, 0.32), 0.68)
light("WS_Light_HairRim", "SPOT", (0.22, 1.54, 1.96), (0.52, 0.44, 1.32), 420, (0.60, 0.74, 1.0), 0.14, spot=46)
light("WS_Light_HandRim", "SPOT", (0.95, 1.05, DESK_Z + 0.50), (0.20, 0.50, DESK_Z), 120, (0.58, 0.72, 1.0), 0.05, spot=40)
light("WS_Light_WindowMoon", "AREA", (0.05, 1.52, 1.94), (0.44, 0.46, 1.14), 30, (0.64, 0.78, 0.98), 1.1)
light("WS_Light_SkinSheen", "AREA", (-0.18, 0.72, 1.56), (0.50, 0.44, 1.24), 2.2, (1.0, 0.88, 0.76), 0.45)
fog = os.environ.get("FOG", "1") == "1"
if fog:
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.6, 1.4)); fo = bpy.context.active_object; fo.name = "WS_AtmosFog"; fo.scale = (3.4, 2.6, 2.4)
    fm = bpy.data.materials.new("Fog"); fm.use_nodes = True; nt = fm.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new("ShaderNodeOutputMaterial"); pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Density"].default_value = 0.005; pv.inputs["Anisotropy"].default_value = 0.55
    nt.links.new(pv.outputs[0], o_.inputs["Volume"]); fo.data.materials.append(fm); fo.visible_shadow = False; fo.display_type = "WIRE"

cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = float(os.environ.get("FSTOP", "4.0"))
# shot: (frame, cam loc, target, lens, focus point)
SHOTS = {
    "cu1_f14": (92, (-0.08, -0.28, 1.24), (0.48, 0.44, 1.22), 48, (0.48, 0.44, 1.22)),
    "cu2_f15": (172, (-0.30, -0.24, 1.18), (0.36, 0.44, 1.08), 44, (0.36, 0.44, 1.12)),
    "cu3_hands": (172, (-0.22, -0.02, 0.92), (0.17, 0.44, DESK_Z + 0.02), 66, (0.17, 0.44, DESK_Z + 0.02)),
    "cu4_f16": (256, (0.46, -0.10, 1.24), (0.10, 0.40, DESK_Z + 0.02), 52, (0.10, 0.40, DESK_Z + 0.02)),
    "cu5_eye": (172, (-0.10, -0.04, 1.18), (0.42, 0.44, 1.16), 88, (0.42, 0.44, 1.16)),
    "kf14": (92, (-0.10, -0.94, 1.24), (0.0, 1.55, 1.18), 25.5, (0.55, 0.40, 1.2)),
    "kf15": (172, (-0.08, -0.58, 1.19), (0.02, 1.05, 1.00), 28, (0.4, 0.44, 1.1)),
    "kf16": (256, (0.58, -0.10, 1.62), (-0.18, 0.50, DESK_Z + 0.02), 27.5, (0.3, 0.45, 1.0)),
}
hp = er.rig.matrix_world @ er.rig.pose.bones["head"].head  # (frame 0 pose: only used for rough placement)
SHOTS["front15"] = (172, None, None, 40, None)
SHOTS["side15"] = (172, None, None, 40, None)
SHOTS["face15"] = (172, None, None, 85, None)
SHOTS["back14"] = (92, None, None, 50, None)
SHOTS["side14"] = (92, None, None, 50, None)
out = os.environ.get("OUT", "/content/s04_char_qa"); os.makedirs(out, exist_ok=True)
for n in os.environ.get("SHOTS", "cu2_f15,cu1_f14,cu3_hands,cu5_eye,kf15").split(","):
    fr, loc, tgt, lens, foc = SHOTS[n]
    sc.frame_set(fr)
    info = {172: p15, 256: p16, 92: p14, 328: p17}[fr]
    if "pencil_tip" in info:
        pen.location = info["pencil_tip"]; pen.rotation_euler = info["pencil_rot"]; pen.hide_render = False
    else:
        pen.hide_render = True
    if loc is None:
        sc.frame_set(fr); bpy.context.view_layer.update()
        hp = er.rig.matrix_world @ er.rig.pose.bones["head"].head
        fwd = er.rig.matrix_world.to_3x3() @ Vector((0, -1, 0)); lf = er.rig.matrix_world.to_3x3() @ Vector((1, 0, 0))
        ec = (er.rig.matrix_world @ er.rig.pose.bones["eye.L"].head + er.rig.matrix_world @ er.rig.pose.bones["eye.R"].head) * 0.5
        if n == "front15": loc, tgt, foc = hp + fwd * 1.3 + Vector((0, 0, 0.1)), hp + Vector((0, 0, -0.30)), hp
        elif n == "side15": loc, tgt, foc = hp + lf * 1.3, hp + Vector((0, 0, -0.25)), hp
        elif n == "back14": loc, tgt, foc = hp - fwd * 0.75 + lf * 0.35 + Vector((0, 0, 0.12)), hp + Vector((0, 0, -0.02)), hp
        elif n == "side14": loc, tgt, foc = hp - lf * 0.80 + fwd * 0.25 + Vector((0, 0, 0.02)), hp + Vector((0, 0, -0.12)), hp
        else: loc, tgt, foc = ec + fwd * 0.50 + lf * 0.12 + Vector((0, 0, 0.10)), ec, ec
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_d.lens = lens; cam_d.dof.focus_distance = (Vector(foc) - Vector(loc)).length
    t = time.time(); sc.render.filepath = f"{out}/{n}.png"; bpy.ops.render.render(write_still=True)
    log(f"render {n} {time.time()-t:.1f}s")
log(f"TOTAL {time.time()-T0:.1f}s")
