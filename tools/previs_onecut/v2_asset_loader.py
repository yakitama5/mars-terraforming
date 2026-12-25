"""v2 ギャラリー全80件を Blender へ安全に読み込む共通ローダー。

使い方（Blender 内。Blender 5.3.1 で検証）:
    import sys; sys.path.insert(0, "<repo>/tools/previs_onecut")
    import v2_asset_loader as L
    root = L.load_v2_asset("p1_08_swing_arm_crew", ground=True)
    root.location = (10, 0, 0)           # 配置・回転・ヨーは root に対して行う

階層（Apply Scale を使わず、順序を構造で固定する）:

    root  (Empty, scale = 目標寸法/傾き補正後の最大寸法 × scale_mult。配置はここ)
     └ fix (Empty, rotation = 傾き補正, location.z = 底面接地/中心寄せのオフセット)
        └ 取り込んだ Armature・Mesh（元の親子関係とスキンをそのまま保持）

評価順は「傾き補正 → 寸法スケーリング → 接地」。接地オフセットは fix のローカルで
`-底面Z` を与え、root の一様スケールが掛かるので、スケールを後から変えても底面は Z=0 のまま。
Armature・ウェイト・アニメーションには一切手を入れない（Apply Scale 不使用）。

元モデルは読み取りのみ。Drive・Tripo には触れない。
"""
from __future__ import annotations

import csv
import math
import os

import bpy
import numpy as np
from mathutils import Euler, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(_HERE, "assets")
MODELS = os.path.join(ASSETS, "v2_gallery_models")
MASTER = os.path.join(ASSETS, "manifests", "dearmars_assets_master.csv")

# 検証済みの初期傾き補正（度, XYZ オイラー）。blender_qa_report.md の実測に基づく。
# 符号は tests（`python -m` ではなく Blender 内 selftest）で主軸が Z に揃うことを確認している。
DEFAULT_TILT_FIX_DEG: dict[str, tuple[float, float, float]] = {
    "p1_04_service_module": (0.0, 5.0, 0.0),
    "p4_05": (46.0, 0.0, 0.0),
}

NONCOLOR_SOCKETS = ("Normal", "Roughness", "Metallic")
SRGB_SOCKETS = ("Base Color",)


# ---------------------------------------------------------------- 検索
def _csv_rows() -> dict[str, dict]:
    if not os.path.exists(MASTER):
        return {}
    with open(MASTER, encoding="utf-8", newline="") as f:
        return {r["id"].strip(): r for r in csv.DictReader(f)}


def resolve_asset(asset_id: str) -> tuple[str, str]:
    """`p1_08` のような接頭辞でも一意なら解決する。(完全ID, ファイルパス) を返す。"""
    files = [f for f in os.listdir(MODELS) if f.endswith((".fbx", ".glb"))]
    keyed = {f.split("__reuse__")[0].removesuffix(".fbx").removesuffix(".glb"): f for f in files}
    if asset_id in keyed:
        return asset_id, os.path.join(MODELS, keyed[asset_id])
    hits = [k for k in keyed if k.startswith(asset_id + "_") or k == asset_id]
    if len(hits) != 1:
        raise FileNotFoundError(f"asset {asset_id!r}: {len(hits)} candidates {hits[:5]}")
    return hits[0], os.path.join(MODELS, keyed[hits[0]])


def _tilt_for(full_id: str) -> tuple[float, float, float]:
    for key, v in DEFAULT_TILT_FIX_DEG.items():
        if full_id == key or full_id.startswith(key + "_"):
            return v
    return (0.0, 0.0, 0.0)


# ---------------------------------------------------------------- 取り込み
def _bone_shape_objects(objs) -> set:
    """glTF 取り込みがボーン表示用に作る球（Icosphere 等）。pose bone の custom_shape で厳密に特定する。"""
    out = set()
    for o in objs:
        if o.type == "ARMATURE" and o.pose:
            for b in o.pose.bones:
                if b.custom_shape:
                    out.add(b.custom_shape)
    return out


def _import(path: str) -> list:
    before = set(bpy.data.objects)
    if path.endswith(".fbx"):
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def _mesh_points(objs) -> np.ndarray:
    """ワールド空間の頂点群（リグはレスト姿勢）。ボーン球は呼び出し前に除外済み。"""
    chunks = []
    for o in objs:
        if o.type != "MESH" or not len(o.data.vertices):
            continue
        a = np.empty(len(o.data.vertices) * 3, dtype=np.float64)
        o.data.vertices.foreach_get("co", a)
        m = np.array(o.matrix_world)
        chunks.append(a.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
    if not chunks:
        raise ValueError("no mesh vertices")
    return np.concatenate(chunks)


# ---------------------------------------------------------------- PBR 検査
def _upstream_images(sock, seen=None):
    seen = seen if seen is not None else set()
    found = []
    for link in sock.links:
        n = link.from_node
        if n.as_pointer() in seen:
            continue
        seen.add(n.as_pointer())
        if n.type == "TEX_IMAGE":
            found.append(n)
        else:
            for i in n.inputs:
                if i.is_linked:
                    found.extend(_upstream_images(i, seen))
    return found


def check_pbr(objs, fix: bool = True) -> list[str]:
    """Base Color=sRGB、Normal/Roughness/Metallic=Non-Color を確認し、fix=True なら画像側を直す。"""
    issues: list[str] = []
    mats = {s.material for o in objs if o.type == "MESH" for s in o.material_slots if s.material}
    for mat in mats:
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) \
            if mat.use_nodes and mat.node_tree else None
        if bsdf is None:
            issues.append(f"{mat.name}:no_principled")
            continue
        for name in ("Base Color", *NONCOLOR_SOCKETS):
            sock = bsdf.inputs[name]
            if not sock.is_linked:
                issues.append(f"{mat.name}:{name}:unlinked")
                continue
            want = "sRGB" if name in SRGB_SOCKETS else "Non-Color"
            for t in _upstream_images(sock):
                img = t.image
                if img is None:
                    issues.append(f"{mat.name}:{name}:no_image")
                elif img.colorspace_settings.name != want:
                    if fix:
                        img.colorspace_settings.name = want
                    issues.append(f"{mat.name}:{name}:colorspace_{'fixed' if fix else 'wrong'}")
    return issues


# ---------------------------------------------------------------- 本体
def load_v2_asset(
    asset_id: str,
    *,
    target_size_m: float | None = None,
    scale_mult: float = 1.0,
    tilt_fix_deg: tuple[float, float, float] | None = None,
    ground: bool = False,
    center_xy: bool = False,
    collection: bpy.types.Collection | None = None,
    name: str | None = None,
    fix_pbr: bool = True,
):
    """資産を読み込み root Empty を返す。

    target_size_m: 傾き補正後バウンディングボックスの最大辺をこの長さにする。省略時は CSV の値、
        それも無ければ等倍。scale_mult は上に掛ける任意倍率。
    tilt_fix_deg: None なら内蔵辞書。(0,0,0) を渡せば補正なし。
    ground: 傾き補正後の底面を root ローカル Z=0 に置く。center_xy: XY の中心を原点へ。
    戻り値の root["v2_info"] 相当は root.get("v2_*") カスタムプロパティに格納。
    """
    full_id, path = resolve_asset(asset_id)
    objs = _import(path)

    # 1) ボーン球などの除外（deleteする前に参照を外す）
    shapes = _bone_shape_objects(objs)
    for o in objs:
        if o.type == "ARMATURE" and o.pose:
            for b in o.pose.bones:
                b.custom_shape = None
    shape_names = {o.name for o in shapes}
    objs = [o for o in objs if o.name not in shape_names]
    for n in shape_names:
        bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)

    # 2) 計測は階層を作る前のワールド座標で行い、傾き補正を解析的に掛ける
    pts = _mesh_points(objs)
    tilt = tuple(tilt_fix_deg) if tilt_fix_deg is not None else _tilt_for(full_id)
    R = Euler(tuple(math.radians(a) for a in tilt), "XYZ").to_matrix()
    Rn = np.array(R)
    pts = pts @ Rn.T
    mn, mx = pts.min(axis=0), pts.max(axis=0)
    max_dim = float((mx - mn).max())
    if max_dim <= 0:
        raise ValueError(f"{full_id}: degenerate bbox")

    if target_size_m is None:
        row = _csv_rows().get(full_id.split("__")[0]) or _csv_rows().get(full_id) or {}
        try:
            target_size_m = float(row.get("target_size_m") or 0) or None
        except ValueError:
            target_size_m = None
    s = (target_size_m / max_dim if target_size_m else 1.0) * scale_mult

    # 3) 階層: root(scale) > fix(tilt + 接地) > 取り込み物
    label = name or full_id
    root = bpy.data.objects.new(label, None)
    fix = bpy.data.objects.new(label + "_fix", None)
    root.empty_display_type = fix.empty_display_type = "PLAIN_AXES"
    fix.parent = root
    fix.rotation_euler = Euler(tuple(math.radians(a) for a in tilt), "XYZ")
    off = np.zeros(3)
    if center_xy:
        off[:2] = -(mn[:2] + mx[:2]) / 2
    if ground:
        off[2] = -mn[2]
    fix.location = tuple(off)  # 回転後の座標で測った値。root の一様スケールが後から掛かる
    root.scale = (s, s, s)

    col = collection or bpy.data.collections.new(f"v2_{label}")
    if collection is None:
        bpy.context.scene.collection.children.link(col)
    for o in (root, fix):
        col.objects.link(o)

    # 取り込み物のうち親を持たないものだけを fix にぶら下げる（元の子孫関係は保持）
    top = [o for o in objs if o.parent is None or o.parent not in objs]
    for o in top:
        mw = o.matrix_world.copy()
        o.parent = fix
        # 親の逆行列を使わず、取り込み時のワールド姿勢をそのまま fix ローカルへ移す
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = mw
    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)

    issues = check_pbr(objs, fix=fix_pbr)
    root["v2_id"] = full_id
    root["v2_tilt_deg"] = list(tilt)
    root["v2_scale"] = s
    root["v2_src_max_dim_tilted"] = max_dim
    root["v2_pbr_issues"] = ";".join(issues)
    root["v2_armatures"] = sum(1 for o in objs if o.type == "ARMATURE")
    bpy.context.view_layer.update()
    return root


def world_bounds(root) -> tuple[np.ndarray, np.ndarray]:
    """root 配下メッシュのワールド bbox（検証用。リグはレスト姿勢）。"""
    objs = [o for o in bpy.data.objects if o.type == "MESH" and _is_descendant(o, root)]
    p = _mesh_points(objs)
    return p.min(axis=0), p.max(axis=0)


def _is_descendant(o, root) -> bool:
    while o is not None:
        if o == root:
            return True
        o = o.parent
    return False


def selftest(ids=("p1_04", "p4_05", "p2_06", "p4_02", "p1_08")) -> None:
    for i in ids:
        r = load_v2_asset(i, ground=True)
        mn, mx = world_bounds(r)
        print(f"[selftest] {r['v2_id']} scale={r['v2_scale']:.4f} dims={np.round(mx-mn,3)} "
              f"minZ={mn[2]:.4f} arm={r['v2_armatures']} pbr={r['v2_pbr_issues'] or 'ok'}")
