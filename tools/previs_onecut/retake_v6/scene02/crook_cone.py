"""カメラと遮蔽三角形の作る錐に線分をクリップし、線分全長の隠れを検査。"""
import numpy as np
from mathutils import Vector

def covered(eye,ends,surfaces):
    # 三角形ABCを遮蔽物とする。AO,BO,COを基底にした交差線分の両端の座標で
    # 全成分が非負かつ和が1を超える範囲は、投影が三角形内かつ面より奥になる。
    points=np.array([ends[0],ends[-1]])-eye
    frontier=[(0.,1.)]
    tested=set()
    margin=1.e6
    for i in range(64):
        if not frontier:return dict(complete=True,rays=i,margin_mm=margin)
        lo,hi=max(frontier,key=lambda item:item[1]-item[0])
        m=(lo+hi)*.5
        v=points[0]*(1-m)+points[1]*m
        ray=Vector(v).normalized()
        start=Vector(eye+v)-ray*2400.
        depth=0.
        winner=None
        for j,(tree,coords,faces)in enumerate(surfaces):
            _,_,k,h=tree.ray_cast(start,ray)
            if h is not None and 2400.-h>depth:
                depth=2400.-h
                winner=(j,k)
        if depth<.01 or winner in tested:break
        tested.add(winner)
        j,k=winner
        _,coords,faces=surfaces[j]
        basis=(coords[faces[k]]-eye).T
        try:w=np.linalg.solve(basis,points.T)
        except np.linalg.LinAlgError:break
        # 共通辺の誤差は重心係数で1e-9まで。遮蔽面の奥行き差を0.005mm以上確保。
        scale=np.linalg.norm(points.mean(0))
        eq=np.vstack((w+1e-9,w.sum(0)-1.-.005/scale))
        x,y=0.,1.
        for a,b in eq:
            if a<0 and b<0:x,y=1.,0.
            elif a<0:x=max(x,-a/(b-a))
            elif b<0:y=min(y,a/(a-b))
        if x>y:break
        left=w.sum(0)
        margin=min(margin,min(scale*(1.-1./(left[0]+t*(left[1]-left[0])))for t in (x,y)))
        pieces=[]
        for low,high in frontier:
            if low<x-1e-10:pieces.append((low,min(high,float(x))))
            if high>y+1e-10:pieces.append((max(low,float(y)),high))
        frontier=pieces
    return dict(complete=not frontier,rays=len(tested),left=frontier)
