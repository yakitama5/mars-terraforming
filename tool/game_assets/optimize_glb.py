"""Tripo の原本を、ゲーム用の軽量 GLB 2.0 に加工する。Blender 5.3.1 のヘッドレス専用。

blender --background --factory-startup --python tool/game_assets/optimize_glb.py -- --asset <asset_id>
原本は .game-models/<asset_id>/source.glb（Git 管理外）から読むだけで、変更しない。なければ
--fallback-source-dir の同じ配置から読む。画像は無劣化の PNG で埋め込み、圧縮はビルド時の KTX2 だけにする。

画像は BaseColor、ORM（R=遮蔽、G=粗さ、B=金属度）、接空間の法線の3枚。原本に PBR の画像があれば転写し、
BaseColor だけの原本では、色と高さから材質を推定する。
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
import zlib
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import convex_hull_2d

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT / "tools")]
from check_budget import PLAN, RUNTIME, inspect_glb, load_plan, split_glb, texture_images, violations  # noqa: E402
from game_models import check_game_data  # noqa: E402

PRIVATE = ROOT / ".game-models"
GENERATOR = "DearMars-GameAssets-2.0"
MERGE_DISTANCE = 0.0005
SHARP_ANGLE, SHARP_ANGLE_NATURE = 42, 65  # 人工物と自然物。計画の sharp_angle でモデル別に変えられる
UV_ANGLE = 60  # 計画の uv_angle でモデル別に変えられる
UV_MARGIN = 128  # 島の間隔と塗り足しは画像の幅の 1/128。最小の128px画像でも1画素を確保する
SUPERSAMPLE = 4
AO_SAMPLES = 32
AO_DISTANCE = 0.35  # 水平幅に対する比率
CAVITY = {True: 0.15, False: 0.18}  # 原本に PBR があるかどうか別の、くぼみの陰りの強さ
# 8bit 値の丸め幅。KTX2 の4x4ブロックで失われる差より小さく、均一な面のブロックをそろえて容量を減らす。
QUANTUM = {"albedo": 3, "orm": 8, "normal": 4}
DETAIL_STRENGTH = 0.16  # BaseColor の濃淡から作る細かな凹凸
SPECK_SIZE = 0.03  # 水平幅に対する比率。計画の speck_size でモデル別に変えられる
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


class SourceShader:
    """原本のマテリアルから、焼き付ける値だけを発光として取り出す。"""

    def __init__(self, mesh):
        self.materials, self.channels = [], set()
        for material in {m for m in mesh.materials if m and m.node_tree}:
            nodes = material.node_tree.nodes
            shader = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
            output = next((n for n in nodes if n.type == "OUTPUT_MATERIAL"), None)
            if shader is None or output is None:
                raise ValueError(f"対応していないマテリアルです: {material.name}")
            # ガラスの透過が残ると、光線が抜けて奥の面を焼いてしまう。
            for link in list(shader.inputs["Alpha"].links):
                material.node_tree.links.remove(link)
            shader.inputs["Alpha"].default_value = 1.0
            self.channels |= {k for k in ("Base Color", "Metallic", "Roughness", "Normal") if shader.inputs[k].links}
            self.materials.append((material.node_tree, shader, output, nodes.new("ShaderNodeEmission")))
        if not self.materials:
            raise ValueError("原本にマテリアルがありません")

    @property
    def pbr(self):
        return {"Metallic", "Roughness"} <= self.channels

    def emit(self, channel):
        for tree, shader, output, emission in self.materials:
            socket, color = shader.inputs[channel], emission.inputs["Color"]
            if socket.links:
                tree.links.new(socket.links[0].from_socket, color)
            else:
                for link in list(color.links):
                    tree.links.remove(link)
                value = socket.default_value
                color.default_value = value if channel == "Base Color" else (value, value, value, 1.0)
            tree.links.new(emission.outputs["Emission"], output.inputs["Surface"])

    def emit_surface(self, unit):
        """R=高さ、B=光線が当たった印。"""
        for tree, _, output, emission in self.materials:
            geometry, split = tree.nodes.new("ShaderNodeNewGeometry"), tree.nodes.new("ShaderNodeSeparateXYZ")
            scale, pack = tree.nodes.new("ShaderNodeMath"), tree.nodes.new("ShaderNodeCombineXYZ")
            scale.operation, scale.inputs[1].default_value = "DIVIDE", unit
            pack.inputs["Z"].default_value = 1.0
            for a, b in ((geometry.outputs["Position"], split.inputs[0]), (split.outputs["Z"], scale.inputs[0]),
                         (scale.outputs[0], pack.inputs["X"]), (pack.outputs[0], emission.inputs["Color"]),
                         (emission.outputs["Emission"], output.inputs["Surface"])):
                tree.links.new(a, b)

    def shade(self):
        for tree, shader, output, _ in self.materials:
            tree.links.new(shader.outputs["BSDF"], output.inputs["Surface"])


def floor_patch(mesh, spec):
    """基礎の上面のすぐ下に床板を足し、原本の地面の穴や縁の裂け目を塞ぐ。色は基礎の角から採る。"""
    unit = spec["footprint_unit"]
    height = spec["floor_patch"] * unit
    low = [v.co.xy for v in mesh.vertices if v.co.z <= height * 1.3]
    outline = [low[i] * (1 - spec.get("floor_inset", 0.015)) for i in convex_hull_2d(low)]
    corner = Vector((*max(outline, key=lambda p: p.length), height))
    bm = bmesh.new()
    bm.from_mesh(mesh)
    layer = bm.loops.layers.uv.active
    ground = min((f for f in bm.faces if f.normal.z > 0.8),
                 key=lambda f: (f.calc_center_median() - corner).length)
    uv = sum((loop[layer].uv for loop in ground.loops), Vector((0, 0))) / len(ground.loops)
    face = bm.faces.new([bm.verts.new((*p, height)) for p in outline])
    face.material_index = ground.material_index
    face.normal_update()
    if face.normal.z < 0:
        face.normal_flip()
    for loop in face.loops:
        loop[layer].uv = uv
    bmesh.ops.triangulate(bm, faces=[face])
    bm.to_mesh(mesh)
    bm.free()


def smooth(mesh, spec):
    nature = spec["category"] == "environments" and "bridge" not in spec["asset_id"]
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(
        spec.get("sharp_angle", SHARP_ANGLE_NATURE if nature else SHARP_ANGLE)))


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
    if spec.get("voxel_size"):
        # 微小な貫通穴が多い原本は面の削減が途中で止まる。形状だけを作り直して穴を閉じ、見た目は原本から焼く。
        modifier = obj.modifiers.new("Remesh", "REMESH")
        modifier.mode, modifier.voxel_size = "VOXEL", spec["voxel_size"] * spec["footprint_unit"]
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        mesh = obj.data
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
    smooth(mesh, spec)
    mesh.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(spec.get("uv_angle", UV_ANGLE)),
                             island_margin=1 / UV_MARGIN,
                             area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def read_pixels(image):
    width, height = image.size
    pixels = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    return pixels.reshape(height, width, 4)


def shrink(pixels, size, hit=None):
    """面積平均で縮める。光線が外れた画素は平均から除き、隣の値で埋める。"""
    step = pixels.shape[0] // size
    blocks = pixels[..., :3].reshape(size, step, size, step, 3)
    if hit is None:
        return blocks.mean(axis=(1, 3))
    weight = hit.reshape(size, step, size, step, 1)
    total, count = (blocks * weight).sum(axis=(1, 3)), weight.sum(axis=(1, 3))
    result, known = total / np.maximum(count, 1), count[..., 0] > 0
    for _ in range(size // UV_MARGIN * 2):
        near = [(np.roll(result, d, a), np.roll(known, d, a)) for d, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))]
        votes = sum(k.astype(np.float32) for _, k in near)
        fill = sum(v * k[..., None] for v, k in near) / np.maximum(votes, 1)[..., None]
        fresh = ~known & (votes > 0)
        result[fresh], known = fill[fresh], known | fresh
    if known.any():
        result[~known] = result[known].mean(axis=0)  # 使わない余白を均一にし、容量を増やさない
    return result


def blur(values):
    padded = np.pad(values, ((1, 1), (1, 1), (0, 0)), mode="edge")
    padded = (padded[:-2] + 2 * padded[1:-1] + padded[2:]) / 4
    return (padded[:, :-2] + 2 * padded[:, 1:-1] + padded[:, 2:]) / 4


# 材質ごとの（金属度, 粗さ）
SOLAR, GLASS, STEEL, SHELL, PAINT, EARTH = (
    (0.38, 0.22), (0.16, 0.18), (0.62, 0.38), (0.10, 0.52), (0.18, 0.42), (0.02, 0.88))
ICE, ORE, RUBBER = (0.04, 0.20), (0.72, 0.32), (0.04, 0.78)


def classify(color, surface, spec):
    """BaseColor だけの原本について、画素ごとの金属度と粗さを推定する。"""
    key = spec["asset_id"]
    high, low = color.max(axis=2), color.min(axis=2)
    span = high - low
    sat = span / np.maximum(high, 1e-5)
    r, g, b = np.moveaxis(color, 2, 0)
    safe = np.maximum(span, 1e-5)
    hue = np.select([high == r, high == g], [((g - b) / safe) % 6, (b - r) / safe + 2], (r - g) / safe + 4) * 60
    result = np.empty((*high.shape, 2), dtype=np.float32)
    result[:] = SHELL

    def paint(mask, material):
        result[mask] = material

    warm = (hue < 48) | (hue > 340)
    soil = warm & (sat > 0.28) & ~((sat > 0.62) & (high > 0.62))
    # 敷地の上面と基礎の側面。車両や小物は脚・車輪が低い位置にあるため含めない。
    ground = (surface[..., 0] < 0.10) & (spec["category"] == "buildings")
    cool = (hue >= 160) & (hue < 260)
    if key.startswith(("env_earth_tree", "prop_earth_park", "env_mars_rock", "env_moon_rock", "env_earth_rock")):
        paint(high >= 0, EARTH)
    elif key.startswith(("env_mars_ice", "env_moon_ice")):
        paint(high >= 0, ICE)
        paint(soil | ((sat < 0.35) & (high < 0.55)), EARTH)
    elif key.startswith("env_mars_mineral"):
        paint(high >= 0, EARTH)
        paint(~soil | (high > 0.72), ORE)
    else:
        paint((sat < 0.24) & (high < 0.64), STEEL)
        paint(warm & (r - b > 0.02) & (sat < 0.28) & (high < 0.72), EARTH)  # 暖かい灰色はコンクリート
        paint((sat < 0.30) & (high < 0.30), RUBBER)
        paint(warm & (sat > 0.45) & (high > 0.55), PAINT)
        paint(soil, EARTH)
        paint(ground & (sat < 0.28), EARTH)
        paint((hue >= 60) & (hue < 160) & (sat > 0.20), EARTH if key.startswith(("earth_", "prop_earth")) else GLASS)
        paint(cool & (sat > 0.24), GLASS)
        paint((hue >= 195) & (hue < 262) & (sat > 0.38) & (high < 0.50), SOLAR)
    return result


def detail_normal(color):
    """BaseColor の濃淡を高さとみなし、Sobel の勾配から細かな凹凸を作る。"""
    height = np.pad(color @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32), 1, mode="edge")
    smooth_v = height[:-2] + 2 * height[1:-1] + height[2:]
    smooth_u = height[:, :-2] + 2 * height[:, 1:-1] + height[:, 2:]
    return np.stack([smooth_v[:, :-2] - smooth_v[:, 2:], smooth_u[:-2] - smooth_u[2:]], axis=2) * DETAIL_STRENGTH


def png_bytes(pixels, quantum):
    """8bit RGB の PNG。行ごとに最も縮むフィルタを選び、制作環境の情報は入れない。"""
    # Blender の画素は下の行から並ぶ。中央の 128 は丸めても動かず、平らな法線が保たれる。
    values = np.rint(np.clip(pixels[::-1], 0, 1) * 255 / quantum) * quantum
    rows = np.clip(values, 0, 255).astype(np.int16)
    left = np.pad(rows, ((0, 0), (1, 0), (0, 0)))[:, :-1]
    up = np.pad(rows, ((1, 0), (0, 0), (0, 0)))[:-1]
    corner = np.pad(up, ((0, 0), (1, 0), (0, 0)))[:, :-1]
    guess = left + up - corner
    pa, pb, pc = abs(guess - left), abs(guess - up), abs(guess - corner)
    paeth = np.where((pa <= pb) & (pa <= pc), left, np.where(pb <= pc, up, corner))
    options = np.stack([rows - p for p in (0, left, up, (left + up) // 2, paeth)]).astype(np.uint8)
    cost = abs(options.astype(np.int8).astype(np.int32)).sum(axis=(2, 3)).argmin(axis=0)
    data = b"".join(bytes([kind]) + options[kind, y].tobytes() for y, kind in enumerate(cost))

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    height, width = rows.shape[:2]
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(data, 9)) + chunk(b"IEND", b""))


def packed_image(name, pixels, role):
    """書き出し時に埋め込み済みの PNG がそのまま使われるよう、画像を読み込んで格納する。"""
    data = png_bytes(pixels, QUANTUM[role])
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / f"{name}.png"
        path.write_bytes(data)
        image = bpy.data.images.load(str(path))
        image.pack(data=data, data_len=len(data))
    image.name, image.filepath_raw = name, f"{name}.png"
    image.colorspace_settings.name = "sRGB" if role == "albedo" else "Non-Color"
    return image


def bake_maps(obj, source, shader, spec):
    """原本の色・材質・凹凸・遮蔽を軽量版の UV に焼き付け、（BaseColor, ORM, 法線）を返す。"""
    size, small, unit = spec["tex_size"], spec["pbr_tex_size"], spec["footprint_unit"]
    material = bpy.data.materials.new("bake_target")
    material.use_nodes = True
    target = material.node_tree.nodes.new("ShaderNodeTexImage")
    material.node_tree.nodes.active = target
    obj.data.materials.append(material)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.world = scene.world or bpy.data.worlds.new("bake")
    scene.world.light_settings.distance = AO_DISTANCE * unit
    select_only(obj, source)

    def bake(kind, resolution, samples=1, color=False):
        image = bpy.data.images.new("bake", resolution, resolution, alpha=False, float_buffer=not color)
        image.colorspace_settings.name = "sRGB" if color else "Non-Color"
        target.image = image
        scene.cycles.samples = samples
        options = {"normal_space": "TANGENT"} if kind == "NORMAL" else {}
        bpy.ops.object.bake(type=kind, target="IMAGE_TEXTURES", use_selected_to_active=True,
                            cage_extrusion=BAKE_EXTRUSION * unit, max_ray_distance=0.0,
                            margin=resolution // UV_MARGIN, margin_type="EXTEND", use_clear=True, **options)
        pixels = read_pixels(image)
        bpy.data.images.remove(image)
        return pixels

    large = size * SUPERSAMPLE
    shader.emit_surface(unit)
    surface = bake("EMIT", large)
    hit = (surface[..., 2] > 0.5).astype(np.float32)
    shader.emit("Base Color")
    albedo = shrink(bake("EMIT", large, color=True), size, hit)
    shader.shade()
    # 遮蔽は低い解像度で焼いても、画素あたりの光線数で滑らかさを保てる。
    ao_large = bake("AO", size * 2, AO_SAMPLES)
    ao_hit = hit.reshape(size * 2, SUPERSAMPLE // 2, size * 2, SUPERSAMPLE // 2).min(axis=(1, 3))
    ao = np.clip(shrink(ao_large, size, ao_hit)[..., :1], 0, 1)

    fine = small * SUPERSAMPLE
    fine_hit = hit.reshape(fine, large // fine, fine, large // fine).min(axis=(1, 3))
    if shader.pbr:
        shader.emit("Metallic")
        metallic = shrink(bake("EMIT", fine), small, fine_hit)[..., :1]
        shader.emit("Roughness")
        roughness = shrink(bake("EMIT", fine), small, fine_hit)[..., :1]
    else:
        guess = classify(albedo, shrink(surface, size, hit), spec)
        guess = shrink(np.pad(blur(guess), ((0, 0), (0, 0), (0, 1))), small)
        metallic, roughness = guess[..., :1], guess[..., 1:2]
    orm = np.concatenate([shrink(np.repeat(ao, 3, axis=2), small)[..., :1], roughness, metallic], axis=2)

    normal = None
    if not spec["no_normal_map"]:
        shader.shade()
        vectors = shrink(bake("NORMAL", fine) * 2 - 1, small, fine_hit)
        # 裏返った面に当たった画素は、陰影が反転するため平らに戻す。
        vectors[vectors[..., 2] < 0.25] = (0, 0, 1)
        if not shader.pbr:
            vectors[..., :2] += detail_normal(shrink(albedo, small))
        normal = vectors / np.linalg.norm(vectors, axis=2, keepdims=True) * 0.5 + 0.5
    strength = CAVITY[shader.pbr]
    obj.data.materials.clear()
    bpy.data.materials.remove(material)
    return albedo * (1 - strength + strength * ao), orm, normal


def finish_material(obj, maps, spec):
    """焼き付けた画像だけを使うマテリアルを割り当てる。遮蔽の参照は sanitize で加える。"""
    key = spec["asset_id"]
    material = bpy.data.materials.new(key)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    output, shader = nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeBsdfPrincipled")
    links.new(shader.outputs["BSDF"], output.inputs["Surface"])

    def texture(role, pixels):
        node = nodes.new("ShaderNodeTexImage")
        node.image = packed_image(f"{key}_{role}", pixels, role)
        return node.outputs["Color"]

    albedo, orm, normal = maps
    links.new(texture("albedo", albedo), shader.inputs["Base Color"])
    split = nodes.new("ShaderNodeSeparateColor")
    links.new(texture("orm", orm), split.inputs["Color"])
    links.new(split.outputs["Green"], shader.inputs["Roughness"])
    links.new(split.outputs["Blue"], shader.inputs["Metallic"])
    if normal is not None:
        bump = nodes.new("ShaderNodeNormalMap")
        links.new(texture("normal", normal), bump.inputs["Color"])
        links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    obj.data.materials.append(material)


def export(obj, path, tangents):
    select_only(obj)
    bpy.ops.export_scene.gltf(
        filepath=str(path), check_existing=False, export_format="GLB", use_selection=True,
        export_yup=True, export_apply=True, export_texcoords=True, export_normals=True,
        export_tangents=tangents, export_materials="EXPORT", export_vertex_color="NONE",
        export_image_format="AUTO", export_extras=False,
        export_animations=False, export_skins=False, export_morph=False,
        export_cameras=False, export_lights=False,
    )


def sanitize(path, key):
    """制作環境の情報を JSON チャンクから外し、GLB を組み直す。"""
    document, binary = split_glb(path.read_bytes())
    document["asset"] = {"version": "2.0", "generator": GENERATOR}
    document.pop("extras", None)
    if any("uri" in image for image in document.get("images", [])):
        raise ValueError("外部画像を参照しています")
    for material in document["materials"]:
        # 遮蔽は粗さ・金属度と同じ画像の R に入っている。
        orm = material["pbrMetallicRoughness"]["metallicRoughnessTexture"]
        material["occlusionTexture"] = {"index": orm["index"]}
    for role, index in texture_images(document).items():
        document["images"][index]["name"] = f"{key}_{role}"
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


def find_source(key, directories):
    for directory in directories:
        path = directory / key / "source.glb"
        if path.is_file():
            return path
    raise ValueError(f"原本がありません: {key}/source.glb")


def optimize(spec, out_dir, directories):
    key = spec["asset_id"]
    source = find_source(key, directories)
    source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
    original = import_mesh(source)
    source_tris = sum(len(p.vertices) - 2 for p in original.data.polygons)
    normalize(original.data, spec["footprint_unit"])
    shader = SourceShader(original.data)
    base = original.data.copy()
    clean(base)
    # 焼き付け元には原本の頂点法線を保ち、削減で失う面取りの丸みを法線画像に残す。
    if spec.get("floor_patch"):
        floor_patch(base, spec)
        original.data = base.copy()
        smooth(original.data, spec)

    # 予算を満たすまで一時ファイルで検証し、合格した GLB だけを置く。
    with tempfile.TemporaryDirectory(prefix="mars-glb-") as temp:
        work, limit = Path(temp) / "runtime.glb", spec["target_tris"]
        tangents = not spec["no_normal_map"]
        for _ in range(ATTEMPTS):
            obj = reduce(base, spec, limit)
            export(obj, work, tangents)
            info = inspect_glb(work.read_bytes())
            if info["verts"] <= spec["max_verts"]:
                break
            bpy.data.objects.remove(obj, do_unlink=True)
            limit = int(min(limit, info["tris"]) * max(0.6, spec["max_verts"] / info["verts"] * 0.99))
        else:
            raise ValueError(f"頂点を {spec['max_verts']} 以下にできません（最後は {info['verts']}）")
        finish_material(obj, bake_maps(obj, original, shader, spec), spec)
        normalize(obj.data, spec["footprint_unit"])  # 削減で外形がわずかに変わるため、最後にそろえ直す
        export(obj, work, tangents)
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
    if not target.is_file() or target.read_bytes() != data:
        partial = target.with_suffix(".glb.partial")
        partial.write_bytes(data)
        partial.replace(target)
    return {"asset_id": key, "ok": True, "source_pbr": shader.pbr, "source_tris": source_tris,
            "source_bytes": source.stat().st_size, "source_sha256": source_sha, "sha256": sha, **info}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=PLAN)
    parser.add_argument("--out-dir", type=Path, default=RUNTIME)
    parser.add_argument("--source-dir", type=Path, default=PRIVATE, help="優先して読む原本の置き場")
    parser.add_argument("--fallback-source-dir", type=Path, help="なければ読む原本の置き場（読み取りのみ）")
    parser.add_argument("--no-normal-map", action="store_true", help="法線画像と接線を省く")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--asset", action="append", help="制作 ID。複数回指定できる")
    target.add_argument("--all-ready", action="store_true", help="原本がある全モデル")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    plan = load_plan(args.plan)
    directories = [d.resolve() for d in (args.source_dir, args.fallback_source_dir) if d]
    keys = args.asset or [k for k in plan if any((d / k / "source.glb").is_file() for d in directories)]
    failed = not keys
    for key in keys:
        try:
            if key not in plan:
                raise ValueError("catalog_plan.json にありません")
            spec = {**plan[key], "no_normal_map": args.no_normal_map}
            result = optimize(spec, args.out_dir.resolve(), directories)
        except Exception as error:  # 1点の失敗で残りの一括処理を止めない
            traceback.print_exc()
            result, failed = {"asset_id": key, "ok": False, "error": str(error)}, True
        print("RESULT " + json.dumps(result, ensure_ascii=False), flush=True)
    sys.stdout.flush()
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
