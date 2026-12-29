"""柄に対向する母指末節、示指腹の同じ頂点群を追跡する。"""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def millimeters(p,offset):
    r=3.46
    y,z=p[:,1:].T
    return np.column_stack((p[:,0]-offset,y*np.cos(r)+z*np.sin(r),z*np.cos(r)-y*np.sin(r)))*1000


class Pads:
    def __init__(self,original,faces,offset):
        self.offset=offset
        x,y,z=millimeters(original,offset).T
        # 母指末節中心(47,17,14)、半径12.35mm。母指球や上側の掌は集合から外す。
        thumb=(x-47)**2+(y-17)**2+(z-14)**2<13.7**2
        self.pads=[np.flatnonzero(thumb&(x>37)&(x<55)&(y>6)&(z>3)&(z<14)&(np.hypot(y,z)<15)),
                   np.flatnonzero((x>36)&(x<56)&(y<3)&(z<-6)&(np.hypot(y,z)<15))]
        tip=(x>31)&(x<75)&(z>0)&(z<26)&(y>5)&(y<55)
        fingers=(x>-64)&(x<67)&(z<0)&(z>-39)&(y>0)&(y<35)
        self.faces=[faces[a[faces].all(axis=1)] for a in [tip,fingers]]
        self.regions=[np.unique(f,return_inverse=True)for f in self.faces]

    def evaluate(self,shaft,xyz):
        def mesh(ids,idx):
            return BVHTree.FromPolygons(xyz[ids].tolist(),idx.reshape(-1,3).tolist(),all_triangles=True)
        thumb,fingers=[mesh(*region)for region in self.regions]
        result=dict(tip_hits=len(thumb.overlap(fingers)))
        for name,indices in zip(('thumb','opposed_index'),self.pads):
            if not len(indices):continue
            surface=xyz[indices]
            distances=np.array([shaft.find_nearest(Vector(p))[3]for p in surface])*1000
            contacts=millimeters(surface,self.offset)
            p=contacts[distances.argmin()]
            result[name]=dict(distance_mm=distances.min(),n=len(indices),under_half=int((distances<.5).sum()),point_mm=p.tolist())
        if 'thumb'in result and 'opposed_index'in result:
            a,b=[np.array(result[k]['point_mm'])[1:]for k in ('thumb','opposed_index')]
            result['angle_deg']=np.degrees(np.arccos(np.clip(a@b/np.linalg.norm(a)/np.linalg.norm(b),-1,1)))
        return result
