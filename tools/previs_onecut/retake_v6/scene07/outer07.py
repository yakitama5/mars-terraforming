"""キャビン側窓の既存の鋲を外板基準で研削し、同じ中心に低い頭を旋削する。"""
import numpy as np
from fasteners import unit
from stud import stud


def replace(p,marks):
    plate=marks[:12,:3]
    normal=np.linalg.svd(plate-plate.mean(0),full_matrices=False)[2][-1]
    if normal[0]<0:normal=-normal
    u=unit(plate[0]-plate[2])
    v=unit(np.cross(normal,u))
    u=unit(np.cross(v,normal))
    new=p.copy()
    weights=np.zeros(len(p))
    parts=[]
    screws=[]
    for j in [0,1,2,6,7,8,9,10,11]:
        origin=plate[j]
        d=p-origin
        h=d@normal
        xy=d@np.stack([u,v]).T
        d2=np.linalg.norm(xy,axis=1)
        peak=(d2<.033)&(h>-.007)&(h<.006)
        x=xy[peak]
        centre=np.linalg.lstsq(np.c_[2*x,np.ones(len(x))],(x*x).sum(1),rcond=None)[0][:2]
        assert np.linalg.norm(centre)<.011 and peak.sum()>=7
        r=np.linalg.norm(xy-centre,axis=1)
        ring=(r>.014)&(r<.034)&(h<-.008)&(h>-.024)
        assert ring.sum()>=4
        z=float(np.median(h[ring]))
        a=np.clip((.043-r)/.012,0.,1.)*np.clip((h+.028)/.005,0.,1.)
        a[h>.007]=0.
        # 薄い壁に正の面積を残す。旧頭と座金の取付面を一致させる。
        new+=((z-h)*a*.93)[:,None]*normal
        weights=np.maximum(weights,a)
        q=origin+centre[0]*u+centre[1]*v+z*normal
        radius=.0265
        vtx,tri,zone=stud(q,normal,radius,48)
        # #0 だけ下地の深さが3mmを超える。座金背面の脚を2.4mm延長。
        if j==0:
            low=(vtx-q)@normal<-.06*radius
            assert low.sum()==49
            vtx[low]-=.0024*normal
        screws.append((vtx,tri,zone))
        parts.append(dict(i=j,centre=q.tolist(),n=normal.tolist(),r=radius,
                          moved=int((a>0.).sum()),old_top=int(peak.sum()),seat_depth=z))
    return new,weights,screws,parts


def liner(ship,ob,marks):
    from materials import Shader
    from laminate07 import matrix,local
    # 窓の上辺に沿う座標を使う。艇の移動中も同じ位置にある断面。
    plate=marks[:12,:3]
    n=np.linalg.svd(plate-plate.mean(0),full_matrices=False)[2][-1]
    if n[0]<0:n=-n
    v=unit(np.cross(n,plate[0]-plate[2]))
    u=unit(np.cross(v,n))
    uvw=(local(ob,ship.root)-plate[0])@np.stack([u,v,n]).T
    attr=ob.data.attributes.new('Upper extrusion','FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',uvw.astype('f').ravel())
    tree=ob.active_material.node_tree
    bs=next(o for o in tree.nodes if o.type=='BSDF_PRINCIPLED')
    s=Shader(tree)
    p=s.node('Attribute',attribute_name=attr.name).outputs['Vector']
    x,y,z=s.node('SeparateXYZ',p).outputs
    def band(q,a,b,c,d):
        return s.mul(s.range(q,a,b),s.range(q,d,c))
    mask=band(x,-.5,-.449,-.012,.034)
    mask=s.mul(mask,band(y,.058,.065,.092,.099))
    mask=s.mul(mask,band(z,-.076,-.066,-.046,-.034))
    edge=s.range(y,.081,.094)
    def to_local(axis):return tuple(unit(axis@matrix(ob,ship.root)[:3,:3]))
    flat=to_local(n-.17*v+.019*u)
    bevel=to_local(n+.168*v+.007*u)
    texture=s.noise(s.vec('MULTIPLY',p,(.52,6.83,.71)),69.,2,.54,.16)
    variation=s.range(texture,.31,.68,-.012,.011)
    normal=s.mix(edge,flat,bevel)
    normal=s.plus(normal,s.scale(to_local(v),variation))
    normal=s.node('VectorTransform',normal,vector_type='NORMAL',convert_from='OBJECT',convert_to='WORLD').outputs[0]
    original=bs.inputs['Normal'].links[0].from_socket
    norm=s.plus(original,s.scale(s.vec('SUBTRACT',normal,original),mask))
    s.out(bs,'Normal',s.node('VectorMath',norm,operation='NORMALIZE').outputs[0])
    shade=s.mix(s.range(texture,.16,.83),(.083,.083,.078),(.233,.206,.175))
    for key,val in [('Base Color',shade),('Roughness',s.range(edge,0.,1.,.43,.31)),('Metallic',.77)]:
        current=bs.inputs[key].links[0].from_socket
        s.out(bs,key,s.mix(mask,current,val))
    return dict(attribute=attr.name,axis=[u.tolist(),v.tolist(),n.tolist()])
