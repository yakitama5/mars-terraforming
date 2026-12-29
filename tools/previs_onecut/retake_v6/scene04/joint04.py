"""机上群の支持状態を部品まで確かめ、取手・引き鎖・ねじ軸と重ねた定規を接続。"""
import bpy,numpy as np,json
from math import cos,sin,pi,tau
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from desk_check import faces,coords
from frame04 import ROTATION,LOCATION
from islands04 import components
from sections import ROOT
from basis04 import dump

def child(sc,key):
    return next(o for o in sc.objects[key].children_recursive if o.type=='MESH')
def local(ob):
    return (coords(ob.data,ob.matrix_world)-np.array(LOCATION))@np.array(ROTATION.to_matrix())
def into(ob,v):
    mat=ob.matrix_world.inverted()
    q=np.array(ROTATION.to_matrix())
    return ((v@q.T+np.array(LOCATION))@np.array(mat.to_3x3()).T+np.array(mat.translation))

def ceramic(shot):
    sc=shot.sc
    h=child(sc,'WS_Tripo_Mug4K')
    b=sc.objects['Porcelain • lip 5.5 mm']
    for v in h.data.vertices:
        # 各足が厚さ5.5mmの胴に2.55mmほど入る。内壁まで貫かない。
        v.co.x-=.00381
    h.data.update()
    shot.office.update()
    import bmesh
    bt=bmesh.new()
    bt.from_mesh(b.data)
    # 取手が接する帯に支持ループを設け、胴を縦断する長く細い三角形を防ぐ。
    vertical=[e for e in bt.edges if abs(e.calc_length()-.083)<.0001]
    bmesh.ops.subdivide_edges(bt,edges=vertical,cuts=34,use_grid_fill=True)
    bmesh.ops.triangulate(bt,faces=bt.faces[:],quad_method='BEAUTY',ngon_method='EAR_CLIP')
    bt.to_mesh(b.data)
    bt.free()
    mod=b.modifiers.new('Kiln • welded grip','BOOLEAN')
    mod.operation='UNION'
    mod.solver='MANIFOLD'
    mod.object=h
    shot.office.update()
    baked=bpy.data.meshes.new_from_object(b.evaluated_get(shot.office.depsgraph))
    b.modifiers.clear()
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(baked)
    print('VERIFIED cast',len(bm.verts),len(bm.edges),len(bm.faces),sum(not e.is_manifold for e in bm.edges),flush=True)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.000024)
    bmesh.ops.triangulate(bm,faces=bm.faces[:])
    print('VERIFIED kiln',len(bm.verts),len(bm.edges),len(bm.faces),sum(not e.is_manifold for e in bm.edges),flush=True)
    bm.to_mesh(baked)
    bm.free()
    b.data=baked
    h.modifiers.clear()
    h.data=bpy.data.meshes.new('Original handle pivot')
    shot.office.update()
    p=local(b)
    t=faces(b.data)
    groups=components(p,t)
    edges=np.sort(np.stack([t.ravel(),np.roll(t,1,axis=1).ravel()],1),axis=1)
    _,count=np.unique(edges,axis=0,return_counts=True)
    result=dict(parts=len(groups),faces=len(t),loose=int((count!=2).sum()),chi=len(p)-len(count)+len(t))
    print('VERIFIED grip',result,flush=True)
    return result

def turn(shot,ref,name,xy,profile,material,n=48):
    verts=[]
    polys=[]
    for j,(h,r)in enumerate(profile):
        for i in range(n):
            verts.append(((xy[0]+r*cos(i*tau/n))*.001,(xy[1]+r*sin(i*tau/n))*.001,h*.001))
            a,b=j*n+i,j*n+(i+1)%n
            if j:polys.append((a-n,b-n,b,a))
    polys.extend([tuple(range(n-1,-1,-1)),tuple(range(len(verts)-n,len(verts)))])
    # 原型のローカル空間で精度を確保し、退避時に同じ親へ従属。
    new=bpy.data.meshes.new(name)
    mat=shot.study.room.matrix_world.inverted()@ref.matrix_world
    new.from_pydata([mat.inverted()@Vector(v)for v in verts],[],polys)
    new.materials.append(material)
    new.shade_smooth()
    ob=bpy.data.objects.new(name,new)
    shot.study.props.objects.link(ob)
    ob.parent=ref

def fixture(shot):
    sc=shot.sc
    ref=child(sc,'WS_Bankers_Lamp')
    p=local(ref)
    t=faces(ref.data)
    tree=BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
    anchor=(-672.4,669.96)
    cap=tree.ray_cast((-.6724,.66996,1.09),(0.,0.,1.))[0]
    print('VERIFIED canopy',cap,flush=True)
    top=cap.z*1000
    from opaline import spun
    mat=spun()
    profile=[(1082.75,1.15),(1084.91,1.12)]
    count=max(1,round((top-1086-17.)/5.72))
    step=(top-1085-17.)/count
    for i in range(count):
        z=1085.+i*step
        profile += [(z+t*step,r)for t,r in ((0.,1.05),(.19,1.08),(.29,1.75),(.48,2.21),(.61,2.21),(.79,1.76),(.89,1.04))]
    profile+=[(top-17.,1.02),(top-16.85,3.15),(top-16.4,3.65),(top-15.3,3.65),
              (top-14.9,3.34),(top-13.5,3.72),(top-12.,5.58),(top-10.3,6.26),
              (top-6.3,6.26),(top-5.9,5.83),(top-5.4,6.28),(top-4.4,6.36),
              (top-3.7,6.86),(top-3.,7.97),(top-2.4,8.34),(top-1.7,8.34),
              (top-1.1,6.14),(top-.4,4.82),(top+.54,3.24)]
    turn(shot,ref,'Pull • return spring',anchor,profile,mat)
    comp=child(sc,'WS_Tripo_DraftingCompass')
    turn(shot,comp,'Axle • drafting compass',(-804.68,246.25),[(785.4,1.48),(785.7,1.65),(798.45,1.65),(798.74,1.48)],mat)

def stack(shot):
    square=child(shot.sc,'WS_Tripo_SetSquares')
    p=local(square)
    t=faces(square.data)
    (a,_),(v,_)=components(p,t)
    q=(p[v]-[0.,0.,.78])*1000
    for row in json.loads((ROOT/'walnut07/squareseat.json').read_text()):
        c=np.array(row['origin'])
        q=(q-c)@np.asarray(row['rotation']).T+c+row['shift']
    mat=shot.study.room.matrix_world.inverted()@square.matrix_world
    inv=mat.inverted()
    xyz=(q/1000+[0.,0.,.78])@np.array(inv.to_3x3()).T+np.array(inv.translation)
    for k,x in zip(np.flatnonzero(v),xyz):square.data.vertices[int(k)].co=x
    square.data.update()

def fasten(shot,folder):
    from straightedge import install
    install(shot)
    result=ceramic(shot)
    fixture(shot)
    stack(shot)
    if getattr(shot,'instrument',True):
        from compass04 import compass
        compass(shot)
    shot.office.update()
    dump(folder/'kiln.json',result)
