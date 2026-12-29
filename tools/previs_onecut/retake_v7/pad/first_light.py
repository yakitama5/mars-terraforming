"""中央点火の照り返し。圧力と排気の力学から切り離して金物・水滴を照らす瞬間だけを再撮影する。"""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))


def start(name,selection):
    import run
    assert name.startswith('Flash') and name.isidentifier()
    for token in selection.split(','):
        assert all(121<=int(f)<=130 for f in token.split('..'))
    work=run.launch04.work

    def pickup(job,blend,folder,args):
        assert job=='camera7'
        work('first_light',blend,folder,args)

    run.launch04.work=pickup
    run.run(name,selection)


def fill(t,smooth):
    return .172*smooth(t,0.,2.76)*(1.-smooth(t,2.,10.75))


def pickup(folder,spec):
    import camera7
    from camera7 import base,radiation
    original=radiation.update

    def beginning(shot,p):
        report=original(shot,p)
        d=p-radiation.SHIFT-radiation.IGNITION
        power=fill(d,radiation.smooth)
        if power:
            assert 1<=d<=10
            # 中央から回り込む光。四隅のバルブ、排気の密度・圧力は通常どおりの時刻。
            burn=shot.burn
            centre=burn.fires[0]
            early=radiation.smooth(d,0.,7.)
            priming=radiation.smooth(d,0.,2.76)
            centre.data.energy+=5170.*max(0.,priming-early)
            burn.trench.data.energy+=45000.*power
            for lamp in burn.kickers:
                lamp.data.energy+=13600.*power
            for i,lamp in enumerate(shot.lip):
                lamp.data.energy+=(7110.+i*467.)*power
            shot.dawn.update()
            report.update(flux=[o.data.energy for o in burn.fires],deflector=burn.trench.data.energy,
                          reflection=[o.data.energy for o in shot.lip],reflected=power)
        return report

    def record(path,row):
        if path.name=='negative.json':
            row=dict(row,pickup=base.sha(Path(__file__)))
        return camera7.seal(path,row)

    radiation.update=beginning
    camera7.rig.stream=camera7.water
    base.seal=record
    base.driver.shoot=camera7.install
    base.run(folder,spec)


if __name__=='__main__':
    if '--' in sys.argv:
        position=sys.argv.index('--')
        pickup(Path(sys.argv[position+1]),sys.argv[position+2])
    else:
        start(*sys.argv[1:])
