"""Scene 6 r03。組立済みの機体を照明とカメラだけ変えて確認する。"""

import bpy
import numpy as np
from mathutils import Vector

from .blender_common import add_light, aim_camera, create_camera, reset_scene
from .s06_step_a import DOCS, assemble


def _geometry(root):
    points = []
    for obj in root.children_recursive:
        if obj.type == "MESH":
            xyz = np.empty((len(obj.data.vertices), 3), dtype=np.float32)
            obj.data.vertices.foreach_get("co", xyz.ravel())
            matrix = np.array(obj.matrix_world)
            points.append(xyz @ matrix[:3, :3].T + matrix[:3, 3])
    return np.concatenate(points)


def main():
    scene = reset_scene()
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.cycles.samples = 24
    scene.render.film_transparent = False
    root = assemble()
    bpy.context.view_layer.update()
    points = _geometry(root)
    station = (points - np.array(root.location)) @ np.array(root.matrix_world)[:3, 1]

    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (
        0.046,
        0.051,
        0.061,
        1,
    )
    for name, pos, target, size, power, color in (
        ("Main", (-4, -7, 10), (-3, 0, 0), 7, 2400, (1, 0.94, 0.86)),
        ("Edge", (2, 5, 6), (0, 0, 0), 5, 1850, (1, 0.81, 0.55)),
        ("Fill", (1, -8, -2), (-1, 0, 0), 6, 650, (0.76, 0.85, 1)),
        ("Engine", (-14, -5, 2), (-9, -2, 0), 5, 580, (1, 0.73, 0.41)),
        ("Legs", (11, -2, 4), (4, 1, 0), 6, 950, (1, 0.94, 0.86)),
        ("Bottom", (-5, 2, -7), (-2, 0, 0), 4, 520, (0.88, 0.90, 1)),
    ):
        add_light(name, "AREA", pos, power, color, target=target, size=size)

    out = DOCS / "v4-qa/s06_step_a/model_r03"
    out.mkdir(parents=True, exist_ok=True)
    cam = create_camera("Studio")
    cam.data.type = "ORTHO"
    for name, offset, part in (
        ("assembly", (-0.14, -1, 0.20), points),
        ("csm", (-0.44, -1, 0.50), points[station < 0.3]),
        ("lm", (0.60, -1, 0.40), points[station > -0.65]),
    ):
        aim_camera(cam, Vector(offset).normalized() * 60, (0, 0, 0))
        basis = np.array(cam.rotation_quaternion.to_matrix())[:, :2]
        plane = part @ basis
        center = (plane.min(axis=0) + plane.max(axis=0)) / 2
        width, height = np.ptp(plane, axis=0)
        cam.location += Vector(basis @ center)
        cam.data.ortho_scale = 1.105 * max(width, height * 16 / 9)
        scene.render.filepath = str(out / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
