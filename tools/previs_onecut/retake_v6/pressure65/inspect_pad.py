"""指の変形前後を机上 mm で検査する。"""
from mathutils.bvhtree import BVHTree
import numpy as np


def compare(x,y,r,tri,masks,rule_faces):
    moved=np.linalg.norm(y-x,axis=1)
    selected=tri[np.max(moved[tri],axis=1)>.001]
    def normal(p,t):
        a,b,c=p[t].transpose(1,0,2)
        return np.cross(b-a,c-a)
    n=normal(x,selected)
    reversed_faces=selected[((n*normal(y,selected)).sum(1)<0)&(np.linalg.norm(n,axis=1)>.001)]
    report={'max_mm':float(moved.max()), 'flips':len(reversed_faces)}
    if len(reversed_faces):
        print('FLIP',x[reversed_faces[:2]],flush=True)
    top=r[:,2].max()
    rule=BVHTree.FromPolygons(r.tolist(),rule_faces.tolist(),all_triangles=True)
    surfaces={}
    for name,use in masks.items():
        patch=tri[use[tri].all(1)]
        indices,t=np.unique(patch,return_inverse=True)
        surfaces[name]=BVHTree.FromPolygons(y[indices].tolist(),t.reshape(-1,3).tolist(),all_triangles=True)
        def data(p):
            v=p[use]
            low=v[v[:,2].argmin()]
            distances=np.array([rule.find_nearest(a)[3] for a in p[indices]])
            h=distances[t.reshape(-1,3)]
            area=.5*np.abs(normal(p,patch)[:,2])
            return dict(rule_mm=float(distances.min()),low=low.tolist(),rule_top_mm=float(low[2]-top),paper_mm=float(low[2]-782.5),
                        area_mm2=float(area[h.max(1)<.5].sum()))
        report[name]=dict(before=data(x),after=data(y),max_mm=float(moved[use].max()))
    report['hits']={i+j:len(surfaces[i].overlap(surfaces[j])) for i,j in [('Thumb','Index'),('Index','Mid'),('Mid','Ring')]}
    return report
