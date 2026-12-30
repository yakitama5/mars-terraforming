"""設計図から続く周回を49回の独立した露光で撮る。始点と散水のシャッター速度を守る。"""
from pathlib import Path
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from clock8 import BASE, V6, OUT, HEAD, EVENTS, approach

END = EVENTS['water'] - HEAD[4]
CAP = BASE/'retake_v7/cape'
STUDY = HERE.parent/'workshop'


def launch(take, spec):
    assert take.isidentifier() and os.environ['MARS_SERIAL_LOCK']==str(V6/'cycles.lock')
    for token in spec.split(','):
        bounds = list(map(int,token.split('..')))
        assert len(bounds)<=2 and 1<=bounds[0]<=bounds[-1]<END
    sys.path.insert(0,str(BASE/'retake_v6'))
    from shoot import launch04, SOURCES
    launch04.LOCAL = HERE
    launch04.work('approach',BASE/'assets'/SOURCES[5],OUT/'pad'/take,['frames:'+spec])


def iris(q):
    """模型から実寸に近づくときだけ一段弱開き、海岸から発射塔にピントを絞る。"""
    def ease(x):
        t = max(0.,min(1.,x))
        return t*t*(3.-2.*t)
    return 1.-.273*ease((q-1.)/7.)*ease((92.-q)/30.)


def retime(shot, rig):
    import numpy as np
    link = rig.driver.link
    sc = shot.sc
    times = [(f,approach(f)) for f in range(1,END)]
    indices = [round(q) for f,q in times]
    assert len(set(indices))==END-1 and indices[-1]<approach(END)
    # 測定器・明滅・散水キャッシュは元の整数番号 k。露光を挟む連続姿勢は
    # k を中心に 1/8 コマ間隔で q(f+Δ) から焼き直す。元のカメラを先に独立採寸。
    for k,(f,q) in zip(indices,times):
        ref = rig.camera_trace.sample(sc,q,rig.sim.END,rig.sim.OFFSET)
        ref['fstop'] *= iris(q)
        shot.reference05[k] = ref
    from arc8 import controls
    knots = [(k+d/8,f+d/8) for k,(f,q) in zip(indices,times)
            for d in range(-3,4)]
    camera,arc = controls(shot,rig,approach,knots)
    keys = [(key,approach(t)) for key,t in knots]
    actions = set(link.animated(shot))
    for obj in (sc,shot.cam,shot.cam.data):
        actions.add(obj.animation_data.action)
    for obj in sc.objects:
        if obj.name.startswith('Swing arm '):
            actions.add(obj.animation_data.action)
    receipt = []
    for action in sorted(actions,key=lambda a:a.name):
        channels = []
        for fc in link.curves(action):
            if not fc.keyframe_points or fc.keyframe_points[0].co.x>97 or fc.keyframe_points[-1].co.x<0:
                continue
            if action==sc.animation_data.action and fc.data_path!='view_settings.exposure':
                continue
            assert not fc.modifiers and not fc.sampled_points
            values = [(x,camera(fc,x,fc.evaluate(q))*(iris(q) if fc.data_path=='dof.aperture_fstop' else 1.))
                      for x,q in keys]
            if len(set(y for x,y in values))==1:
                continue
            pts = fc.keyframe_points
            pts.clear()
            pts.add(len(values))
            pts.foreach_set('co',np.array(values,'f').ravel())
            for point in pts:
                point.interpolation = 'LINEAR'
            fc.update()
            channels.append([fc.data_path,fc.array_index])
        if channels:
            action.update_tag()
            receipt.append(dict(action=action.name,channels=channels))
    assert all(owner.animation_data.action.name in {a['action'] for a in receipt}
               for owner in (shot.cam,shot.cam.data,shot.cape.root,sc))
    return dict(actions=receipt,keys=keys,times=times,arc=arc)


def expose(folder,spec):
    sys.path[:0] = [str(BASE/'retake_v6/scene05'),str(CAP)]
    import measured as rig
    from marine import Gulf
    shoot = rig.driver.shoot

    def install(shot,directory,frames):
        gulf = Gulf(shot,directory)
        # 夜の机上から始まった模型と同じ光を、外装が線材を隠す瞬間まで保つ。
        sys.path[:0] = [str(HERE),str(STUDY)]
        from lift8 import wire
        materials = [o.data.materials[0] for o in shot.build.frames]
        assert len(set(materials))==3
        for material in materials:
            wire(material.node_tree).default_value = 1.
        log = retime(shot,rig)
        shot.build_id = rig.seal(directory/'v8.json',dict(parent=shot.build_id,
            marine=gulf.identifier,program=rig.sha(Path(__file__)),clock=rig.sha(HERE.parent/'clock8.py'),
            shell=rig.sha(STUDY/'lift8.py'),track=rig.sha(HERE/'arc8.py'),
            **log))
        print('STEP DOLLY',len(log['actions']),len(log['keys']),flush=True)

        def place(sh,group,f):
            q = approach(f)
            k = round(q)
            row = rig.update(sh,group,k)
            rig.patina.update(sh,q)
            for obj,morph in sh.straps:
                morph.value = 1.-rig.sim.smooth(q,37,61)
                obj.hide_viewport = obj.hide_render = q<38
            row['quay'] = gulf.update(636+q)
            row['cut8'] = dict(G=HEAD[4]+f,F=f,mechanical=k,projected=q,
                               open=approach(f-.25),close=approach(f+.25))
            assert sh.sc.frame_current==k and sh.sc.frame_subframe==0
            return row

        rig.driver.update = place
        # 周回両端と中間の速度・撮影投影を検算。直前のコマへの依存を避ける。
        for f in (1,9,19,27,39,45,49,1):
            row = place(shot,'frames',f)
            print('TEST',f,row['cut8'],row['camera']['focus_m'],flush=True)
        shoot(shot,directory,frames)

    rig.driver.shoot = install
    rig.run(folder,spec)


if __name__=='__main__':
    if '--' in sys.argv:
        i = sys.argv.index('--')
        expose(Path(sys.argv[i+1]),sys.argv[i+2])
    else:
        launch(*sys.argv[1:])
