"""原型の部品と灯具軸を引き継ぐI06j用の取り付け。照明の登録順は従来通り。"""
import bpy,bmesh
from mathutils import Vector
from math import sin,cos,radians
from basis04 import dump
from opaline import spun,shade,socket
import shadeJ as profile
import numpy as np

def room(pts):
    c,s=cos(radians(38)),sin(radians(38))
    return .001*(pts@np.array([[s,c,0.],[c,-s,0.],[0.,0.,1.]]))+[-.718,.62,1.057]

def glass():
    mat=shade('Milk glass')
    # 縁の自発光は廃止。緑色は乳白層と球からの光・フレネル反射・体積による吸収で出す。
    outer,=[n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED' and n.inputs['Transmission Weight'].is_linked]
    emission=outer.inputs['Emission Strength']
    for link in list(emission.links):mat.node_tree.links.remove(link)
    emission.default_value=0.
    return mat

def build(shot,obj,parts,mats):
    # 旧メッシュのローカル系へ戻し、退避を含め親行列には触れない。
    mesh=bpy.data.meshes.new(obj.name+' • loft')
    xform=obj.matrix_world.inverted()@shot.study.room.matrix_world
    points=room(np.vstack([m.points for m in parts]))@np.array(xform.to_3x3()).T+np.array(xform.translation)
    faces=[]
    slots=[]
    offset=0
    for m,i in zip(parts,range(len(mats))):
        faces.extend(tuple(k+offset for k in f) for f in m.faces)
        slots.extend([i]*len(m.faces))
        offset+=len(m.points)
    mesh.from_pydata(points.tolist(),[],faces)
    for mat in mats:mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',np.array(slots,'i'))
    for key,values in zip(('Milk glass','Rolled edge','Ridge polish'),np.vstack([m.fields for m in parts]).T):
        field=mesh.attributes.new(key,'FLOAT','POINT')
        field.data.foreach_set('value',np.ascontiguousarray(values,'f'))
    bm=bmesh.new()
    bm.from_mesh(mesh)
    assert all(e.is_manifold for e in bm.edges)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bm.normal_update()
    if xform.to_3x3().determinant()<0:bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
    for f in bm.faces:f.smooth=True
    for e in bm.edges:
        assert e.is_contiguous
        if e.calc_face_angle()>.73:e.smooth=False
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj.data=mesh

def install(shot,folder):
    sc=shot.sc
    ob=next(o for o in sc.objects['WS_Bankers_Lamp'].children_recursive if o.type=='MESH')
    ob.visible_glossy=True
    ob.visible_diffuse=True
    metal=spun()
    shell,theta=profile.canopy()
    body=profile.base()
    flange=profile.mount(theta)
    pull=profile.pull()
    ring=bpy.data.objects.new('Pivot • 45.92 mm',bpy.data.meshes.new('Bearing'))
    shot.study.props.objects.link(ring)
    ring.parent=shot.study.room
    shot.office.update()
    build(shot,ob,[body,shell],[metal,glass()])
    build(shot,ring,[flange],[metal])
    build(shot,sc.objects['Pull • return spring'],[pull],[metal])
    socket(shot,metal)
    if getattr(shot,'instrument',True):
        from compass04 import connect
        connect(shot)
        from ferrule import collar
        collar(shot)
    source=bpy.data.lights.new('Window strip','AREA')
    source.shape='RECTANGLE'
    source.size=.125
    source.size_y=.674
    source.color=(.54,.715,1.)
    source.diffuse_factor=.0
    source.specular_factor=1.
    obj=bpy.data.objects.new(source.name,source)
    shot.study.set.objects.link(obj)
    obj.parent=shot.study.room
    obj.location=(-.097,1.565,1.646)
    obj.rotation_euler=(Vector((-.703,.611,1.096))-obj.location).to_track_quat('-Z','Y').to_euler()
    obj.visible_camera=False
    receivers=bpy.data.collections.new('Glass and brass')
    receivers.objects.link(ob)
    obj.light_linking.receiver_collection=receivers
    shot.study.lamps[obj.name]=(obj,1.913)
    info=dict(closure=dict(after=0,junctions=0),brass=len(body.faces),glass=len(shell.faces),
        opal=int((shell.fields[:,0]>.5).sum()),density=852.,glass_ior=1.517,colour=[.042,.813,.443],
        window=[source.size,source.size_y],edge_emission=0.,shell_rings=profile.LAT+18,radial=profile.N)
    dump(folder/'lamp.json',info)
    print('VERIFIED lamp J',info,flush=True)
