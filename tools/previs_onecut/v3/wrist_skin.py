"""最後尾の持ち手を切り出す前の表面で計測。柄に触れる指とは別に接合部を調べる。"""
import numpy as np
from mathutils.bvhtree import BVHTree
from wrist_check import deviation
from huntqa import overlap


def unit(v):
    return v/np.linalg.norm(v)


def submesh(tris):
    ids,ix=np.unique(tris,return_inverse=True)
    return ids,ix.reshape(-1,3)


class Wrist:
    def __init__(self,actor):
        self.actor=actor
        mesh=actor.mesh
        skin=mesh.obj
        arm=actor.arm
        fore,hand=[skin.vertex_groups['L_'+s].index for s in ('Forearm','Hand')]
        weights=np.array([sum(g.weight for g in v.groups if g.group in (fore,hand))
                          for v in skin.data.vertices])
        origin=np.asarray(skin.matrix_world.inverted()@arm.matrix_world@arm.data.bones['L_Hand'].head_local)
        scale=np.median(np.asarray(skin.matrix_world.to_scale()))
        radius=np.linalg.norm((mesh.rest-origin)*scale,axis=1)
        arm_zone=weights>.5
        tri=mesh.tri
        self.joint=submesh(tri[(arm_zone&(radius<.068))[tri].all(axis=1)])
        self.wrist=submesh(tri[(arm_zone&(radius<.175))[tri].all(axis=1)])
        self.body=submesh(tri[(weights<.02)[tri].all(axis=1)])
        ids,local=self.joint
        self.edges=np.unique(np.sort(np.stack((local,np.roll(local,1,axis=1)),axis=2).reshape(-1,2),axis=1),axis=0)
        print('WRIST_PATCH',len(ids),len(self.edges),len(self.wrist[0]),flush=True)
        if len(ids)<24:
            raise ValueError('手首接合部が不足')

    def measure(self,graph):
        r=self.actor
        arm=r.arm
        skin=r.mesh.world(graph)
        from grip import xyz
        hand_local=xyz(r.mesh.obj.evaluated_get(graph),r.staff)
        def head(part):
            return np.array(arm.matrix_world@arm.pose.bones['L_'+part].head)
        elbow,wrist=head('Forearm'),head('Hand')
        grip=np.array(r.staff.matrix_world.translation)
        angle=deviation(elbow,wrist,grip)
        n=unit(unit(wrist-grip)+unit(elbow-wrist))
        ids,tri=self.joint
        points=skin[ids]-wrist
        x=unit(np.cross(n,[1,0,0]))
        y=np.cross(n,x)
        widths=[]
        for dist in np.arange(-.015,.020,.005):
            level=points@n-dist
            pairs=self.edges
            a,b=pairs[(level[pairs[:,0]]<0)!=(level[pairs[:,1]]<0)].T
            if len(a)<6:
                raise ValueError(('断面が開いた',len(a),dist))
            t=level[a]/(level[a]-level[b])
            samples=points[a]+(points[b]-points[a])*t[:,None]
            theta=np.arange(32)*np.pi/32
            width=np.ptp(samples@(np.outer(x,np.cos(theta))+np.outer(y,np.sin(theta))),axis=0)
            widths.append(float(1000*width.min()))
        tree=BVHTree.FromPolygons(points.tolist(),tri.tolist(),all_triangles=True)
        pairs=np.asarray(tree.overlap(tree),dtype=int).reshape(-1,2)
        pairs=pairs[pairs[:,0]<pairs[:,1]]
        if len(pairs):
            a,b=tri[pairs].transpose(1,0,2)
            pairs=pairs[~(a[:,:,None]==b[:,None,:]).any(axis=(1,2))]
        hand=(skin[self.wrist[0]],self.wrist[1])
        torso=(skin[self.body[0]],self.body[1])
        return dict(angle_deg=angle,width_mm=widths,folds=len(pairs),
                    torso=overlap(hand,torso),shaft=overlap((r.shaft,r.prop.tri),(hand_local,r.mesh.tri)))
