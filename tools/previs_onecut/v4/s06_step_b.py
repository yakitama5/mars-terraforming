"""Scene 6 Step B 試写。リポジトリ直下で python -m tools.previs_onecut.v4.s06_step_b

承認済み Step A r04 の F23（寄り・SPS 噴射）と F24（引き・惰性飛行・月）を、
1ショットの連続した動きでつなぐ。24fps・192コマ（8秒）。

  f001–072  右上へ進む機体を追いながら寄り、F23 の画角に収まる
  f072–108  F23 の画角でわずかに寄り続ける。f084–108 で SPS が停止し噴流が消える
  f108–192  進行方向を保って F24 の画角まで引き、月が右から入る（時間を圧縮）

機体は全尺で機軸の前方へ等速で進む。画角の変化は正射影カメラの移動（パン）と
ortho_scale（ズーム）で作る。星と月は背景に固定し、カメラの動きに連動して流れる。
f072 でカメラは原点に戻り、Step A r04 の F23 と同じ配置になる。
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

from .blender_common import aim_camera, create_camera, reset_scene
from .s06_step_a import assemble, composite, lighting, plume

DOCS = Path(__file__).resolve().parents[3] / "docs/opening-previs"
FPS = 24
FRAMES = 192
PROFILES = {
    # 試写は 720p・12fps（奇数コマ f001〜191）。マスターは 1080p・24fps 全コマ。
    "preview": {"width": 1280, "step": 2, "samples": 16},
    "master": {"width": 1920, "step": 1, "samples": 24},
}

# (コマ, 値)。Step A r04 の F23・F24 の値を通る。SCREEN はカメラから見た機体の
# 位置を ortho_scale で割った画面上の比。画面上の配置をズームと独立に補間する。
ORTHO = [(1, 33.0), (72, 26.5), (108, 26.0), (192, 60.0)]
SCREEN = [
    (1, (1.2 / 33.0, 0, -0.6 / 33.0)),
    (72, (4.05 / 26.5, 0, 1.0 / 26.5)),
    (192, (-11.0 / 60.0, 0, 2.4 / 60.0)),
]
SPEED = 0.12  # 機体の前進量（描画単位 / 24fps のコマ）
THROTTLE = [(84, 1.0), (108, 0.0)]
SPS_ENERGY = 60.0
MOON_OFFSET = (43.473, 200, -42.436)  # F24 でのカメラからの位置
MOON_RADIUS = 59.169
# 星の密度は F23 の画角（26.5 × 14.9）で Step A と同じ約245個。
STAR_DENSITY = 245 / (26.5 * 26.5 * 9 / 16)


def key(target, path, points, index=-1):
    for frame, value in points:
        if index < 0:
            setattr(target, path, value)
        else:
            getattr(target, path)[index] = value
        target.keyframe_insert(path, frame=frame, index=index)


def key_socket(socket, points):
    for frame, value in points:
        socket.default_value = value
        socket.keyframe_insert("default_value", frame=frame)


def build(profile):
    scene = reset_scene()
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 1, FRAMES
    scene.render.resolution_x = profile["width"]
    scene.render.resolution_y = profile["width"] * 9 // 16
    scene.cycles.samples = profile["samples"]
    scene.cycles.sample_clamp_direct = 100
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (
        0.07, 0.08, 0.12, 1,
    )
    scene.render.film_transparent = True
    cam = create_camera("S06")
    aim_camera(cam, (0, -100, 0), (0, 0, 0))
    cam.data.type = "ORTHO"
    key(cam.data, "ortho_scale", ORTHO)

    root = assemble("v01")
    # 照明は F23 の配置で作り、機体に追従させる。
    root.location = (4.05, 0, 1.0)
    bpy.context.view_layer.update()
    before = set(bpy.data.objects)
    lighting(root, True)
    to_root = root.matrix_world.inverted()
    for light in set(bpy.data.objects) - before:
        if light.type == "LIGHT" and light.data.type != "SUN":
            # 作成直後は matrix_world が未評価のため、親の逆行列で位置を保つ。
            light.parent = root
            light.matrix_parent_inverse = to_root
    sps = bpy.data.objects["SPS"].data
    key(sps, "energy", [(f, SPS_ENERGY * v) for f, v in THROTTLE])
    rel = bpy.data.objects.new("S06_Rel", None)
    bpy.context.scene.collection.objects.link(rel)
    for frame, loc in SCREEN:
        rel.location = loc
        rel.keyframe_insert("location", frame=frame)

    throttle = plume(root)
    key_socket(throttle.outputs[0], THROTTLE)

    from .s06_moon import build_moon

    forward = root.matrix_world.to_3x3() @ Vector((0, 1, 0))
    path = Path3(root.location.copy(), forward, rel, cam)
    end = path.camera(scene, FRAMES)
    moon = build_moon(tuple(end + Vector(MOON_OFFSET)), MOON_RADIUS)
    composite(scene, 24)
    stars = Stars(scene, path)
    stars.root = root
    return scene, cam, root, moon, path, stars


class Path3:
    """機体の等速前進と、SCREEN の画面配置を満たすカメラの位置。"""

    def __init__(self, f23, forward, rel, cam):
        self.forward = forward
        self.rel = rel
        self.cam = cam
        self.start = f23 - forward * SPEED * 71  # f072 で F23 の位置

    def ship(self, frame):
        return self.start + self.forward * SPEED * (frame - 1)

    def camera(self, scene, frame):
        scene.frame_set(frame)
        rel = self.rel.matrix_world.translation * self.cam.data.ortho_scale
        ship = self.ship(frame)
        return Vector((ship.x - rel.x, -100, ship.z - rel.z))

    def camera_now(self, scene, frame):
        # frame_set（小数コマ含む）後に呼ぶ。frame は小数でよい。
        rel = self.rel.matrix_world.translation * self.cam.data.ortho_scale
        ship = self.ship(frame)
        return Vector((ship.x - rel.x, -100, ship.z - rel.z))

    def apply(self, scene, cam, root, frame):
        position = self.camera(scene, frame)
        cam.location = position
        root.location = self.ship(frame)
        bpy.context.view_layer.update()
        return position


class Stars:
    """背景に固定した星。間隔はズームで変わり、見かけの数は F23・F24 と同じ約245個に保つ。

    各星に順位 u を与える。u ≤ (26.5/60)^2 の星は F24 まで残る。それ以外は順位の低い
    星から順に、ortho が 1.35 倍になる間（0.6 秒以上）をかけて f192 より前に消える。点像は画素内の位置で明るさが揺れない
    よう総光量を正規化する。24fps の 180° シャッター相当の区間を5点で求め、その
    折れ線を 0.4 画素以下の間隔で平均して流れの方向に連続した短い尾を引く。
    """

    SHUTTER = 0.5  # 24fps のコマに対する露光の比
    KEEP = (26.5 / 60.0) ** 2  # F24 まで残る星の順位
    SUBSAMPLES = 5

    def __init__(self, scene, path):
        cams = [path.camera(scene, f) for f in (1, 72, 108, 150, FRAMES)]
        half = max(o for _, o in ORTHO) * 0.6
        x0, x1 = min(c.x for c in cams) - half, max(c.x for c in cams) + half
        z0, z1 = min(c.z for c in cams) - half, max(c.z for c in cams) + half
        rng = np.random.default_rng(6219)
        count = int(STAR_DENSITY * (x1 - x0) * (z1 - z0))
        self.xz = rng.uniform((x0, z0), (x1, z1), (count, 2))
        self.lum = rng.random(count)
        self.rank = rng.random(count)
        self.path = path
        self.image = bpy.data.images["DeepSpace"]

    def draw(self, scene, cam, frame):
        w, h = scene.render.resolution_x, scene.render.resolution_y
        views = []
        for i in range(self.SUBSAMPLES):
            offset = self.SHUTTER * (i / (self.SUBSAMPLES - 1) - 0.5)
            whole = math.floor(frame + offset)
            scene.frame_set(whole, subframe=frame + offset - whole)
            position = self.path.camera_now(scene, frame + offset)
            views.append((position.x, position.z, cam.data.ortho_scale))
        self.path.apply(scene, cam, self.root, frame)
        ortho = cam.data.ortho_scale
        sky = np.ones((h, w, 4), dtype="f")
        sky[:, :, :3] = (0.001, 0.002, 0.004)
        # 順位 KEEP 以下の星は F24 まで残り、F24 の画角で約245個になる。それより下位の
        # 星は消えきる ortho を 59.0（KEEP）〜35.9（順位1）に割り当て、その 1/1.35 から
        # 薄れ始める。F23（ortho 26.5 以下）では全星が全点灯し、f192 より前に消えきる。
        end = 59.0 * (self.KEEP / np.maximum(self.rank, self.KEEP)) ** 0.304
        fade = np.clip((end - ortho) / (end * (1 - 1 / 1.35)), 0, 1)
        fade[self.rank <= self.KEEP] = 1.0
        shown = 0
        for k in np.flatnonzero(fade > 0):
            lum = self.lum[k]
            r = max(0.55, (0.38 + 0.14 * lum) * w / 1664)
            flux = (0.11 + lum**3 * 3.2) * fade[k] * 2 * math.pi * ((0.38 + 0.14 * lum) * w / 1664) ** 2
            coarse = [
                ((self.xz[k, 0] - cx) / o * w + w / 2, (self.xz[k, 1] - cz) / o * w + h / 2)
                for cx, cz, o in views
            ]
            # 露光区間の折れ線を 0.4 画素以下の間隔に細分し、尾を連続した線にする。
            pts = [coarse[0]]
            for (ax, ay), (bx, by) in zip(coarse, coarse[1:]):
                steps = max(1, math.ceil(math.hypot(bx - ax, by - ay) / 0.4))
                pts += [(ax + (bx - ax) * t / steps, ay + (by - ay) * t / steps) for t in range(1, steps + 1)]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            if max(xs) < -4 or min(xs) > w + 4 or max(ys) < -4 or min(ys) > h + 4:
                continue
            shown += 1
            ix0, ix1 = int(min(xs)) - 3, int(max(xs)) + 4
            iy0, iy1 = int(min(ys)) - 3, int(max(ys)) + 4
            yy, xx = np.mgrid[max(0, iy0) : min(h, iy1), max(0, ix0) : min(w, ix1)]
            if yy.size == 0:
                continue
            kernel = np.zeros(yy.shape)
            for x, y in pts:
                g = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * r * r))
                total = g.sum()
                if total > 0:
                    kernel += g / total
            kernel *= flux / len(pts)
            sky[yy, xx, :3] += kernel[:, :, None] * np.array([1, 0.94, 0.88])
        self.image.pixels.foreach_set(sky.ravel())
        self.image.update()
        return shown


def measure(scene, cam, root, moon, frame, path):
    # 機体の外接箱と月の縁の画面座標（0〜1、左下原点）。
    points = []
    for ob in root.children_recursive:
        if ob.type == "MESH" and ob.name.startswith("S06_"):
            points += [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    uv = [world_to_camera_view(scene, cam, p) for p in points]
    xs, ys = [p.x for p in uv], [p.y for p in uv]
    # 月の中心から画面中心方向の縁の点。
    center = moon.matrix_world.translation
    toward = (cam.matrix_world.translation - center)
    toward.y = 0
    limb = world_to_camera_view(scene, cam, center + toward.normalized() * MOON_RADIUS)
    nozzle = world_to_camera_view(scene, cam, root.matrix_world @ Vector((0, -10.67, 0)))
    return {
        "frame": frame,
        "ship": [min(xs), min(ys), max(xs), max(ys)],
        "nozzle": [nozzle.x, nozzle.y],
        "moon_limb": [limb.x, limb.y],
        "ortho": cam.data.ortho_scale,
        "camera": [cam.location.x, cam.location.z],
        # 星（背景）に対する機体の画面上の移動量（幅に対する比 / コマ）。正なら前進に見える。
        "ship_vs_stars": SPEED * path.forward.x / cam.data.ortho_scale,
        "throttle": bpy.data.materials["SPS_Plasma"].node_tree.nodes["Throttle"].outputs[0].default_value,
    }


def encode(frames, out, fps):
    import av
    from PIL import Image

    with av.open(str(out), "w") as container:
        stream = container.add_stream("libx264", rate=fps)
        stream.pix_fmt = "yuv420p"
        stream.options = {
            "crf": "14",
            "preset": "slow",
            "x264-params": "colorprim=bt709:transfer=iec61966-2-1:colormatrix=bt709:range=tv",
        }
        for i, path in enumerate(frames):
            image = Image.open(path).convert("RGB")
            if i == 0:
                stream.width, stream.height = image.size
            frame = av.VideoFrame.from_image(image).reformat(
                format="yuv420p", dst_colorspace="ITU709", dst_color_range="MPEG"
            )
            for packet in stream.encode(frame):
                container.mux(packet)
        for packet in stream.encode():
            container.mux(packet)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="b01")
    parser.add_argument("--profile", choices=PROFILES, default="preview")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--frames", type=int, nargs="*", help="指定コマのみ描画（動画は作らない）")
    args = parser.parse_args()
    profile = PROFILES[args.profile]
    out = args.out or Path(".previs_colab_dist/s06_step_b") / args.run / "out"
    (out / "frames").mkdir(parents=True, exist_ok=True)
    scene, cam, root, moon, path, stars = build(profile)
    frames = args.frames or list(range(1, FRAMES + 1, profile["step"]))
    motion, paths = [], []
    for frame in frames:
        count = stars.draw(scene, cam, frame)
        motion.append(measure(scene, cam, root, moon, frame, path) | {"stars": count})
        png = out / "frames" / f"f{frame:04d}.png"
        scene.render.filepath = str(png.resolve())
        bpy.ops.render.render(write_still=True)
        paths.append(png)
    (out / "motion.json").write_text(json.dumps(motion, indent=1))
    if not args.frames:
        encode(paths, out / f"scene6_step_b_{args.run}.mp4", FPS // profile["step"])


if __name__ == "__main__":
    main()
