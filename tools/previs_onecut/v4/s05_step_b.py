"""Scene 5 動画。試写は 24fps 基準の奇数コマを 720p・12fps 連番、マスターは全コマを 1080p・24fps 連番に書き出す。"""
import argparse
import json
import sys
from math import cos, sin, tau
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s05_step_a_cuts as still


# 試写とマスターの差は解像度と採取間隔だけ。動作・カメラ・素材は共通。
PROFILES = dict(standard=dict(size=(1280, 720), step=2), master=dict(size=(1920, 1080), step=1))


def smooth(t):
    x = min(1., max(0., t))
    return x*x*(3 - 2*x)


def flow_offsets(material, velocity):
    """ワールド座標を使う乱流のみ移流。体積境界の Generated 座標は維持。"""
    nt = material.node_tree
    for node in list(nt.nodes):
        if node.type != "NEW_GEOMETRY":
            continue
        pos = node.outputs["Position"]
        targets = [link.to_socket for link in pos.links]
        offset = nt.nodes.new("ShaderNodeVectorMath")
        offset.operation = "SUBTRACT"
        nt.links.new(pos, offset.inputs[0])
        for target in targets:
            nt.links.new(offset.outputs[0], target)
        yield offset.inputs[1], Vector(velocity)


def prepare_ground(scene, shot, marks):
    cut = shot["cut"]
    cam = scene.camera
    rest = cam.rotation_quaternion.copy()
    objects = scene.objects
    lights = [(o.data, o.data.energy) for o in objects if o.type == 'LIGHT' and
              o.name.startswith(("Cabin_Window", "Cabin_RightConsole", "F1_Bell",
                                 "Trench_Bell", "Trench_Thrust", "Trench_Fire",
                                 "Tower_Fire", "Tower_Rocket", "Tower_Smoke", "Tower_MLP"))]
    flows, billows, sparks, arms, plumes = [], [], [], [], []
    for mat in bpy.data.materials:
        if mat.name.startswith("Cabin_VolFireDepth"):
            flows.extend(flow_offsets(mat, (.05, .12, .82)))
        elif mat.name.startswith(("F1_", "Trench_FloorImpact", "Tower_CinemaExhaust")):
            flows.extend(flow_offsets(mat, (.18, .1, -8 if cut == 3 else -3.6)))
        elif mat.name.startswith(("Trench_SandDust", "Trench_FloorBillow", "Trench_BgSteam")):
            flows.extend(flow_offsets(mat, (.1, -.85, .52)))
    for obj in objects:
        if obj.type != 'MESH' or not obj.active_material:
            continue
        mat = obj.active_material
        loc = obj.location.copy()
        scale = obj.scale.copy()
        if mat.name.startswith(("Trench_TinyEmber", "Trench_HotEmber")):
            sparks.append((obj, loc, scale))
        elif mat.name.startswith(("Trench_SandDust", "Trench_FloorBillow", "Tower_WindSteam")):
            billows.append((obj, loc, scale))
            if cut == 3:
                flows.extend(flow_offsets(mat, (loc.x*.087, -.8, .58)))
        elif mat.name == "Tower_ArmRed" and scale.x > 18:
            arms.append((obj, loc, scale.x/2))
        elif obj.name.startswith(("F1_CoreHot", "F1_Plume", "Tower_CinemaExhaust")):
            plumes.append((obj, loc, scale, obj.dimensions.z/2))
    if cut == 3:
        rocket = objects["Tower_SaturnV_Precision"]
        base = rocket.location.copy()
        assert len(arms) == 5 and len(plumes) == 2
    if cut == 2:
        assert len(sparks) == 360 and len(plumes) == 20

    def apply(frame):
        t = (frame-shot["first"])/24
        dt = (frame-shot["frame"])/24
        # 承認コマに対して相対時間で計算し、端点の先行試写でも同じ状態に戻せる。
        pulse = .074*sin(tau*3.15*dt) + .038*sin(tau*4.75*dt)
        power = (.52+.48*smooth(t/1.76), .72+.28*smooth(t/.95), 1.)[cut-1]
        for light, energy in lights:
            light.energy = energy*power*(1+pulse)
        for socket, speed in flows:
            socket.default_value = dt*speed
        # 船内は全体に振動を伝える。人物と操縦桿の相対姿勢は固定。
        amp = (.0041, .0029, .00048)[cut-1]*power
        pitch = amp*(sin(24*dt) + .41*sin(31.7*dt))
        yaw = amp*(.63*sin(17.8*dt) - .29*sin(29*dt))
        updated = dict(marks)
        rise = 0.
        if cut == 3:
            # 発射時の正味加速度 2.4 m/s²。塔のアームは支点を固定して奥へ退避。
            rise = 1.2*t*t
            delta = Vector((0, 0, rise))
            rocket.location = base + delta
            for key in ("nose", "bells"):
                updated[key] = marks[key] + delta
            angle = 1.36*smooth((t+.24)/1.24)
            for arm, loc, radius in arms:
                arm.rotation_euler.z = angle
                arm.location = loc + Vector((radius*(cos(angle)-1), radius*sin(angle), 0))
            pitch += .00245*rise
        cam.rotation_quaternion = rest @ Quaternion((1,0,0), pitch) @ Quaternion((0,1,0), yaw)
        for obj, loc, scale, half in plumes:
            # 燃焼柱の始点を固定。発射台の火炎は下端を溝に残して伸ばす。
            stretch = 1 + rise/(2*half) if cut == 3 else power + pulse*.28
            obj.scale.z = scale.z*stretch
            obj.location.z = loc.z + (rise/2 if cut == 3 else half*(1-stretch))
        for obj, loc, scale in billows:
            factor = 1 + dt*(.115 if cut == 3 else .14)
            obj.scale = scale*factor
            obj.location = Vector((loc.x*factor, loc.y-.52*dt, loc.z+scale.z*.04*dt))
        for i, (obj, loc, scale) in enumerate(sparks):
            # 周期をずらした火の粉。放出点からの弾道を線の向きにも反映。
            a = (.13 + .74*((i*.618034) % 1) + dt/(.53 + .037*(i%11))) % 1
            origin = Vector((0,-.5,-6.08))
            direction = loc-origin
            obj.location = origin + direction*a*1.37 + Vector((0,0,2.2*a*(1-a)))
            obj.rotation_quaternion = (direction*1.37 + Vector((0,0,2.2*(1-2*a)))).to_track_quat("Z","Y")
            obj.scale = scale*(smooth(a/.12)*smooth((1-a)/.23))
        return updated

    return apply


def project(scene, marks):
    points = {}
    for key, vec in marks.items():
        x,y,z = world_to_camera_view(scene, scene.camera, Vector(vec))
        w, h = scene.render.resolution_x, scene.render.resolution_y
        points[key] = dict(world=list(vec), px=[w*x, h*(1-y)], depth=z)
    return points


def configure_render(scene, args):
    r, c = scene.render, scene.cycles
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y = PROFILES[args.profile]["size"]
    r.resolution_percentage = 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"
    r.image_settings.compression = 15
    r.use_persistent_data = True
    c.samples, c.use_denoising = args.samples, True
    c.use_animated_seed = False
    if args.device == "CPU":
        c.device, c.denoiser = "CPU", "OPENIMAGEDENOISE"
        return
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = args.device
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == args.device
    gpu = [d.name for d in prefs.devices if d.use]
    if not gpu:
        raise RuntimeError(f"{args.device} GPU がありません")
    print("GPU", gpu, flush=True)
    c.device, c.denoiser = "GPU", args.denoiser
    if args.denoiser == "OPENIMAGEDENOISE":
        c.denoising_use_gpu = False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cut", type=int, choices=range(1,7), required=True)
    parser.add_argument("--profile", choices=sorted(PROFILES), default="standard")
    parser.add_argument("--tripo-dir", type=Path, required=True)
    parser.add_argument("--sat-dir", type=Path, default=Path("/content/s05_earth_sat"))
    parser.add_argument("--sha-file", type=Path, default=still.REPO_ROOT/"docs/opening-previs/tripo_blender.sha256")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--device", choices=("CUDA", "OPTIX", "CPU"), default="CUDA")
    parser.add_argument("--denoiser", choices=("OPTIX", "OPENIMAGEDENOISE"), default="OPTIX")
    parser.add_argument("--samples", type=int, default=12)
    parser.add_argument("--skip-existing", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--keyframes", action="store_true")
    group.add_argument("--frames")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    shot = list(still.plan())[args.cut-1]
    step = PROFILES[args.profile]["step"]
    frames = list(range(shot["first"], shot["last"]+1, step))
    if args.keyframes:
        frames = [frames[0], (shot["frame"]-1)//step*step+1, frames[-1]]
    elif args.frames:
        requested = [int(f) for f in args.frames.split(",")]
        if not set(requested).issubset(frames):
            parser.error("指定カット内の描画対象フレームを指定してください")
        frames = requested
    if args.cut == 2:
        shot["fluid_range"] = (shot["first"], shot["last"])
    args.out.mkdir(parents=True, exist_ok=True)
    scene = still.reset_scene(shot["frame"])
    lib = still.AssetLibrary(args.tripo_dir, still.load_sha_table(args.sha_file))
    eye, marks, roll = still.BUILDERS[shot["name"]](scene, shot, lib, args.tripo_dir, args.sat_dir)
    still.configure_camera(scene, shot, eye, marks[next(iter(shot["marks"]))], roll)
    bpy.context.view_layer.update()
    if args.cut <= 3:
        apply = prepare_ground(scene, shot, marks)
    else:
        import s05_step_b_flight
        apply = s05_step_b_flight.prepare(scene, shot, marks)
    scene.render.resolution_x, scene.render.resolution_y = PROFILES[args.profile]["size"]
    if not args.dry_run:
        configure_render(scene, args)
    samples = []
    for frame in frames:
        index = (frame+step-1)//step
        scene.frame_set(frame)
        current = apply(frame)
        bpy.context.view_layer.update()
        record = dict(frame=frame, index=index, marks=project(scene, current))
        if args.cut in (4, 5) and hasattr(s05_step_b_flight, "plate_uv"):
            record["plate_uv"] = s05_step_b_flight.plate_uv(scene)
        if args.cut == 6:
            record["gap"] = (current["spent_rim"]-current["upper_bells"]).length
        samples.append(record)
        path = args.out/f"f{index:04d}.png"
        if args.dry_run or (args.skip_existing and path.is_file() and
                            path.read_bytes().endswith(bytes.fromhex("49454e44ae426082"))):
            continue
        scene.render.filepath = str(path)
        print(f"STEP_B cut={args.cut} frame={frame} index={index}", flush=True)
        bpy.ops.render.render(write_still=True)
    meta = dict(shot=shot, verified_assets=lib.verified, frames=samples,
                blender=bpy.app.version_string, profile=args.profile, samples=args.samples, device=args.device,
                denoiser=bpy.context.scene.cycles.denoiser if not args.dry_run else None,
                dry_run=args.dry_run)
    (args.out/f"cut{args.cut:02d}.json").write_text(json.dumps(meta, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
