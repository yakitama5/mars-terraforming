"""月から機内に入る間、地表・衣装・着陸船の最終状態を実際のジオメトリで引き継ぐ。"""
from pathlib import Path
import os
import sys

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(Path(__file__).resolve().parent),str(ROOT/'retake_v6/scene06'),str(ROOT/'retake_v4/scene07')]
import deposit
assert os.environ['MARS_SERIAL_LOCK']==str(deposit.OUT.parent/'cycles.lock')
SURFACE=10
deposit.choose(SURFACE)
os.environ['MARS_SERIAL_LOCK']=os.environ['MARS_LEGACY_LOCK']
import shoot07_local as shot
import bridge06, camera06, camera_trace

# 16コマ分の両側ハンドルは初代の持ち替えで確定している。地表の粒・衣装のみ更新する。
bake,curve=camera06.bake,camera06.track
import expose, surface06, powder, canvas
import shuttle
camera06.bake,camera06.track=bake,curve
from base06 import start,seal,sha,read
folder,args=start()


class Stage(expose.Mare):
    def __init__(self,sc,z):
        super().__init__(sc,z)
        self.fade,cloth=canvas.suit(self.body)
        lm=canvas.module(self)
        seal(folder/'surface.json',dict(cloth=cloth,lm=lm,craft=canvas.PIN,material=sha(deposit.ground.DIR/'geometry.json')))


def restore(sc,guard,h,take=bridge06.TAKE):
    # 原板の姿勢・光量・センサーは照合し、変更対象の土壌と散った粒は両章の新テイク間で照合。
    assert sha(take/'handles.json')==h['curve_sha256']
    stage,lens=bridge06.build(sc,guard,take)
    state=stage.update(360,'main')
    expected=h['lunar']['state']
    for o in [stage.glass,stage.flag]:
        assert state['geometry'][o.name]==expected['geometry'][o.name]
    assert state['geometry'][stage.body.name]['world']==expected['geometry'][stage.body.name]['world']
    assert state==read(deposit.OUT/f'sand{SURFACE:02}/frames/0360.json')['body']
    for key in ('press','lights','sun','sky'):assert state[key]==expected[key]
    assert [sum(group)for group in zip(*state['dust']['count'])]==[0,read(deposit.ground.DST/'evidence.json')['n']]
    assert lens.update(360,'main')==h['lunar']['optics']
    bridge06.shift(stage,guard,take)
    for j,reference in enumerate(h['samples']):
        cam=camera_trace.sample(sc,(j-128)/8,0,shot.F0)
        delta=(shot.F0-bridge06.G0-bridge06.N)/30
        assert abs(cam['global_time_s']-reference['global_time_s']-delta)<1e-9
        for k in cam:
            if k not in ('frame','time_s','global_time_s'):assert cam[k]==reference[k],(j,k)
    assert j==256
    sc.frame_set(0)
    seal(guard/'transfer.json',dict(reference=sha(take/'handoff.json'),samples=j+1,body=state,
                                    handles=sha(guard/'handles.json'),rate=read(guard/'channels.json')['actual']))
    print('VERIFIED lunar transfer',j+1,flush=True)
    return stage,lens


surface06.Mare=Stage
surface06.powder=powder.powder
surface06.scatter=powder.scatter
bridge06.restore_guard=restore
class Passage(shot.Stage):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        if not self.simple:
            import bpy
            before=bpy.context.window.view_layer
            bpy.context.window.view_layer=self.layers[1]
            self.layers[1].update()
            seal(folder/'aurora.json',shuttle.skin(self.ship,folder.name))
            self.layers[1].update()
            bpy.context.window.view_layer=before

shot.Stage=Passage
shot.F0=3040
shot.run(folder,*args)
