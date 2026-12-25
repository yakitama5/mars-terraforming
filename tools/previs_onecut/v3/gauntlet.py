"""元の手袋の甲と指の縫い目を維持し、竿の軸に直交する断面でつぶれた中綿を戻す。"""
import bpy
import bmesh
import numpy as np
import eva
from spray import value_noise as ease


def shape(sc):
    body=sc.objects[eva.BODY]
    arm=sc.objects['Armature']
    hand=arm.pose.bones['mixamorig:LeftHand']
    tr=arm.matrix_world@hand.matrix@hand.bone.matrix_local.inverted()
    me=body.data
    dg=bpy.context.evaluated_depsgraph_get()
    p=eva.located(body.evaluated_get(dg).data,body.matrix_world)
    mask=(np.linalg.norm(p[:,:2],axis=1)<.104)&(abs(p[:,2]-1.415)<.116)
    # 甲や袖口の外では元の解像度を維持。UV、法線、頂点ウェイトも補間する。
    bm=bmesh.new()
    bm.from_mesh(me)
    edges=[e for e in bm.edges if all(mask[v.index] for v in e.verts)]
    bmesh.ops.subdivide_edges(bm,edges=edges,cuts=1,use_grid_fill=True)
    bm.to_mesh(me)
    bm.free()
    me.update()
    bpy.context.view_layer.update()
    p=eva.located(body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data,body.matrix_world)
    orig=eva.raw(me)
    f=np.array([float('LeftHand' in g.name) for g in body.vertex_groups])
    w=np.array([sum(f[g.group]*g.weight for g in v.groups) for v in me.vertices])
    ok=(np.linalg.norm(p[:,:2],axis=1)<.104)&(abs(p[:,2]-1.415)<.116)&(w>.48)
    # 手指は同じ関節で竿を把持。連結した指の間でも高さ方向の写像を単調に保つ。
    local=p[ok].copy()*1000.
    x,y,z=local.T
    a=np.arctan2(x,y)
    a+=2.*np.pi*(a<-1.2)
    r=np.hypot(x,y)
    influence=ease((a-.18)/1.01)*ease((4.64-a)/.55)*ease((76.-r)/23.)
    z-=1415.
    mid=-31.4-7.74*(a-1.51)
    lo=mid-12.1
    hi=mid+11.9
    dz=6.37*ease((z-lo)/24.)+2.06*ease((z-lo-1.3)/20.)-8.64
    dz+=2.28*ease((z-hi)/18.)
    dz*=ease((z+107.)/24.)*ease((62.-z)/37.)
    z+=influence*dz
    z+=1415.
    # 原本切面の粗い稜線だけを弱く均し、竿の曲率に沿って内面を座らせる。
    ids=np.full(len(p),-1,dtype=int)
    ids[ok]=np.arange(len(local))
    indices=np.empty((len(me.edges),2),'i')
    me.edges.foreach_get('vertices',indices.ravel())
    ij=ids[indices]
    ij=ij[(ij>=0).all(1)]
    u,v=np.vstack([ij,ij[:,::-1]]).T
    n=np.bincount(u,minlength=len(local))
    for _ in range(3):
        total=np.zeros_like(local)
        np.add.at(total,u,local[v])
        diff=total/np.maximum(1,n)[:,None]-local
        smooth=(n>0)*ease((94.-r)/25.)*ease((110.-abs(z-1415.))/18.)*ease((w[ok]-.69)/.309)
        local+=.528*smooth[:,None]*diff
    rho=np.hypot(x,y)
    local[:,:2]*=np.maximum(1.,16.50/np.maximum(1.,rho))[:,None]
    orig[ok]+=(local*.001-p[ok])@np.array(tr.inverted().to_3x3()).T
    me.vertices.foreach_set('co',orig.ravel())
    me.update()
