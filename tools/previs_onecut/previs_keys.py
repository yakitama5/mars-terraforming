"""組立済みのシーンから主要ショットを直列で撮影する。"""
import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene1_v2 as first
import scene2_v2
scene2_v2.volume_compatibility()


def render_keys(scene, folder, frames, iteration, samples):
    first.setup_cycles(scene, samples)
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = False
    scene.render.use_motion_blur = False
    scene.cycles.max_bounces = 3
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 3.0
    if scene.objects.get("F1 port 0"):
        scene.cycles.max_bounces = 10
        scene.cycles.volume_bounces = 8
        scene.cycles.volume_step_rate = .35
    scene.cycles.use_adaptive_sampling = False
    directory = folder / f"keys_iter_{iteration}"
    directory.mkdir(exist_ok=True)
    paths = []
    for frame in frames:
        path = directory / f"frame_{frame:04d}.png"
        paths.append(str(path))
        if path.exists():
            continue
        print("KEY", frame, scene.cycles.device, flush=True)
        first.render_still(scene, str(path), frame)
    first.tile_images(paths, str(folder / f"keyframes_iter_{iteration}.png"), 2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--iteration", type=int, required=True)
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("frames", nargs="+", type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    render_keys(bpy.context.scene, Path(bpy.data.filepath).parent, args.frames, args.iteration, args.samples)
