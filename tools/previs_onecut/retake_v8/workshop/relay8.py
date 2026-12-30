"""V7の演技検査後、Cycles が見る実カメラと照明を差し替える。"""
import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from library8 import BASE, OUT, ENTRY, RAIL, EXIT, PULL, RETURN
from blocking8 import read_depth, pull, lamp_plan, mix


def cloth_response(s):
    # 肩の糸束、返し縫いと髪の反応を筆記時にも残し、紙一杯になる前に従来の素材に戻す。
    value = s.value('C7 exposure', 0.)
    for f, level in ((45, 0.), (59, 1.), (337, 1.), (368, 0.)):
        value.default_value = level
        value.keyframe_insert(data_path='default_value', frame=f)
    return value


def optics(shot, name):
    from math import radians
    from mathutils import Vector
    from camera8 import Aperture, exposure
    depth = read_depth()
    lens = Aperture(shot)
    previous = shot.put
    pool = shot.study.lamps['Print'][0]
    pos, rot = pool.location.copy(), pool.rotation_euler.copy()
    size, spread = pool.data.size, pool.data.spread
    assert pool.data.shape=='DISK' and pool.rotation_mode=='XYZ'
    target = Vector((.128,.429,.785))
    source = Vector((-.393,.598,1.170))
    aim = (target-source).to_track_quat('-Z','Y')
    old = rot.to_quaternion()

    def set_pool(weight):
        # 紙全体の返しを、同じ側からの小さな反射へ。影は手・芯・定規の形で遮られる。
        pool.location = pos.lerp(source,weight)
        pool.rotation_euler = old.slerp(aim,weight).to_euler('XYZ') if weight else rot
        pool.data.size = mix(size,.153,weight)
        pool.data.spread = mix(spread,radians(53.),weight)

    def expose(k, group='frames'):
        assert group=='frames' and ENTRY<=k<=EXIT
        lens.mute(False)
        set_pool(0.)
        row = previous(k,group)
        planned = pull(depth,k)
        factors, weight = lamp_plan(k,name)
        set_pool(weight)
        for lamp, gain in factors.items():
            shot.study.lamps[lamp][0].data.energy *= gain
        if k<RAIL:
            actual = lens.set(k,row,planned)
        else:
            # 俯瞰カメラの生成と両端の検査は元のV5カーブを使う。その後は絞りと焦点だけを
            # 送り、カメラと配置時計が切り替わった後の実測値を現像で再照合する。
            assert weight==0. and all(v==1. for v in factors.values())
            shot.sc.camera = other = shot.sc.objects['Into the blueprint']
            second = Aperture(shot,other)
            second.mute(False)
            row['camera'] = second.sample(shot.sc,k)
            actual = second.set(k,row,planned)
            shot.sc.camera = shot.cam
        lamps = {o.name:o.data.energy for o in shot.office.objects
                 if o.type=='LIGHT' and not o.hide_render}
        assert lamps.keys()==row['lights'].keys()
        for lamp, power in lamps.items():
            assert abs(power-row['lights'][lamp]*factors.get(lamp,1.)) < 5.e-5
        row['lights'] = lamps
        row['focus8'] = dict(take=name, **planned, powers=factors,
                             pool=dict(position=list(pool.location),size=pool.data.size,
                                       spread=pool.data.spread,weight=weight))
        # 開いた入射瞳でも窓の小さな反射と陰影が安定するよう適応下限を上げる。
        exposure(shot,row)
        print('VERIFIED focus8',k,actual['focus_m'],actual['fstop'],weight,flush=True)
        return row
    shot.put = expose


def main():
    rig = BASE/'retake_v7/workshop'
    folder = Path(sys.argv[sys.argv.index('--')+1])
    assert folder.parent == OUT
    sys.path[:0] = [str(rig/'cloth'), str(rig)]
    import skin_bounce
    prior = skin_bounce.install

    def decorate(shot):
        prior(shot)
        import soft_light
        if folder.name == RETURN:
            soft_light.textile.amount = cloth_response
        else:
            assert folder.name == PULL
        soft_light.install(shot)
        optics(shot,folder.name)

    try:
        skin_bounce.install = decorate
        runpy.run_path(str(rig/'cradle/capture.py'),run_name='__main__')
    finally:
        skin_bounce.install = prior


if __name__=='__main__':
    main()
