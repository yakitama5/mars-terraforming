"""Scene 6。F23 のパネル割りに合わせた Forma 製の司令船・機械船と SPS。"""

import math
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

# 軸方向に +Z、見えている側の中央で方位角 0。組立後に飛行軸を +Y へ向ける。
_ALLOYS = {
    "Hull": ((0.40, 0.362, 0.332), 0.72, 0.415),
    "Plate": ((0.408, 0.379, 0.348), 0.73, 0.38),
    "Silver": ((0.60, 0.61, 0.62), 0.84, 0.29),
    "Cabin": ((0.93, 0.85, 0.74), 0.45, 0.28),
    "Titanium": ((0.18, 0.16, 0.15), 0.78, 0.32),
    "Graphite": ((0.048, 0.034, 0.026), 0.70, 0.45),
    "Brass": ((0.72, 0.38, 0.11), 0.79, 0.29),
    "Bronze": ((0.43, 0.245, 0.126), 0.73, 0.36),
    "Gold": ((0.94, 0.56, 0.21), 0.81, 0.24),
    "Glass": ((0.015, 0.021, 0.029), 0.26, 0.23),
}


def _alloy(label):
    color, metallic, rough = _ALLOYS[label]
    mat = bpy.data.materials.new("CSM_" + label)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes.get("Principled BSDF")
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = rough
    if label in ("Hull", "Plate", "Cabin", "Bronze", "Silver"):
        # 切削方向の反射むら。法線には凹凸を入れず滑らかな面を保つ。
        uv = tree.nodes.new("ShaderNodeTexCoord")
        mapping = tree.nodes.new("ShaderNodeVectorMath")
        mapping.operation = "MULTIPLY"
        mapping.inputs[1].default_value = (1.5, 1.5, 26)
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 1.3
        noise.inputs["Detail"].default_value = 2.0
        finish = tree.nodes.new("ShaderNodeMapRange")
        finish.inputs["To Min"].default_value = rough - 0.072
        finish.inputs["To Max"].default_value = rough + 0.072
        tree.links.new(uv.outputs["Object"], mapping.inputs[0])
        tree.links.new(mapping.outputs[0], noise.inputs["Vector"])
        tree.links.new(noise.outputs["Fac"], finish.inputs["Value"])
        tree.links.new(finish.outputs["Result"], shader.inputs["Roughness"])
    return mat


@lru_cache(maxsize=128)
def _forma(source):
    """Forma の閉じた部品を一度だけ生成し、取付箇所ごとに再利用する。"""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "piece.obj"
        subprocess.run(
            ["forma", "eval", "--strict", "--out", str(path)],
            input="piece = " + source + "\n",
            text=True,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        vertices, faces = [], []
        for line in path.read_text().splitlines():
            if line.startswith("v "):
                vertices.append(tuple(map(float, line.split()[1:])))
            elif line.startswith("f "):
                faces.append(tuple(int(i) - 1 for i in line.split()[1:]))
        return vertices, faces


class _Stack:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.indices = []

    def add(self, label, source, pos=(0, 0, 0), angle=0, tilt=0, scale=(1, 1, 1)):
        vertices, faces = _forma(source)
        transform = (
            Matrix.Rotation(math.radians(angle), 4, "Z")
            @ Matrix.Translation(pos)
            @ Matrix.Rotation(tilt, 4, "Y")
            @ Matrix.Diagonal((*scale, 1))
        )
        base = len(self.vertices)
        self.vertices.extend(transform @ Vector(v) for v in vertices)
        self.faces.extend(tuple(base + i for i in face) for face in faces)
        self.indices.extend([list(_ALLOYS).index(label)] * len(faces))

    def profile(self, label, points):
        self.add(label, f"revolve({points},segs=96)")

    def ring(self, label, z, r, width, bevel=0.009):
        lo, hi = z - width / 2, z + width / 2
        self.profile(
            label, [(r - bevel, lo), (r, lo + bevel), (r, hi - bevel), (r - bevel, hi)]
        )

    def box(self, label, r, angle, z, sizes, tilt=0):
        self.add(label, "box(1,1,1) | bevel(all,0.055)", (r, 0, z), angle, tilt, sizes)

    def stud(self, r, angle, z, radius=0.036, label="Brass", tilt=0):
        self.add(
            label,
            "revolve([(1,-0.8),(1,0.14),(0.72,0.62)],segs=10)",
            (r, 0, z),
            angle,
            math.pi / 2 - tilt,
            (radius,) * 3,
        )

    def finish(self):
        mesh = bpy.data.meshes.new("S06_CSM")
        mesh.from_pydata(self.vertices, [], self.faces)
        for label in _ALLOYS:
            mesh.materials.append(_alloy(label))
        mesh.polygons.foreach_set("material_index", self.indices)
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.update()
        mesh.set_sharp_from_angle(angle=math.radians(16))
        obj = bpy.data.objects.new("S06_CSM", mesh)
        bpy.context.collection.objects.link(obj)
        obj.rotation_euler.x = -math.pi / 2
        return obj


def _sps(ship):
    # ベルの断面を一周。内壁は絞りから開口へ、外壁はフランジへ戻る。
    ship.profile(
        "Bronze",
        [
            (0.34, -8.72),
            (0.60, -9.35),
            (0.85, -9.94),
            (1.125, -10.67),
            (1.17, -10.67),
            (1.18, -10.63),
            (1.08, -10.25),
            (0.92, -9.78),
            (0.70, -9.30),
            (0.62, -8.98),
            (0.62, -8.69),
        ],
    )
    ship.add("Gold", "torus(1.154,0.028,segs=96)", (0, 0, -10.66))
    for z, r in [(-10.26, 1.09), (-10.11, 1.043), (-9.82, 0.951), (-9.36, 0.744)]:
        ship.add("Titanium", f"torus({r},0.018,segs=96)", (0, 0, z))
    ship.profile(
        "Titanium",
        [(0.62, -9.08), (0.74, -9.01), (0.74, -8.90), (0.69, -8.86), (0.69, -8.38)],
    )
    ship.ring("Brass", -8.88, 0.76, 0.21, 0.024)
    ship.ring("Gold", -8.98, 0.785, 0.042)
    for a in range(0, 360, 45):
        ship.stud(0.765, a, -8.87, 0.054, "Titanium")


def _service(ship):
    ship.profile(
        "Titanium", [(1.92, -8.58), (2.035, -8.49), (2.05, -8.41), (2.05, -3.66)]
    )
    ship.ring("Hull", -8.22, 2.073, 0.48, 0.025)
    ship.ring("Brass", -8.49, 2.064, 0.036)
    ship.ring("Graphite", -7.98, 2.082, 0.058)
    ship.ring("Silver", -7.91, 2.102, 0.065)
    ship.ring("Brass", -7.84, 2.104, 0.048)
    ship.ring("Hull", -6.94, 2.094, 1.74, 0.009)
    ship.ring("Plate", -5.12, 2.094, 1.865, 0.009)
    ship.ring("Titanium", -4.096, 2.11, 0.165)
    ship.ring("Brass", -4.036, 2.12, 0.032)
    ship.ring("Silver", -3.95, 2.112, 0.127)
    ship.ring("Hull", -3.78, 2.107, 0.19)
    for angle in range(-158, 180, 30):
        ship.box("Titanium", 2.094, angle, -6.0, (0.013, 0.022, 3.62))
        for z in [-7.74, -7.36, -6.82, -6.2, -5.84, -5.13, -4.53, -4.28]:
            ship.stud(2.095, angle, z, 0.044)
        for z in [-7.88, -4.1]:
            ship.box("Brass", 2.115, angle, z, (0.068, 0.068, 0.26))
            ship.stud(2.147, angle, z, 0.04, "Gold")
        for z in [-7.67, -6.21, -5.91, -4.35]:
            ship.stud(2.098, angle + 15, z, 0.034, "Gold")
    # 曲面に沿うアクセスパネル。板ごとに継ぎ目と留め金を分ける。
    for angle, z, width, length in [
        (-20, -6.99, 17, 1.42),
        (-46, -6.55, 12, 0.69),
        (14, -7.21, 14, 1.08),
        (-17, -5.10, 14, 1.35),
        (12, -5.02, 17, 1.18),
        (40, -5.32, 11, 1.13),
    ]:
        for side in [-1, 1]:
            ship.box(
                "Titanium", 2.095, angle + side * width / 2, z, (0.012, 0.014, length)
            )
            for i in range(6):
                ship.box(
                    "Titanium",
                    2.095,
                    angle + width * ((i + 0.5) / 6 - 0.5),
                    z + side * length / 2,
                    (0.009, math.radians(width) * 2.094 / 6, 0.014),
                )
            ship.stud(2.10, angle + width / 2, z + side * length * 0.46, 0.03)
    for angle in (-24, 15, 55, -70):
        for z in (-7.63, -6.94, -5.81, -4.61):
            ship.stud(2.106, angle, z, 0.042, "Brass")
            ship.stud(2.113, angle + 0.2, z - 0.065, 0.024, "Gold")
    for angle in range(-142, 180, 90):
        for z in (-7.2,) if angle == 38 else (-7.2, -5.02):
            ship.box("Titanium", 2.105, angle, z, (0.09, 0.42, 0.74))
            ship.box("Brass", 2.18, angle, z, (0.15, 0.36, 0.64))
            ship.box("Titanium", 2.25, angle, z, (0.032, 0.19, 0.49))
            for d in (-0.29, 0.29):
                ship.box("Gold", 2.21, angle, z + d, (0.12, 0.37, 0.04))
        # 艉部姿勢制御ユニット
        for shift in (-14, 14):
            ship.add(
                "Titanium", "cyl(.208,.20,segs=24)", (1.73, 0, -8.60), angle + shift
            )
            ship.add("Brass", "cyl(.176,.07,segs=24)", (1.73, 0, -8.713), angle + shift)
            ship.add(
                "Bronze", "cyl(.133,.07,segs=24)", (1.73, 0, -8.744), angle + shift
            )
        ship.box("Titanium", 1.80, angle, -8.64, (0.47, 0.43, 0.31))
        ship.box("Brass", 1.87, angle, -8.84, (0.35, 0.41, 0.23))
        ship.add(
            "Gold",
            "revolve([(0.1,-.14),(.147,-.12),(.126,-.065),(.096,.06),(.155,.08)],segs=24)",
            (1.84, 0, -9.0),
            angle,
        )
        ship.add("Graphite", "cyl(.093,.03,segs=24)", (1.84, 0, -9.135), angle)
        ship.stud(2.047, angle, -8.82, 0.079, "Gold")


def _command(ship):
    ship.profile(
        "Cabin", [(2.093, -3.72), (2.082, -3.63), (1.38, -1.68), (1.34, -1.63)]
    )
    ship.ring("Silver", -3.66, 2.104, 0.061)
    ship.profile(
        "Titanium",
        [(1.36, -1.69), (1.35, -1.62), (0.83, -0.81), (0.73, -0.53), (0.53, -0.345)],
    )
    ship.ring("Bronze", -1.63, 1.368, 0.046)
    ship.ring("Brass", -0.52, 0.75, 0.042)
    ship.add("Titanium", "torus(.93,.021,segs=96)", (0, 0, -0.97))
    for a in range(0, 360, 30):
        ship.stud(0.81, a, -0.75, 0.028, "Brass", math.atan(0.66))
    for z in (-3.15, -2.41, -1.86):
        r = 2.082 - 0.36 * (z + 3.63)
        ship.profile("Silver", [(r + 0.01, z - 0.01), (r + 0.004, z + 0.01)])
        for a in range(-180, 180, 36):
            ship.stud(r + 0.01, a, z - 0.066, 0.035, tilt=math.atan(0.36))
    for angle in range(-155, 180, 30):
        ship.box("Silver", 1.735, angle, -2.66, (0.008, 0.014, 1.91), -math.atan(0.36))
        for z in [-3.50, -2.245, -1.80]:
            r = 2.082 - 0.36 * (z + 3.63)
            ship.stud(r + 0.006, angle, z, 0.036, "Brass", math.atan(0.36))
    for angle in (-59, -24, 33, 127, 190):
        # 窓枠と窓を円錐斜面の接平面に並べる。
        z = -2.92 if angle < 0 else -2.80
        r = 2.082 - 0.36 * (z + 3.63)
        slope = -math.atan(0.36)
        for label, depth, width, length in [
            ("Silver", 0.015, 0.58, 0.61),
            ("Brass", 0.049, 0.53, 0.55),
            ("Glass", 0.075, 0.47, 0.49),
        ]:
            ship.box(label, r + depth, angle, z, (0.049, width, length), slope)
    for angle in (-27, 1, 55, 103):
        z = -2.098
        r = 2.082 - 0.36 * (z + 3.63)
        ship.box("Silver", r + 0.01, angle, z, (0.045, 0.27, 0.31), -math.atan(0.36))
        ship.box("Titanium", r + 0.036, angle, z, (0.026, 0.23, 0.26), -math.atan(0.36))


def build_csm():
    ship = _Stack()
    _sps(ship)
    _service(ship)
    _command(ship)
    return ship.finish()
