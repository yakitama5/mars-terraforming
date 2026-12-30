"""芯が進む間に机上の返しを下げ、紙と手に同じ灯りの変化を残す。"""
from pathlib import Path
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library8 import HERE, BASE, OUT, ASSETS, load, write, sha
from graphite8 import MARK, START_PEN, END_PEN, plan
from blocking8 import ease

FIBRE = 'Fibre01'


def gain(f):
    # 露光中心での机上灯の光量。持ち上げた芯から影が離れる間は低く保ち、
    # 広い返しへ戻すカーブに合わせて持ち直す。端のコマでは同じ値。
    return 1.-.38*ease(f,START_PEN,307.5)*plan(f)['weight']


def expose():
    import graphite8
    import relay8
    initial,prior = graphite8.MARK,relay8.optics

    def install(shot,name):
        assert name==FIBRE
        prior(shot,name)
        expose_frame = shot.put
        lamp = shot.study.lamps['Print'][0]
        assert lamp.name=='Print'

        def fill(k,group='frames'):
            row = expose_frame(k,group)
            value = gain(k)
            power = row['lights']['Print']
            assert power==lamp.data.energy
            lamp.data.energy = power*value
            row['lights']['Print'] = lamp.data.energy
            row['fibre8'] = dict(gain=value,prior=power)
            return row
        shot.put = fill

    try:
        graphite8.MARK = FIBRE
        relay8.optics = install
        graphite8.expose()
    finally:
        graphite8.MARK,relay8.optics = initial,prior


def launch(take,spec):
    from run import frames
    requested = tuple(frames(spec))
    assert take==FIBRE and len(set(requested))==len(requested)
    assert START_PEN<=min(requested)<=max(requested)<=END_PEN
    path = OUT/take/'settings8.json'
    recipe = load(OUT/MARK/'settings8.json')
    for key,digest in recipe.items():
        assert sha(BASE/key)==digest
    code = HERE/'fibre8.py'
    recipe[str(code.relative_to(BASE))] = sha(code)
    if path.is_file():
        assert load(path)==recipe
    else:
        write(path,recipe)
    sys.path.insert(0,str(BASE/'retake_v4/scene04'))
    import launch04
    launch04.LOCAL = HERE
    source = ASSETS/'v4_retake_assets/scene03/motion01/land.blend'
    launch04.work('fibre8',source,OUT/take,['7','frames:'+spec])


if __name__=='__main__':
    assert os.environ.get('MARS_SERIAL_LOCK')==str(ASSETS/'v6_retake_assets/cycles.lock')
    if '--' in sys.argv:
        assert Path(sys.argv[sys.argv.index('--')+1])==OUT/FIBRE
        expose()
    else:
        launch(*sys.argv[1:])
