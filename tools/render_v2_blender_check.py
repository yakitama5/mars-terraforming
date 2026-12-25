"""重点モデルの軽量 Cycles テスト撮影と比較シート作成。

実行: blender --background --python tools/render_v2_blender_check.py
出力: tools/previs_onecut/assets/v2_gallery_models/_blender_check/（Git 管理外）
  gold_foil_p2_02.png / visor_p3_04.png / rig_p2_06.png / rig_p3_04.png / tilt_*.png / contact_sheet.png
元モデルは読み取りのみ。補正は Blender 内のノード差し替えだけで、ファイルへは書き戻さない。
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Euler, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODELS = os.path.join(ROOT, "tools/previs_onecut/assets/v2_gallery_models")
OUT = os.path.join(MODELS, "_blender_check")
RES, SAMPLES = 640, 40
os.makedirs(OUT, exist_ok=True)


def fresh(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(MODELS, name + ".fbx"))


def mesh_objs():
    arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    shapes = {b.custom_shape for a in arms for b in a.pose.bones if b.custom_shape}
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and o not in shapes]


def bounds():
    mn, mx = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in mesh_objs():
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector(map(min, mn, w))
            mx = Vector(map(max, mx, w))
    return mn, mx


def setup_render():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.render.resolution_x = sc.render.resolution_y = RES
    sc.render.film_transparent = False
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        sc.cycles.device = "GPU"
    except Exception:
        sc.cycles.device = "CPU"
    # 簡易スタジオ: 暗めの環境 + キー/リム面光源
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.35, 0.37, 0.42, 1)
    bg.inputs["Strength"].default_value = 0.45
    sc.view_settings.view_transform = "Standard"


def add_lights(c, r):
    for loc, e, col in (((1.6, -1.8, 1.4), 1.0, (1, 0.97, 0.92)), ((-2, -1, 0.8), 0.45, (0.8, 0.9, 1)),
                        ((0, 2, 1.5), 0.6, (1, 1, 1))):
        d = bpy.data.lights.new("l", "AREA")
        d.energy = 220 * e * r * r
        d.size = 3 * r
        d.color = col
        o = bpy.data.objects.new("l", d)
        bpy.context.scene.collection.objects.link(o)
        o.location = c + Vector(loc) * r
        o.rotation_euler = (c - o.location).to_track_quat("-Z", "Y").to_euler()


def camera(c, r, az_deg=-20, el_deg=12, dist=2.6, lens=60, target_off=(0, 0, 0)):
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.scene.collection.objects.link(cam)
    cam.data.lens = lens
    t = c + Vector(target_off)
    az, el = math.radians(az_deg), math.radians(el_deg)
    d = r * dist
    cam.location = t + Vector((d * math.sin(az) * math.cos(el), -d * math.cos(az) * math.cos(el), d * math.sin(el)))
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam


def shot(fname, **cam_kw):
    mn, mx = bounds()
    c, r = (mn + mx) / 2, (mx - mn).length / 2
    setup_render()
    add_lights(c, r)
    camera(c, r, **cam_kw)
    bpy.context.scene.render.filepath = os.path.join(OUT, fname)
    bpy.ops.render.render(write_still=True)


def gold_boost(rough=0.12, metal=1.0, sat=0.35):
    """ベースカラーが金色（色相 0.07-0.18・彩度>sat）の領域だけ Metallic↑ / Roughness↓ にする補正。"""
    n = 0
    for o in mesh_objs():
        for s in o.material_slots:
            m = s.material
            if not m or not m.node_tree:
                continue
            nt = m.node_tree
            b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
            if not b.inputs["Base Color"].is_linked:
                continue
            src = b.inputs["Base Color"].links[0].from_socket
            hsv = nt.nodes.new("ShaderNodeSeparateColor")
            hsv.mode = "HSV"
            nt.links.new(src, hsv.inputs[0])

            def math(op, a=None, bb=None, asock=None, bsock=None):
                nd = nt.nodes.new("ShaderNodeMath")
                nd.operation = op
                for i, (v, sk) in enumerate(((a, asock), (bb, bsock))):
                    if sk is not None:
                        nt.links.new(sk, nd.inputs[i])
                    elif v is not None:
                        nd.inputs[i].default_value = v
                return nd
            g1 = math("GREATER_THAN", None, 0.07, hsv.outputs[0])
            g2 = math("LESS_THAN", None, 0.18, hsv.outputs[0])
            g3 = math("GREATER_THAN", None, sat, hsv.outputs[1])
            g4 = math("GREATER_THAN", None, 0.25, hsv.outputs[2])
            mk = math("MULTIPLY", asock=g1.outputs[0], bsock=g2.outputs[0])
            mk = math("MULTIPLY", asock=mk.outputs[0], bsock=g3.outputs[0])
            mk = math("MULTIPLY", asock=mk.outputs[0], bsock=g4.outputs[0])
            mask = mk.outputs[0]
            for key, tgt in (("Metallic", metal), ("Roughness", rough)):
                orig = b.inputs[key].links[0].from_socket if b.inputs[key].is_linked else None
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type = "FLOAT"
                nt.links.new(mask, mix.inputs[0])
                if orig is not None:
                    nt.links.new(orig, mix.inputs[2])
                else:
                    mix.inputs[2].default_value = b.inputs[key].default_value
                mix.inputs[3].default_value = tgt
                nt.links.new(mix.outputs[0], b.inputs[key])
            n += 1
    return n


def rig_pose(deg):
    arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
    bpy.context.view_layer.objects.active = arm
    pb = arm.pose.bones
    for b in pb:
        b.rotation_mode = "XYZ"
        b.rotation_euler = (0, 0, 0)
    if deg:
        def rot(name, axis, d):
            e = [0, 0, 0]
            e[axis] = math.radians(d)
            pb["mixamorig:" + name].rotation_euler = Euler(e)
        for s, sg in (("Left", 1), ("Right", -1)):
            rot(s + "Arm", 2, -40 * sg)
            rot(s + "ForeArm", 1, 60 * sg)
            rot(s + "UpLeg", 0, -45)
            rot(s + "Leg", 0, 60)
    bpy.context.view_layer.update()


def rig_test(aid):
    for pose in (0, 1):
        fresh(aid)
        rig_pose(pose)
        shot(f"rig_{aid[:5]}_{'bent' if pose else 'rest'}.png", az_deg=50, el_deg=8, dist=2.4)


def main():
    fresh("p2_02_lm_descent_stage")
    shot("gold_p2_02_before.png", az_deg=-35, el_deg=20, dist=2.5)
    fresh("p2_02_lm_descent_stage")
    print("gold materials patched:", gold_boost())
    shot("gold_p2_02_after.png", az_deg=-35, el_deg=20, dist=2.5)
    for tag in ("before", "after"):
        fresh("p3_04_aurora_pilot")
        if tag == "after":
            print("visor patched:", gold_boost(rough=0.04))
        mn, mx = bounds()
        shot(f"visor_p3_04_{tag}.png", az_deg=-15, el_deg=5, dist=0.9, lens=85,
             target_off=(0, 0, (mx.z - mn.z) * 0.38))
    for aid in ("p2_06_lunar_astronaut", "p3_04_aurora_pilot"):
        rig_test(aid)
    for aid in ("p1_04_service_module", "p4_05_stone_spear"):
        fresh(aid)
        # 傾き確認: p1_04 は主な傾きが X 方向なので正面、p4_05 は Y-Z 面なので側面から撮る
        shot(f"tilt_{aid[:5]}.png", az_deg=90 if "spear" in aid else 0, el_deg=0, dist=3.0)


main()
