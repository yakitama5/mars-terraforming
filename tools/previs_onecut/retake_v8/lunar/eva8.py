"""月面の三つの撮影軌道を1本に繋ぎ、接写から飛行士の視線を追う。"""
from pathlib import Path
import os
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from clock8 import V6, OUT, BASE, HEAD, EVENTS

LUNAR = BASE/'retake_v7/lunar'
PICKS = (10,29,44,60,76,88,93,94,97,100,105,115,131,148,160,
         179,196,212,219,227,244,273,290,314,329,343)


def launch(take,selection):
    assert os.environ['MARS_SERIAL_LOCK']==str(V6/'cycles.lock') and take.isidentifier()
    sys.path[:0] = [str(LUNAR),str(BASE/'retake_v6')]
    import run
    shoot = run.launch04.work
    run.STORE = OUT/'lunar/scene06'

    def photograph(job,blend,folder,args):
        assert job=='stage' and folder.parent==run.STORE
        run.launch04.LOCAL = HERE
        shoot('eva8',blend,folder,args)

    run.launch04.work = photograph
    if selection=='picks':
        selection = ','.join(map(str,PICKS))
    run.main(take,selection)


def motion():
    import stunt06
    from stunt06 import step
    old = stunt06.body

    def position(f):
        state = old(f)
        if f<=219. or f>=334.:
            return state
        # 送信が終わってから頭部が先に地球を向き、胸の回転が追い付く。
        # 骨盤から両手までのIKや手首とパネルの接触計算は元の時刻を使う。
        ahead = 3.2*step(f,219.,239.)*(1.-step(f,285.,334.))
        target = old(f+ahead)
        state = state.copy()
        state[6:8] = target[6:8]
        state[7] += 2.35*step(f,219.,226.)*(1.-step(f,226.,240.))
        state[7] -= 1.68*step(f,242.,270.)*(1.-step(f,286.,322.))
        return state

    stunt06.body = position


def optics():
    import lunar_rail as rail
    import retreat_rail as retreat
    import traverse_rail as walk
    import slide_rail as slide
    import numpy as np
    slide.TRAVEL = .00625
    retreat.use(rail)
    walk.use(rail)
    origin = rail.trajectory

    def trajectory(times):
        import camera06
        result = origin(times)
        def ease(a,b):
            u = np.clip((times-a)/(b-a),0.,1.)
            return u**3*(10.+u*(-15.+6.*u))
        # 接写では移動する撮影面を保ち、押し込む直前だけ先端へ合焦を詰める。
        result[:,6] += .0031*ease(17.,46.)*ease(77.,46.)
        # 通話時は指とバイザーの中間へ。左の着陸船を開き、旗の右端に余白を取る。
        call = ease(179.5,211.)*ease(259.,218.)
        turn = ease(222.,272.)*ease(341.,294.)
        for j in np.flatnonzero((call+turn)>0.):
            r = result[j]
            aim = camera06.project(r[:3],r[3:5],r[5],walk.PIVOT[None,:])[0]
            dx = r[:2]-walk.PIVOT[:2]
            a = np.radians(-1.19*call[j]-2.28*turn[j])
            rot = np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
            advance = .064*call[j]
            r[:2] = walk.PIVOT[:2]+rot@dx*(1.-advance/np.linalg.norm(dx))
            r[2] += .033*turn[j]
            r[3:5] = camera06.root_angle(r[:3]-walk.PIVOT,r[5],aim[0]-22.*call[j]-14.*turn[j],aim[1])
            r[6] -= advance+.033*call[j]
            r[7] *= 1.-.231*call[j]-.125*turn[j]
        return result

    rail.trajectory = trajectory


def actual(stage,folder):
    """露光両端と中央で、変形済みの装具・旗・地球・指先の位置を比較する。"""
    import numpy as np
    import camera_trace
    from base06 import S,seal
    from movement06 import box,project
    import eva
    sc = stage.sc
    graph = sc.view_layers[0].depsgraph
    before = sc.frame_current

    def points(obj):
        item = obj.evaluated_get(graph)
        return eva.located(item.data,item.matrix_world)/S

    key = stage.flag.data.shape_keys.key_blocks[0]
    cloth = np.empty((len(key.data),3),'f')
    key.data.foreach_get('co',cloth.ravel())
    cloth = (cloth[:,0]>.08)&(cloth[:,2]>1.60)
    samples = []
    for f in range(179,345):
        for delta in (-.25,0.,.25):
            cam = camera_trace.sample(sc,f+delta,0,HEAD[5])
            body = points(stage.body)
            flag = points(stage.flag)[cloth]
            helmet = points(stage.shell)
            earth = points(stage.earth)
            def limits(p):
                return box(project(p,cam)).round(3).tolist()
            samples.append(dict(f=f+delta,helmet=limits(helmet),visor=limits(points(stage.glass)),
                earth=limits(earth),cloth=limits(flag),right=limits(body[stage.info['Right']['ids']]),
                left=limits(body[stage.info['Left']['ids']]),suit=limits(body),
                matrix=[list(r) for r in stage.shell.evaluated_get(graph).matrix_world]))
    sc.frame_set(before)
    seal(folder/'scope.json',dict(samples=samples,hand=EVENTS['moon']+211,plant=EVENTS['planting']))


def configure(dest):
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(LUNAR),str(BASE/'retake_v6/life31'),str(HERE)]
    import seam31
    setup = seam31.setup

    def apply(original,entry):
        scope = setup(original,entry)
        import gate06
        import pulse
        import lunar_detail as detail
        import lunar_coverage
        from glint import clothe
        optics()
        motion()
        previous = detail.refine
        grip = lunar_coverage.grip
        sensor = gate06.Sensor.update

        def surface(stage,folder):
            previous(stage,folder)
            clothe(stage,folder)

        def check(stage,folder):
            grip(stage,folder)
            actual(stage,folder)

        def exposure(self,t,mode):
            info = sensor(self,t,mode)
            profile = pulse.apply(self.sc.render,t)
            info['shutter_profile'] = [list(k) for k in profile]
            return info

        detail.refine = surface
        lunar_coverage.grip = check
        gate06.Sensor.update = exposure
        shot = scope[entry]
        signature = shot.signature

        def sign(*paths):
            return signature(*paths,HERE/'eva8.py',HERE/'glint.py',LUNAR/'retreat_rail.py',
                             LUNAR/'traverse_rail.py',LUNAR/'pulse.py',HERE.parent/'clock8.py')

        shot.signature = sign
        return scope

    assert dest.parent==OUT/'lunar/scene06'
    seam31.setup = apply
    runpy.run_path(str(LUNAR/'slide_stage.py'))


if __name__=='__main__':
    if '--' in sys.argv:
        configure(Path(sys.argv[sys.argv.index('--')+1]))
    else:
        launch(*sys.argv[1:])
