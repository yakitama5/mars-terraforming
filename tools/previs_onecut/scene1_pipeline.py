"""Blender -b -t 6 --python-exit-code 1 -P scene1_pipeline.py -- keys|preview|pack N"""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scene1_v2 as S
import scene1_v2_plan as P

OUT = HERE / "assets/v2_gallery_models/_pipeline_runs/scene01"
OUT.mkdir(parents=True, exist_ok=True)


def coverage(points, lens):
    front = points[points[:, 2] > 0.3]
    if not len(front):
        return {"out": True, "area": 0}
    uv = 0.5 + front[:, :2] / front[:, 2:] * [lens / P.SENSOR_W, -lens / P.SENSOR_H]
    lo, hi = uv.min(0), uv.max(0)
    extent = np.clip(hi, 0, 1) - np.clip(lo, 0, 1)
    return dict(out=bool(min(extent) <= 0), area=round(float(extent.prod()), 9),
                clipped=bool(min(lo) < 0 or max(hi) > 1),
                bounds=np.round([lo, hi], 5).tolist())


def metrics(sc, ship, cam, n):
    sc.frame_set(1)
    local = []
    graph = bpy.context.evaluated_depsgraph_get()
    for ob in S.A._meshes(ship.root):
        obj = ob.evaluated_get(graph)
        xyz = np.empty(len(obj.data.vertices)*3, dtype=np.float32)
        obj.data.vertices.foreach_get("co", xyz)
        m = np.array(ship.root.matrix_world.inverted() @ obj.matrix_world)
        local.append(xyz.reshape(-1, 3)[::max(1, len(xyz)//2000)] @ m[:3, :3].T + m[:3, 3])
    vertices = np.concatenate(local)
    rows = []
    for f in range(1, P.F_END+1):
        sc.frame_set(f)
        camera = np.array(cam.matrix_world)
        basis = camera[:3, :3] * [1, 1, -1]
        pos = camera[:3, 3]
        ship_matrix = np.array(ship.root.matrix_world)
        v = vertices @ ship_matrix[:3, :3].T + ship_matrix[:3, 3] - pos
        mars = (P.MARS_DIR * P.MARS_DIST_M - pos) @ basis
        direction = P.unit(mars)
        right, up, _ = P.cam_basis(direction)
        phi = np.linspace(0, 2*np.pi, 180)[:, None]
        angle = np.arcsin(P.MARS_RADIUS_M / np.linalg.norm(mars))
        limb = direction*np.cos(angle) + np.sin(angle)*(np.cos(phi)*right + np.sin(phi)*up)
        lens = cam.data.lens
        rows.append(dict(frame=f, preview=(f+1)//2 if f%2 else None, pos=pos.tolist(),
                         aim=basis[:, 2].tolist(), lens=lens, roll=P.cam_roll(f),
                         min_vertex_m=float(np.linalg.norm(v, axis=1).min()),
                         ship=coverage(v @ basis, lens), mars=coverage(limb*P.MARS_DIST_M, lens)))
    def derivative(key):
        return np.gradient(np.array([r[key] for r in rows]), axis=0)*P.FPS
    velocity = derivative("pos")
    acceleration = np.gradient(velocity, axis=0)*P.FPS
    omega = np.linalg.norm(derivative("aim"), axis=1)*180/np.pi
    alpha = np.gradient(omega)*P.FPS
    flags = []
    for i, row in enumerate(rows):
        row.update(speed=float(np.linalg.norm(velocity[i])), acceleration=float(np.linalg.norm(acceleration[i])),
                   pan=float(omega[i]), pan_accel=float(alpha[i]))
        if abs(alpha[i]) > 180 or row["acceleration"] > 4 or row["min_vertex_m"] < 2.5:
            flags.append([i+1, "spike_or_contact"])
        if (i >= 94 and row["ship"]["out"]) or (i >= 157 and row["mars"]["out"]):
            flags.append([i+1, "unexpected_exit"])
        for key in ("speed", "pan"):
            window = [r[key] for r in rows[max(0, i-23):i+1]]
            if len(window) == 24 and min(window) > 0.05 and np.ptp(window) < 0.01*np.mean(window):
                flags.append([i+1, "constant_" + key])
    report = dict(frames=rows, flags=flags, fps=24, preview_fps=12,
                  note="左上原点。面積は評価済み頂点標本と火星接線の投影矩形を画面で切った比率。速度m/s、加速度m/s²、角度deg、panは視線角速度deg/s。静止を除く1秒間の変動1%未満を等速候補とする。")
    (OUT / f"motion_metrics_iter_{n}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print("QA", flags)


def preview(sc, ship, cam, n):
    sc.render.resolution_x, sc.render.resolution_y = 854, 480
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.eevee.taa_render_samples = 8
    metrics(sc, ship, cam, n)
    directory = OUT / f"preview_{n}"
    directory.mkdir(exist_ok=True)
    for i, f in enumerate(range(1, P.F_END+1, 2), 1):
        S.render_still(sc, str(directory / f"frame_{i:04d}.png"), f)


def pack(sc, cam):
    import hashlib
    import re
    bundle = OUT / "colab_bundle"
    bundle.mkdir(exist_ok=True)
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.fps = 24
    sc.cycles.samples = 64
    sc.cycles.device = "GPU"
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.4
    sc.frame_set(P.F_END)
    end = dict(frame=P.F_END, fps=24, camera_world=[list(r) for r in cam.matrix_world],
               lens_mm=cam.data.lens, sensor_mm=P.SENSOR_W,
               color=[sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure],
               mars_center=list(P.MARS_DIR*P.MARS_DIST_M), mars_radius=P.MARS_RADIUS_M,
               mars_rotation=list(S.MARS_ROT), sun_mars=list(S.sun_dirs()[0]),
               ship_world=list(P.ship_rel(P.F_END)), title="Dear Mars")
    (OUT / "end_state.json").write_text(json.dumps(end, indent=2))
    # 文字をメッシュ化して字形とアニメーションを保持。OSフォントは転送しない。
    for obj in list(sc.objects):
        if obj.type == "FONT":
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.convert(target="MESH")
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    for image in bpy.data.images:
        if image.source == "FILE" and not image.packed_file:
            raise RuntimeError(image.filepath)
    sc.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(bundle / "scene01.blend"), compress=True)
    sha = hashlib.file_digest((bundle / "scene01.blend").open("rb"), "sha256").hexdigest()
    code = (HERE / "scene1_colab.py").read_text()
    (bundle / "scene1_colab.py").write_text(re.sub(r'^BLEND_SHA = ".*"$', f'BLEND_SHA = "{sha}"', code, flags=re.M))
    (bundle / "scene1_cell.py").write_text((HERE / "scene1_cell.py").read_text())


def main(mode, n):
    assert 1 <= int(n) <= 5
    sc, ship, cam = S.build_scene1(samples=40, engine="EEVEE" if mode == "preview" else "CYCLES")
    if mode == "keys":
        assert S.audit_scene(ship)[0] >= 2.5
        paths = []
        for f in (30, 95, 118, 158, 240):
            paths.append(str(OUT / f"key_{n}_{f}.png"))
            S.render_still(sc, paths[-1], f)
        S.tile_images(paths, str(OUT / f"keyframes_iter_{n}.png"), 2)
    elif mode == "preview":
        preview(sc, ship, cam, n)
    elif mode == "pack":
        pack(sc, cam)
    else:
        raise ValueError(mode)


if __name__ == "__main__":
    main(*sys.argv[sys.argv.index("--") + 1:])
