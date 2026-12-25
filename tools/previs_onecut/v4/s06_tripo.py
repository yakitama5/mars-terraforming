"""Scene 6 の Tripo Max v01 機体（CSM・LM の接触調整版）を結合状態で配置する。

両原本とも +Y が進行方向。CSM は -Y がベル、+Y がドッキングリング。LM は -Y が
ドッキングトンネル、+Y が脚。結合面を原点、両機の軸心を root の Y 軸に合わせる。
"""

from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ASSETS = Path(__file__).resolve().parents[1] / "assets/tripo_blender"

# 原本座標での実測値。リング端面の最前点を角度10度ごとに取り、平面
# y = gx·x + gz·z + d に当てはめた（残差は CSM 0.0002、LM 0.0022）。center は
# リング中心 (x, z)、face はその中心での端面の y、ring はリングの外径。
CSM = {"file": "ship_s06_csm_8k_connected.blend", "center": (0.0, 0.200),
       "grad": (-0.0003, 0.0120, 0.4875), "ring": 0.057, "length": 0.98108}
LM = {"file": "ship_s06_lm_8k_connected.blend", "center": (0.0112, 0.3862),
      "grad": (-0.0130, -0.0260, -0.4767), "ring": 0.076}
CSM_LENGTH = 10.67  # r03 と同じ全長。噴流とベル照明の位置を共有する。


def _append(spec):
    path = ASSETS / spec["file"]
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.objects = [n for n in src.objects]
    meshes = []
    for ob in dst.objects:
        if ob is None:
            continue
        bpy.context.scene.collection.objects.link(ob)
        if ob.type == "MESH":
            meshes.append(ob)
    if len(meshes) != 1:
        raise RuntimeError(f"{spec['file']}: expected 1 mesh, got {len(meshes)}")
    return meshes[0]


def _place(ob, spec, scale, root, shift=0.0):
    # 端面の法線を Y 軸に合わせ、リング中心を原点に置く。
    cx, cz = spec["center"]
    gx, gz, d = spec["grad"]
    face = Vector((cx, gx * cx + gz * cz + d, cz))
    normal = Vector((-gx, 1.0, -gz)).normalized()
    level = normal.rotation_difference(Vector((0, 1, 0))).to_matrix().to_4x4()
    ob.parent = root
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = (
        Matrix.Translation((0, shift, 0))
        @ Matrix.Diagonal((scale, scale, scale, 1))
        @ level
        @ Matrix.Translation(-face)
    )


# LM のリング外径を CSM のリング外径の 0.92 倍にする。完全一致では LM が絵コンテ
# （CSM と LM の長さの比 1:0.7）より大きくなるため縮める。両端面は CSM の外径
# 0.49〜0.62、LM の内径 0.40〜外径 0.57（描画単位）の重なり 0.49〜0.57 で接する。
RING_LIP = 0.92
# CSM の端面は王冠状の凹凸を持つ。重なり帯で光線を5度・0.01刻みに当て、隙間の
# 下位10%（0.020）だけ LM を寄せる。凸部の先端は最大 0.009 だけ LM のリングに入り、
# 72方向のうち21方向で接触、残りも隙間 0.015 以内（F23 の原寸で1画素未満）。
CONTACT = 0.020


def scales():
    csm = CSM_LENGTH / CSM["length"]
    return csm, csm * RING_LIP * CSM["ring"] / LM["ring"]


def _grade(ob, hue=0.5, saturation=1.0, value=1.0):
    # ベースカラーの色相・彩度・明度だけ調整する。粗さ・金属度・法線は原本のまま。
    tree = ob.active_material.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    socket = bsdf.inputs["Base Color"]
    grade = tree.nodes.new("ShaderNodeHueSaturation")
    grade.inputs["Hue"].default_value = hue
    grade.inputs["Saturation"].default_value = saturation
    grade.inputs["Value"].default_value = value
    tree.links.new(socket.links[0].from_socket, grade.inputs["Color"])
    tree.links.new(grade.outputs[0], socket)


def _dish(ob):
    # 原本 z > 0.78 の面（アンテナの皿と支柱の先端）だけ暖色の白い梨地の金属にする。
    # テクスチャでは銀の鏡面になり、黒い宇宙を映して透明に見えるため。
    import bmesh

    mat = bpy.data.materials.new("S06_LM_Dish")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.86, 0.74, 0.58, 1)
    bsdf.inputs["Metallic"].default_value = 0.55
    bsdf.inputs["Roughness"].default_value = 0.38
    ob.data.materials.append(mat)
    index = len(ob.data.materials) - 1
    mesh = bmesh.new()
    mesh.from_mesh(ob.data)
    count = 0
    for face in mesh.faces:
        if all(v.co.z > 0.78 for v in face.verts):
            face.material_index = index
            count += 1
    mesh.to_mesh(ob.data)
    mesh.free()
    return count


def build_ships(root):
    csm_scale, lm_scale = scales()
    csm = _append(CSM)
    csm.name = "S06_CSM_v01"
    _place(csm, CSM, csm_scale, root)
    lm = _append(LM)
    lm.name = "S06_LM_v01"
    _place(lm, LM, lm_scale, root, -CONTACT)
    # 絵コンテに合わせ、LM の金箔を銅色から黄金色へ、CSM の外板を明るい暖色の銀へ寄せる。
    _grade(lm, hue=0.525, saturation=0.88)
    _dish(lm)
    _grade(csm, saturation=0.9, value=1.12)
    return csm, lm
