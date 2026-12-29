"""発射台の支持脚に固定した配管。共通の鋳型、取付具、8K塗装と材質ごとの表面。"""
import hashlib
from pathlib import Path
import math
import numpy as np
import bpy,bmesh
from mathutils import Vector, Matrix
from ignition26 import check_bay as asset
from materials import Shader,material

def identity():
    return dict(fbx=asset.PIN,loader=hashlib.sha256(Path(asset.__file__).read_bytes()).hexdigest(),
                base='01a2b9fb-7655-70b7-9956-c4fcc36f30d7',export='01a2b9fe-1970-778b-8621-77a173acb191')

def trim(obj):
    # 未接続のパイプ（4,141点）と、アトラス外の孤立した2片は加工時に取り外す。
    m=bmesh.new()
    m.from_mesh(obj.data)
    seen=set()
    components=[]
    for v in m.verts:
        if v.index in seen:continue
        seen.add(v.index)
        todo=[v]
        group=[]
        while todo:
            w=todo.pop()
            group.append(w)
            for e in w.link_edges:
                r=e.other_vert(w)
                if r.index not in seen:
                    todo.append(r)
                    seen.add(r.index)
        components.append(group)
    components.sort(key=len,reverse=True)
    sizes=[len(c) for c in components]
    assert sizes==[118401,4141,5,4],sizes
    bmesh.ops.delete(m,geom=sum(components[1:],[]),context='VERTS')
    m.to_mesh(obj.data)
    m.free()
    return sizes

def finish(pic,mat):
    assert list(pic.image.size)==[8192,8192] and pic.image.packed_file
    # 押え金物と同じ台に付く部品。色はUV画像を使い、各材質の粗さ・研磨・地金は別々に組む。
    mat.name='Steel manifold | satin pipes, black enamel and brass'
    s=Shader(mat.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    rgb=pic.outputs['Color']
    pos=s.node('TexCoord').outputs['Generated']
    x,y,z=s.node('SeparateXYZ',pos).outputs[:3]
    grey=s.node('RGBToBW',rgb).outputs[0]
    # 管中央と両端の継手を分ける。JPEGの極細な境界は緩い遷移にする。
    exposed=s.range(grey,.071,.356)
    barrel=s.mul(exposed,s.mul(s.range(z,.274,.347),s.range(z,.638,.708,1.,0.)))
    brass=s.mul(exposed,s.add(1.,s.mul(-1.,barrel)))
    wear=s.noise(s.vec('MULTIPLY',pos,(1.12,1.07,.46)),12.1,4,.698,.247)
    iron=s.noise(s.vec('MULTIPLY',pos,(.736,1.34,1.11)),73.8,3,.643,.196)
    track=s.noise(s.vec('MULTIPLY',pos,(.774,2.68,.056)),163.,2,.673,.24)
    paint=s.noise(pos,231.,3,.584,.19)
    polish=s.mul(s.range(wear,.341,.579),s.range(iron,.394,.622))
    lip=s.range(s.node('NewGeometry').outputs['Pointiness'],.504,.532)
    chip=s.mul(s.mul(lip,polish),s.add(1.,s.mul(-1.,exposed)))
    # 取付板の黒鉛色塗装には薄い青みを残す。谷に残る油の縁にだけ艶を出す。
    shade=s.vec('MULTIPLY',rgb,(.619,.728,.863))
    shade=s.mix(chip,shade,(.292,.261,.224))
    shade=s.mix(barrel,shade,s.scale((.706,.731,.779),grey))
    shade=s.mix(brass,shade,s.vec('MULTIPLY',rgb,(.888,.741,.472)))
    oxide=s.mul(s.range(wear,.256,.436,1.,.0),s.range(iron,.196,.446,1.,.0))
    shade=s.mix(s.mul(.455,oxide),shade,(.064,.034,.017))
    metal=s.add(.252,s.mul(.711,s.calc('MAXIMUM',exposed,chip)))
    rough=s.add(.475,s.mul(.188,wear))
    rough=s.mix(exposed,rough,s.add(.188,s.mul(.316,iron)))
    rough=s.mix(barrel,rough,s.add(.167,s.mul(.251,track)))
    s.set(p,Base_Color=shade,Metallic=metal,Roughness=rough,Coat_Weight=s.mul(.161,oxide))
    h=s.add(s.mul(oxide,.14),s.add(s.mul(.628,paint),s.mul(.248,s.mul(barrel,track))))
    bump=s.node('Bump')
    s.set(bump,Strength=.214,Distance=.00071,Height=h)
    s.set(p,Normal=bump.outputs[0])
    return len(s.tree.nodes)

def metal():
    m,s,out=material('Tempered channel | ground handling')
    p=s.node('BsdfPrincipled')
    c=s.node('TexCoord').outputs['Object']
    n=s.noise(c,14.4,4,.721,.185)
    r=s.noise(c,142.1,2,.527,.211)
    s.set(p,Base_Color=s.mix(s.range(n,.371,.534),(.049,.033,.024),(.241,.252,.274)),
           Roughness=s.range(r,.311,.771,.261,.542),Metallic=.784)
    s.out(out,'Surface',p.outputs[0])
    return m

def casting(collection):
    # X は法線、Z は上方。左右の当金・二つの桟・六角の取付ボルトを剛体に固定。
    bm=bmesh.new()
    def rect(at,dimensions):
        mat=Matrix.Translation(Vector(at))@Matrix.Diagonal(Vector((*dimensions,1.)))
        bmesh.ops.create_cube(bm,size=1.,matrix=mat)
    def hexagon(at,r,h,n):
        mat=Matrix.Translation(Vector(at))@Matrix.Rotation(math.pi/2,4,'Y')
        bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=n,radius1=r,radius2=r,depth=h,matrix=mat)
    for sign in [-1,1]:
        rect((10.199,sign*.382,1.713),(.406,.098,1.684))
        rect((10.395,0.,1.715+sign*.702),(.104,1.515,.134))
        for y in (-.701,.701):
            hexagon((10.459,y,1.715+sign*.702),.049,.032,18)
            hexagon((10.501,y,1.715+sign*.702),.036,.069,6)
    bmesh.ops.bevel(bm,geom=list(bm.edges),offset=.0056,segments=3,profile=.52,affect='EDGES')
    bm.normal_update()
    mesh=bpy.data.meshes.new('Backing rails')
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(metal())
    ob=bpy.data.objects.new(mesh.name,mesh)
    collection.objects.link(ob)
    return ob

def triangles(mesh):
    mesh.calc_loop_triangles()
    p=np.empty((len(mesh.vertices),3),'f')
    t=np.empty((len(mesh.loop_triangles),3),'i')
    mesh.vertices.foreach_get('co',p.ravel())
    mesh.loop_triangles.foreach_get('vertices',t.ravel())
    return p[t]

def mount(shot,folder):
    o,tex,added=asset.acquire()
    bpy.context.view_layer.update()
    mat=o.active_material
    n=finish(tex,mat)
    sizes=trim(o)
    transform=Matrix.Translation(Vector((10.618,0.,.884)))@Matrix.Diagonal(Vector((1.095,1.473,1.692,1.)))
    o.data.transform(transform@o.matrix_world)
    o.parent=None
    o.matrix_world=Matrix.Identity(4)
    o.data.update()
    for a in added-{o}:bpy.data.objects.remove(a,do_unlink=True)
    for old in list(o.users_collection):old.objects.unlink(o)
    cluster=bpy.data.collections.new('Manifold | grounded bracket assembly')
    cluster.objects.link(o)
    feet=casting(cluster)
    models=[]
    t=np.concatenate([triangles(o.data),triangles(feet.data)])
    sites=[]
    # 半径10.4m、内側の機構には触れない。4台に同一ロットの配管を使う。
    for j in range(4):
        yaw=(j+.5)*math.pi*.5
        inst=bpy.data.objects.new(f'Manifold anchor {j}',None)
        inst.instance_type='COLLECTION'
        inst.instance_collection=cluster
        shot.sc.collection.objects.link(inst)
        inst.parent=shot.cape.root
        inst.rotation_euler.z=yaw
        rot=np.asarray(Matrix.Rotation(yaw,3,'Z'),dtype='f')
        models.append(t@rot.T)
        sites.append(inst.name)
    shot.dawn.update()
    data=np.concatenate(models).astype('f')
    assert data[:,:,2].min()>.7 and data[:,:,2].max()<2.69
    path=folder/'manifolds.npy'
    if path.exists():assert np.array_equal(np.load(path),data)
    else:np.save(path,data)
    info=dict(verified_assets={asset.FILE.name:asset.PIN},embedded=list(tex.image.size),
         brackets=sites,components=sizes,removed=sum(sizes[1:]),per_unit=len(t),
         geometry=hashlib.sha256(data.tobytes()).hexdigest(),nodes=n)
    return info
