"""正面から眼窩、額、衣服の高さ、各手首の断面を測る。"""
from pathlib import Path
import sys
import bpy
from mathutils import Vector
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parents[2]/"retake_v9")]
from people.source import body
from people.measure import HEIGHTS
from clock9 import OUT


def sculpture(obj):
    mesh=obj.data
    return BVHTree.FromPolygons([v.co[:] for v in mesh.vertices],
                              [f.vertices[:] for f in mesh.polygons],all_triangles=False)


def heights(tree,xs,zs):
    data=np.empty((len(zs),len(xs)),'f')
    for j,z in enumerate(zs):
        for i,x in enumerate(xs):
            hit=tree.ray_cast((x,-.5,z),(0.,1.,0.))[0]
            data[j,i]=hit.y if hit is not None else np.nan
    return data


if __name__=='__main__':
    who=sys.argv[-1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj=body(who,HEIGHTS[who])
    tree=sculpture(obj)
    image=heights(tree,np.arange(-120,121)*.001,np.arange(1390,1761)*.001)
    np.save(OUT/'Pattern13'/'Tripo'/who/'measurements.npy',image)
