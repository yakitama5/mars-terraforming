"""地形の標高メッシュを実際の稜線の遮蔽に使う。2、3章で共有する原版を読む。"""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.dont_write_bytecode=True
CODE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(CODE),str(CODE/'basin'),str(CODE.parent)]
from clock7 import OUT,BASE
from strata import STONE


def run():
    root=OUT/'skies'
    root.mkdir(parents=True,exist_ok=True)
    sc=bpy.context.scene
    inputs=Path(bpy.data.filepath)
    source=3 if 'scene03' in inputs.parts else 2
    sc.frame_set(824 if source==3 else 722)
    matrix,edges,names=[],[],[]
    offset=0
    for obj in sc.objects:
        if obj.type!='MESH' or obj.active_material is None or obj.active_material.name not in (*STONE,'Savanna • dry loam, quartz and dead grass'):
            continue
        assert not obj.modifiers and not obj.hide_render, obj.name
        names.append(obj.name)
        data=obj.data
        v=np.empty((len(data.vertices),3),'f')
        e=np.empty((len(data.edges),2),'i')
        data.vertices.foreach_get('co',v.ravel())
        data.edges.foreach_get('vertices',e.ravel())
        world=np.array(obj.matrix_world,dtype='f')
        matrix.append(v@world[:3,:3].T+world[:3,3])
        edges.append(e+offset)
        offset+=len(v)
    assert len(names)==33, len(names)
    transforms=np.stack([np.array(sc.objects[n].matrix_world) for n in names])
    for t in ((776,850) if source==3 else (620,742)):
        sc.frame_set(t)
        now=np.stack([np.array(sc.objects[n].matrix_world) for n in names])
        assert np.allclose(transforms,now,atol=1.e-5)
    xyz=np.concatenate(matrix)
    ij=np.concatenate(edges)
    output=root/f'S{source}.npz'
    np.savez(output,position=xyz,edges=ij)
    sha=hashlib.sha256(xyz.tobytes()+ij.tobytes()).hexdigest()
    with inputs.open('rb') as f:
        info=dict(meshes=names,points=len(xyz),edges=len(ij),sha256=sha,
                  blend=str(inputs.relative_to(BASE)),source=hashlib.file_digest(f,'sha256').hexdigest())
    output.with_suffix('.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')
    print('RIDGES',source,len(xyz),len(ij),sha)


if __name__=='__main__':
    run()
