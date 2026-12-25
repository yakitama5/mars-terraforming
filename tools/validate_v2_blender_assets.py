"""v2 ギャラリー全80件を Blender で実読込し、形状・スケール・PBR・リグを計測する。

実行: blender --background --python tools/validate_v2_blender_assets.py -- [--only ID ...]
入力: tools/previs_onecut/assets/v2_gallery_models/（collect_v2_gallery_models.py で作成）
      tools/previs_onecut/assets/manifests/dearmars_assets_master.csv
出力: tools/previs_onecut/assets/manifests/v2_blender_metrics.json
元モデルは読み取りのみ。
"""
import csv
import json
import os
import sys
import time
import traceback

import bpy
import numpy as np
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ASSETS = os.path.join(ROOT, "tools/previs_onecut/assets")
MODELS = os.path.join(ASSETS, "v2_gallery_models")
MASTER = os.path.join(ASSETS, "manifests/dearmars_assets_master.csv")
OUT = os.path.join(ASSETS, "manifests/v2_blender_metrics.json")
NONCOLOR_SOCKETS = ("Normal", "Roughness", "Metallic")
SRGB_SOCKETS = ("Base Color",)
KEY_BONES = ("Hip", "Pelvis", "Spine", "Head", "Neck", "L_Upperarm", "L_Forearm", "L_Thigh", "L_Calf",
             "R_Upperarm", "R_Forearm", "R_Thigh", "R_Calf")


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for blk in (bpy.data.images, bpy.data.materials, bpy.data.meshes):
        for b in list(blk):
            blk.remove(b)


def import_model(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        bpy.ops.import_scene.gltf(filepath=path)


def upstream_images(sock, seen=None):
    """ソケット上流にある画像テクスチャノードを (node, via_normal_map) で集める。"""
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
                    found.extend(upstream_images(i, seen))
    return found


def image_state(img):
    if img is None:
        return "no_image"
    if img.packed_file or img.has_data:
        return "ok"
    p = bpy.path.abspath(img.filepath)
    return "ok" if p and os.path.exists(p) else "missing"


def check_material(mat):
    r = {"name": mat.name, "principled": False, "sockets": {}, "issues": []}
    if not mat.use_nodes or not mat.node_tree:
        r["issues"].append("no_nodes")
        return r
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        r["issues"].append("no_principled")
        return r
    r["principled"] = True
    for name in ("Base Color", "Normal", "Roughness", "Metallic"):
        s = bsdf.inputs[name]
        info = {"linked": s.is_linked, "images": []}
        if s.is_linked:
            for t in upstream_images(s):
                img = t.image
                cs = img.colorspace_settings.name if img else None
                st = image_state(img)
                info["images"].append({"image": img.name if img else None, "colorspace": cs, "state": st})
                if st != "ok":
                    r["issues"].append(f"{name}:image_{st}")
                if name in NONCOLOR_SOCKETS and cs != "Non-Color":
                    r["issues"].append(f"{name}:colorspace_{cs}")
                if name in SRGB_SOCKETS and cs not in ("sRGB",):
                    r["issues"].append(f"{name}:colorspace_{cs}")
            if not info["images"]:
                info["note"] = "linked_non_image"
        else:
            if name == "Base Color":
                r["issues"].append("Base Color:unlinked")
            else:
                info["value"] = (list(s.default_value)[:3] if hasattr(s.default_value, "__len__") else float(s.default_value)) if name != "Normal" else None
                r["issues"].append(f"{name}:unlinked")
        r["sockets"][name] = info
    return r


def measure():
    # glTF インポートがボーン表示用に作る球などのカスタムシェイプは計測から除外する
    shapes = {b.custom_shape for o in bpy.context.scene.objects if o.type == "ARMATURE"
              for b in o.pose.bones if b.custom_shape}
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o not in shapes]
    pts = []
    verts = faces = 0
    mn = Vector((1e18,) * 3)
    mx = Vector((-1e18,) * 3)
    mats = {}
    for o in meshes:
        verts += len(o.data.vertices)
        arr = np.empty(len(o.data.vertices) * 3, dtype=np.float64)
        o.data.vertices.foreach_get("co", arr)
        mw = np.array(o.matrix_world)
        pts.append(arr.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])
        faces += len(o.data.polygons)
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector(map(min, mn, w))
            mx = Vector(map(max, mx, w))
        for s in o.material_slots:
            if s.material:
                mats[s.material.name] = s.material
    dims = (mx - mn) if meshes else Vector((0, 0, 0))
    arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    arm_info = []
    for a in arms:
        names = [b.name for b in a.data.bones]
        arm_info.append({
            "name": a.name, "bones": len(names), "sample": names[:8],
            "key_bones_found": [k for k in KEY_BONES if any(k.lower() == n.lower().split(":")[-1] for n in names)],
        })
    skinned = sum(1 for o in meshes if any(m.type == "ARMATURE" for m in o.modifiers))
    tilt = {}
    if pts:
        P = np.concatenate(pts)
        P = P - P.mean(axis=0)
        w, v = np.linalg.eigh(np.cov(P.T))
        ax = v[:, -1] * (1 if v[2, -1] >= 0 else -1)  # 最大分散軸（Z+ 側へ向ける）
        tilt = {"principal_axis": [round(float(x), 4) for x in ax],
                "principal_tilt_from_z_deg": round(float(np.degrees(np.arccos(min(1, abs(ax[2]))))), 1),
                "axis_ratio": round(float(np.sqrt(w[-1] / max(w[-2], 1e-12))), 2)}
    return {
        **tilt,
        "mesh_objects": len(meshes), "vertices": verts, "faces": faces,
        "bbox_min": [round(v, 4) for v in mn], "bbox_max": [round(v, 4) for v in mx],
        "dims_m": [round(v, 4) for v in dims], "max_dim_m": round(max(dims), 4),
        "bottom_z": round(mn.z, 4) if meshes else None,
        "armatures": arm_info, "skinned_meshes": skinned,
        "materials": [check_material(m) for m in mats.values()],
    }


def main():
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = [a for a in only if a != "--only"]
    rows = list(csv.DictReader(open(MASTER, encoding="utf-8", newline="")))
    files = {}
    for f in os.listdir(MODELS):
        if f.endswith((".fbx", ".glb")):
            files[f.split("__reuse__")[0].removesuffix(".fbx")] = f
    results = []
    for r in rows:
        rid = r["id"].strip()
        if only and rid not in only:
            continue
        if r["status"].strip() not in ("done", "reuse"):
            continue
        rec = {"id": rid, "status": r["status"], "target_size_m": float(r["target_size_m"] or 0),
               "file": files.get(rid), "import_ok": False, "errors": []}
        if not rec["file"]:
            rec["errors"].append("file_not_found")
            results.append(rec)
            continue
        path = os.path.join(MODELS, rec["file"])
        rec["format"] = os.path.splitext(rec["file"])[1][1:]
        rec["size_bytes"] = os.path.getsize(path)
        t0 = time.time()
        try:
            reset()
            import_model(path)
            m = measure()
            rec.update(m)
            rec["import_ok"] = m["mesh_objects"] >= 1
            if not rec["import_ok"]:
                rec["errors"].append("no_mesh")
            if rec["target_size_m"] and m["max_dim_m"] > 0:
                rec["recommended_scale"] = round(rec["target_size_m"] / m["max_dim_m"], 5)
            issues = sorted({i for mm in m["materials"] for i in mm["issues"]})
            rec["pbr_issues"] = issues
            rec["pbr_ok"] = not issues and bool(m["materials"])
        except Exception as e:
            rec["errors"].append(f"{type(e).__name__}: {e}")
            rec["traceback"] = traceback.format_exc()[-600:]
        rec["import_sec"] = round(time.time() - t0, 2)
        print(f"[{rid}] ok={rec['import_ok']} dims={rec.get('dims_m')} issues={rec.get('pbr_issues')} err={rec['errors']}", flush=True)
        results.append(rec)
    if only:
        print("--only 指定のため JSON は書き出しません")
        return
    doc = {"blender": bpy.app.version_string, "count": len(results), "assets": results}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print("wrote", OUT)


main()
