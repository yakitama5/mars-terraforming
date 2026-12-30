"""月光の反射から機内へ。操作音と共に表示灯とその反射光を移す。"""
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from clock8 import BASE, V6, OUT, HEAD

PORT = BASE/'retake_v7/helmet'
SHOOT = BASE/'retake_v6'
FIRST, LAST = 73, 184
PROBE = [74,88,103,115,116,119,132,146,165,171,183]


def ease(t,a,b):
    u = max(0.,min(1.,(t-a)/(b-a)))
    return u**3*(10.+u*(-15.+6.*u))


def gain(f):
    return ease(f,16.,45.)*(1.-.281*ease(f,72.,114.))*ease(f,185.,141.)


def stops(f):
    return 1.-.233*ease(f,83.,118.)*ease(f,185.,160.)-.211*ease(f,121.,159.)*ease(f,185.,167.)


def levels(f):
    # スイッチを入れた後は一旦明るく立ち上がって定常点灯。窓を抜ける際には表示を切り替える。
    enter = ease(f,75.,115.)*ease(f,185.,156.)
    first = ease(f,115.5,118.75)*(.395+.605*ease(f,133.,119.))*ease(f,171.,160.)
    second = ease(f,167.5,169.75)*ease(f,184.,172.)
    return {
        'Port | canopy cove': 1.+.13*enter,
        'Starboard | sill': 1.-.275*enter+.204*first+.281*second,
        'Canopy top | tungsten': 1.+.136*enter,
        'Pilot | guidance return': 1.-.282*enter+1.459*first+.89*second,
        'Canopy rear | cyan': 1.+.169*enter,
        'Cabin | side return': 1.-.33*enter,
        'panel': 1.-.353*enter+1.484*first+1.037*second,
        'rail': 1.-.158*enter+.549*first+.75*second,
    }


def launch(take,spec):
    from shoot import SOURCES,launch04
    assert os.environ['MARS_SERIAL_LOCK']==str(V6/'cycles.lock')
    assert take.isidentifier() and take.startswith('Signal')
    numbers = PROBE if spec=='picks' else range(FIRST,LAST+1)
    if spec not in ('picks','all'):
        numbers = list(map(int,spec.split(',')))
    assert FIRST<=min(numbers)<=max(numbers)<=LAST and len(set(numbers))==len(numbers)
    launch04.LOCAL = HERE
    launch04.work('signal8',BASE/'assets'/SOURCES[7],OUT/'orbit/scene07'/take,
                  ['native','frames:'+','.join(map(str,numbers))])


def aperture(camera):
    # 被写体距離と頭の軌道を維持して開口を調整。窓の金枠が先に画面を横切る。
    ad = camera.data.animation_data
    curves = ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    fc, = (c for c in curves if c.data_path=='dof.aperture_fstop')
    assert not fc.modifiers
    count = 0
    for k in fc.keyframe_points:
        f,old = k.co
        if 82.<=f<=185.:
            assert k.interpolation=='LINEAR'
            k.co[1] = old*stops(f)
            count += 1
    assert count>=103
    fc.update()
    ad.action.update_tag()


def expose(dest):
    import runpy
    import seam31
    initial = seam31.setup
    assert dest.parent==OUT/'orbit/scene07'

    def setup(original,entry):
        scope = initial(original,entry)
        import bpy
        import coating
        coating.END = LAST+1
        coating.strength = gain
        shot = scope[entry]
        prepare,exposure,signature = shot.prepare,shot.apply,shot.signature
        baseline = {}

        def ready(stage):
            aperture(stage.cam)
            baseline.update({o.name:o.data.energy for o in stage.ship.lights})
            assert set(baseline)==set(levels(116))-{'rail','panel'}
            return prepare(stage)

        def adjust(stage,f,mode):
            for o in stage.ship.lights:
                o.data.energy = baseline[o.name]
            record = exposure(stage,f,mode)
            light = levels(f)
            if record['weight']>0.:
                for o in stage.ship.lights:
                    o.data.energy = baseline[o.name]*light[o.name]
                    record['sources'][o.name][0] = o.data.energy
                for key,(socket,level) in zip(('panel','rail'),stage.ship.leds[-2:]):
                    socket.default_value = level*light[key]
                bpy.context.view_layer.update()
            record['signal'] = dict(G=HEAD[6]+f,coat=gain(f),aperture_ratio=stops(f),lights=light)
            return record

        def sign(*paths):
            return signature(*paths,HERE/'signal8.py',HERE.parent/'clock8.py')

        shot.prepare,shot.apply,shot.signature = ready,adjust,sign
        return scope

    seam31.setup = setup
    runpy.run_path(str(PORT/'port.py'))


if __name__=='__main__':
    sys.path[:0] = [str(PORT),str(SHOOT/'life31'),str(SHOOT)]
    if '--' in sys.argv:
        sys.dont_write_bytecode = True
        expose(Path(sys.argv[sys.argv.index('--')+1]))
    else:
        launch(*sys.argv[1:])
