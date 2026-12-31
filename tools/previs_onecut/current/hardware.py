"""現行版のBlender起動時だけ、旧章の機種名固定を実機の単一Metal GPU選択に替える。"""
from importlib.machinery import PathFinder, SourceFileLoader
import json
from pathlib import Path
import sys

HOME = Path(__file__).resolve().parents[1]


def selected(devices):
    """旧セットの再撮影は1台。CPUや別の実行系が混じった露光を許さない。"""
    active = [d for d in devices if d.use]
    if len(active) != 1 or active[0].type != "METAL" or not active[0].name:
        raise RuntimeError("使用中のMetal GPUが1台ではありません")
    return active[0].name


def configure(scene, bpy):
    if bpy.app.version != (5, 3, 1):
        raise RuntimeError(bpy.app.version_string)
    pref = bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type = "METAL"
    pref.refresh_devices()
    for device in pref.devices:
        device.use = device.type == "METAL"
    name = selected(pref.devices)
    scene.render.engine = "CYCLES"
    scene.render.compositor_device = "GPU"
    cy = scene.cycles
    cy.device = "GPU"
    cy.use_denoising = True
    cy.denoiser = "OPENIMAGEDENOISE"
    cy.denoising_use_gpu = True
    cy.use_adaptive_sampling = True
    print("METAL_ONLY", [name], flush=True)
    print("CURRENT_METAL", json.dumps(name), flush=True)


def source07(module, stage):
    """shoot07_local.prepare と同じ原本・視線・コードを署名し、実機名を記録する。"""
    bpy = module.bpy
    if bpy.app.version != (5, 3, 1):
        raise RuntimeError(bpy.app.version_string)
    name = selected(bpy.context.preferences.addons["cycles"].preferences.devices)
    root, lunar = module.HOME, module.lunar
    paths = [module.CACHE/"input.json", module.PRIOR/"handoff.json", root/"input.json",
             root/"fit06/shape.npz", root/"survey01/rig.json", lunar.DIR/"geometry.json",
             lunar.DIR/"clumps.npy", lunar.DIR/"floor.npz", lunar.DST/"paths.npz", *stage.stage.paths]
    if not stage.simple:
        paths += [stage.folder/f for f in ("membership.json", "entry.json", "breathing.json")]

    def relative(key):
        path = module.BASE/key
        return "run/"+str(path.relative_to(stage.folder)) if path.is_relative_to(stage.folder) else key

    inputs = {relative(k): value for k, value in module.signature(*paths).items()}
    record = dict(blender=bpy.app.version_string, build=bpy.app.build_hash.decode(), hardware=[name],
                  profile="proxy" if stage.proxy else "native", standalone=stage.simple,
                  source=module.code(), inputs=inputs, tracking=module.sha(stage.folder/"guard/channels.json"),
                  seating=stage.stage.rays)
    return module.seal(stage.folder/"source.json", record)


class Session(SourceFileLoader):
    """別名の撮影器に触れず、旧版の2ファイルだけを本来の読み込み順で初期化する。"""

    targets = {"render": HOME/"v3/render.py",
               "shoot07_local": HOME/"retake_v4/scene07/shoot07_local.py"}

    @classmethod
    def find_spec(cls, fullname, path=None, target=None):
        if fullname not in cls.targets:
            return None
        spec = PathFinder.find_spec(fullname, path, target)
        if spec is None or not spec.origin or Path(spec.origin).resolve() != cls.targets[fullname]:
            return None
        spec.loader = cls(fullname, spec.origin)
        return spec

    def exec_module(self, module):
        super().exec_module(module)
        if self.name == "render":
            module.metal = lambda scene: configure(scene, module.bpy)
        else:
            # 帰路の各テイクが、この後 prepare を包んで個別の光とカメラを足す。
            module.prepare = lambda stage: source07(module, stage)


if __name__ == "__main__":
    # 1コマごとに終了するBlender専用。次の -P のモジュールからも参照可能にする。
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(HOME))
    try:
        from current.hardware import Session as Exposure
    finally:
        sys.path.pop(0)
    sys.meta_path.insert(0, Exposure)
