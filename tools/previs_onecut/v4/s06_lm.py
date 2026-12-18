"""Scene 6 のドッキング時の月着陸船。軸は +Y、結合部を原点とする。"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from .blender_common import load_tripo_asset


def metal(name, color, metallic, rough):
    mat = bpy.data.materials.new("S06_" + name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    return mat


def foil(root, rotate):
    # 元の金箔の外装と降下エンジンを再利用。脚と乗員区画のみ描画時に換装する。
    lm = load_tripo_asset("apollo_lm", target_length=6.8, ground_z=False)
    ob = lm["meshes"][0]
    mesh = bmesh.new()
    mesh.from_mesh(ob.data)
    remove = []
    for vertex in mesh.verts:
        p = ob.matrix_world @ vertex.co
        if p.z > -0.52 or p.z < -2.24 or math.hypot(p.x + 0.12, p.y) > 2.015:
            remove.append(vertex)
    bmesh.ops.delete(mesh, geom=remove, context="VERTS")
    mesh.to_mesh(ob.data)
    mesh.free()
    ob.data.update()
    lm["root"].parent = root
    lm["root"].matrix_basis = (
        Matrix.Translation((0, 2.04, 0))
        @ rotate(-162, "Y")
        @ rotate(90, "X")
        @ Matrix.Diagonal((0.98, 0.98, 1.35, 1))
        @ Matrix.Translation((0.12, 0, 0))
    )


def build_lm(root, forma, rotate, mast_source):
    foil(root, rotate)
    gold = metal("Alloy", (0.91, 0.43, 0.09), 0.72, 0.32)
    pale = metal("Titanium", (0.51, 0.46, 0.43), 0.62, 0.37)
    dark = metal("Glazing", (0.006, 0.009, 0.015), 0.46, 0.31)
    seal = metal("Recess", (0.068, 0.043, 0.027), 0.61, 0.37)
    prototypes = {}

    def part(name, source, mat, transform):
        if source not in prototypes:
            obj = forma("part = " + source)
            prototypes[source] = obj
        else:
            obj = prototypes[source].copy()
            obj.data = prototypes[source].data.copy()
            bpy.context.scene.collection.objects.link(obj)
        obj.name = "S06_LM_" + name
        obj.parent = root
        obj.matrix_basis = transform
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        return obj

    def strut(a, b, r=0.043, mat=gold):
        a, b = Vector(a), Vector(b)
        d = b - a
        part(
            "Brace",
            "cyl(1,1,segs=16)",
            mat,
            Matrix.Translation((a + b) * 0.5)
            @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
            @ Matrix.Diagonal((r, r, d.length, 1)),
        )

    def stud(p, r=0.055, mat=gold):
        part(
            "Boss",
            "sphere(1,segs=16)",
            mat,
            Matrix.Translation(p) @ Matrix.Diagonal((r, r, r, 1)),
        )

    # 八角形の乗員区画。傾斜面の小窓と側面の黒い窓は、各面法線と平行に配置する。
    axial = rotate(22.5, "Y") @ rotate(-90, "X")
    part(
        "Cabin",
        "revolve([(0.83,0.30),(2.02,1.31),(2.02,2.64),(1.86,2.87)],segs=8)",
        pale,
        axial,
    )
    part(
        "FoilBase",
        "revolve([(1.74,2.72),(1.78,4.58),(1.48,4.89),(0.9,4.97)],segs=8)",
        gold,
        axial,
    )
    part(
        "Sill",
        "cyl(2.028,0.054,segs=8)",
        gold,
        Matrix.Translation((0, 1.31, 0)) @ axial,
    )
    part(
        "Rim", "cyl(2.037,0.086,segs=8)", gold, Matrix.Translation((0, 2.61, 0)) @ axial
    )
    for a in range(8):
        side = rotate(22.5 + 45 * a, "Y")
        v = side @ Vector((2.02, 1.31, 0))
        strut(v, side @ Vector((0.83, 0.30, 0)), 0.016)
        strut(v, side @ Vector((2.02, 2.64, 0)), 0.018)
        stud(v)
        stud(side @ Vector((2.02, 2.64, 0)))

    def window(basis, polygon):
        geom = (
            "extrude2d(["
            + ",".join(f"({x},{y})" for x, y in polygon)
            + "],-0.031,0.006)"
        )
        for size, depth, mat in [
            (1, 0, seal),
            (0.96, 0.009, gold),
            (0.913, 0.014, dark),
        ]:
            part(
                "Window",
                geom,
                mat,
                basis
                @ Matrix.Translation((0, 0, depth))
                @ Matrix.Diagonal((size, size, 1, 1)),
            )

    forward = [
        (-0.51, -0.21),
        (-0.44, -0.285),
        (0.40, -0.46),
        (0.52, -0.38),
        (0.52, 0.37),
        (0.41, 0.46),
        (-0.44, 0.285),
        (-0.51, 0.21),
    ]
    side = [
        (-0.605, -0.57),
        (-0.51, -0.687),
        (0.39, -0.69),
        (0.599, -0.48),
        (0.60, 0.44),
        (0.475, 0.69),
        (-0.48, 0.69),
        (-0.605, 0.59),
    ]
    # プリズムの局所座標は X が奥行き方向、Y が上、Z が面の外向き。
    for angle in (0, 45, -45):
        frame = rotate(angle, "Y")
        across = rotate(90, "Z") @ rotate(90, "X")
        window(
            frame
            @ Matrix.Translation((1.317, 0.805, 0))
            @ rotate(-47.42, "Z")
            @ across
            @ Matrix.Diagonal((0.83, 0.88, 1, 1)),
            forward,
        )
        if angle == 0:
            window(frame @ Matrix.Translation((1.869, 1.97, 0)) @ across, side)
        for offset in (-0.59, 0.59):
            for y in (1.4, 2.51):
                stud(frame @ Vector((1.87, y, offset)), 0.031)
    # 窓周りの固定具、上面の機器、姿勢制御ノズル。
    for sz in (-1, 1):
        base = Vector((0.37, 1.62, sz * 1.90))
        part(
            "Quad",
            "box(0.38,0.32,0.25) | bevel(all,0.03)",
            gold,
            Matrix.Translation(base),
        )
        for vec in (Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, sz))):
            part(
                "RCS",
                "revolve([(0.047,0.08),(0.06,0.27),(0.120,0.43),(0.12,0.455),(0.035,0.455)],segs=24)",
                seal,
                Matrix.Translation(base)
                @ vec.to_track_quat("Z", "Y").to_matrix().to_4x4(),
            )
            strut(base + vec * 0.409, base + vec * 0.43, 0.12)
        bracket = rotate(-sz * 45, "Y")
        part(
            "Avionics",
            "box(0.15,0.55,0.38) | bevel(all,0.025)",
            pale,
            bracket @ Matrix.Translation((1.906, 2.18, 0)),
        )
        part(
            "Port",
            "box(0.04,0.49,0.36) | bevel(all,0.012)",
            seal,
            bracket @ Matrix.Translation((1.974, 2.18, 0)),
        )
        for y in (1.32, 2.63):
            stud(bracket @ Vector((1.896, y, 0.54)), 0.065)
            stud(bracket @ Vector((1.896, y, -0.54)), 0.065)
    # 四隅の脚、閉じた先端フレーム、斜めの支持材。脚皿はフレームの各節点で固定。
    tips = []
    for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
        edge = rotate(-3, "Y")
        p = edge @ Vector((a * 1.89, 5.71, b * 1.96))
        tips.append(p)
        anchor = Vector((a * 1.44, 2.47, b * 1.33))
        strut(anchor, p, 0.052)
        stud(anchor, 0.103)
        stud(p, 0.126)
        strut(Vector((a * 1.66, 4.22, b * 0.39)), p, 0.038)
        strut(Vector((a * 0.41, 4.1, b * 1.69)), p, 0.037)
        normal = Vector((0.56, -0.83, b * 0.12)).normalized()
        pad = (
            Matrix.Translation(p) @ normal.to_track_quat("Z", "Y").to_matrix().to_4x4()
        )
        part(
            "Foot",
            "revolve([(0.095,-0.13),(0.29,-0.084),(0.36,-0.04),(0.365,0.009),(0.32,0.034),(0.2,0.049),(0.114,0.083)],segs=44)",
            gold,
            pad,
        )
        stud(p + normal * 0.10, 0.074)
    for a, b in zip(tips, tips[1:] + tips[:1]):
        strut(a, b, 0.045)
        for t in (0.34, 0.66):
            strut(a.lerp(b, t - 0.018), a.lerp(b, t + 0.018), 0.062)
    mast = forma(
        mast_source.replace("1.74", "1.18")
        .replace("1.75", "1.19")
        .replace("1.66", "1.10")
        .replace("1.63", "1.07")
    )
    mast.name = "S06_LM_Antenna"
    mast.parent = root
    mast.matrix_basis = (
        Matrix.Translation((0.17, 2.48, 1.85))
        @ rotate(-10, "X")
        @ Matrix.Diagonal((1, 1, 1, 1))
    )
