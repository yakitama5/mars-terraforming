"""V7 の発射台を引き継ぎ、噴流が伸びる p444〜473 を追加撮影する。"""
from pathlib import Path
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from clock8 import BASE, V6, OUT, HEAD, COVER, OFFSET, physical, verify

START = 444
STOP = physical(COVER-1)


def shoot(take, spec):
    assert take.isidentifier()
    assert os.environ['MARS_SERIAL_LOCK'] == str(V6/'cycles.lock')
    for token in spec.split(','):
        ends = list(map(int, token.split('..')))
        assert len(ends) <= 2 and START <= ends[0] <= ends[-1] <= STOP
    sys.path.insert(0, str(BASE/'retake_v6'))
    from shoot import launch04, SOURCES
    launch04.LOCAL = HERE
    launch04.work('rise', BASE/'assets'/SOURCES[5], OUT/'pad'/take, ['frames:'+spec])


def expose(folder, spec):
    sys.path.insert(0, str(BASE/'retake_v7/pad'))
    import camera7 as rig
    source = rig.capture

    def capture(shot, group, p):
        row = source(shot, group, p)
        if START <= p <= STOP:
            f = p - OFFSET
            v = row['screening']
            # V7 の撮影器内の F は撮影素材を現像するときの番号。上映時計とは分ける。
            row['cut8'] = dict(F=f, G=HEAD[4]+f, p=p, camera=v['projected'])
            assert v['projected'] == p and physical(HEAD[4]+f) == p
        return row

    def seal(path, record):
        if path.name == 'negative.json':
            record = dict(record, v8=verify(), continuation=rig.base.sha(Path(__file__)),
                          clock8=rig.base.sha(HERE.parent/'clock8.py'))
        return rig.seal(path, record)

    rig.capture = capture
    rig.rig.stream = rig.water
    rig.base.seal = seal
    rig.base.driver.shoot = rig.install
    rig.base.run(folder, spec)


if __name__ == '__main__':
    if '--' in sys.argv:
        i = sys.argv.index('--')
        expose(Path(sys.argv[i+1]), sys.argv[i+2])
    else:
        shoot(*sys.argv[1:])
