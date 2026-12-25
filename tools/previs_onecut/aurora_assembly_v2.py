"""AURORA 船体アセンブリ v2（Phase 3 の p3_01〜p3_19 を 1 隻に組む。Blender 5.3.1 / `v2_asset_loader` 使用）。

使い方（Blender 内）:
    import sys; sys.path.insert(0, "<repo>/tools/previs_onecut")
    import aurora_assembly_v2 as A
    ship = A.build_aurora(ship_len_m=36.0, interior="light")
    ship.root           # 親 Empty。移動・回転・拡縮はこの 1 つだけで制御する
    ship.info           # 部品一覧・全長・ギャップ検査結果

船体座標（root ローカル）: 機首 +Y / 上 +Z / 右舷 +X、原点は全長の中央。
各素材の向きはバラバラ（船首外殻は機首+X、リング類は軸X、ベルは軸Z…）なので、
部品ごとに「向き補正 → 縮尺 → bbox/軸フィットで配置」を宣言テーブルで行う。
  - 円筒部品の軸は長さ方向中央 50% の頂点でフィットし、突起による bbox ずれを避ける。
  - 隣接部品は 0.05〜0.4m の重なりを持たせ、浮きを出さない。
  - ベル×3・翼×4・ラジエーター×4・RCS×4 はメッシュを共有するリンク複製（テクスチャ/メモリ節約）。
Gate 1（Opus）反映: ラジエーターは船軸平行の側面板、翼は左右 2 対＋上反角＋太陽へフェザー、
中央に銀MLI円筒、ベル用の推力板、機首先端に小さなドッキング口、窓は境界ループを埋めた疑似ガラス。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

import v2_asset_loader as L

# ---------------------------------------------------------------- 配置テーブル（船体座標・縮尺前の m）
BELL_SCALE = 0.70
BELL_R = 1.78                      # 隣接ベル間 2×r×sin60° = 3.08 > 直径 2.8
BELL_ANGLES = (90.0, 210.0, 330.0)  # 上1・下2
HAB_R = 2.05
MLI_R = 2.0
MLI_LEN = 5.0
WING_FEATHER_DEG = 28.0            # 太陽(右上)へ向ける。左右で世界座標の傾きを揃える
WING_DIHEDRAL_DEG = 7.0


@dataclass
class Ship:
    root: bpy.types.Object
    parts: dict = field(default_factory=dict)
    info: dict = field(default_factory=dict)
    glass: list = field(default_factory=list)
    nav_lights: list = field(default_factory=list)
    wing_tips: dict = field(default_factory=dict)
    collection: object = None


# ---------------------------------------------------------------- ユーティリティ
def _descendants(root):
    out, stack = [], [root]
    while stack:
        o = stack.pop()
        out.append(o)
        stack.extend(o.children)
    return out


def _meshes(root):
    return [o for o in _descendants(root) if o.type == "MESH" and len(o.data.vertices)]


def _pts(root) -> np.ndarray:
    bpy.context.view_layer.update()
    return L._mesh_points(_meshes(root))


def _bounds(root):
    p = _pts(root)
    return p.min(0), p.max(0)


def _axis_center(root, axis_slice=True):
    """船軸(Y)に沿う部品の (cx, cz)。中央 50% の頂点の bbox 中心。"""
    p = _pts(root)
    if axis_slice:
        y0, y1 = p[:, 1].min(), p[:, 1].max()
        sel = p[(p[:, 1] > y0 + 0.25 * (y1 - y0)) & (p[:, 1] < y1 - 0.25 * (y1 - y0))]
        if len(sel):
            p = sel
    return (p[:, 0].min() + p[:, 0].max()) / 2, (p[:, 2].min() + p[:, 2].max()) / 2


def _set_rot(root, m: Matrix):
    root.rotation_mode = "XYZ"
    root.rotation_euler = m.to_euler("XYZ")


def _load(asset, name, col, rot: Matrix | None = None, scale=1.0):
    r = L.load_v2_asset(asset, name=name, collection=col, tilt_fix_deg=None)
    if rot is not None:
        _set_rot(r, rot)
    r.scale = tuple(v * scale for v in r.scale)
    bpy.context.view_layer.update()
    return r


def _clone(root, name, col):
    """階層ごとリンク複製（メッシュ・マテリアルは共有）。"""
    mp = {}

    def walk(o, par):
        c = o.copy()
        c.name = f"{name}.{o.name[:20]}"
        col.objects.link(c)
        c.parent = par
        if par is not None:
            c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        mp[o] = c
        for ch in o.children:
            walk(ch, c)
        return c

    new = walk(root, None)
    new.name = name
    bpy.context.view_layer.update()
    return new


def _place(root, *, y_min=None, y_max=None, y_c=None, cx=None, cz=None, z_min=None, x_c=None, axis=True):
    """bbox/軸フィットで root.location を更新（ワールド=船体座標、ship_root は恒等の状態で呼ぶ）。"""
    p = _pts(root)
    mn, mx = p.min(0), p.max(0)
    d = Vector((0, 0, 0))
    if y_min is not None:
        d.y = y_min - mn[1]
    elif y_max is not None:
        d.y = y_max - mx[1]
    elif y_c is not None:
        d.y = y_c - (mn[1] + mx[1]) / 2
    if cx is not None or cz is not None:
        ax, az = _axis_center(root, axis_slice=axis)
        if cx is not None:
            d.x = cx - ax
        if cz is not None:
            d.z = cz - az
    if x_c is not None:
        d.x = x_c - (mn[0] + mx[0]) / 2
    if z_min is not None:
        d.z = z_min - mn[2]
    root.location = root.location + d
    bpy.context.view_layer.update()


def _mat(name, color, metallic=0.0, rough=0.5, emission=None, strength=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if emission:
        b.inputs["Emission Color"].default_value = (*emission, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


def _silver_mli_material():
    m = _mat("AUR_silver_MLI", (0.78, 0.80, 0.84), metallic=0.62, rough=0.30)   # 宇宙は反射する環境が無いので完全金属だと黒くなる。拡散成分を残す
    t = m.node_tree
    b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    vor = t.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 9.0
    noi = t.nodes.new("ShaderNodeTexNoise")
    noi.inputs["Scale"].default_value = 24.0
    noi.inputs["Detail"].default_value = 6.0
    mix = t.nodes.new("ShaderNodeMath")
    mix.operation = "ADD"
    t.links.new(vor.outputs["Distance"], mix.inputs[0])
    t.links.new(noi.outputs["Fac"], mix.inputs[1])
    bump = t.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.64
    bump.inputs["Distance"].default_value = 0.08
    t.links.new(mix.outputs[0], bump.inputs["Height"])
    t.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    tint = t.nodes.new("ShaderNodeValToRGB")
    t.links.new(noi.outputs["Fac"], tint.inputs["Fac"])
    tint.color_ramp.elements[0].color = (0.62, 0.65, 0.70, 1)
    tint.color_ramp.elements[1].color = (0.78, 0.79, 0.82, 1)
    t.links.new(tint.outputs["Color"], b.inputs["Base Color"])
    return m


def _cylinder(name, r, length, col, mat, segments=96, axis_y=True, caps=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segments, radius1=r, radius2=r, depth=length)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.rotation_euler = (math.radians(90), 0, 0)   # 円柱軸 Z → Y
    o.data.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    bpy.context.view_layer.update()
    return o


def _shade_bell(root):
    """開口縁の反射を残し、噴口奥の遮光を半径で補う。複製前に共有メッシュへ設定。"""
    points = _pts(root)
    radius = np.max(np.linalg.norm(points[:, [0, 2]], axis=1))
    materials = set()
    for obj in _meshes(root):
        mesh = obj.data
        xyz = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
        mesh.vertices.foreach_get("co", xyz)
        m = np.array(obj.matrix_world)
        world = xyz.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        r = np.linalg.norm(world[:, [0, 2]], axis=1) / radius
        depth = (world[:, 1] - points[:, 1].min()) / np.ptp(points[:, 1])
        shade = np.clip((0.94 - r) * 5, 0, 1) * np.clip(1 - depth * 3, 0, 1)
        attr = mesh.attributes.new("bell_shadow", "FLOAT", "POINT")
        attr.data.foreach_set("value", shade.astype(np.float32))
        materials.update(mesh.materials)
    for mat in materials:
        tree = mat.node_tree
        surface = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"]
        original = surface.links[0].from_socket
        mask = tree.nodes.new("ShaderNodeAttribute")
        mask.attribute_name = "bell_shadow"
        dark = tree.nodes.new("ShaderNodeBsdfDiffuse")
        dark.inputs["Color"].default_value = (0.003, 0.002, 0.002, 1)
        mix = tree.nodes.new("ShaderNodeMixShader")
        tree.links.new(mask.outputs["Fac"], mix.inputs[0])
        tree.links.new(original, mix.inputs[1])
        tree.links.new(dark.outputs[0], mix.inputs[2])
        tree.links.new(mix.outputs[0], surface)


def _thrust_plate(col):
    mat = _mat("AUR_thrust_plate", (0.13, 0.13, 0.14), metallic=0.85, rough=0.42)
    plate = _cylinder("AUR_thrust_plate", 2.55, 0.42, col, mat, 72)
    return plate


def _collar(col, r=2.2, length=0.55):
    mat = _mat("AUR_collar", (0.52, 0.52, 0.54), metallic=0.6, rough=0.4)
    return _cylinder("AUR_hab_collar", r, length, col, mat, 72)


# ---------------------------------------------------------------- 組み立て
def build_aurora(
    ship_len_m: float = 36.0,
    interior: str = "light",
    collection: bpy.types.Collection | None = None,
    name: str = "AURORA",
    sun_dir_hint=(0.55, -0.35, 0.75),
) -> Ship:
    """interior: "none" | "light"(座席+コンソール) | "full"(+パイロット)。"""
    col = collection or bpy.data.collections.new(name)
    if collection is None:
        bpy.context.scene.collection.children.link(col)
    parts: dict[str, bpy.types.Object] = {}
    top: list = []           # ship root へぶら下げる最上位オブジェクト
    RX = lambda d: Matrix.Rotation(math.radians(d), 4, "X")
    RY = lambda d: Matrix.Rotation(math.radians(d), 4, "Y")
    RZ = lambda d: Matrix.Rotation(math.radians(d), 4, "Z")

    # --- 1) メインエンジン×3（開口を -Y。喉が +Y） ---
    bell0 = _load("p3_14", "bell_0", col, RX(-90), BELL_SCALE)
    _place(bell0, y_min=0.0, cx=0.0, cz=0.0, axis=False)
    _shade_bell(bell0)
    bells = [bell0]
    for i in (1, 2):
        bells.append(_clone(bell0, f"bell_{i}", col))
    for b, a in zip(bells, BELL_ANGLES):
        th = math.radians(a)
        b.location = (BELL_R * math.cos(th), bell0.location.y, BELL_R * math.sin(th))
    bpy.context.view_layer.update()
    bell_ymax = max(_bounds(b)[1][1] for b in bells)
    top += bells
    parts["p3_14_bell_x3"] = bells

    plate = _thrust_plate(col)
    plate.location = (0, bell_ymax - 0.32, 0)
    top.append(plate)
    plate_ymax = bell_ymax - 0.32 + 0.21

    # --- 2) トラス（軸Y） ---
    truss = _load("p3_08", "truss", col, None, 1.15)
    _place(truss, y_min=plate_ymax - 0.05, cx=0.0, cz=0.0, axis=False)
    top.append(truss)
    parts["p3_08_truss"] = truss
    y = _bounds(truss)[1][1]

    # --- 3) 金箔リング（軸X → Y） ---
    gold = _load("p3_13", "gold_ring", col, RZ(90), 0.72)
    _place(gold, y_min=y - 0.12, cx=0.0, cz=0.0)
    top.append(gold)
    parts["p3_13_gold_foil_ring"] = gold
    y = _bounds(gold)[1][1]

    # --- 4) 銀MLI円筒（手続き）＋推進剤タンクケージ×2 ---
    mli = _cylinder("AUR_silver_MLI", MLI_R, MLI_LEN, col, _silver_mli_material(), 96)
    mli.location = (0, y - 0.05 + MLI_LEN / 2, 0)
    top.append(mli)
    parts["procedural_silver_MLI"] = mli
    mli_c = mli.location.y
    y = mli_c + MLI_LEN / 2

    tank0 = _load("p3_11", "tank_cage_0", col, RY(90), 0.85)
    tank1 = _clone(tank0, "tank_cage_1", col)
    parts["p3_11_tank_cage_x2"] = [tank0, tank1]
    # 実際の取付は radial 関数で後述（pivot）
    # --- 5) 居住区A / 継手 / 居住区B ---
    sleeve = _collar(col, r=2.03, length=1.15)
    sleeve.location = (0, y + 0.28, 0)
    top.append(sleeve)
    habA = _load("p3_05", "hab_A", col)
    _place(habA, y_min=y - 0.08, cx=0.0, cz=0.0)
    top.append(habA)
    parts["p3_05_hab_a"] = habA
    ya0, ya1 = _bounds(habA)[0][1], _bounds(habA)[1][1]

    collar = _collar(col)
    collar.location = (0, ya1 - 0.05, 0)
    top.append(collar)

    habB = _load("p3_06", "hab_B", col)
    _place(habB, y_min=ya1 - 0.2, cx=0.0, cz=0.0)
    top.append(habB)
    parts["p3_06_hab_b"] = habB
    yb0, yb1 = _bounds(habB)[0][1], _bounds(habB)[1][1]

    # --- 6) 船首外殻（機首 +X → +Y） ---
    hull = _load("p3_01", "cockpit_hull", col, RZ(90))
    _place(hull, y_min=yb1 - 0.55, cx=0.0, cz=0.0)
    top.append(hull)
    parts["p3_01_cockpit_hull"] = hull
    hy0, hy1 = _bounds(hull)[0][1], _bounds(hull)[1][1]

    # --- 7) 機首先端のドッキング口（p3_07 を小さく） ---
    dock = _load("p3_07", "dock_collar", col, RZ(90), 0.46)
    _place(dock, y_min=hy1 - 0.55, cx=0.0, cz=0.0)
    top.append(dock)
    parts["p3_07_docking_ring"] = dock
    y_top = _bounds(dock)[1][1]

    # --- 8) ソーラーウィング 左右2対（後方=大、前方=小） ---
    wings = {}
    wing0 = _load("p3_09", "wing_aft_R", col, None, 0.90)
    wing_defs = [("aft_R", +1, 0.90, mli_c), ("aft_L", -1, 0.90, mli_c),
                 ("fwd_R", +1, 0.60, (yb0 + yb1) / 2 + 0.6), ("fwd_L", -1, 0.60, (yb0 + yb1) / 2 + 0.6)]
    for nm, side, sc, yc in wing_defs:
        w = wing0 if nm == "aft_R" else _clone(wing0, f"wing_{nm}", col)
        w.name = f"wing_{nm}"
        f = math.radians(WING_FEATHER_DEG) * (1 if side > 0 else -1)
        d = math.radians(WING_DIHEDRAL_DEG)
        rm = (RZ(180) if side < 0 else Matrix.Identity(4)) @ RY(-WING_DIHEDRAL_DEG) @ \
            Matrix.Rotation(f, 4, "X")
        _set_rot(w, rm)
        base_scale = wing0.scale.copy() if nm != "aft_R" else w.scale.copy()
        if nm.startswith("fwd"):
            w.scale = tuple(v * (sc / 0.90) for v in base_scale)
        bpy.context.view_layer.update()
        p = _pts(w)
        # 根元(ヨーク側)の端が船体表面に来るよう、船軸側の端を HAB_R に合わせ、Y/Z は中心合わせ
        if side > 0:
            dx = (HAB_R - 0.05) - p[:, 0].min()
        else:
            dx = -(HAB_R - 0.05) - p[:, 0].max()
        dy = yc - (p[:, 1].min() + p[:, 1].max()) / 2
        dz = 0.0     # 翼の Z は船軸高さ(0)基準。上反角/フェザーは回転で与えるため中心合わせはしない
        w.location = w.location + Vector((dx, dy, dz))
        bpy.context.view_layer.update()
        top.append(w)
        wings[nm] = w
    parts["p3_09_solar_wing_x4"] = list(wings.values())

    # --- 9) 周方向に取り付く部品（pivot＋表面接地） ---
    pivots = []

    def mount(obj, alpha_deg, y_c, radius, sink=0.06, tag=""):
        """obj は rot/scale 設定済み。真上(+Z)に接地させてから pivot を船軸まわりに alpha 回す。"""
        _place(obj, y_c=y_c, x_c=0.0, z_min=radius - sink)
        pv = bpy.data.objects.new(f"pivot_{tag or obj.name}", None)
        pv.empty_display_type = "ARROWS"
        pv.empty_display_size = 0.5
        col.objects.link(pv)
        pv.rotation_euler = (0, math.radians(alpha_deg), 0)
        bpy.context.view_layer.update()
        mw = obj.matrix_world.copy()
        obj.parent = pv
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj.matrix_basis = mw        # 親(pivot)の回転が後から掛かる
        pivots.append(pv)
        return pv

    # タンクケージ: MLI 円筒の下側左右(±135°)
    mount(tank0, 135.0, mli_c, MLI_R, tag="tank0")
    mount(tank1, -135.0, mli_c, MLI_R, tag="tank1")

    # ラジエーター 4 枚（長辺=船軸, 居住区A側面の±55°/±125°）
    rad0 = _load("p3_10", "radiator_0", col, RZ(90), 0.62)
    rads = [rad0] + [_clone(rad0, f"radiator_{i}", col) for i in range(1, 4)]
    for r_, a in zip(rads, (55.0, -55.0, 125.0, -125.0)):
        mount(r_, a, (ya0 + ya1) / 2, HAB_R, sink=0.02, tag=f"rad_{a:+.0f}")
    parts["p3_10_radiator_x4"] = rads

    # RCS 4 基: 居住区B後端の±45°/±135°
    rcs0 = _load("p3_15", "rcs_0", col, None, 0.8)
    rcss = [rcs0] + [_clone(rcs0, f"rcs_{i}", col) for i in range(1, 4)]
    for r_, a in zip(rcss, (45.0, -45.0, 135.0, -135.0)):
        mount(r_, a, yb0 + 0.9, HAB_R, tag=f"rcs_{a:+.0f}")
    parts["p3_15_rcs_x4"] = rcss

    # ディッシュ(居住区B上面, 少し横へ) / マスト(居住区A上面) / アーム(居住区B下面) / 配管(居住区A下面)
    dish = _load("p3_16", "dish", col, RZ(-25), 0.85)
    mount(dish, 12.0, yb0 + 4.2, HAB_R, tag="dish")
    mast = _load("p3_17", "sensor_mast", col, None, 0.9)
    mount(mast, -8.0, ya0 + 2.0, HAB_R, tag="mast")
    arm = _load("p3_18", "robotic_arm", col, RZ(90), 0.85)
    mount(arm, 180.0, yb0 + 3.8, HAB_R, tag="arm")
    pipe = _load("p3_19", "pipe_module", col, RZ(90), 0.9)
    mount(pipe, 180.0, ya0 + 3.5, HAB_R, tag="pipe")
    parts.update({"p3_16_high_gain_dish": dish, "p3_17_sensor_mast": mast,
                  "p3_18_robotic_arm": arm, "p3_19_pipe_module": pipe})
    top += pivots

    # --- 10) 全体を中心化 ---
    allp = np.concatenate([_pts(o) for o in top if o.type == "EMPTY" or _meshes(o)])  # pivot は子から
    mn, mx = allp.min(0), allp.max(0)
    mid = (mn[1] + mx[1]) / 2
    for o in top:
        o.location.y -= mid
    bpy.context.view_layer.update()
    length_units = float(mx[1] - mn[1])

    # --- 11) 内装（窓越しにだけ見える） ---
    ship_root = bpy.data.objects.new(name + "_ROOT", None)
    ship_root.empty_display_type = "SINGLE_ARROW"
    ship_root.empty_display_size = 3.0
    col.objects.link(ship_root)
    ship = Ship(root=ship_root, parts=parts, collection=col)

    glass_objs, interior_objs = _build_cockpit(hull, interior, col)
    ship.glass = glass_objs
    top += glass_objs + interior_objs

    # --- 12) 航行灯 ---
    ship.nav_lights = _nav_lights(col, wings, hull, plate)
    top += [n[0] for n in ship.nav_lights]
    for k, w in wings.items():
        p = _pts(w)
        tip = p[np.argmax(np.abs(p[:, 0]))]
        ship.wing_tips[k] = tuple(float(v) for v in tip)

    # --- 13) 親子付け・縮尺 ---
    bpy.context.view_layer.update()
    for o in top:
        o.parent = ship_root
        o.matrix_parent_inverse = Matrix.Identity(4)
    s = ship_len_m / length_units
    ship_root.scale = (s, s, s)
    ship_root["aurora_len_units"] = length_units
    ship_root["aurora_scale"] = s
    bpy.context.view_layer.update()

    ship.info = {"length_units": length_units, "scale": s, "ship_len_m": ship_len_m,
                 "parts": sorted(parts.keys()), "glass_panels": len(glass_objs)}
    return ship


# ---------------------------------------------------------------- コックピット（窓ガラス・内装）
def _boundary_loops(obj):
    """メッシュ境界エッジの閉ループをワールド座標で返す。"""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    mw = obj.matrix_world
    edges = [e for e in bm.edges if e.is_boundary]
    adj: dict[int, list] = {}
    for e in edges:
        a, b = e.verts[0].index, e.verts[1].index
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    seen, loops = set(), []
    for start in adj:
        if start in seen:
            continue
        comp, stack = [], [start]
        while stack:
            v = stack.pop()
            if v in seen:
                continue
            seen.add(v)
            comp.append(v)
            stack.extend(adj[v])
        # 並び順を辿る
        order, prev, cur = [comp[0]], None, comp[0]
        for _ in range(len(comp)):
            nxt = [n for n in adj[cur] if n != prev and n not in order[-2:]]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
            if cur == order[0]:
                break
            order.append(cur)
        loops.append([mw @ bm.verts[i].co for i in order])
    bm.free()
    return loops


def _glass_material():
    m = bpy.data.materials.get("AUR_window_glass") or bpy.data.materials.new("AUR_window_glass")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    lw = t.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.18
    gl = t.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value = (0.55, 0.68, 0.80, 1)
    gl.inputs["Roughness"].default_value = 0.04
    tr = t.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.05, 0.08, 0.10, 1)   # わずかに暗く（ティント）
    mix = t.nodes.new("ShaderNodeMixShader")
    t.links.new(lw.outputs["Fresnel"], mix.inputs[0])
    t.links.new(tr.outputs[0], mix.inputs[1])
    t.links.new(gl.outputs[0], mix.inputs[2])
    # 影レイは透過
    lp = t.nodes.new("ShaderNodeLightPath")
    mix2 = t.nodes.new("ShaderNodeMixShader")
    tr2 = t.nodes.new("ShaderNodeBsdfTransparent")
    t.links.new(lp.outputs["Is Shadow Ray"], mix2.inputs[0])
    t.links.new(mix.outputs[0], mix2.inputs[1])
    t.links.new(tr2.outputs[0], mix2.inputs[2])
    t.links.new(mix2.outputs[0], out.inputs["Surface"])
    return m


# 窓の輪郭（船首外殻ローカル、中心=bbox中心。上面図/側面図の実測 200px/m から読み取り）
#   kind "top": (x,y) を真上から垂直レイ、 "flank": (y,z) を側方から水平レイ（±X 対称）
_WINDOWS = [
    ("center", "top", [(-.55, 1.00), (-.30, .90), (.30, .90), (.55, 1.00), (.55, 1.70), (.30, 1.80), (-.30, 1.80), (-.55, 1.70)]),
    ("fwd_flank", "flank", [(0.88, 3.08), (0.82, 2.45), (0.97, 2.26), (1.72, 2.25), (1.88, 2.45), (1.20, 3.00)]),
    ("aft_flank", "flank", [(0.06, 2.50), (0.06, 3.05), (0.22, 3.18), (0.62, 3.18), (0.82, 3.00), (0.80, 2.40), (0.62, 2.32), (0.18, 2.38)]),
]


def _hull_bvh(hull):
    verts, polys, off = [], [], 0
    for m in _meshes(hull):
        mw = m.matrix_world
        verts += [mw @ v.co for v in m.data.vertices]
        polys += [tuple(i + off for i in p.vertices) for p in m.data.polygons]
        off += len(m.data.vertices)
    return BVHTree.FromPolygons(verts, polys)


def _window_glass(hull, col, mat, sink=0.05):
    """窓枠の外側リング（外皮が実在する所）のレイ交点を二次曲面でフィットし、開口内を補間した疑似ガラス面を作る。
    開口内へ直接レイを撃つと奥の内装/反対側の外皮に当たり破綻するため、必ず外側リングから推定する。"""
    bvh = _hull_bvh(hull)
    bpy.context.view_layer.update()
    t0 = hull.matrix_world.translation       # 素材原点(= 計測時の bbox 中心 XY, 底面 Z)
    cx, cy, zb = t0.x, t0.y, t0.z
    made = []

    def shoot(kind, name, sd, u, v):
        if kind == "top":
            x = u * sd if name != "center" else u
            o, d = Vector((cx + x, cy + v, 9.0)), Vector((0, 0, -1))
            uv = (x, v)
        else:
            o, d = Vector((cx + sd * 6.0, cy + u, zb + v)), Vector((-sd, 0, 0))
            uv = (u, v)
        r = bvh.ray_cast(o, d)
        return None if r[0] is None else (uv, float((r[0] - o).dot(d)), o, d)

    def basis(uv):
        u, v = uv
        return [1.0, u, v, u * u, u * v, v * v]

    for name, kind, poly in _WINDOWS:
        sides = (1,) if (kind == "top" and name == "center") else (1, -1)
        for sd in sides:
            P = np.array(poly)
            c2 = P.mean(0)
            ring = []
            for k in (1.35, 1.6):
                Q = c2 + (P - c2) * k
                for i in range(len(Q)):
                    ring.append(tuple(Q[i]))
                    ring.append(tuple((Q[i] + Q[(i + 1) % len(Q)]) / 2))
            samples = [shoot(kind, name, sd, u, v) for u, v in ring]
            samples = [q for q in samples if q is not None]
            if len(samples) < 8:
                print(f"[aurora] window {name} side{sd}: only {len(samples)} ring hits")
                continue
            depth = np.array([q[1] for q in samples])
            med = np.median(depth)
            inl = np.abs(depth - med) < 0.45
            A = np.array([basis(q[0]) for q in samples])
            coef, *_ = np.linalg.lstsq(A[inl], depth[inl], rcond=None)
            hits = []
            for u, v in c2 + (P - c2) * 1.02:
                uv = shoot(kind, name, sd, 0, 0)  # 方向/原点のテンプレート
                if kind == "top":
                    x = u * sd if name != "center" else u
                    uvp, o, d = (x, v), Vector((cx + x, cy + v, 9.0)), Vector((0, 0, -1))
                else:
                    uvp, o, d = (u, v), Vector((cx + sd * 6.0, cy + u, zb + v)), Vector((-sd, 0, 0))
                dp = float(np.dot(basis(uvp), coef))
                hits.append(o + d * (dp + sink))
            bm = bmesh.new()
            vs = [bm.verts.new(h) for h in hits]
            vc = bm.verts.new(sum(hits, Vector()) / len(hits))
            for i in range(len(vs)):
                bm.faces.new((vs[i], vs[(i + 1) % len(vs)], vc))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            me = bpy.data.meshes.new(f"AUR_glass_{name}_{sd}")
            bm.to_mesh(me)
            bm.free()
            o_ = bpy.data.objects.new(me.name, me)
            o_.data.materials.append(mat)
            col.objects.link(o_)
            made.append(o_)
    return made


def _build_cockpit(hull, interior, col):
    """窓開口を疑似ガラスで塞ぎ、窓越しに見える内装を置く。"""
    glass_objs, interior_objs = [], []
    hmn, hmx = _bounds(hull)
    glass_objs = _window_glass(hull, col, _glass_material())
    print(f"[aurora] glass panels created: {len(glass_objs)} (hull y {hmn[1]:.2f}..{hmx[1]:.2f}, z {hmn[2]:.2f}..{hmx[2]:.2f})")
    # 内装
    if interior != "none":
        seat = _load("p3_02", "cabin_seat", col, Matrix.Rotation(math.radians(-90), 4, "Z"), 1.0)
        cons = _load("p3_03", "cabin_console", col, Matrix.Rotation(math.radians(180), 4, "Z"), 1.0)
        t0 = hull.matrix_world.translation
        floor = t0.z + 0.55                      # 外殻内の床（素材ローカル z≈0.55）
        cons.scale = tuple(v * 0.55 for v in cons.scale)
        seat.scale = tuple(v * 0.75 for v in seat.scale)
        bpy.context.view_layer.update()
        _place(cons, y_c=t0.y + 1.05, x_c=t0.x, z_min=floor)
        _place(seat, y_c=t0.y + 0.10, x_c=t0.x, z_min=floor)
        hy = hmx[1] - hmn[1]
        interior_objs += [seat, cons]
        # コンソール画面の発光（シアン）。小さな面光源も添える
        pc = _pts(cons)
        cmn, cmx = pc.min(0), pc.max(0)
        scr = bpy.data.meshes.new("AUR_console_screen")
        bm = bmesh.new()
        w, d = (cmx[0] - cmn[0]) * 0.32, (cmx[1] - cmn[1]) * 0.16
        zc = cmn[2] + (cmx[2] - cmn[2]) * 0.78
        for sx in (-1, 1):
            vv = [bm.verts.new((sx * w * 0.9 + dx, (cmn[1] + cmx[1]) / 2 + dy, zc)) for dx, dy in
                  ((-w * 0.45, -d), (w * 0.45, -d), (w * 0.45, d), (-w * 0.45, d))]
            bm.faces.new(vv)
        bm.to_mesh(scr)
        bm.free()
        so = bpy.data.objects.new("AUR_console_screen", scr)
        so.data.materials.append(_mat("AUR_console_cyan", (0.05, 0.3, 0.35), emission=(0.1, 0.8, 0.95), strength=12.0))
        col.objects.link(so)
        interior_objs.append(so)
        li = bpy.data.lights.new("AUR_cabin_fill", "POINT")
        li.energy = 150.0
        li.color = (1.0, 0.82, 0.62)
        li.shadow_soft_size = 0.3
        lo = bpy.data.objects.new("AUR_cabin_fill", li)
        lo.location = ((cmn[0] + cmx[0]) / 2, t0.y + 0.2, t0.z + 2.1)
        col.objects.link(lo)
        interior_objs.append(lo)
        if interior == "full":
            pil = _load("p3_04", "cabin_pilot", col, Matrix.Rotation(math.radians(-90), 4, "Z"), 0.95)
            _place(pil, y_c=t0.y - 0.5, x_c=t0.x, z_min=floor)
            interior_objs.append(pil)
    return glass_objs, interior_objs


# ---------------------------------------------------------------- 航行灯
def _nav_lights(col, wings, hull, plate):
    out = []

    def sph(name, pos, color, size=0.09):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=size)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        m = _mat(f"AUR_nav_{name}", color, emission=color, strength=0.0)
        o.data.materials.append(m)
        o.location = pos
        col.objects.link(o)
        return o, m

    for k in ("aft_R", "aft_L", "fwd_R", "fwd_L"):
        w = wings[k]
        p = _pts(w)
        tip = p[np.argmax(np.abs(p[:, 0]))]
        right = tip[0] > 0
        color = (0.1, 1.0, 0.2) if right else (1.0, 0.05, 0.05)
        pos = (tip[0], tip[1], tip[2] + 0.035)
        o, m = sph(f"nav_{k}", pos, color)
        out.append((o, m, "steady" if k.startswith("aft") else "steady"))
    t0 = hull.matrix_world.translation
    hit = _hull_bvh(hull).ray_cast(Vector((t0.x, t0.y - 1.6, 9.0)), Vector((0, 0, -1)))
    o, m = sph("strobe_top", (t0.x, t0.y - 1.6, (hit[0].z if hit[0] else t0.z + 3.4) + 0.08), (1, 1, 1), size=0.12)
    out.append((o, m, "strobe"))
    o, m = sph("strobe_aft", (0, plate.location.y, 2.58), (1, 1, 1))
    out.append((o, m, "strobe"))
    return out


def animate_nav_lights(ship: Ship, f_start=1, f_end=264, fps=24, peak=16.0):
    """航行灯: 常時点灯(弱)＋ストロボ(周期1.5s・パルス約0.1s)。Emission Strength を per-frame キー。"""
    for o, m, kind in ship.nav_lights:
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        sock = b.inputs["Emission Strength"]
        for f in range(f_start, f_end + 1):
            if kind == "strobe":
                ph = ((f - f_start) / fps) % 1.5
                v = peak * 2.0 if ph < 0.1 else 0.0
            else:
                v = peak * 0.22
            sock.default_value = v
            sock.keyframe_insert("default_value", frame=f)
        if m.node_tree.animation_data and m.node_tree.animation_data.action:
            for fc in m.node_tree.animation_data.action.fcurves if hasattr(m.node_tree.animation_data.action, "fcurves") else []:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


# ---------------------------------------------------------------- 検査
def report_gaps(ship: Ship, pairs=None, sample_stride=25):
    """隣接部品の最小距離(≈0 なら接触/めり込み、大きいと浮き)を一覧出力。"""
    P = ship.parts
    names = pairs or [("p3_08_truss", "p3_13_gold_foil_ring"), ("p3_13_gold_foil_ring", "procedural_silver_MLI"),
                      ("procedural_silver_MLI", "p3_05_hab_a"), ("p3_05_hab_a", "p3_06_hab_b"),
                      ("p3_06_hab_b", "p3_01_cockpit_hull"), ("p3_01_cockpit_hull", "p3_07_docking_ring")]
    out = {}

    def tree(o):
        dg = bpy.context.evaluated_depsgraph_get()
        verts, polys, off = [], [], 0
        for m in (_meshes(o) if o.type == "EMPTY" else [o]):
            if m.type != "MESH":
                continue
            me = m.data
            mw = m.matrix_world
            verts += [tuple(mw @ v.co) for v in me.vertices]
            polys += [tuple(i + off for i in p.vertices) for p in me.polygons if len(p.vertices) >= 3]
            off += len(me.vertices)
        return BVHTree.FromPolygons(verts, polys), verts

    for a, b in names:
        if a not in P or b not in P:
            continue
        ta, va = tree(P[a])
        tb, vb = tree(P[b])
        best = 1e9
        for v in va[::sample_stride]:
            r = tb.find_nearest(Vector(v))
            if r and r[0] is not None:
                best = min(best, r[3])
        out[f"{a} ↔ {b}"] = round(best, 4)
        print(f"[aurora][gap] {a} <-> {b}: {best:.4f} units")
    return out
