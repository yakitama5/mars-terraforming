"""V6 の接触・測光・地形データを読み、同じ3D空間で旗の根元から引く。"""
from pathlib import Path
import sys
import runpy

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
V6 = HERE.parents[1] / 'retake_v6'
sys.path[:0] = [str(HERE), str(V6 / 'life31'), str(V6)]
import seam31

build = seam31.setup


def setup(original, entry):
    scope = build(original, entry)
    import expose
    import camera06
    import gate06
    import lunar_rail as rail
    shoot = scope[entry]
    import soil_cache
    import scree, rig06, movement06, touch06, surface06, stunt06
    soil_cache.install()
    scree.BED = soil_cache.SOIL
    for mod in (shoot, surface06, rig06, movement06, touch06):
        mod.DIR = soil_cache.SOIL
    shoot.DST = surface06.DST = soil_cache.FLIGHT
    stunt06.shaft = touch06.shaft = rail.shaft
    shoot.G0 = 2280
    # 以前の炎・火花・横フレアの光路は開かない。露光そのものの光学と粒状は保つ。
    sensor = gate06.Sensor.update

    def clear(self, t, mode):
        out = sensor(self, t, 'lunar')
        assert not out['identity']
        return out

    gate06.Sensor.update = clear

    from lunar_coverage import projection, grip
    actors = []

    def camera(sc, folder):
        cam = expose.bake(sc, folder)
        rail.install(sc, folder, cam, expose.flag)
        projection(actors[0], folder)
        grip(actors[0], folder)
        return cam

    camera06.bake = camera
    import lunar_detail
    original_attach = seam31.attach

    def finish(stage, t, output):
        lunar_detail.refine(stage, output)
        original_attach(stage, t, output)
        actors.append(stage)

    seam31.attach = finish
    signature = shoot.signature

    def sign(*paths):
        return signature(*paths, HERE / 'run.py', HERE / 'stage.py', HERE / 'lunar_rail.py',
                         HERE / 'lunar_detail.py', HERE / 'soil_cache.py', HERE / 'lunar_coverage.py')

    shoot.signature = sign
    return scope


seam31.setup = setup
runpy.run_path(str(V6 / 'union54/bed.py'))
