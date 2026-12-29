"""Landing01 の組み立てを読み、カメラの途中だけを差し替える。"""
from pathlib import Path
import runpy
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'retake_v6/life31')]
import seam31
import retreat_rail
build=seam31.setup


def boot_samples(stage,folder):
    # 新旧で共通の、手前の靴の実際の頂点を露光3時点で記録する。
    import numpy as np
    import eva
    from base06 import S, seal, sha
    from transfer03 import array_hash
    sc = stage.sc
    graph = sc.view_layers[0].depsgraph
    before = sc.frame_current
    traces = []
    body = []
    mask = None
    for f in range(96,180):
        frames = []
        for dt in (-.25,0.,.25):
            t = f+dt
            sc.frame_set(int(t),subframe=t%1.)
            obj = stage.body.evaluated_get(graph)
            xyz = eva.located(obj.data,obj.matrix_world)/S
            if mask is None:
                mask = (xyz[:,2]<.14)&(xyz[:,1]<0.)
            if dt==0:
                body.append(array_hash(eva.raw(obj.data)))
            frames.append(xyz[mask])
        traces.append(frames)
    sc.frame_set(before)
    dst = folder/'boots.npy'
    samples = np.array(traces,dtype='f')
    if dst.exists():
        assert np.array_equal(samples,np.load(dst))
    else:
        np.save(dst,samples)
    seal(folder/'projection.json',dict(boot=sha(dst),geometry=body,
         first=96,last=179,vertices=int(mask.sum()),exposure=[-.25,0.,.25]))
    print('VERIFIED boot',samples.shape,flush=True)


def configure(original,entry):
    scope=build(original,entry)
    import lunar_rail
    retreat_rail.use(lunar_rail)
    attach=seam31.attach
    def probe(stage,t,folder):
        attach(stage,t,folder)
        boot_samples(stage,folder)
    seam31.attach=probe
    unit=scope[entry]
    signature=unit.signature
    def include(*paths):
        return signature(*paths,HERE/'retreat_stage.py',HERE/'retreat_run.py',HERE/'retreat_rail.py')
    unit.signature=include
    return scope


seam31.setup=configure
runpy.run_path(str(HERE/'stage.py'))
