"""Scene 1 v2（Frame 01〜04: 星空 → AURORA フライバイ → 火星 → "Dear Mars"）の組み直し。Blender 5.3.1。

    blender -b --python tools/previs_onecut/scene1_v2.py -- all            # 検証出力すべて
    blender -b --python tools/previs_onecut/scene1_v2.py -- turnaround
    blender -b --python tools/previs_onecut/scene1_v2.py -- keyframes
    blender -b --python tools/previs_onecut/scene1_v2.py -- playblast      # PNG 連番 (EEVEE)
    blender -b --python tools/previs_onecut/scene1_v2.py -- encode         # 連番 → mp4 (Blender FFMPEG)
    blender -b --python tools/previs_onecut/scene1_v2.py -- audit          # 軌道/距離の自動検査のみ

出力先は `assets/v2_gallery_models/_scene1_v2_check/`（.gitignore 対象）。元モデル・Drive・Tripo には触れない。
旧 Scene 1 (`v4/scenes/s01_space_aurora_mars.py`) は比較用にそのまま残す。

設計（Gate 1 反映）:
  * カメラは原点固定で回転/焦点距離/DoF のみ動かし、船が `scene1_v2_plan.ship_rel(f)` に従って通過する（相対運動）。
  * ライトは 2 灯＋リンク: Sun_Mars（火星のみ・位相≈50°）/ Sun_Ship（船のみ・右上リム）＋火星照り返し＋弱い寒色フィル。
  * 星は World シェーダ（3 レイヤの Voronoi、輝度/半径/色温度を乱数でばらつかせる、1px 前後でガウス減衰）。
  * タイトルは遠方(1000m)のテキスト。Transparent との Mix でアルファフェード（黒い遮蔽物を残さない）。
"""
from __future__ import annotations

import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import aurora_assembly_v2 as A  # noqa: E402
import scene1_v2_plan as P  # noqa: E402

OUT = os.path.join(_HERE, "assets", "v2_gallery_models", "_scene1_v2_check")
PLANETS = os.path.join(_HERE, "assets", "planets")
RES = (960, 540)
TITLE_FONTS = ("/System/Library/Fonts/Supplemental/Times New Roman.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
               "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf")
MARS_ROT = (0.0, 0.0, math.radians(125))     # Valles Marineris を F4 のタイトル直下へ置く回転（試行で決定）


# ================================================================ 共通ヘルパ
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = 100
    sc.render.fps = P.FPS
    sc.frame_start, sc.frame_end = 1, P.F_END
    return sc


def setup_cycles(sc, samples=48, gpu=True):
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.samples = samples
    cy.use_denoising = True
    try:
        cy.denoiser = "OPENIMAGEDENOISE"
    except TypeError:
        pass
    cy.sample_clamp_indirect = 4.0
    cy.blur_glossy = 0.6
    cy.max_bounces = 6
    cy.glossy_bounces = 4
    cy.transmission_bounces = 4
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    try:
        cy.texture_limit_render = "2048"
        cy.texture_limit = "2048"
    except Exception:
        pass
    sc.render.filter_size = 1.5
    if gpu:
        pref = bpy.context.preferences.addons["cycles"].preferences
        for t in ("METAL", "OPTIX", "CUDA"):
            try:
                pref.compute_device_type = t
                pref.get_devices()
                if any(d.type != "CPU" for d in pref.devices):
                    for d in pref.devices:
                        d.use = d.type != "CPU"
                    cy.device = "GPU"
                    break
            except Exception:
                continue
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    sc.view_settings.exposure = 0.0
    sc.render.use_motion_blur = False


def setup_eevee(sc):
    sc.render.engine = "BLENDER_EEVEE"
    ee = sc.eevee
    for attr, v in (("taa_render_samples", 16), ("use_shadows", True)):
        if hasattr(ee, attr):
            setattr(ee, attr, v)
    sc.view_settings.view_transform = "AgX"


def mk_node(nt, typ, **kw):
    n = nt.nodes.new(typ)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def principled(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


# ================================================================ 星空（World）
def build_world(sc):
    w = bpy.data.worlds.new("S1_space")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = mk_node(nt, "ShaderNodeOutputWorld")
    bg = mk_node(nt, "ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    coord = mk_node(nt, "ShaderNodeTexCoord")
    sub = mk_node(nt, "ShaderNodeVectorMath", operation="SUBTRACT")
    sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(coord.outputs["Generated"], sub.inputs[0])
    nrm = mk_node(nt, "ShaderNodeVectorMath", operation="NORMALIZE")
    nt.links.new(sub.outputs[0], nrm.inputs[0])
    direction = nrm.outputs[0]

    def math(op, a, b=None, clamp=False):
        n = mk_node(nt, "ShaderNodeMath", operation=op)
        n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                nt.links.new(v, n.inputs[i])
        return n.outputs[0]

    layers = []
    # (Voronoi scale, 保持率, 半径[px], ピーク輝度, 乱数シード位置)
    for scale, keep_p, rad_px, peak, seed in ((55.0, 0.013, 1.0, 3.6, 3.1), (140.0, 0.0042, 0.95, 3.4, 11.7), (380.0, 0.0007, 0.85, 2.4, 27.3)):
        vec = mk_node(nt, "ShaderNodeVectorMath", operation="ADD")
        nt.links.new(direction, vec.inputs[0])
        vec.inputs[1].default_value = (seed, seed * 0.37, seed * 0.71)
        vor = mk_node(nt, "ShaderNodeTexVoronoi", feature="F1", voronoi_dimensions="3D")
        vor.inputs["Scale"].default_value = scale
        nt.links.new(vec.outputs[0], vor.inputs["Vector"])
        sep = mk_node(nt, "ShaderNodeSeparateColor")
        nt.links.new(vor.outputs["Color"], sep.inputs["Color"])
        keep = math("LESS_THAN", sep.outputs["Red"], keep_p * 0.72)
        # 半径: 角半径 rad_px[px] ≒ rad_px*1e-3 rad → セル単位は ×scale。G でばらつかせる
        rad = math("MULTIPLY", math("ADD", 0.65, math("MULTIPLY", sep.outputs["Green"], 0.55)), rad_px * 1.0e-3 * scale)
        d = math("DIVIDE", vor.outputs["Distance"], rad)
        prof = math("EXPONENT", math("MULTIPLY", math("MULTIPLY", d, d), -2.0))
        # 輝度: 対数的に偏らせる（大半は暗く、まれに明るい）。上位だけ強調
        g4 = math("POWER", sep.outputs["Green"], 4.0)
        bright = math("MULTIPLY", math("ADD", 0.12, math("MULTIPLY", g4, 1.9)), peak)
        amp = math("MULTIPLY", math("MULTIPLY", prof, keep), bright)
        # 色温度: B 乱数で 青白〜白〜やや橙白（幅は控えめ）
        ramp = mk_node(nt, "ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.80, 0.88, 1.0, 1)
        e1 = ramp.color_ramp.elements.new(0.55)
        e1.color = (1.0, 0.98, 0.95, 1)
        ramp.color_ramp.elements[-1].position = 1.0
        ramp.color_ramp.elements[-1].color = (1.0, 0.90, 0.76, 1)
        nt.links.new(sep.outputs["Blue"], ramp.inputs["Fac"])
        col = mk_node(nt, "ShaderNodeVectorMath", operation="SCALE")
        nt.links.new(ramp.outputs["Color"], col.inputs[0])
        nt.links.new(amp, col.inputs["Scale"])
        layers.append(col.outputs[0])

    acc = layers[0]
    for l in layers[1:]:
        add = mk_node(nt, "ShaderNodeVectorMath", operation="ADD")
        nt.links.new(acc, add.inputs[0])
        nt.links.new(l, add.inputs[1])
        acc = add.outputs[0]
    base = mk_node(nt, "ShaderNodeRGB")
    base.outputs[0].default_value = (0.003, 0.0038, 0.006, 1)       # M11: 影側が潰れすぎない微かな冷色
    add = mk_node(nt, "ShaderNodeVectorMath", operation="ADD")
    nt.links.new(acc, add.inputs[0])
    nt.links.new(base.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0


# ================================================================ 火星
def build_mars(sc, sun_dir_mars):
    col = bpy.data.collections.new("MARS")
    sc.collection.children.link(col)
    center = P.MARS_DIR * P.MARS_DIST_M
    bm_segments = (256, 128)

    def sphere(name, r, mat):
        me = bpy.data.meshes.new(name)
        import bmesh
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=bm_segments[0], v_segments=bm_segments[1], radius=r)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        o = bpy.data.objects.new(name, me)
        o.data.materials.append(mat)
        col.objects.link(o)
        o.location = center
        return o

    # 本体
    m = bpy.data.materials.new("MARS_surface")
    m.use_nodes = True
    nt = m.node_tree
    b = principled(m)
    tc = mk_node(nt, "ShaderNodeTexCoord")
    mp = mk_node(nt, "ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = MARS_ROT
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    alb = mk_node(nt, "ShaderNodeTexImage")
    alb.image = bpy.data.images.load(os.path.join(PLANETS, "mars_viking_albedo_4k.jpg"))
    alb.projection = "SPHERE"
    nt.links.new(mp.outputs[0], alb.inputs["Vector"])
    hsv = mk_node(nt, "ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 1.0
    hsv.inputs["Value"].default_value = 1.05
    nt.links.new(alb.outputs["Color"], hsv.inputs["Color"])
    # 暗部の青み(紫寄り)を抑え、焦茶〜赤褐色のパレットへ寄せる（元の色と 70% ブレンド）
    lum = mk_node(nt, "ShaderNodeRGBToBW")
    nt.links.new(hsv.outputs["Color"], lum.inputs["Color"])
    pal = mk_node(nt, "ShaderNodeValToRGB")
    pal.color_ramp.elements[0].position = 0.0
    pal.color_ramp.elements[0].color = (0.10, 0.035, 0.02, 1)
    pe = pal.color_ramp.elements.new(0.45)
    pe.color = (0.42, 0.16, 0.07, 1)
    pal.color_ramp.elements[-1].position = 1.0
    pal.color_ramp.elements[-1].color = (0.80, 0.45, 0.24, 1)
    nt.links.new(lum.outputs["Val"], pal.inputs["Fac"])
    mixp = mk_node(nt, "ShaderNodeMix", data_type="RGBA")
    mixp.inputs["Factor"].default_value = 0.7
    nt.links.new(hsv.outputs["Color"], mixp.inputs["A"])
    nt.links.new(pal.outputs["Color"], mixp.inputs["B"])
    nt.links.new(mixp.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Emission Color"].default_value = (0.012, 0.004, 0.003, 1)
    b.inputs["Emission Strength"].default_value = 1.0
    nrm = mk_node(nt, "ShaderNodeTexImage")
    nrm.image = bpy.data.images.load(os.path.join(PLANETS, "mars_mola_normal_2k.png"))
    nrm.image.colorspace_settings.name = "Non-Color"
    nrm.projection = "SPHERE"
    nt.links.new(mp.outputs[0], nrm.inputs["Vector"])
    nm = mk_node(nt, "ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.2
    nt.links.new(nrm.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.92
    for name in ("Diffuse Roughness",):
        if name in b.inputs:
            b.inputs[name].default_value = 0.8        # L2: ターミネーターをやわらげる
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.1
    mars = sphere("Mars", P.MARS_RADIUS_M, m)

    # 大気リム（薄い外殻。Fresnel × 太陽に照らされた側）
    am = bpy.data.materials.new("MARS_atmo")
    am.use_nodes = True
    nt = am.node_tree
    nt.nodes.clear()
    out = mk_node(nt, "ShaderNodeOutputMaterial")
    lw = mk_node(nt, "ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    # 昼夜マスクは法線ではなく「火星中心からの位置ベクトル」で作る（面の表裏に依存しない）
    tco = mk_node(nt, "ShaderNodeTexCoord")
    nrm_pos = mk_node(nt, "ShaderNodeVectorMath", operation="NORMALIZE")
    nt.links.new(tco.outputs["Object"], nrm_pos.inputs[0])
    dot = mk_node(nt, "ShaderNodeVectorMath", operation="DOT_PRODUCT")
    dot.inputs[1].default_value = tuple(float(v) for v in sun_dir_mars)
    nt.links.new(nrm_pos.outputs[0], dot.inputs[0])
    lit = mk_node(nt, "ShaderNodeMapRange")
    lit.interpolation_type = "SMOOTHSTEP"
    lit.inputs["From Min"].default_value = -0.10
    lit.inputs["From Max"].default_value = 0.50
    nt.links.new(dot.outputs["Value"], lit.inputs["Value"])
    mulf = mk_node(nt, "ShaderNodeMath", operation="MULTIPLY")
    nt.links.new(lw.outputs["Fresnel"], mulf.inputs[0])
    nt.links.new(lit.outputs["Result"], mulf.inputs[1])
    pw = mk_node(nt, "ShaderNodeMath", operation="POWER")
    nt.links.new(mulf.outputs[0], pw.inputs[0])
    pw.inputs[1].default_value = 1.6
    em = mk_node(nt, "ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.55, 0.25, 1)
    em.inputs["Strength"].default_value = 2.3
    tr = mk_node(nt, "ShaderNodeBsdfTransparent")
    mix = mk_node(nt, "ShaderNodeMixShader")
    nt.links.new(pw.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    am.surface_render_method = "BLENDED" if hasattr(am, "surface_render_method") else None
    atmo = sphere("Mars_atmosphere", P.MARS_RADIUS_M * 1.014, am)
    atmo.visible_shadow = False
    return col, mars


# ================================================================ ライト
def mk_light(sc, name, kind, color, energy, direction=None, loc=None, size=None, link=None):
    li = bpy.data.lights.new(name, kind)
    li.color = color
    li.energy = energy
    if kind == "SUN":
        li.angle = math.radians(0.53)
    if size is not None:
        if kind == "AREA":
            li.shape = "SQUARE"
            li.size = size
        else:
            li.shadow_soft_size = size
    o = bpy.data.objects.new(name, li)
    sc.collection.objects.link(o)
    if direction is not None:
        d = Vector(direction).normalized()               # 光が「来る」方向（太陽側）。Sun は -Z 向きに照らす
        o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    if loc is not None:
        o.location = loc
    if link is not None and hasattr(o, "light_linking"):
        o.light_linking.receiver_collection = link
    return o


def sun_dirs():
    m = P.MARS_DIR
    r0 = P.unit(np.cross(m, [0, 0, 1.0]))
    u0 = np.cross(r0, m)
    ph = math.radians(58.0)
    s_mars = P.unit(math.cos(ph) * (-m) + math.sin(ph) * (0.72 * r0 + 0.69 * u0))
    aim = P.cam_aim(P.F_NEAR)
    r, u, a = P.cam_basis(aim)
    s_ship = P.unit(0.28 * (-a) + 0.60 * r + 0.75 * u)
    return s_mars, s_ship


# ================================================================ カメラ・船・タイトル
def build_camera(sc):
    cd = bpy.data.cameras.new("S1_cam")
    cd.sensor_fit = "HORIZONTAL"
    cd.sensor_width = P.SENSOR_W
    cd.clip_start, cd.clip_end = 0.3, 400_000.0
    cd.dof.use_dof = True
    co = bpy.data.objects.new("S1_cam", cd)
    sc.collection.objects.link(co)
    sc.camera = co
    return co


def cam_matrix(f):
    r, u, a = P.cam_basis(P.cam_aim(f), P.cam_roll(f))
    M = Matrix(((r[0], u[0], -a[0], 0), (r[1], u[1], -a[1], 0), (r[2], u[2], -a[2], 0), (0, 0, 0, 1)))
    return M


def key_camera(cam, f_end=P.F_END):
    cam.rotation_mode = "QUATERNION"
    prev = None
    for f in range(1, f_end + 1):
        q = cam_matrix(f).to_quaternion()
        if prev is not None and q.dot(prev) < 0:
            q.negate()
        prev = q
        cam.location = tuple(P.camera_position(f))
        cam.keyframe_insert("location", frame=f)
        cam.rotation_quaternion = q
        cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.lens = P.focal(f)
        cam.data.keyframe_insert("lens", frame=f)
        cam.data.dof.focus_distance = P.dof_focus(f)
        cam.data.dof.keyframe_insert("focus_distance", frame=f)
        cam.data.dof.aperture_fstop = P.dof_fstop(f)
        cam.data.dof.keyframe_insert("aperture_fstop", frame=f)


def ship_matrix(f):
    r, fw, u = P.ship_basis(f)
    return Matrix(((r[0], fw[0], u[0], 0), (r[1], fw[1], u[1], 0), (r[2], fw[2], u[2], 0), (0, 0, 0, 1)))


def key_ship(ship, f_end=P.F_END):
    root = ship.root
    root.rotation_mode = "QUATERNION"
    prev = None
    for f in range(1, f_end + 1):
        q = ship_matrix(f).to_quaternion()
        if prev is not None and q.dot(prev) < 0:
            q.negate()
        prev = q
        root.rotation_quaternion = q
        root.location = tuple(P.ship_rel(f))
        root.keyframe_insert("rotation_quaternion", frame=f)
        root.keyframe_insert("location", frame=f)


def build_title(sc, cam):
    fp = next((f for f in TITLE_FONTS if os.path.exists(f)), None)
    if fp is None:
        print("[scene1] WARNING: serif font not found; falling back to Blender default font")
    font = bpy.data.fonts.load(fp) if fp else None
    dist = 1000.0
    ty = (0.5 - 0.41) * 2 * (P.SENSOR_H / 2) / 35.0          # 35mm 時の画面 y=39%
    objs = []
    for name, off, col, strength, base_alpha in (("title_glow", (0.0, 0.0), (1.0, 0.80, 0.55), 1.0, 0.06),
                                                   ("title_shadow", (0.004, -0.006), (0.0, 0.0, 0.0), 0.0, 0.27),
                                                   ("title", (0.0, 0.0), (1.0, 0.955, 0.86), 2.2, 1.0)):
        cu = bpy.data.curves.new(name, "FONT")
        cu.body = "Dear Mars"
        cu.align_x, cu.align_y = "CENTER", "CENTER"
        cu.space_character = 1.12
        if font:
            cu.font = font
        o = bpy.data.objects.new(name, cu)
        sc.collection.objects.link(o)
        bpy.context.view_layer.update()
        w = o.dimensions.x or 1.0
        target_w = dist * 0.39 * 2 * (P.SENSOR_W / 2) / 35.0
        sc_ = target_w / w * (1.035 if name == "title_glow" else 1.0)
        o.scale = (sc_, sc_, sc_)
        o.parent = cam
        o.location = (off[0] * target_w, ty * dist + off[1] * target_w, -dist - (3.0 if name == "title_shadow" else (-2.0 if name == "title_glow" else 0.0)))
        m = bpy.data.materials.new(name + "_mat")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = mk_node(nt, "ShaderNodeOutputMaterial")
        mix = mk_node(nt, "ShaderNodeMixShader")
        tr = mk_node(nt, "ShaderNodeBsdfTransparent")
        em = mk_node(nt, "ShaderNodeEmission")
        em.inputs["Color"].default_value = (*col, 1)
        em.inputs["Strength"].default_value = strength if strength else 1.0
        fac = mk_node(nt, "ShaderNodeValue")
        fac.outputs[0].default_value = 0.0
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(fac.outputs[0], mix.inputs[0])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
        o.data.materials.append(m)
        o.visible_shadow = False
        for f in range(P.F_TITLE0 - 2, P.F_END + 1):
            o.scale = (sc_ * 35 / P.focal(f),) * 3
            o.location.y = (ty * dist + off[1] * target_w) * 35 / P.focal(f)
            o.keyframe_insert("scale", frame=f)
            o.keyframe_insert("location", frame=f)
            fac.outputs[0].default_value = P.title_alpha(f) * base_alpha
            fac.outputs[0].keyframe_insert("default_value", frame=f)
        objs.append(o)
    return objs


def build_glint(sc):
    """遠景(>2.5km)で船が 1〜2px の点になる区間用の反射グリント（F4 の『淡い反射ドット』）。"""
    import bmesh
    me = bpy.data.meshes.new("ship_glint")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("ship_glint", me)
    sc.collection.objects.link(o)
    m = bpy.data.materials.new("ship_glint_mat")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = mk_node(nt, "ShaderNodeOutputMaterial")
    em = mk_node(nt, "ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.93, 0.82, 1)
    em.inputs["Strength"].default_value = 5.0
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    o.data.materials.append(m)
    o.visible_shadow = False
    o.visible_glossy = o.visible_transmission = o.visible_diffuse = False
    for f in range(1, P.F_END + 1):
        d = float(np.linalg.norm(P.ship_rel(f)))
        w = P.ease(2500, 6000, d)
        r = 1.25 * d * (P.SENSOR_W / P.focal(f)) / RES[0] * w
        o.location = tuple(P.ship_rel(f))
        o.scale = (r, r, r) if r > 0 else (1e-4,) * 3
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("scale", frame=f)
    return o


def key_fade_in(sc):
    for f in range(1, 20):
        a = P.fade_in(f)
        sc.view_settings.exposure = -10.0 * (1.0 - a) ** 1.5
        sc.view_settings.keyframe_insert("exposure", frame=f)


# ================================================================ 組み立て
def build_scene1(samples=48, engine="CYCLES", interior="light", f_end=P.F_END):
    t0 = time.time()
    sc = reset_scene()
    setup_cycles(sc, samples) if engine == "CYCLES" else setup_eevee(sc)
    build_world(sc)
    s_mars, s_ship = sun_dirs()
    mars_col, mars = build_mars(sc, s_mars)

    ship = A.build_aurora(P.SHIP_LEN_M, interior=interior)
    A.animate_nav_lights(ship, 1, f_end, P.FPS)
    key_ship(ship, f_end)

    # --- ライト（ライトリンキング）。火星用/船用で完全に分離 ---
    mk_light(sc, "Sun_Mars", "SUN", (1.0, 0.96, 0.90), 5.3, direction=s_mars, link=mars_col)
    mk_light(sc, "Sun_Ship", "SUN", (1.0, 0.97, 0.93), 4.4, direction=s_ship, link=ship.collection)
    # 火星の照り返し（船のみ）: 船→火星方向にある大きな橙の面光源。船へ追従
    bounce = mk_light(sc, "Mars_bounce", "AREA", (1.0, 0.42, 0.17), 4.0e5, size=120.0, link=ship.collection)
    fill = mk_light(sc, "Cold_fill", "AREA", (0.55, 0.65, 1.0), 5.5e4, size=200.0, link=ship.collection)
    # 背面リム: 船のみ。ベルの口縁・翼の縁を拾う（太陽側と反対の上寄り）
    r_dir = P.unit(-np.asarray(s_ship) + 0.3 * np.array([0, 0, 1.0]))
    mk_light(sc, "Rim_ship", "SUN", (1.0, 0.85, 0.7), 2.1, direction=r_dir, link=ship.collection)
    bounce.rotation_mode = fill.rotation_mode = "QUATERNION"
    m = P.MARS_DIR
    for f in range(1, f_end + 1):
        pos = Vector(P.ship_rel(f))
        for lt, d, dist in ((bounce, Vector(m), 300.0), (fill, Vector(-s_ship), 150.0)):
            lt.location = pos + d * dist
            lt.rotation_quaternion = (-d).to_track_quat("-Z", "Y")
            lt.keyframe_insert("location", frame=f)
            lt.keyframe_insert("rotation_quaternion", frame=f)

    cam = build_camera(sc)
    key_camera(cam, f_end)
    build_title(sc, cam)
    build_glint(sc)
    key_fade_in(sc)
    # 補間を線形に（per-frame キーなので滑らかさは計画側で保証）
    for ob in bpy.data.objects:
        ad = ob.animation_data
        if ad and ad.action:
            for fc in _fcurves(ad.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
    print(f"[scene1] built in {time.time() - t0:.1f}s")
    return sc, ship, cam


def _fcurves(action):
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    out = []
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []):
                out.extend(cb.fcurves)
    return out


# ================================================================ 検査
def audit_scene(ship):
    """全フレームで船メッシュ頂点とカメラの最小距離、火星の画面外条件を検査。"""
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    vs = []
    for o in A._meshes(ship.root):
        n = len(o.data.vertices)
        stride = 1 if "wing" in o.name or "radiator" in o.name else max(1, n // 4000)
        a = np.empty(n * 3)
        o.data.vertices.foreach_get("co", a)
        a = a.reshape(-1, 3)[::stride]
        mw = np.array(o.matrix_world)
        # 船ルートのローカル系へ（フレーム 1 の船姿勢を除去）
        vs.append(a @ mw[:3, :3].T + mw[:3, 3])
    V = np.concatenate(vs)
    R1 = np.array(ship.root.matrix_world)
    loc = V - R1[:3, 3]
    Vl = loc @ np.linalg.inv(R1[:3, :3]).T          # root ローカル
    worst = (1e9, 0)
    for f in range(30, 140):
        Mf = np.array(ship_matrix(f))[:3, :3]
        W = Vl @ (Mf @ np.diag([ship.root.scale[0]] * 3)).T + P.relative(f)
        d = float(np.linalg.norm(W, axis=1).min())
        if d < worst[0]:
            worst = (d, f)
    print(f"[audit] 最近接距離(カメラ↔船メッシュ): {worst[0]:.2f} m @ f{worst[1]} (>= 2.5 m 必須)")
    P.audit()
    return worst


# ================================================================ レンダー
def render_still(sc, path, frame=None):
    if frame is not None:
        sc.frame_set(frame)
    sc.render.filepath = path
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


def tile_images(paths, out, cols, tile=(960, 540)):
    tw, th = tile
    rows = (len(paths) + cols - 1) // cols
    sheet = np.zeros((rows * th, cols * tw, 4), np.float32)
    sheet[..., 3] = 1
    for k, f in enumerate(paths):
        im = bpy.data.images.load(f)
        w, h = im.size
        px = np.array(im.pixels[:], np.float32).reshape(h, w, 4)
        ys = np.arange(th) * h // th
        xs = np.arange(tw) * w // tw
        r, c = divmod(k, cols)
        y0 = (rows - 1 - r) * th
        sheet[y0:y0 + th, c * tw:(c + 1) * tw] = px[ys][:, xs]
        bpy.data.images.remove(im)
    im = bpy.data.images.new("sheet", cols * tw, rows * th)
    im.pixels = sheet.ravel()
    im.filepath_raw = out
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def do_turnaround(samples=40):
    """AURORA 単体: 斜め前・斜め後ろ・真横・上面を 軽量 Cycles で撮影し 2x2 シートに。"""
    os.makedirs(OUT, exist_ok=True)
    sc = reset_scene()
    setup_cycles(sc, samples)
    build_world(sc)
    ship = A.build_aurora(P.SHIP_LEN_M, interior="light")
    s_mars, s_ship = sun_dirs()
    sun = (0.62, -0.42, 0.66)
    mk_light(sc, "Sun_Ship", "SUN", (1.0, 0.97, 0.93), 4.4, direction=sun)
    mk_light(sc, "Mars_bounce", "AREA", (1.0, 0.42, 0.17), 1.4e5, size=120.0,
             loc=Vector((0.4, 1.0, 0.2)).normalized() * 300, direction=(-0.4, -1.0, -0.2))
    cam = build_camera(sc)
    cam.data.dof.use_dof = False
    sc.frame_set(1)
    mk_light(sc, "Cold_fill_sun", "SUN", (0.55, 0.65, 1.0), 0.9, direction=(-0.6, 0.5, 0.35))
    mk_light(sc, "Rim_sun", "SUN", (1.0, 0.9, 0.8), 1.4, direction=(-0.2, 0.9, 0.5))
    views = [("fwd34", (0.35, 1.0, 1.05), 60.0, 38), ("aft34", (-0.75, -1.0, 0.55), 60.0, 38),
             ("side", (1.0, 0.0, 0.08), 70.0, 40), ("top", (0.02, -0.05, 1.0), 70.0, 40)]
    paths = []
    for name, v, dist, lens in views:
        v = Vector(v).normalized()
        cam.data.lens = lens
        cam.location = v * dist
        cam.rotation_euler = (-v).to_track_quat("-Z", "Y" if name != "top" else "Y").to_euler()
        p = os.path.join(OUT, f"_ta_{name}.png")
        render_still(sc, p)
        paths.append(p)
    tile_images(paths, os.path.join(OUT, "aurora_v2_turnaround.png"), 2)
    for p in paths:
        os.remove(p)
    print("[scene1] turnaround done")


KEY_FRAMES = (30, 58, 90, 118, 158, 240)       # F1 星空 / 船進入 / F2 最接近(船尾・ベル) / 火星予告 / F3 / F4+タイトル


def do_keyframes(samples=48):
    os.makedirs(OUT, exist_ok=True)
    sc, ship, cam = build_scene1(samples=samples)
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.4
    paths = []
    for f in KEY_FRAMES:
        p = os.path.join(OUT, f"_kf_{f:03d}.png")
        t = time.time()
        render_still(sc, p, f)
        print(f"[scene1] keyframe f{f} {time.time() - t:.1f}s")
        paths.append(p)
    tile_images(paths, os.path.join(OUT, "scene1_v2_keyframes.png"), 2)
    os.makedirs(os.path.join(OUT, "keyframes"), exist_ok=True)
    for p in paths:
        os.replace(p, os.path.join(OUT, "keyframes", os.path.basename(p).replace("_kf_", "kf_")))


def do_playblast(stride=1, samples=10):
    d = os.path.join(OUT, "frames_playblast")
    os.makedirs(d, exist_ok=True)
    sc, ship, cam = build_scene1(samples=samples)
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.4
    sc.render.image_settings.file_format = "PNG"
    t = time.time()
    for f in range(1, P.F_END + 1, stride):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(d, f"f{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        if f % 24 == 1:
            print(f"[scene1] playblast f{f} elapsed {time.time() - t:.0f}s")


def do_encode():
    d = os.path.join(OUT, "frames_playblast")
    files = sorted(f for f in os.listdir(d) if f.endswith(".png"))
    sc = reset_scene()
    if hasattr(sc.render.image_settings, "media_type"):
        sc.render.image_settings.media_type = "VIDEO"       # Blender 5.x: 動画出力は media_type=VIDEO
    sc.render.image_settings.file_format = "FFMPEG"
    sc.render.ffmpeg.format = "MPEG4"
    sc.render.ffmpeg.codec = "H264"
    sc.render.ffmpeg.constant_rate_factor = "MEDIUM"
    sc.render.ffmpeg.ffmpeg_preset = "GOOD"
    sc.sequence_editor_create()
    seq = sc.sequence_editor
    strips = seq.strips if hasattr(seq, "strips") else seq.sequences
    st = strips.new_image("pb", os.path.join(d, files[0]), channel=1, frame_start=1)
    for f in files[1:]:
        st.elements.append(f)
    sc.frame_start, sc.frame_end = 1, len(files)
    sc.render.filepath = os.path.join(OUT, "scene1_v2_motion_preview.mp4")
    bpy.ops.render.render(animation=True)
    print("[scene1] encoded", len(files), "frames")


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["all"]
    os.makedirs(OUT, exist_ok=True)
    cmd = args[0]
    samples = int(args[1]) if len(args) > 1 else None
    if cmd == "audit":
        sc, ship, cam = build_scene1(samples=8, engine="EEVEE")
        audit_scene(ship)
    elif cmd == "turnaround":
        do_turnaround(samples or 40)
    elif cmd == "keyframes":
        do_keyframes(samples or 48)
    elif cmd == "sheet":
        frames = [int(x) for x in args[2].split(",")]
        sc, ship, cam = build_scene1(samples=samples or 12)
        sc.render.resolution_x, sc.render.resolution_y = 640, 360
        sc.render.use_motion_blur = True
        sc.render.motion_blur_shutter = 0.4
        ps = []
        for f in frames:
            p = os.path.join(OUT, f"_sh_{f:03d}.png")
            render_still(sc, p, f)
            ps.append(p)
        tile_images(ps, os.path.join(OUT, "_sheet_preview.png"), 3, tile=(640, 360))
        for p in ps:
            os.remove(p)
    elif cmd == "playblast":
        do_playblast()
    elif cmd == "encode":
        do_encode()
    elif cmd == "all":
        do_turnaround()
        do_keyframes()
        do_playblast()
        do_encode()
    print("[scene1] done", cmd)


if __name__ == "__main__":
    main()
