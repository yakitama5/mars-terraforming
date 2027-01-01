"""Tripoのリグ派生の骨と頂点ウェイトのみを8Kの形状へ移す。"""
import bpy
import bmesh
import math
from mathutils import Matrix, Vector
import numpy as np
import hull
from people.measure import source
from people.source import body
from clock9 import sha,check

RIG={
    'navigator':'59c46b16e0248f0703673541327e74771d7e00d004f37b92d8ca63a026bafd25',
}

SIDE={'R':'Right','L':'Left'}
DIGITS={'thumb':'Thumb','index':'Index','middle':'Middle','ring':'Ring','little':'Pinky'}


def cut(actor,rest,trim,height):
    """袖の中で手首を開き、つかむ小道具に合わせて作り込んだ手を接続する。"""
    if not trim:return {}
    a=hull.points(actor)
    keep=np.ones(len(a),bool)
    report={}
    for side in trim:
        start=rest[SIDE[side]+'Hand'].translation
        wrist=start-rest[SIDE[side]+'ForeArm'].translation
        unit=np.array(wrist.normalized())
        delta=a-np.array(start)
        along=delta@unit
        dist=np.linalg.norm(delta-along[:,None]*unit,axis=1)
        gap=(.004 if height>1.74 else .0015)*height/1.76
        mask=(dist<.142)&(along>gap)&(along<.247)
        keep&=~mask
        edge=np.flatnonzero((abs(along-gap)<.005)&(dist<.109))
        check(mask.sum()>150 and len(edge),"袖口の切り分け")
        report[side]=dict(distance=gap,count=int(mask.sum()),
                          radius_mm=np.round(np.percentile(dist[edge],[5,50,95])*1000,2).tolist())
    bm=bmesh.new()
    bm.from_mesh(actor.data)
    for side in trim:
        base=rest[SIDE[side]+'Hand'].translation
        direction=(base-rest[SIDE[side]+'ForeArm'].translation).normalized()
        gap=report[side]["distance"]
        plane=base+gap*direction
        nearby=[f for f in bm.faces if (f.verts[0].co-base).length<.172]
        edges=set(e for f in nearby for e in f.edges)
        verts=set(v for e in edges for v in e.verts)
        bmesh.ops.bisect_plane(bm,geom=nearby+list(edges)+list(verts),
                               plane_co=plane,plane_no=direction,dist=.000001)
        remove=[]
        for v in bm.verts:
            delta=v.co-base
            along=delta.dot(direction)
            if gap+.000009<along<.247 and (delta-along*direction).length<.142:remove.append(v)
        bmesh.ops.delete(bm,geom=remove,context="VERTS")
    bm.to_mesh(actor.data)
    bm.free()
    actor.data.update()
    return report


def bind(person,height,root,trim):
    actor=body(person,height)
    src=source(person,True)
    if person=='astronomer':
        from people.scholar import ARMATURE
        RIG[person]=ARMATURE
    check(sha(src)==RIG[person],f'{person} リグ原本の照合')
    before=set(bpy.data.objects)
    bpy.ops.wm.fbx_import(filepath=str(src),use_anim=False)
    bpy.context.view_layer.update()
    sc=bpy.context.scene
    sc.render.fps,sc.render.fps_base=30,1.
    objects=[o for o in bpy.data.objects if o not in before]
    arm,=[o for o in objects if o.type=="ARMATURE"]
    mesh,=[o for o in objects if o.type=="MESH"]
    pos=(np.array(mesh.matrix_world)[:3,:3]@hull.points(mesh).T).T+np.array(mesh.matrix_world)[:3,3]
    origin=(pos.max(0)+pos.min(0))*.5
    origin[2]=pos[:,2].min()
    A=(Matrix.Scale(height/float(np.ptp(pos[:,2])),4)
       @Matrix.Rotation(-math.pi/2,4,'Z')@Matrix.Translation(-Vector(origin)))
    m=A@mesh.matrix_world
    b=A@arm.matrix_world
    mesh.modifiers.clear()
    mesh.parent=None
    mesh.matrix_world=Matrix.Identity(4)
    mesh.data.transform(m)
    arm.parent=None
    arm.matrix_world=Matrix.Identity(4)
    arm.data.transform(b)
    arm.name="Body • "+person
    arm.animation_data_clear()
    for bone in arm.data.bones:
        label=bone.name.split(':')[-1]
        group=mesh.vertex_groups.get(bone.name)
        if group:group.name=label
        bone.name=label
    for bone in arm.pose.bones:
        bone.matrix_basis=Matrix.Identity(4)
        bone.rotation_mode='QUATERNION'
    rest={b.name:b.matrix_local.copy() for b in arm.data.bones}
    report=cut(actor,rest,trim,height)

    # 最近接の三角形内で重心補間する。粗い派生のマテリアルも法線も移さない。
    bpy.ops.object.select_all(action='DESELECT')
    mesh.select_set(True)
    actor.select_set(True)
    bpy.context.view_layer.objects.active=mesh
    bpy.context.view_layer.update()
    result=bpy.ops.object.data_transfer(data_type='VGROUP_WEIGHTS',vert_mapping='POLYINTERP_NEAREST',
                use_create=True,layers_select_src='ALL',layers_select_dst='NAME',mix_mode='REPLACE')
    check(result=={'FINISHED'} and len(actor.vertex_groups)>=18,'頂点グループの補間')
    check(all(len(v.groups) for v in actor.data.vertices),'頂点ウェイトの欠落')
    hem(actor,rest,trim,person)
    for ob in objects:
        if ob!=arm:bpy.data.objects.remove(ob,do_unlink=True)
    arm.parent=actor.parent=root
    deform=actor.modifiers.new("Costume • dual quaternion",'ARMATURE')
    deform.object=arm
    deform.use_deform_preserve_volume=True
    bpy.context.view_layer.objects.active=actor
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.update()
    report.update(vertices=len(actor.data.vertices),bones=len(rest),groups=len(actor.vertex_groups))
    return actor,arm,rest,report



def skirt(actor,bm,weights,trim):
    """手元を別に作る衣装。もとの指が腿やローブの裾を引かないようにする。"""
    labels={g.index:g.name for g in actor.vertex_groups}
    lower={k for k,n in labels.items() if n=='Hips' or n.endswith(('Leg','Foot','ToeBase','ToeEnd'))}
    sides=tuple(SIDE[side]+'Hand' for side in trim)
    digit={k:actor.vertex_groups[n.split('Hand')[0]+'ForeArm'].index
           for k,n in labels.items() if n.startswith(sides) and n not in sides}
    hands={k for k,n in labels.items() if n.startswith(sides)}
    hem_count=cuff_count=0
    for vertex in bm.verts:
        value=vertex[weights]
        active=set(value.keys())
        if not active&hands:
            continue
        if any(value[k]>0. for k in active&lower):
            # 衣装の左右と脚の曲がりは、8Kの頂点に補間した比率を保つ。
            total=sum(w for k,w in value.items() if k not in hands)
            check(total>.5,'脚を主とする裾のウェイト')
            for k in active&hands:
                del value[k]
            for k in active-hands:
                value[k]/=total
            hem_count+=1
        elif active&digit.keys():
            # 旧モデルの指と距離の近かった袖。残った小さな影響を同じ側の前腕へ。
            for k in sorted(active&digit.keys()):
                joint=digit[k]
                value[joint]=value.get(joint,0.)+value[k]
                del value[k]
            cuff_count+=1
    actor['skirt_points']=hem_count
    actor['sleeve_points']=cuff_count


def hem(actor,rest,trim,person):
    """袖底を折り返してシャツの口へつなぐ。親指側の皮膚を二重に残さない。"""
    if not trim:return
    import stage as s
    from math import atan2,cos,sin
    m=actor.data
    mat,bs,p=s.pigment("Sleeves • flax",rough=.678)
    dye=s.noise(mat,p,536.,4.,.647,.364)
    nap=s.noise(mat,p,1648.,4.,.587,.211)
    rgb=s.ramp(mat,dye,[(.211,(.141,.083,.037)),(.51,(.347,.247,.161)),(.73,(.539,.448,.314))])
    s.feed(mat,bs,'Base Color',rgb)
    s.bump(mat,bs,nap,.000174,.482)
    m.materials.append(mat)
    bm=bmesh.new()
    bm.from_mesh(m)
    weights=bm.verts.layers.deform.verify()
    for side in trim:
        fore=SIDE[side]+'ForeArm'
        group=actor.vertex_groups[fore].index
        wrist=rest[SIDE[side]+'Hand'].translation
        up=(wrist-rest[fore].translation).normalized()
        left=up.orthogonal().normalized()
        top=up.cross(left)
        edges=[e for e in bm.edges if e.is_boundary and
               all((v.co-wrist).length<.132 for v in e.verts)]
        check(len(edges)>4,'袖口の断面')
        ends=set(v for e in edges for v in e.verts)
        def weight(v):
            a=v[weights]
            a.clear()
            a[group]=1.
        for v in bm.verts:
            d=v.co-wrist
            if d.length<.103 and d.dot(up)>-.061:weight(v)
        rings={}
        for v in ends:
            diff=v.co-wrist
            direction=(diff-diff.dot(up)*up).normalized()
            angle=atan2(direction.dot(top),direction.dot(left))
            wobble=cos(3.*angle+.324)+.415*sin(7.*angle)
            # 袖の厚みを取り、少しだけしわの入った綿シャツがのぞく。
            # 細かい三角形の断端を同一の袖面へそろえ、端の上で布の薄さを残す。
            offset=diff-diff.dot(up)*up
            desired=.055 if person=='navigator' else .063
            v.co=wrist+direction*(desired+.48*(offset.length-desired))+up*(.0032+.0007*wobble)
            rings[v]=[v]
            for r,z in ((.049,.0014),(.044,.0021),(.0415,.0057),(.0397,.0098),(.0383,.0106),
                        (.034,.011),(.032,.008),(.0308,.001),(.031,-.026)):
                d=direction*(r+.00115*wobble)
                vert=bm.verts.new(wrist+d+up*(z+.00081*sin(4.*angle)))
                weight(vert)
                rings[v].append(vert)
        for e in edges:
            loop=e.link_loops[0]
            row=rings[loop.link_loop_next.vert]
            other=rings[loop.vert]
            for i in range(len(row)-1):
                face=bm.faces.new((row[i],other[i],other[i+1],row[i+1]))
                face.smooth=True
                face.material_index=len(m.materials)-1
    skirt(actor,bm,weights,trim)
    bm.to_mesh(m)
    bm.free()
    m.update()
