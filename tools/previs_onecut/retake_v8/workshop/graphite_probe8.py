"""測定済みの芯と筆圧を使い、線幅・時刻・繊維位置に変更がないことを調べる。"""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library8 import OUT, RETURN, load, write
from lens_probe import inspect_rig, np, head, pose, skin_bounce, soft_light
from relay8 import cloth_response
from lining8 import light
from graphite8 import material, START_PEN, END_PEN, PICKS
from motion10Ink import current
from motion10Pressure import profile


def inspect(env):
    shot = env.shot
    head.install(shot)
    pose.apply(shot)
    skin_bounce.install(shot)
    soft_light.textile.amount = cloth_response
    soft_light.install(shot)
    light(env.body)
    env.at(337)
    m = shot.sc.objects['WS_Blueprint_Sheet'].active_material
    tree = m.node_tree
    links = {(k.from_socket,k.to_socket) for k in tree.links}
    adjust = material(shot)
    # 組み替えた結線は黒鉛の反射光の1つだけ。繊維と圧の濃淡は同じ面上に残す。
    lost = links-{(k.from_socket,k.to_socket) for k in tree.links}
    assert len(lost)==1 and list(lost)[0][1].node.type=='MIX_RGB'
    measure = {}
    for f in (*PICKS,*range(START_PEN,END_PEN+1)):
        env.at(f)
        previous = load(OUT/RETURN/f'frames/{f:04}.json')
        items = adjust(f)
        shot.office.update()
        assert items['weight']==previous['focus8']['pool']['weight']
        assert current(shot,f)==previous['graphite']
        if f in measure:
            assert measure[f]==items
        measure[f] = items
    assert measure[END_PEN]['weight']==0.
    assert all(measure[f]['weight']==1. for f in range(START_PEN,318))
    assert all(measure[f]['weight']>=measure[f+1]['weight'] for f in range(START_PEN,END_PEN))
    pts = np.array([0.,3.65,79.1,150.4,158.2])
    widths,pressure = profile(pts)
    assert abs(widths[2]-1.05)<.00001
    write(OUT/'graphite.json',dict(along=pts.tolist(),width=widths.tolist(),pressure=pressure.tolist(),
                                 samples=measure))
    print('VERIFIED 黒鉛',len(measure),widths,pressure,flush=True)


if __name__=='__main__':
    inspect_rig.OUT = OUT
    inspect_rig.assemble(inspect)
