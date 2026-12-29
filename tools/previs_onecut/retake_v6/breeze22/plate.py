"""監督試写後の追加露光。風・三脚以外は Scene 2 の4段階仕上げを維持。"""
from pathlib import Path
import sys
import os

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import breeze
sys.path.insert(0,str(HERE.parent/'scene02'))
import plate as original
import tremor
c=original.c
assert Path(original.__file__).resolve()==HERE.parent/'scene02/plate.py'


def shoot(folder,selection,mode,stages):
    assert os.environ['MARS_SERIAL_LOCK']==str(folder.parents[1]/'cycles.lock')
    assert stages=='1234'
    sc=c.bpy.context.scene
    curves=breeze.rephase(sc)
    save=c.write
    cfg=folder/'breeze.json'
    summary=dict(source=c.digest(Path(c.bpy.data.filepath)),programs={p.name:c.digest(p) for p in
        (HERE/'breeze.py',HERE/'plate.py',HERE/'run.py',Path(original.__file__))},
        profiles=curves)
    if cfg.exists():assert summary==c.read(cfg)
    save(cfg,summary)
    print('READY WIND',[(r['former_peak_rate'],r['peak_rate'])for r in curves['Steppe 0']],flush=True)
    def record(path,obj):
        if path==folder/'trajectory.json':
            save(folder/'tripod.json',obj)
            controls=c.camera_c1.controls(sc.camera)
            step=breeze.vibration(sc.camera,controls,tremor.STEPS)
            step['base']=c.digest(folder/'tripod.json')
            step['wind']=c.digest(cfg)
            save(folder/'shake22.json',step)
            for row in obj['rows']:
                f=row['source']
                row['quaternion']=[controls[f'rotation_quaternion[{i}]'].evaluate(f)for i in range(4)]
            print('READY PITCH',step['count'],flush=True)
        return save(path,obj)
    c.write=record
    original.main(folder,selection,mode,stages)
    assert (folder/'shake22.json').exists()


if __name__=='__main__':
    folder,spec,profile,stages=sys.argv[sys.argv.index('--')+1:][:4]
    shoot(Path(folder),spec,profile,stages)
