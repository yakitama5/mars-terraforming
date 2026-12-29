"""底面の三角面をそのまま使い、爪の間や外周に面を補わない。"""
import numpy as np
from mathutils.bvhtree import BVHTree


class Footprint:
    def __init__(self,mesh,points,ids):
        faces=np.empty((len(mesh.loop_triangles),3),'i')
        mesh.loop_triangles.foreach_get('vertices',faces.ravel())
        self.points=points[ids]
        self.faces=np.searchsorted(ids,faces[np.isin(faces,ids).all(1)])
        assert len(self.faces)==3766
        self.lo,self.hi=self.points.min(0),self.points.max(0)
        self.tree=BVHTree.FromPolygons(self.points.tolist(),self.faces.tolist(),all_triangles=True)
        self.samples=[]

    def mask(self,roots,label):
        mask=np.zeros(len(roots),bool)
        local=np.flatnonzero(((roots[:,:2]>=self.lo[:2]-.04)&(roots[:,:2]<=self.hi[:2]+.04)).all(1))
        for i in local:
            x,y=roots[i,:2]
            # 下から上へ足底を直撃する根だけを選ぶ。マージン0。
            mask[i]=self.tree.ray_cast((x,y,self.lo[2]-.1),(0,0,1),.2)[0] is not None
        self.samples.append(dict(name=label,indices=local.tolist(),roots=roots[local,:2].tolist(),
                                 count=len(roots),on=np.flatnonzero(mask).tolist()))
        return mask.astype(float)

    def evidence(self):
        return dict(points=self.points.tolist(),faces=self.faces.tolist(),samples=self.samples)
