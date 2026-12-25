"""Blender 5.3.1内で実行。Metal単独で、検証済み連番を保持しながら1シーンを描く。"""
from pathlib import Path
import json
import sys
import time

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from previs_colab import digest, valid


def main():
    source = Path(bpy.data.filepath)
    directory = source.parent.parent
    assert directory.name == source.stem
    frames = directory / "metal_frames"
    frames.mkdir(exist_ok=True)
    audit = json.loads((directory / "pack_audit.json").read_text())
    assert bpy.app.version[:3] == (5, 3, 1)
    assert digest(source) == audit["sha256"]
    sc = bpy.context.scene
    rd = sc.render
    assert (sc.frame_start, sc.frame_end) == (1, audit["frames"])
    assert (rd.resolution_x, rd.resolution_y, rd.resolution_percentage) == (1280, 720, 100)
    assert rd.engine == "CYCLES" and rd.fps == 24 and rd.fps_base == 1
    pref = bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type = "METAL"
    pref.get_devices()
    for dev in pref.devices:
        dev.use = dev.type == "METAL"
    devices = [(d.type, d.name) for d in pref.devices if d.use]
    if not devices or any(t != "METAL" for t, name in devices):
        raise RuntimeError(f"Metal GPUが利用不可 {devices}")
    cy = sc.cycles
    cy.device = "GPU"
    cy.use_denoising = True
    cy.denoiser = "OPENIMAGEDENOISE"
    cy.denoising_use_gpu = True
    cy.use_adaptive_sampling = True
    rd.use_persistent_data = True
    rd.image_settings.file_format = "PNG"
    rd.image_settings.color_mode = "RGB"
    rd.image_settings.compression = 15
    for vol in bpy.data.volumes:
        assert vol.packed_file and vol.grids.load() and "density" in vol.grids, vol.name
    settings = dict(source=audit["sha256"], blender=bpy.app.version_string, devices=devices,
                    render=cy.device, denoiser=cy.denoiser, samples=cy.samples,
                    adaptive=cy.adaptive_threshold, motion_blur=rd.use_motion_blur)
    print("METAL_CONFIG", json.dumps(settings), flush=True)
    marker = frames / "settings.json"
    config = json.dumps(settings, indent=2)
    if marker.exists() and marker.read_text() != config:
        raise RuntimeError("前回の描画条件と一致しません")
    marker.write_text(config)
    record = frames / "progress.jsonl"
    known = {}
    if record.exists():
        for line in record.read_text().splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            known[row["frame"]] = row["sha256"]
    probe = "probe" in sys.argv
    for f in range(1, 2 if probe else sc.frame_end+1):
        dest = frames / f"frame_{f:04d}.png"
        if valid(dest) and digest(dest) == known.get(f):
            continue
        start = time.monotonic()
        sc.frame_set(f)
        temp = frames / "pending.png"
        rd.filepath = str(temp)
        if temp.exists():
            temp.unlink()
        assert sc.cycles.device == "GPU"
        if "FINISHED" not in bpy.ops.render.render(write_still=True) or not valid(temp):
            raise RuntimeError(f"描画失敗 {f}")
        temp.replace(dest)
        row = dict(frame=f, seconds=round(time.monotonic()-start, 3), sha256=digest(dest))
        with record.open("a") as log:
            print(json.dumps(row), file=log)
        print("METAL_FRAME", source.stem, f, "/", sc.frame_end, row["seconds"], flush=True)


if __name__ == "__main__":
    main()
