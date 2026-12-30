"""Tripo の原本を、ゲーム用の軽量 GLB 2.0 に加工する。Blender 5.3.1 のヘッドレス専用。

blender --background --factory-startup --python tool/game_assets/optimize_glb.py -- --asset <asset_id>
原本は .game-models/<asset_id>/source.glb（Git 管理外）から読むだけで、変更しない。
"""

import argparse
import hashlib
import json
import math
import re
import struct
import sys
import tempfile
import traceback
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT / "tools")]
from check_budget import PLAN, RUNTIME, inspect_glb, load_plan, split_glb, violations  # noqa: E402
from game_models import check_game_data  # noqa: E402

PRIVATE = ROOT / ".game-models"
GENERATOR = "DearMars-GameAssets-1.0"
METALLIC, ROUGHNESS = 0.12, 0.72
MERGE_DISTANCE = 0.0005
SHARP_ANGLE = 50  # 計画の sharp_angle でモデル別に変えられる
UV_ANGLE = 60  # 計画の uv_angle でモデル別に変えられる
UV_MARGIN = 2  # 仕上がりのピクセル数
SUPERSAMPLE = 4
JPEG_QUALITY = 92
JPEG_MIN_SIZE = 256  # Blender の JPEG は色差を間引く。にじみが目立つ128pxは PNG にする
SPECK_SIZE = 0.05  # 水平幅に対する比率。計画の speck_size でモデル別に変えられる
GROUND_CUT = 0.004  # 水平幅に対する比率。計画の ground_cut を上げると、原本に混入した地面の板も除ける
BAKE_EXTRUSION = 0.02
ATTEMPTS = 10


def import_mesh(path):
    """原本の全メッシュをワールド座標で1つにまとめ、他のデータを残さない。"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    bpy.context.view_layer.update()
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        raise ValueError("原本にメッシュがありません")
    for obj in meshes:
        world = obj.matrix_world.copy()
        obj.animation_data_clear()
        obj.modifiers.clear()
        obj.shape_key_clear()
        obj.data = obj.data.copy()
        obj.parent = None
        obj.matrix_world = Matrix.Identity(4)
        obj.data.transform(world)
        if world.determinant() < 0:
            obj.data.flip_normals()
    for obj in [o for o in bpy.data.objects if o not in meshes]:
        bpy.data.objects.remove(obj, do_unlink=True)
    for action in list(bpy.data.actions):
        bpy.data.actions.remove(action)
    # UV0 の名前がメッシュごとに違うと、結合時に別レイヤーへ分かれる。
    for obj in meshes:
        layers = obj.data.uv_layers
        while len(layers) > 1:
            layers.remove(layers[-1])
        if layers:
            layers[0].name = "UVMap"
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


def normalize(mesh, footprint):
    """底面 Z=0、X/Y 中央、水平の最大幅を footprint にそろえる。"""
    points = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", points)
    points = points.reshape(-1, 3)
    low, high = points.min(axis=0), points.max(axis=0)
    width = float(max(high[0] - low[0], high[1] - low[1]))
    if width <= 0:
        raise ValueError("水平方向の幅がありません")
    center = Vector(((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, low[2]))
    mesh.transform(Matrix.Scale(footprint / width, 4) @ Matrix.Translation(-center))


def clean(mesh):
    """重複頂点と破片を除き、法線をそろえて三角化する。"""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=MERGE_DISTANCE)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()


def base_color(mesh):
    """使用中のマテリアルから BaseColor 画像と係数を取る。画像は最大1枚。"""
    used = {p.material_index for p in mesh.polygons}
    images, factors = [], []
    for index in used:
        material = mesh.materials[index] if index < len(mesh.materials) else None
        if material is None or material.node_tree is None:
            continue
        shader = next((n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if shader is None:
            continue
        socket = shader.inputs["Base Color"]
        factors.append(tuple(socket.default_value))
        queue, seen = [link.from_node for link in socket.links], set()
        while queue:
            node = queue.pop()
            if node in seen:
                continue
            seen.add(node)
            if node.type == "TEX_IMAGE" and node.image and node.image not in images:
                images.append(node.image)
            queue.extend(link.from_node for s in node.inputs for link in s.links)
    if len(images) > 1:
        raise ValueError(f"BaseColor 画像が {len(images)} 枚あります。原本を1枚のアトラスで書き出してください")
    return (images[0] if images else None), (factors[0] if factors else (0.8, 0.8, 0.8, 1.0))


def set_emission(mesh, image, factor):
    """原本の色だけを、照明の影響なしで焼き付けられるマテリアルにする。"""
    material = bpy.data.materials.new("bake_source")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    output, emission = nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = factor
    links.new(emission.outputs["Emission"], output.inputs["Surface"])
    if image and mesh.uv_layers:
        texture = nodes.new("ShaderNodeTexImage")
        texture.image = image
        links.new(texture.outputs["Color"], emission.inputs["Color"])
    mesh.materials.clear()
    mesh.materials.append(material)
    mesh.polygons.foreach_set("material_index", [0] * len(mesh.polygons))


def new_object(name, mesh):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def select_only(active, *others):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in (active, *others):
        obj.select_set(True)
    bpy.context.view_layer.objects.active = active


def drop_underside(mesh, height):
    """接地して見えない底面を除き、頂点とテクスチャの面積を見える面に回す。"""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    hidden = [f for f in bm.faces if all(v.co.z < height for v in f.verts)]
    if len(hidden) < len(bm.faces):
        bmesh.ops.delete(bm, geom=hidden, context="FACES")
    bm.to_mesh(mesh)
    bm.free()


def drop_specks(mesh, size):
    """俯瞰では見えない小石などの独立部品を除き、限られた三角形を主要な形に回す。"""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    pending, doomed = set(bm.verts), []
    while pending:
        stack, island = [pending.pop()], []
        while stack:
            vert = stack.pop()
            island.append(vert)
            for edge in vert.link_edges:
                other = edge.other_vert(vert)
                if other in pending:
                    pending.remove(other)
                    stack.append(other)
        if all(max(v.co[a] for v in island) - min(v.co[a] for v in island) < size for a in range(3)):
            doomed += island
    if len(doomed) < len(bm.verts):
        bmesh.ops.delete(bm, geom=doomed, context="VERTS")
    bm.to_mesh(mesh)
    bm.free()


def drop_loose(mesh):
    """面のない頂点は書き出されない。残すと外形の計算だけがずれる。"""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()


def reduce(source, spec, limit):
    """形だけの複製を limit 以下の三角形へ減らし、角と UV の境界をそろえて展開し直す。"""
    mesh = source.copy()
    obj = new_object(spec["asset_id"], mesh)
    select_only(obj)
    # 原本の細かい UV の境目は削減の妨げになり、書き出し時の頂点も増やすため引き継がない。
    while mesh.uv_layers:
        mesh.uv_layers.remove(mesh.uv_layers[0])
    mesh.materials.clear()
    if mesh.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    if len(mesh.polygons) > limit:
        drop_specks(mesh, spec.get("speck_size", SPECK_SIZE) * spec["footprint_unit"])
    drop_underside(mesh, spec.get("ground_cut", GROUND_CUT) * spec["footprint_unit"])
    # COLLAPSE は指定比率ちょうどで止まらないことがあるため、上限に入るまで詰める。
    for attempt in range(ATTEMPTS):
        current = len(obj.data.polygons)
        if current <= limit:
            break
        modifier = obj.modifiers.new("Decimate", "DECIMATE")
        modifier.decimate_type = "COLLAPSE"
        modifier.use_collapse_triangulate = True
        modifier.ratio = limit / current * (0.995 if attempt else 1.0)
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    mesh = obj.data
    drop_loose(mesh)
    mesh.name = spec["asset_id"]
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(spec.get("sharp_angle", SHARP_ANGLE)))
    if spec["tex_size"]:
        mesh.uv_layers.new(name="UVMap")
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(spec.get("uv_angle", UV_ANGLE)),
                                 island_margin=UV_MARGIN / spec["tex_size"],
                                 area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def read_pixels(image):
    width, height = image.size
    pixels = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    return pixels.reshape(height, width, 4)


def finish_material(obj, color_source, spec):
    """原本の色を軽量版に焼き付け、BaseColor とスカラー値だけのマテリアルを割り当てる。"""
    key, size, mesh = spec["asset_id"], spec["tex_size"], obj.data
    material = bpy.data.materials.new(key)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    shader = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(shader.outputs["BSDF"], output.inputs["Surface"])
    shader.inputs["Metallic"].default_value = METALLIC
    shader.inputs["Roughness"].default_value = ROUGHNESS
    mesh.materials.append(material)
    if size:
        # 4倍の解像度で焼いて面積平均で縮める。余白も色で埋め、縮小時のにじみを防ぐ。
        large = bpy.data.images.new("bake", size * SUPERSAMPLE, size * SUPERSAMPLE, alpha=False)
        color = nodes.new("ShaderNodeTexImage")
        color.image = large
        nodes.active = color
        target = "IMAGE_TEXTURES"
    else:
        layer = mesh.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
        mesh.color_attributes.active_color = layer
        color = nodes.new("ShaderNodeVertexColor")
        color.layer_name = layer.name
        target = "VERTEX_COLORS"
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 1
    select_only(obj, color_source)
    unit = spec["footprint_unit"]
    bpy.ops.object.bake(type="EMIT", target=target, use_selected_to_active=True,
                        cage_extrusion=BAKE_EXTRUSION * unit, max_ray_distance=0.0,
                        margin=UV_MARGIN * SUPERSAMPLE, margin_type="EXTEND", use_clear=True)
    if size:
        jpeg = size >= JPEG_MIN_SIZE
        name = f"{key}_albedo.{'jpg' if jpeg else 'png'}"
        small = read_pixels(large).reshape(size, SUPERSAMPLE, size, SUPERSAMPLE, 4).mean(axis=(1, 3))
        small[..., 3] = 1.0
        image = bpy.data.images.new(name, size, size, alpha=False)
        image.pixels.foreach_set(small.astype(np.float32).ravel())
        image.file_format = "JPEG" if jpeg else "PNG"
        # 書き出し時は埋め込み済みの画像がそのまま使われるため、品質はここで決まる。
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / name
            image.save(filepath=str(path), quality=JPEG_QUALITY)
            data = path.read_bytes()
        image.pack(data=data, data_len=len(data))
        image.filepath_raw = name
        color.image = image
        bpy.data.images.remove(large)
    links.new(color.outputs["Color"], shader.inputs["Base Color"])


def export(obj, path):
    select_only(obj)
    bpy.ops.export_scene.gltf(
        filepath=str(path), check_existing=False, export_format="GLB", use_selection=True,
        export_yup=True, export_apply=True, export_texcoords=True, export_normals=True,
        export_tangents=False, export_materials="EXPORT", export_vertex_color="MATERIAL",
        export_image_format="AUTO", export_jpeg_quality=JPEG_QUALITY, export_extras=False,
        export_animations=False, export_skins=False, export_morph=False,
        export_cameras=False, export_lights=False,
    )


def sanitize(path, key):
    """制作環境の情報を JSON チャンクから外し、GLB を組み直す。"""
    document, binary = split_glb(path.read_bytes())
    document["asset"] = {"version": "2.0", "generator": GENERATOR}
    document.pop("extras", None)
    for index, image in enumerate(document.get("images", [])):
        if "uri" in image:
            raise ValueError("外部画像を参照しています")
        image["name"] = f"{key}_albedo" + (f"_{index}" if index else "")
    text = json.dumps(document, ensure_ascii=False, separators=(",", ":"))
    if re.search(r"://|/Users/|/private/|/tmp/", text):
        raise ValueError("GLB にパスまたは URL が残っています")
    payload = text.encode()
    payload += b" " * (-len(payload) % 4)
    binary += b"\0" * (-len(binary) % 4)
    body = struct.pack("<I4s", len(payload), b"JSON") + payload
    if binary:
        body += struct.pack("<I4s", len(binary), b"BIN\0") + binary
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body)


def optimize(spec, out_dir):
    key = spec["asset_id"]
    source = PRIVATE / key / "source.glb"
    if not source.is_file():
        raise ValueError(f"原本がありません: .game-models/{key}/source.glb")
    source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
    original = import_mesh(source)
    source_tris = sum(len(p.vertices) - 2 for p in original.data.polygons)
    normalize(original.data, spec["footprint_unit"])
    clean(original.data)
    color_source = original
    base = original.data.copy()
    set_emission(original.data, *base_color(original.data))

    # 予算を満たすまで一時ファイルで検証し、合格した GLB だけを置く。
    work = PRIVATE / key / "runtime.tmp.glb"
    limit = spec["target_tris"]
    for _ in range(ATTEMPTS):
        obj = reduce(base, spec, limit)
        export(obj, work)
        info = inspect_glb(work.read_bytes())
        if info["verts"] <= spec["max_verts"]:
            break
        bpy.data.objects.remove(obj, do_unlink=True)
        limit = int(min(limit, info["tris"]) * max(0.6, spec["max_verts"] / info["verts"] * 0.99))
    else:
        raise ValueError(f"頂点を {spec['max_verts']} 以下にできません（最後は {info['verts']}）")
    finish_material(obj, color_source, spec)
    normalize(obj.data, spec["footprint_unit"])  # 削減で外形がわずかに変わるため、最後にそろえ直す
    export(obj, work)
    sanitize(work, key)
    data = work.read_bytes()
    info = inspect_glb(data)
    errors = violations(info, spec)
    sha = hashlib.sha256(data).hexdigest()
    if sha == source_sha:
        errors.append("原本と SHA-256 が同じです")
    check_game_data(f"{key}.glb", data)
    if errors:
        raise ValueError("; ".join(errors))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{key}.glb"
    # 内容が同じなら更新日時を変えず、不要な再変換と計測のやり直しを避ける。
    if target.is_file() and target.read_bytes() == data:
        work.unlink()
    else:
        work.replace(target)
    return {"asset_id": key, "ok": True, "source_tris": source_tris, "source_bytes": source.stat().st_size,
            "source_sha256": source_sha, "sha256": sha, **info}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=PLAN)
    parser.add_argument("--out-dir", type=Path, default=RUNTIME)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--asset", action="append", help="制作 ID。複数回指定できる")
    target.add_argument("--all-ready", action="store_true", help="原本がある全モデル")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    plan = load_plan(args.plan)
    keys = args.asset or [k for k in plan if (PRIVATE / k / "source.glb").is_file()]
    failed = not keys
    for key in keys:
        try:
            if key not in plan:
                raise ValueError("catalog_plan.json にありません")
            result = optimize(plan[key], args.out_dir.resolve())
        except Exception as error:  # 1点の失敗で残りの一括処理を止めない
            traceback.print_exc()
            result, failed = {"asset_id": key, "ok": False, "error": str(error)}, True
        print("RESULT " + json.dumps(result, ensure_ascii=False), flush=True)
    sys.stdout.flush()
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
