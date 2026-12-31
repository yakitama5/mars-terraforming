#!/usr/bin/env python3
"""ゲーム用の軽量 GLB と変換後の .fsceneb が、100モデル前提の容量・性能予算に収まるかを検査する。"""

import argparse
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "tool/game_assets/catalog_plan.json"
RUNTIME = ROOT / "assets/game/models"
GENERATED = ROOT / "flutter_scene_generated"
KB, MB = 1024, 1024 * 1024
GLB_MAX, GLB_MAX_TIER_S, GLB_MAX_1024 = 650 * KB, 850 * KB, 1200 * KB
GLB_TOTAL_MAX, SCENE_TOTAL_MAX = 38 * MB, 36 * MB
MAX_MATERIALS = 3


def load_plan(path=PLAN):
    models = json.loads(Path(path).read_text(encoding="utf-8"))["models"]
    plan = {m["asset_id"]: m for m in models}
    if len(plan) != len(models):
        raise ValueError(f"{path} の asset_id が重複しています")
    return plan


def split_glb(data):
    """GLB 2.0 を JSON とバイナリチャンクに分ける。"""
    if data[:8] != b"glTF\x02\x00\x00\x00" or struct.unpack_from("<I", data, 8)[0] != len(data):
        raise ValueError("GLB 2.0 のヘッダが不正です")
    chunks, offset = {}, 12
    while offset < len(data):
        size, kind = struct.unpack_from("<I4s", data, offset)
        chunks[kind] = data[offset + 8:offset + 8 + size]
        offset += 8 + size
    return json.loads(chunks[b"JSON"]), chunks.get(b"BIN\0", b"")


def image_size(blob):
    """PNG / JPEG の (幅, 高さ) を読む。"""
    if blob[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", blob[16:24])
    if blob[:2] == b"\xff\xd8":
        i = 2
        while i + 9 <= len(blob):
            if blob[i] != 0xFF:
                break
            marker = blob[i + 1]
            if marker == 0xFF:
                i += 1
                continue
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                height, width = struct.unpack(">HH", blob[i + 5:i + 9])
                return width, height
            i += 2 + struct.unpack(">H", blob[i + 2:i + 4])[0]
    raise ValueError("対応していない画像形式です")


def texture_images(document):
    """画像の役割から番号を引く。遮蔽・粗さ・金属度は1枚（orm）を共用する。"""
    roles = {}
    for material in document.get("materials", []):
        pbr = material.get("pbrMetallicRoughness", {})
        for role, info in (("albedo", pbr.get("baseColorTexture")), ("orm", pbr.get("metallicRoughnessTexture")),
                           ("orm", material.get("occlusionTexture")), ("normal", material.get("normalTexture"))):
            if info:
                image = document["textures"][info["index"]]["source"]
                if roles.setdefault(role, image) != image:
                    raise ValueError(f"{role} の画像が複数あります")
    return roles


def inspect_glb(data):
    """描画に渡る頂点・三角形・画像・外形を、書き出し後の実データから数える。"""
    doc, binary = split_glb(data)
    accessors = doc.get("accessors", [])
    verts, tris, lows, highs = 0, 0, [], []
    for mesh in doc.get("meshes", []):
        for prim in mesh["primitives"]:
            if prim.get("mode", 4) != 4:
                raise ValueError("三角形以外のプリミティブがあります")
            position = accessors[prim["attributes"]["POSITION"]]
            verts += position["count"]
            count = accessors[prim["indices"]]["count"] if "indices" in prim else position["count"]
            tris += count // 3
            lows.append(position["min"])
            highs.append(position["max"])
    images, png = [], True
    for image in doc.get("images", []):
        view = doc["bufferViews"][image["bufferView"]]
        start = view.get("byteOffset", 0)
        blob = binary[start:start + view["byteLength"]]
        png &= blob[:8] == b"\x89PNG\r\n\x1a\n"
        images.append(list(image_size(blob)))
    return {
        "tris": tris, "verts": verts, "images": images, "png": png, "bytes": len(data),
        "textures": {role: images[index] for role, index in texture_images(doc).items()},
        "tangents": all("TANGENT" in p["attributes"] for m in doc.get("meshes", []) for p in m["primitives"]),
        "materials": len(doc.get("materials", [])),
        "min": [round(min(v), 5) for v in zip(*lows)], "max": [round(max(v), 5) for v in zip(*highs)],
        "nodes_transformed": any(k in n for n in doc.get("nodes", [])
                                 for k in ("matrix", "translation", "rotation", "scale")),
        "animated": bool(doc.get("animations") or doc.get("skins")),
        "generator": doc["asset"].get("generator"),
    }


def violations(info, spec):
    """1モデル分の予算違反。optimize_glb.py の書き出し検証と共用する。"""
    errors = []

    def require(ok, message):
        if not ok:
            errors.append(message)

    require(0 < info["tris"] <= spec["target_tris"], f"三角形 {info['tris']} > {spec['target_tris']}")
    require(0 < info["verts"] <= spec["max_verts"], f"頂点 {info['verts']} > {spec['max_verts']}")
    limit = GLB_MAX_1024 if spec["tex_size"] >= 1024 else GLB_MAX_TIER_S if spec["tier"] == "S" else GLB_MAX
    require(info["bytes"] <= limit, f"GLB {info['bytes']} bytes > {limit}")
    require(info["materials"] <= MAX_MATERIALS, f"マテリアル {info['materials']} > {MAX_MATERIALS}")
    size, small, textures = spec["tex_size"], spec["pbr_tex_size"], info["textures"]
    # 法線は --no-normal-map で省ける。あるときは接線も必要になる。
    require(textures.get("albedo") == [size, size], f"BaseColor {textures.get('albedo')}（計画は {size}px）")
    require(textures.get("orm") == [small, small], f"ORM {textures.get('orm')}（計画は {small}px）")
    require(textures.get("normal", [small, small]) == [small, small], f"法線 {textures.get('normal')}（計画は {small}px）")
    require("normal" not in textures or info["tangents"], "法線画像に対する接線がありません")
    require(len(info["images"]) == len(textures) <= 3, f"使わない画像があります: {info['images']}")
    require(info["png"], "PNG 以外の画像があります（KTX2 化で二重に劣化します）")
    require(all(w % 4 == 0 and h % 4 == 0 for w, h in info["images"]), "テクスチャ寸法が4の倍数ではありません")
    require(not info["animated"], "アニメーションまたはスキンが残っています")
    require(not info["nodes_transformed"], "ノードに未適用の変換が残っています")
    low, high = info["min"], info["max"]
    require(abs(low[1]) < 1e-3, f"底面が原点にありません: {low[1]}")
    require(all(abs(low[a] + high[a]) < 2e-3 for a in (0, 2)), "水平中心が原点にありません")
    width = max(high[0] - low[0], high[2] - low[2])
    require(abs(width - spec["footprint_unit"]) < 2e-3, f"水平幅 {width:.4f} ≠ {spec['footprint_unit']}")
    return errors


def converted_scenes():
    """ビルドフックのマニフェストから、変換元の GLB → .fsceneb を引く。"""
    manifest = GENERATED / "manifest.json"
    if not manifest.is_file():
        return {}
    entries = json.loads(manifest.read_text(encoding="utf-8")).get("entries", [])
    return {e["source"]: GENERATED / e["file"] for e in entries if e.get("family") == "scene" and "source" in e}


def scene_bytes(path, scenes):
    """変換結果の (容量, GLB より古いか)。古い結果は計測に使わない。"""
    scene = scenes.get(path.relative_to(ROOT).as_posix())
    if not scene or not scene.is_file():
        return None, False
    if scene.stat().st_mtime < path.stat().st_mtime:
        return None, True
    return scene.stat().st_size, False


def forecast(rows, plan, key):
    """計画の各ティアを、同じティアの実測平均（なければ三角形数で按分）で補って100点を予測する。"""
    known = [r for r in rows if r.get(key)]
    if not known:
        return None
    per_tri = sum(r[key] for r in known) / sum(plan[r["asset_id"]]["target_tris"] for r in known)
    total = 0
    measured = {r["asset_id"]: r[key] for r in known}
    for spec in plan.values():
        same = [r[key] for r in known if plan[r["asset_id"]]["tier"] == spec["tier"]]
        total += measured.get(spec["asset_id"],
                              sum(same) / len(same) if same else per_tri * spec["target_tris"])
    return round(total)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="結果を JSON で出力")
    args = parser.parse_args()
    plan = load_plan()
    rows, errors, stale = [], [], []
    scenes = converted_scenes()
    for path in sorted(RUNTIME.glob("*.glb")):
        key = path.stem
        if key not in plan:
            errors.append(f"{key}: catalog_plan.json にありません")
            continue
        try:
            info = inspect_glb(path.read_bytes())
        except (ValueError, KeyError, IndexError, struct.error) as error:
            errors.append(f"{key}: GLB を解析できません ({error})")
            continue
        errors.extend(f"{key}: {e}" for e in violations(info, plan[key]))
        size, outdated = scene_bytes(path, scenes)
        if outdated:
            stale.append(key)
        rows.append({"asset_id": key, "tier": plan[key]["tier"], **info,
                     "fsceneb_bytes": size})
    totals = {}
    for key, limit, label in (("bytes", GLB_TOTAL_MAX, "GLB"), ("fsceneb_bytes", SCENE_TOTAL_MAX, ".fsceneb")):
        total = sum(r[key] or 0 for r in rows)
        predicted = forecast(rows, plan, key)
        totals[label] = {"count": sum(bool(r[key]) for r in rows), "total": total,
                         "forecast_100": predicted, "limit": limit}
        if total > limit:
            errors.append(f"{label} 合計 {total} bytes > {limit}")
        if predicted and predicted > limit:
            errors.append(f"{label} 100モデル予測 {predicted} bytes > {limit}")
    if not rows:
        errors.append(f"検査する GLB がありません: {RUNTIME.relative_to(ROOT)}")
    if args.json:
        print(json.dumps({"models": rows, "totals": totals, "stale": stale, "errors": errors}, ensure_ascii=False, indent=2))
    else:
        print(f"{'asset_id':<30}{'tier':>5}{'tris':>7}{'verts':>7}{'tex':>13}{'glb':>9}{'fsceneb':>9}")
        for r in rows:
            tex = "+".join(str(r["textures"][k][0]) for k in ("albedo", "orm", "normal") if k in r["textures"])
            print(f"{r['asset_id']:<30}{r['tier']:>5}{r['tris']:>7}{r['verts']:>7}{tex:>13}"
                  f"{r['bytes']:>9}{r['fsceneb_bytes'] or '-':>9}")
        for label, t in totals.items():
            predicted = f"{t['forecast_100'] / MB:.2f} MB" if t["forecast_100"] else "未計測"
            print(f"{label}: {t['count']}点 {t['total'] / MB:.2f} MB / 100モデル予測 {predicted}"
                  f" / 上限 {t['limit'] / MB:.0f} MB")
        if stale:
            print(f"変換結果が GLB より古いため除外（再ビルドで計測）: {', '.join(stale)}")
        print("\n".join(f"NG {e}" for e in errors) or "OK 予算内")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
