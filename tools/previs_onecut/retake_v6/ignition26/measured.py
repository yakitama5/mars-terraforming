"""第5章の物理・水・氷・火・照り返しを同じ露光に収める。"""
from pathlib import Path
import sys
import numpy as np
import bpy
LOCAL=Path(__file__).resolve().parent
SRC=LOCAL.parent
sys.path[:0]=[str(SRC/'scene05'),str(SRC)]
from spray21 import measured as rain
base=rain.base
sys.path.insert(0,str(SRC))
from contact26 import filter26
from ignition26 import dolly,radiation,countdown,brine,service,membrane
from steam50 import history

assert Path(base.__file__).resolve()==SRC/'scene05/measured.py'
assert Path(rain.__file__).resolve()==SRC/'spray21/measured.py'
stream=None

def expose(shot,group,f):
    assert group=='frames' and not shot.preview
    a=f-countdown.SHIFT
    if f<=rain.flow.END:
        row=rain.expose(shot,group,f)
        row['membrane']=membrane.adjust(shot,f,rain.NAME)
    else:
        shot.tails.show(f)
        shot.deluge.fan.obj.data.attributes[rain.NAME].data.foreach_set('value',np.ones(10*121*27,'f'))
        row=base.update(shot,group,f)
    if stream is not None:
        row['torrent39']=stream.update(shot,f)
    # 上側マストが視界に残る時間は、伸縮する支柱も同じ時計で動かす。
    for ob,k in shot.straps:
        k.value=1.-base.sim.smooth(a,37,61)
        ob.hide_viewport=ob.hide_render=a<38
    pressure=radiation.update(shot,f)
    row['incandescence']=history.update(shot,f)
    if stream is not None:
        from refinery51 import rims
        row['refinery']=rims.update(shot,f)
    row['vfx']['time_reference']=dict(stock_thrust=row['vfx']['thrust'],stock_radiance=row['vfx']['radiance'])
    row['vfx']['thrust']=pressure['pressure']
    row['vfx']['radiance']=pressure['gas']
    shed=shot.frost.release(f)
    shot.dawn.update()
    record=base.witness(shot,group,f)
    row.update(record)
    row['screening']=dict(frame=a,projected=countdown.camera(a),G=base.sim.OFFSET+a,
         body=base.sim.state(f),pressure=pressure,ice=shed,construction=shot.bay_log)
    assert abs(row['vfx']['evaluated'][2]-base.sim.height(f))<.0001
    return row

def install(shot,folder,spec):
    # 初回の既存機構検査が終わってから、撮影したい区間だけ新しいカメラへ移す。
    filter26.install(shot)
    # 既存の鋼材に対する接触判定の後、追加配管との初回接触で止める。
    stock_radii=rain.clearance.radii
    def at_fittings(f,d):
        return filter26.radii(f,d,stock_radii(f,d))
    rain.clearance.radii=at_fittings
    row=dolly.build(shot)
    base.seal(folder/'dolly.json',row)
    print('STEP NEW DOLLY',row['peak_angular_deg_s'],flush=True)
    shot.tails=rain.setup(shot)
    membrane.build(shot.deluge.fan.obj)
    if stream is not None:
        stream.install(shot)
    shot.frost=brine.Shed(shot)
    shot.bay_log=service.mount(shot,folder)
    radiation.build(shot)
    history.build(shot)
    if stream is not None:
        from refinery51 import rims
        shot.rim_log=rims.build(shot)
        print('STEP RIMS',shot.rim_log,flush=True)
    print('STEP FITTINGS',shot.bay_log,flush=True)
    # 飛沫の点の属性・露光位置・照度に順序依存がないことを撮影の前に確認。
    for f in (219,266,334,413,451,597,679,219):
        r=expose(shot,'frames',f)
        c=r['camera']
        if f==219:
            signature=(c['lens_mm'],*c['position_m'],r['screening']['pressure']['deflector'])
            if hasattr(shot,'again'):assert shot.again==signature
            shot.again=signature
        if f>=countdown.SHIFT+countdown.trackclock.END or f<=countdown.SHIFT+120:
            index=f if f>countdown.SHIFT+120 else f-countdown.SHIFT
            ref=base.read(folder.parent/f'masterV6_01/frames/{index:04}.json')['camera']
            for key in ('camera_world','lens_mm','fstop','exposure_ev','focus_m'):
                err=np.max(np.abs(np.subtract(c[key],ref[key])))
                assert err<.00012,(f,key,err)
        print('TEST DIRECTOR',f,c['lens_mm'],r['screening']['ice'],flush=True)
    base.driver.update=expose
    rain.old_shoot(shot,folder,spec)

def provenance(path,record):
    if path.name=='negative.json':
        files=[LOCAL/(name+'.py')for name in ['run','measured','trackclock','countdown','dolly','radiation','brine','service','membrane']]
        record=dict(record,onscreen={p.name:base.sha(p)for p in files},
                    fittings=service.identity(),data_rate=30,interlock=base.sha(Path(filter26.__file__)),
                    moisture=base.sha(filter26.OUT/'mask.npz'),tips=base.sha(filter26.OUT/'tips.npy'))
        if stream is not None:
            record['torrent39']=stream.identity()
            record['coatings']=base.sha(SRC/'refinery51/rims.py')
        record['combustion']=base.sha(Path(history.__file__))
    return rain.provenance(path,record)

if __name__=='__main__':
    i=sys.argv.index('--')
    if Path(sys.argv[i+1]).name.startswith('launch26W'):
        from spindrift52 import water as stream
    base.seal=provenance
    base.driver.shoot=install
    base.run(Path(sys.argv[i+1]),sys.argv[i+2])
