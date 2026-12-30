"""撮影用の各断面を組み、実際に評価された縦材と環の線分を取り出す。"""
from pathlib import Path
import sys
import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hoops8 import framework, CLOSURES, small_room
from library8 import OUT, BASE, ref, load, sha, write
from closing8 import BEGIN, END

HOME = OUT/'ribs'


def segments(shot, f):
    k = f+87
    shot.sc.frame_set(k)
    shot.office.update()
    graph = shot.office.depsgraph
    labels,edges,thickness = [],[],[]
    origin = np.asarray(shot.build.hero.evaluated_get(graph).matrix_world)
    row = load(ref(f)/f'frames/{f:04}.json')
    assert abs(np.linalg.norm(origin[:3,2])-row['launch']['scale'])<2.e-8
    for i,(shell,close) in enumerate(zip(shot.build.frames,CLOSURES,strict=True)):
        if k>=close+28:
            continue
        current = shell.evaluated_get(graph)
        assert np.allclose(origin,np.asarray(current.matrix_world),atol=1.e-6)
        for curve in current.data.splines:
            assert curve.type=='POLY'
            is_ring = curve.use_cyclic_u
            rod = len(curve.points)>3 and not is_ring
            code = 1 if is_ring else 2 if rod else 3
            xyz = np.array([v.co[:3] for v in curve.points])
            if is_ring:
                xyz = np.vstack([xyz,xyz[:1]])
            for left,right in zip(xyz,xyz[1:]):
                labels.append((i,code))
                edges.append([left,right])
                thickness.append(current.data.bevel_depth*curve.points[0].radius)
    assert len(edges)>900
    file = HOME/f'{f:04}.npz'
    np.savez_compressed(file,tag=np.asarray(labels,'u1'),local=np.asarray(edges,'f'),
                        width=np.asarray(thickness,'f'),pose=origin)
    return dict(F=f,K=k,count=len(edges),levels=int(max(i for i,_ in labels))+1,sha256=sha(file))


if __name__=='__main__':
    HOME.mkdir(exist_ok=True)
    shot = small_room(bpy.context.scene)
    shot.build = framework(shot.sc)
    rows = [segments(shot,f) for f in range(BEGIN,END+1)]
    write(HOME/'index.json',dict(program=sha(Path(__file__)),
          source=sha(BASE/'v3/erection.py'),samples=rows))
    print('VERIFIED 線材の中心軸',len(rows),flush=True)
