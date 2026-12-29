"""斜めから見上げた発射。旋回と推力、付着氷とレンズを同じ露光で撮る。"""
from pathlib import Path
import sys
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
from clock7 import BASE,OLD,OFFSET,DELAY,HEAD,camera,verify
sys.path[:0]=[str(BASE/'retake_v6'),str(BASE/'retake_v6/scene05')]
from ignition26 import measured as rig
from ignition26 import dolly,membrane,service,radiation
from steam50 import history
from aerosol68 import water
from refinery51 import rims
from bolts62 import seats
from contact26 import filter26
import frost
from materials import Shader
import patina

base=rig.base
rain=rig.rain
advance=dolly.umbilicals


def arms(shot):
    # 撮影前の旧時刻で評価・記録された回転の形は維持し、3本の退避開始時刻のみを移す。
    before=dolly.SHIFT
    try:
        dolly.SHIFT=OFFSET
        return advance(shot)
    finally:
        dolly.SHIFT=before


def fluting(shot):
    """スカート上の水の流れと薄い霜を外板の筋に沿わせる。塗り分けを残す。"""
    mats=list(shot.sc.objects['Section 1 1'].data.materials)[:3]
    for mat in mats:
        s=Shader(mat.node_tree)
        bsdf=patina.craft.principled(mat)
        rgb=patina.current(s,bsdf,'Base Color')
        rough=patina.current(s,bsdf,'Roughness')
        p=s.node('TexCoord',object=shot.cape.hero).outputs['Object']
        z=s.node('SeparateXYZ',p).outputs[2]
        layer=s.noise(s.vec('MULTIPLY',p,(2.5,2.5,.14)),3.7,4,.58,.21)
        streak=s.noise(s.vec('MULTIPLY',p,(5.9,5.9,.15)),4.8,3,.6,.125)
        cold=s.mul(s.range(z,10.8,15.),s.range(z,25.,35.,1.,0.))
        drain=s.mul(s.range(layer,.475,.669),s.range(streak,.27,.681))
        brine=s.mul(s.mul(cold,.27),drain)
        waterline=s.mul(s.range(z,5.,16.,1.,0.),s.mul(.26,drain))
        wet=s.mix(waterline,rgb,s.vec('MULTIPLY',rgb,(.31,.294,.246)))
        s.set(bsdf,Base_Color=s.mix(brine,wet,(.797,.879,.948)),
              Roughness=s.mix(brine,s.mix(waterline,rough,.186),.906))


def capture(shot,group,p):
    row=rig.expose(shot,group,p)
    f=p-OFFSET
    v=row['screening']
    v.update(frame=f,G=HEAD[4]+f,projected=camera(f-DELAY),simulation=p,ascent_frame=f-DELAY)
    assert abs(row['sim'][0]-base.sim.height(p))<1e-5
    if f<=120 or f>=236:
        ref=f if f<=120 else p
        b=base.read(OLD/f'scene05/masterV6_01/frames/{ref:04}.json')['camera']
        for k in ('camera_world','lens_mm','fstop','exposure_ev','focus_m'):
            err=np.max(np.abs(np.subtract(row['camera'][k],b[k])))
            assert err<.00015,(f,k,err)
    return row


def install(shot,folder,spec):
    filter26.install(shot)
    old=rain.clearance.radii
    rain.clearance.radii=lambda p,d:filter26.radii(p,d,old(p,d))
    dolly.camera=camera
    dolly.umbilicals=arms
    tracks=dolly.build(shot)
    tracks.update(physical_offset=OFFSET,show_clock=verify())
    base.seal(folder/'dolly.json',tracks)
    print('STEP V7 DOLLY',tracks['peak_angular_deg_s'],flush=True)
    shot.tails=rain.setup(shot)
    membrane.build(shot.deluge.fan.obj)
    water.install(shot)
    shot.frost=frost.Shed(shot)
    shot.bay_log=service.mount(shot,folder)
    radiation.build(shot)
    history.build(shot)
    shot.rim_log=rims.build(shot)
    shot.bolt_log=seats.build(shot)
    fluting(shot)
    signature=None
    for p in (219,270,334,345,387,415,444,219):
        rec=capture(shot,'frames',p)
        if p==219:
            current=(rec['camera']['lens_mm'],*rec['camera']['position_m'],rec['screening']['ice'])
            if signature is not None:
                assert current==signature
            signature=current
        print('TEST CLOCK',p,p-OFFSET,rec['screening']['ice'],rec['camera']['lens_mm'],flush=True)
    base.driver.update=capture
    rain.old_shoot(shot,folder,spec)


def seal(path,record):
    if path.name=='negative.json':
        files=[HERE/'camera7.py',HERE/'frost.py',HERE/'run.py',HERE.parent/'clock7.py',Path(seats.__file__)]
        record=dict(record,retake7={p.name:base.sha(p) for p in files})
    return rig.provenance(path,record)


if __name__=='__main__':
    i=sys.argv.index('--')
    rig.stream=water
    base.seal=seal
    base.driver.shoot=install
    base.run(Path(sys.argv[i+1]),sys.argv[i+2])
