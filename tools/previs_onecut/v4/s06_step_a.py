"""Scene 6 構図検品。リポジトリ直下で python -m tools.previs_onecut.v4.s06_step_a"""

import argparse
import math
import subprocess
import tempfile
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

from .blender_common import (
    add_light,
    aim_camera,
    create_camera,
    load_tripo_asset,
    reset_scene,
)

DOCS = Path(__file__).resolve().parents[3] / "docs/opening-previs"
COLLAR = """collar = revolve([
 (0.38,-0.51),(0.47,-0.45),(0.47,-0.42),(0.39,-0.40),(0.39,-0.33),
 (0.45,-0.31),(0.45,-0.28),(0.38,-0.26),(0.38,-0.12),(0.43,-0.10),
 (0.44,-0.08),(0.44,0.03),(0.58,0.08),(0.60,0.11),(0.60,0.16),
 (0.56,0.17),(0.56,0.19),(0.69,0.22),(0.70,0.25),(0.70,0.60)],
 segs=72) | mat("Dock",color=(0.25,0.15,0.08),metallic=0.78,roughness=0.27)
"""


def rotate(degrees, axis):
    return Matrix.Rotation(math.radians(degrees), 4, axis)


def forma(source):
    with tempfile.TemporaryDirectory() as tmp:
        glb = Path(tmp) / "collar.glb"
        subprocess.run(
            ["forma", "eval", "--strict", "--out", str(glb)],
            input=source,
            text=True,
            check=True,
        )
        bpy.ops.import_scene.gltf(filepath=str(glb))
    return bpy.context.selected_objects[0]


MAST = """bowl = revolve([(0.055,-0.066),(0.10,-0.06),(0.20,-0.045),(0.30,-0.019),(0.37,0.011),(0.40,0.030),(0.41,0.033),(0.41,0.05),(0.40,0.055),(0.37,0.035),(0.30,0.005),(0.20,-0.022),(0.10,-0.037),(0.078,-0.043),(0.078,0.064),(0.046,0.065),(0.042,0.159)],segs=72)
  | rot(0,90,-13) | move(0.43,0,1.74)
stand = revolve([(0.14,-0.18),(0.14,0.025),(0.09,0.035),(0.09,0.09),(0.057,0.11),(0.028,0.24),(0.025,0.24),(0.025,1.63),(0.059,1.66),(0.059,1.75)],segs=32)
hub = cyl(0.081,0.108,axis=x,at=(0,0,1.74))
mast = stand | add(hub)
       | add(cyl(0.028,0.43,axis=x,at=(0.20,0,1.74)))
       | add(bowl)
       | mat("Antenna",color=(0.93,0.60,0.22),metallic=0.72,roughness=0.30)
"""


def fit_mast(ob, orient, root):
    # 原本のアンテナは結合部にかかるため、描画時だけ基部より先を交換する。
    import bmesh

    mesh = bmesh.new()
    mesh.from_mesh(ob.data)
    removed = []
    for vertex in mesh.verts:
        p = ob.matrix_world @ vertex.co
        if p.x > 1.31 and abs(p.y) < 0.46 and p.z > 1.79:
            removed.append(vertex)
        # フットパッドを畳む。トラスは着陸船の下端に向かって滑らかに絞る。
        if p.z < -0.5:
            factor = 1.0 - 0.135 * min(1, (-p.z - 0.5) / 2.1) ** 2
            vertex.co.x *= factor
            vertex.co.y *= factor
    bmesh.ops.delete(mesh, geom=removed, context="VERTS")
    mesh.to_mesh(ob.data)
    mesh.free()
    ob.data.update()

    # 機体の座標で取付位置を決めて屋根に接地。皿、ヒンジ、支柱、台座は一体。
    to_stack = orient @ ob.matrix_world
    inv = to_stack.inverted()
    start = Vector((0.20, 2.78, 4))
    hit, point, _, _ = ob.ray_cast(inv @ start, inv.to_3x3() @ Vector((0, 0, -1)))
    if not hit:
        raise RuntimeError("LM antenna mount misses roof")
    mast = forma(MAST)
    mast.name = "S06_LM_Antenna"
    mast.parent = root
    mast.location = to_stack @ point
    mast.rotation_mode = "XYZ"
    mast.rotation_euler.x = -0.17


def fair_hull(ob):
    # 円筒・円錐の反射を面に沿わせる。Tripo の突起・窓・法線テクスチャは残す。
    import numpy as np

    mesh = ob.data
    p = np.empty((len(mesh.vertices), 3), dtype=np.float32)
    mesh.vertices.foreach_get("co", p.ravel())
    scale = ob.scale.x
    x, y, z = (p * scale).T
    z += 0.68
    r = np.hypot(x, z)
    bell = y < -3.12
    y[bell] = -5.5 + 0.81 * (y[bell] + 5.5)
    y[~bell] = -5.5 + 0.81 * 2.38 + (y[~bell] + 3.12) * ((10.67 - 0.81 * 2.38) / 8.29)
    p[:, 1] = y / scale
    mesh.vertices.foreach_set("co", p.ravel())
    mesh.update()
    normals = np.empty_like(p)
    mesh.vertices.foreach_get("normal", normals.ravel())
    slope = np.where(y < -2.0, -0.34, np.where(y > 2.45, 0.74, 0))
    smooth = np.stack((x, slope * r, z), axis=1)
    smooth /= np.maximum(0.01, np.linalg.norm(smooth, axis=1, keepdims=True))
    weight = 0.99 * np.clip((np.sum(smooth * normals, axis=1) - 0.48) / 0.36, 0, 1)
    weight[bell & (np.sum(smooth * normals, axis=1) > 0.30)] = 1.0
    normals += weight[:, None] * (smooth - normals)
    mesh.normals_split_custom_set_from_vertices(normals.tolist())
    ob.active_material.node_tree.nodes["Normal Map"].inputs[
        "Strength"
    ].default_value = 0.20
    bsdf = ob.active_material.node_tree.nodes["Principled BSDF"]
    tree = ob.active_material.node_tree
    for name, amount in (("Metallic", 0.34), ("Roughness", -0.085)):
        socket = bsdf.inputs[name]
        mix = tree.nodes.new("ShaderNodeMath")
        mix.operation = "ADD"
        mix.use_clamp = True
        mix.inputs[1].default_value = amount
        tree.links.new(socket.links[0].from_socket, mix.inputs[0])
        tree.links.new(mix.outputs[0], socket)
    tint = tree.nodes.new("ShaderNodeVectorMath")
    tint.operation = "MULTIPLY"
    tint.inputs[1].default_value = (0.76, 0.71, 0.67)
    tree.links.new(bsdf.inputs["Base Color"].links[0].from_socket, tint.inputs[0])
    tree.links.new(tint.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Coat Weight"].default_value = 0.11
    bsdf.inputs["Coat Roughness"].default_value = 0.20


def assemble(ship="v01"):
    # ドッキング部を原点、+Y を進行方向とする。各原本の外接箱中心と軸心の差を補正。
    root = bpy.data.objects.new("S06_CSM_LM", None)
    bpy.context.scene.collection.objects.link(root)
    if ship == "v01":
        # r04 以降は Tripo Max v01 の接触調整版。r03 の Forma 造形は比較用に残す。
        from .s06_tripo import build_ships

        build_ships(root)
        root.rotation_euler = (rotate(-10, "Y") @ rotate(-74, "Z")).to_euler()
        return root
    if Path(__file__).with_name("s06_csm.py").exists():
        from .s06_csm import build_csm

        build_csm().parent = root
    else:
        csm = load_tripo_asset("apollo_csm", target_length=11, ground_z=False)
        fair_hull(csm["meshes"][0])
        csm["root"].parent = root
        csm["root"].matrix_basis = rotate(115, "Y") @ Matrix.Translation(
            (0, -5.17, 0.68)
        )
    from .s06_lm import build_lm

    build_lm(root, forma, rotate, MAST)
    joint = forma(COLLAR.replace("\n", ""))
    joint.parent = root
    joint.rotation_mode = "XYZ"
    joint.rotation_euler.x = -math.pi / 2
    root.rotation_euler = (rotate(-10, "Y") @ rotate(-74, "Z")).to_euler()
    return root


def lighting(origin, thrust):
    add_light(
        "Sun",
        "SUN",
        (-0.64, 0.30, 0.75),
        10,
        (1.0, 0.65, 0.4),
        target=(0, 0, 0),
        angle_deg=0.65,
    )
    for name, pos, energy, color, size in [
        ("Nozzle", (-10, -5, 5), 350, (1.0, 0.57, 0.21), 3),
        ("Softbox", (-3, -6, 10), 875, (1.0, 0.85, 0.71), 4),
        ("Earthshine", (0, -9, -2), 95, (0.58, 0.71, 1.0), 9),
        ("Rim", (7, 6, 6), 2400, (1.0, 0.53, 0.23), 5),
        ("LM", (6, -3, 2), 140, (1.0, 0.64, 0.32), 2),
        ("Gold", (-4, -2, -8), 140, (1.0, 0.46, 0.19), 5),
    ]:
        add_light(
            name,
            "AREA",
            origin.location + Vector(pos),
            energy,
            color,
            target=origin.location,
            size=size,
        )
    add_light(
        "Bell",
        "AREA",
        origin.matrix_world @ Vector((0, -13.0, 1.0)),
        165,
        (1.0, 0.44, 0.155),
        target=origin.matrix_world @ Vector((0, -10.0, 0)),
        size=1.5,
    )
    if thrust:
        add_light(
            "SPS",
            "POINT",
            origin.matrix_world @ Vector((0, -11.25, 0)),
            60,
            (1.0, 0.28, 0.03),
            size=0.7,
        )


def plume(root):
    # ベル中心から機体軸に沿う 3D 発光体。高温の芯、外炎、ブルーム用の青い尾。
    volume = forma("plasma = cyl(2.50, 11, axis=y, at=(0,-5,0))")
    volume.parent = root
    volume.location = (0, -10.67, 0)
    volume.data.materials.clear()
    material = bpy.data.materials.new("SPS_Plasma")
    volume.data.materials.append(material)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    node = tree.nodes.new
    link = tree.links.new

    def op(name, a, b=0):
        n = node("ShaderNodeMath")
        n.operation = name
        for idx, x in enumerate((a, b)):
            if isinstance(x, (int, float)):
                n.inputs[idx].default_value = x
            else:
                link(x, n.inputs[idx])
        return n.outputs[0]

    # Step B で SPS 停止を描くため、全成分の発光量に共通の係数を掛ける。
    throttle = node("ShaderNodeValue")
    throttle.name = "Throttle"
    throttle.outputs[0].default_value = 1.0
    coord = node("ShaderNodeTexCoord").outputs["Object"]
    xyz = node("ShaderNodeSeparateXYZ")
    link(coord, xyz.inputs[0])
    x, y, z = xyz.outputs
    t = op("MAXIMUM", 0, op("MULTIPLY", y, -1))
    noise = node("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.9
    noise.inputs["Detail"].default_value = 4
    link(coord, noise.inputs["Vector"])
    r2 = op("ADD", op("MULTIPLY", x, x), op("MULTIPLY", z, z))
    r2 = op("MULTIPLY", r2, op("ADD", 0.7, op("MULTIPLY", 0.60, noise.outputs["Fac"])))
    parts = []
    for width, decay, color in [
        (0.30, 0.42, (44.0, 27.0, 14.0)),
        (0.69, 0.85, (9.0, 2.1, 0.02)),
        (0.19, 0.36, (0.57, 7.0, 21.0)),
        (0.31, 0.25, (0.016, 0.125, 0.7)),
        (0.50, 0.25, (0.006, 0.04, 0.14)),
    ]:
        w = op(
            "ADD",
            0.08 if color[0] > 0.1 else 0.45,
            op("MULTIPLY", width, op("EXPONENT", op("MULTIPLY", t, -0.45))),
        )
        d = op("DIVIDE", r2, op("MULTIPLY", w, w))
        falloff = op("MULTIPLY", t, decay)
        if color[0] > 1:
            falloff = op("MULTIPLY", falloff, t)
        if color[0] < 1:
            falloff = op(
                "ADD",
                falloff,
                op("MAXIMUM", 0, op("SUBTRACT", 4.0, op("MULTIPLY", 1.7, t))),
            )
        else:
            falloff = op(
                "ADD",
                falloff,
                op("MAXIMUM", 0, op("SUBTRACT", 3.2, op("MULTIPLY", 5.0, t))),
            )
        emission = node("ShaderNodeEmission")
        emission.inputs[0].default_value = (*color, 1.0)
        link(
            op(
                "MULTIPLY",
                op("EXPONENT", op("SUBTRACT", op("MULTIPLY", d, -1), falloff)),
                throttle.outputs[0],
            ),
            emission.inputs[1],
        )
        parts.append(emission.outputs[0])
    while len(parts) > 1:
        add = node("ShaderNodeAddShader")
        link(parts.pop(), add.inputs[0])
        link(parts.pop(), add.inputs[1])
        parts.append(add.outputs[0])
    link(parts[0], node("ShaderNodeOutputMaterial").inputs["Volume"])
    return throttle


def composite(scene, cut):
    import numpy as np

    w, h = scene.render.resolution_x, scene.render.resolution_y
    rng = np.random.default_rng(6219)
    sky = np.ones((h, w, 4), dtype="f")
    sky[:, :, :3] = (0.0005, 0.0007, 0.001) if cut == 23 else (0.001, 0.002, 0.004)
    for a, b, lum in rng.random((245, 3)):
        x, y = int(a * w), int(b * h)
        r = (0.38 + 0.14 * lum) * w / 1664
        yy, xx = np.ogrid[max(0, y - 3) : min(h, y + 4), max(0, x - 3) : min(w, x + 4)]
        value = (0.11 + lum**3 * 3.2) * np.exp(
            -((xx - a * w) ** 2 + (yy - b * h) ** 2) / (2 * r * r)
        )
        sky[yy, xx, :3] += value[:, :, None] * np.array([1, 0.94, 0.88])
    stars = bpy.data.images.new("DeepSpace", width=w, height=h, float_buffer=True)
    stars.pixels.foreach_set(sky.ravel())
    stars.update()
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    node = tree.nodes.new
    link = tree.links.new
    background = node("CompositorNodeImage")
    background.image = stars
    over = node("CompositorNodeAlphaOver")
    link(background.outputs["Image"], over.inputs[1])
    link(node("CompositorNodeRLayers").outputs["Image"], over.inputs[2])
    glare = node("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.inputs["Threshold"].default_value = 1.9
    glare.inputs["Strength"].default_value = 0.29
    glare.inputs["Size"].default_value = 0.38
    link(over.outputs[0], glare.inputs[0])
    link(glare.outputs[0], node("CompositorNodeComposite").inputs[0])


def render(cut, args):
    scene = reset_scene()
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.width * 9 // 16
    scene.cycles.samples = args.samples
    scene.cycles.sample_clamp_direct = 100
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (
        0.07,
        0.08,
        0.12,
        1,
    )
    scene.render.film_transparent = True
    cam = create_camera("S06")
    aim_camera(cam, (0, -100, 0), (0, 0, 0))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 26.5 if cut == 23 else 60.0
    root = assemble(args.ship)
    root.location = (4.05, 0, 1.0) if cut == 23 else (-11.0, 0, 2.4)
    bpy.context.view_layer.update()
    lighting(root, cut == 23)
    if cut == 24:
        from .s06_moon import build_moon

        build_moon((43.473, 200, -42.436), 59.169)
    else:
        plume(root)
    composite(scene, cut)
    scene.render.filepath = str(args.out.resolve() / f"f{cut}.png")
    bpy.ops.render.render(write_still=True)


def compare(out):
    from PIL import Image, ImageDraw, ImageFont

    refs = DOCS / "storyboard-v4/part3_frames"
    board = Image.new("RGB", (1920, 1160), "#0b121c")
    font = ImageFont.load_default(size=20)
    draw = ImageDraw.Draw(board)
    for i, cut in enumerate((23, 24)):
        (reference,) = refs.glob(f"frame_{cut}_*.png")
        for j, (path, label, color) in enumerate(
            (
                (reference, "STORYBOARD v4", "#ffda99"),
                (out / f"f{cut}.png", "CYCLES  /  STEP A", "#abdbff"),
            )
        ):
            x, y = 960 * j, 580 * i
            draw.text((x + 14, y + 7), f"F{cut}    /    {label}", color, font)
            with Image.open(path) as im:
                board.paste(
                    im.resize((960, 540), Image.Resampling.LANCZOS), (x, y + 40)
                )
    board.save(out / "compare_board.png")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=DOCS / "v4-qa/s06_step_a/r04")
    parser.add_argument("--ship", choices=["v01", "r03"], default="v01")
    parser.add_argument("--width", type=int, default=1664)
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--cut", type=int, choices=[23, 24])
    args = parser.parse_args()
    for cut in [args.cut] if args.cut else [23, 24]:
        render(cut, args)
    if not args.cut:
        compare(args.out)


if __name__ == "__main__":
    main()
