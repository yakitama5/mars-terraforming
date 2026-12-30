"""最初の送話の強勢で着火器が照らす金物・散水・床。推力の時間積分とは独立。"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from clock8 import BASE, OUT, EVENTS, physical

FIRST = physical(EVENTS['ignition'])
# 火花の光は初期の水膜と金物だけに強く返る。弁・圧力・噴出のモデルは元の時刻で進める。
PULSE = ((2.85,.652),(2.57,.535),(1.83,.356),(1.29,.233),(1.048,.166))
LAST = FIRST+len(PULSE)-1


def expose(folder,spec):
    sys.path.insert(0,str(BASE/'retake_v7/pad'))
    import camera7
    from camera7 import base, radiation
    original = radiation.update
    heat = camera7.history.update

    def measure(shot,p):
        shot.ignition_record = original(shot,p)
        return shot.ignition_record

    def strike(shot,p):
        # 圧力・排気の発光がゼロから始まることを旧版と同じ順で検査後、電弧の照り返しだけ足す。
        result = heat(shot,p)
        info = shot.ignition_record
        if FIRST<=p<=LAST:
            i = p-FIRST
            # 中央の着火器のみ。外側4基の弁は実際に開くまで発光しない。
            arc,power = PULSE[i]
            burn = shot.burn
            early = radiation.smooth(i,0.,7.)
            burn.fires[0].data.energy += 5170.*(arc-early)
            burn.trench.data.energy += 45000.*power
            for lamp in burn.kickers:
                lamp.data.energy += 13600.*power
            for j,lamp in enumerate(shot.lip):
                lamp.data.energy += (7110.+j*467.)*power
            shot.dawn.update()
            info.update(flux=[o.data.energy for o in burn.fires],
                        deflector=burn.trench.data.energy,reflection=[o.data.energy for o in shot.lip],
                        reflected=power,arc=arc)
            assert not any(info['flux'][1:])
            assert i>0 or info['pressure']==0.
        return result

    def record(path,row):
        if path.name=='negative.json':
            row = dict(row,flash=base.sha(Path(__file__)),ignition=EVENTS['ignition'])
        return camera7.seal(path,row)

    radiation.update = measure
    camera7.history.update = strike
    camera7.rig.stream = camera7.water
    base.seal = record
    base.driver.shoot = camera7.install
    base.run(folder,spec)


def develop(take):
    import cv2
    from steam import tl,hardware,FLIGHT
    from expose import develop as image
    assert tl.sha(take/'manifolds.npy')==tl.sha(FLIGHT/'manifolds.npy')
    dest = take/'prints'
    dest.mkdir(exist_ok=True)
    for p in range(FIRST,LAST+1):
        bgr,row = image(take,p-99,hardware())
        src = take/f'frames/{p:04}.json'
        old = tl.read(FLIGHT/f'frames/{p:04}.json')
        new = tl.read(src)
        assert old['camera']==new['camera'] and old['sim']==new['sim']
        pressure = new['screening']['pressure']
        assert old['screening']['pressure']['pressure']==pressure['pressure']
        assert pressure['flux'][0]>4000
        path = dest/f'{p-99:04}.png'
        assert cv2.imwrite(str(path),bgr,[cv2.IMWRITE_PNG_COMPRESSION,2])
        row.update(record=tl.sha(src),sha256=tl.sha(path),program=tl.sha(__file__))
        tl.dump(path.with_suffix('.json'),row)


if __name__=='__main__':
    if '--' in sys.argv:
        i = sys.argv.index('--')
        expose(Path(sys.argv[i+1]),sys.argv[i+2])
    else:
        name, = sys.argv[1:]
        assert name.isidentifier()
        sys.path.insert(0,str(BASE/'retake_v6'))
        from shoot import launch04, SOURCES
        launch04.LOCAL = HERE
        take = OUT/'pad'/name
        launch04.work('contact',BASE/'assets'/SOURCES[5],take,[f'frames:{FIRST}..{LAST}'])
        develop(take)
