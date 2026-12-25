"""Scene 5 新6カットの構図設計、素材同期、構築済みシーンの単コマ出力。"""
import argparse
import csv
import hashlib
import json
import shutil
from pathlib import Path

DOC = Path(__file__).resolve().parents[3] / "docs/opening-previs"
DURATIONS = {
    "standard": (60, 60, 72, 72, 72, 84),
    "trim": (48, 48, 60, 60, 60, 72),
    "short": (48, 48, 60, 60, 48, 60),
}
INTERIOR = ("astronaut_female astronaut_male seat control_stick console_main "
            "panel_breaker wall_pipes window_frame ceiling_hatch storage_locker "
            "oxygen_tanks checklist space_camera").split()
STACK = ["rocket_engines_f1", "command_module_les"]
ASSETS = [
    INTERIOR,
    [STACK[0], "hold_down_clamp", "tail_service_mast", "water_deluge_manifold"],
    STACK + ["launch_tower_section", "searchlight_array", "lox_tank"],
    STACK, [STACK[0]], STACK,
]
# 画面左上が (0,0)。先頭の点をカメラの基準点にする。角度は画面内で実測する。
SHOTS = [
    ("cabin", 22, 44, {"female_visor": (.27,.35), "male_visor": (.52,.38),
                       "grip": (.75,.69), "flash": (.89,.27)}),
    ("trench", 20, 39, {"bell_center": (.50,.43), "clamp": (.13,.31),
                        "mast": (.89,.45)}),
    ("tower", 24, 36, {"nose": (.50,.05), "bells": (.50,.69),
                       "tower_top": (.40,.16), "lox": (.90,.85)}),
    ("ascent", 105, 36, {"nose": (.72,.12), "bells": (.47,.49)}),
    ("onboard", 18, 42, {"bells": (.66,.60), "pad": (.55,.96),
                         "horizon": (.42,.28)}),
    ("separation", 65, 48, {"nose": (.80,.21), "spent_rim": (.38,.59),
                             "earth_limb": (.50,.70)}),
]


def plan(profile="standard"):
    start = 1
    for i, (name, lens, offset, marks) in enumerate(SHOTS):
        length = DURATIONS[profile][i]
        frame = start + round(offset * length / DURATIONS["standard"][i])
        yield dict(cut=i+1, name=name, first=start, last=start+length-1,
                   frame=frame, phase=(frame-start)/(length-1), lens=lens,
                   marks=marks, assets=ASSETS[i])
        start += length


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def sync(source, dest=Path("/content/assets/apollo")):
    """Drive の配下は interior|launch / モデル名 / 元FBX・fbm。"""
    models = set().union(*ASSETS)
    files = {}
    with (DOC / "s05-tripo/sources.tsv").open() as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    for row in rows:
        path = Path(row["path"])
        key = path.parts[0]
        if key not in models or ".." in path.parts:
            raise ValueError(path)
        rel = ("interior" if key in INTERIOR else "launch") / path
        src, dst = source / rel, dest / rel
        if src.stat().st_size != int(row["bytes"]) or digest(src) != row["sha256"]:
            raise ValueError(src)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists() or digest(dst) != row["sha256"]:
            tmp = dst.with_suffix(dst.suffix + ".part")
            shutil.copyfile(src, tmp)
            if digest(tmp) != row["sha256"]:
                raise ValueError(tmp)
            tmp.replace(dst)
        if path.suffix.lower() == ".fbx":
            if key in files:
                raise ValueError(key)
            files[key] = str(dst)
    if set(files) != models:
        raise ValueError(models - files.keys())
    return files


def configure_camera(scene, shot, eye, aim, roll_deg=0):
    """カメラ位置と注視点は各セットのワールド座標。構図はレンズシフトで合わせる。"""
    import math
    from mathutils import Vector, Quaternion
    cam = scene.camera
    cam.location = eye
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = ((Vector(aim)-Vector(eye)).to_track_quat("-Z", "Y")
                               @ Quaternion((0,0,1), math.radians(roll_deg)))
    cam.data.type = "PERSP"
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36
    cam.data.lens = shot["lens"]
    x, y = next(iter(shot["marks"].values()))
    cam.data.shift_x = .5-x
    cam.data.shift_y = (y-.5)*9/16


def render_still(shot, landmarks, out):
    """セット構築・frame_set・カメラ配置後、現在のシーン1枚を出力。"""
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    scene = bpy.context.scene
    if scene.frame_current != shot["frame"]:
        raise ValueError("代表フレームが一致しません")
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == "CUDA" and ("L4" in d.name or "T4" in d.name)
    if not any(d.use for d in prefs.devices):
        raise RuntimeError("L4/T4 GPU がありません")
    r = scene.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    r.use_border = False
    r.image_settings.file_format = "PNG"
    c = scene.cycles
    c.device, c.samples, c.use_denoising, c.denoiser = "GPU", 48, True, "OPTIX"
    bpy.context.view_layer.update()
    delta = {}
    for key, (x, y) in shot["marks"].items():
        u, v, depth = world_to_camera_view(scene, scene.camera, landmarks[key])
        if depth <= 0:
            raise ValueError(key)
        delta[key] = [round((u-x)*1280, 1), round((1-v-y)*720, 1)]
    out.mkdir(parents=True, exist_ok=True)
    base = out / "cut{:02d}_f{:03d}".format(shot["cut"], shot["frame"])
    r.filepath = str(base.with_suffix(".png"))
    bpy.ops.render.render(write_still=True)
    base.with_suffix(".json").write_text(json.dumps(dict(shot, delta_px=delta), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=DURATIONS, default="standard")
    parser.add_argument("--sync-from", type=Path)
    parser.add_argument("--summary", action="store_true", help="確認用に代表フレームだけ表示")
    args = parser.parse_args()
    result = {"shots": list(plan(args.profile))}
    if args.sync_from:
        result["fbx"] = sync(args.sync_from)
    if args.summary:
        print(args.profile, *(shot["frame"] for shot in result["shots"]))
    else:
        print(json.dumps(result, indent=2))
