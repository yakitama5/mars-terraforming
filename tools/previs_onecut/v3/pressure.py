"""実機Metalで速度場・混合比を計算し、Blenderの体積連番へ変換する。"""
from pathlib import Path
import hashlib
import subprocess
import sys
import json
from run import HERE,OUT,BLENDER


def folder(deck=False):
    tag=hashlib.sha256((HERE/'pyro.swift').read_bytes()+Path(__file__).read_bytes()).hexdigest()[:16]
    return HERE.parent/'assets/motion_cache_v3'/(('runoff_' if deck else 'vorticity_')+tag)


def volume(n,deck=False):
    return folder(deck)/f'trace{n:04}.vdb'


def validate(n,deck=False):
    path=volume(n,deck)
    info=path.with_suffix('.json')
    if not path.exists() or not info.exists():
        return False
    meta=json.loads(info.read_text())
    if meta['sha256']!=hashlib.sha256(path.read_bytes()).hexdigest() or meta['device']!='Apple M5 Pro':
        raise ValueError('煙幕キャッシュが変化')
    return True


def make(frames,deck=False):
    frames=sorted(n for n in set(frames) if not validate(n,deck))
    if not frames:
        return
    if min(frames)<(163 if deck else 323) or max(frames)>(344 if deck else 391):
        raise ValueError(frames)
    path=folder(deck)
    path.mkdir(parents=True,exist_ok=True)
    app=path/'jet'
    system='deck' if deck else 'screen'
    subprocess.run(['swiftc','-O','-module-cache-path',OUT/'swiftcache',HERE/'pyro.swift','-o',app],
                   check=True)
    with (path/('integrate%04d.log'%frames[-1])).open('w') as log:
        subprocess.run([app,path,system,*map(str,frames)],stdout=log,stderr=subprocess.STDOUT,check=True)
    python=Path(BLENDER).parents[1]/'Resources/5.3/python/bin/python3.13'
    subprocess.run([python,__file__,'volume',system,*map(str,frames)],check=True)


def save(n,deck=False):
    import numpy as np
    import openvdb
    step=.224 if deck else .04
    raw=folder(deck)/f'mix{n:04}.bin'
    a=np.memmap(raw,mode='r',dtype=np.float16,shape=(2,144,216,320,4))
    data=a.transpose(0,3,2,1,4)
    soot,mist,hot=[np.ascontiguousarray(data[0,...,k],np.float32) for k in range(3)]
    density=soot+mist
    peak=[float(v.max()) for v in (density,soot,mist,hot)]
    velocity=np.ascontiguousarray(data[1,...,:3],np.float32)
    if not (np.all(np.isfinite(peak)) and np.all(np.isfinite(velocity)) and
            np.max(np.abs(velocity))<=(31.1 if deck else 8.1) and peak[0]>.00001):
        raise RuntimeError(('3D流体の計算異常',n,peak))
    keep=density>.0007
    density[~keep]=0.
    velocity[~keep]=0.
    hot[hot<.0006]=0.
    mist[~keep]=0.
    grids=[]
    for key,field in [('density',density),('mist',mist),('fire',hot),('velocity',velocity)]:
        g=openvdb.Vec3SGrid() if key=='velocity' else openvdb.FloatGrid()
        g.transform=openvdb.createLinearTransform(voxelSize=step)
        if key!='velocity':
            g.gridClass=openvdb.GridClass.FOG_VOLUME
        g.name=key
        g.copyFromArray(field,ijk=(-160,-108,-72))
        if key!='velocity':
            g.prune()
        grids.append(g)
    target=volume(n,deck)
    tmp=target.with_suffix('.pending.vdb')
    openvdb.write(str(tmp),grids=grids)
    tmp.replace(target)
    record=dict(frame=n,shape=[320,216,144],voxel_m=step,device='Apple M5 Pro',metal=True,
                peak=peak,dt=1/60,jacobi=12,active=grids[0].activeVoxelCount(),
                sha256=hashlib.sha256(target.read_bytes()).hexdigest())
    target.with_suffix('.json').write_text(json.dumps(record,indent=2))
    print(n,peak,record['active'],flush=True)
    raw.unlink()


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='volume':
        for k in sys.argv[3:]:
            save(int(k),sys.argv[2]=='deck')
    elif sys.argv[1:2]==['deck']:
        make(list(map(int,sys.argv[2:])) or range(163,345),True)
    else:
        make(list(map(int,sys.argv[1:])) or range(323,392))
