"""消灯しても外板と座面のつながりが読める、乳白色の灯具と防振パッキン。"""
import math
import bpy
from mathutils import Vector
from lathe07 import lathe,volume
import numpy as np


def finish(name,rgb,metal,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    node=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    node.inputs['Base Color'].default_value=(*rgb,1.)
    node.inputs['Roughness'].default_value=rough
    node.inputs['Metallic'].default_value=metal
    node.inputs['Coat Weight'].default_value=.08
    return m


def housing(r):
    # 取付面は外板の起伏に沿って取り付けるシール。段の両側に面取りを施す。
    p=[(0,-.099,2),(.148,-.099,2),(.152,-.098,2),(.153,-.094,2),(.153,-.068,2),
       (.152,-.067,1),(.156,-.066,1),(.158,-.064,1),(.158,-.058,1),
       (.157,-.056,1),(.154,-.055,1),(.141,-.055,1),(.139,-.054,1),
       (.136,-.051,1),(.134,-.047,1),(.134,-.043,2),(.134,-.039,2),
       (.135,-.038,1),(.138,-.037,1),(.139,-.035,1),(.139,-.028,1),
       (.138,-.026,1),(.135,-.024,1),(.127,-.024,2),(.124,-.023,2),
       (.123,-.019,2),(.122,-.018,2),(.120,-.018,2)]
    a=math.asin(-.018/r)
    for j in range(42):
        q=a+(math.pi/2-a)*j/42.
        p.append((r*math.cos(q),r*math.sin(q),0))
    return [*p,(0.,r,0)]


def seal(v,ob,body):
    # 円周を128点で切削。辺の途中の外板の谷にもパッキンを圧着する。
    a=body.matrix_world.inverted()@ob.matrix_world
    b=a.inverted()
    down=a.to_3x3()@Vector((0.,0.,-1.))
    def height(x,y):
        ok,pt,_,_=body.ray_cast(a@Vector((x,y,.38)),down)
        assert ok
        return (b@pt).z
    outer=[]
    for k,(x,y,z)in enumerate(v):
        if z>-.094:continue
        h=height(x,y)
        assert -.113<h<-.068,(k,x,y,h)
        v[k]=(x,y,h-(.0015 if z==-.094 else .0028 if z==-.098 else .004))
        if z==-.094:outer.append(k)
    assert len(outer)==128
    depth=[]
    for refine in (True,False):
        for i,j in zip(outer,outer[1:]+outer[:1]):
            row=[]
            for t in np.arange(8)/8.:
                x,y,z=(1.-t)*np.array(v[i])+t*np.array(v[j])
                row.append(float(1000*(height(x,y)-z)))
            if not refine:depth.extend(row)
            elif min(row)<.5:
                for k in (i,j):
                    x,y,z=v[k]
                    v[k]=(x,y,z+min(0.,min(row)-.5)*.001)
    assert min(depth)>.49,min(depth)
    return dict(samples=len(depth),contact_mm=[min(depth),max(depth)])


def opal(tree,p):
    # 乳白カバーの奥の光源を見込める中心と、厚い縁を通る斜めの光に差を付ける。
    # 船に落ちる光と外板への映り込みは同じ強度。発光のキーには触れない。
    socket=p.inputs['Emission Color']
    assert not socket.is_linked
    tint=tuple(socket.default_value)
    def node(name):
        return tree.nodes.new('ShaderNode'+name)
    connect=tree.links.new
    geo=node('NewGeometry')
    dot=node('VectorMath')
    dot.operation='DOT_PRODUCT'
    connect(geo.outputs['Incoming'],dot.inputs[0])
    connect(geo.outputs['Normal'],dot.inputs[1])
    def curve(operation,s,a):
        n=node('Math')
        n.operation=operation
        n.inputs[1].default_value=a
        connect(s,n.inputs[0])
        return n.outputs[0]
    angle=curve('MAXIMUM',dot.outputs['Value'],0.)
    central=curve('POWER',angle,3.4)
    ratio=curve('ADD',curve('MULTIPLY',central,.126),.009)
    mixed=node('MixRGB')
    mixed.blend_type='MULTIPLY'
    mixed.inputs[1].default_value=tint
    connect(node('LightPath').outputs['Is Camera Ray'],mixed.inputs[0])
    connect(ratio,mixed.inputs[2])
    connect(mixed.outputs[0],socket)
    return dict(center=.135,edge=.009,power=3.4,tint=tint)


def fit(ob,body):
    raw=ob.data
    m=ob.active_material
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    old=p.inputs['Emission Strength']
    radius=max(v.co.length for v in raw.vertices)
    assert len(raw.vertices)==86 and abs(radius-.12)<.0001
    v,f,t=lathe(housing(radius),128)
    seat=seal(v,ob,body)
    mesh=bpy.data.meshes.new('Opal cover | shoulder and gasket')
    mesh.from_pydata(v,[],f)
    mesh.materials.append(m)
    mesh.materials.append(finish('Clamp | machined alloy',(.263,.243,.217),.782,.331))
    mesh.materials.append(finish('Seal | fluorocarbon',(.025,.026,.032),.186,.58))
    mesh.polygons.foreach_set('material_index',np.array(t,dtype='i'))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(t),dtype='?'))
    mesh.update()
    assert not mesh.validate()
    # 発光は既存のノードと入力を維持。外筒の色は消灯時の拡散反射と反射膜のみで作る。
    p.inputs['Base Color'].default_value=(.414,.456,.494,1.)
    p.inputs['Coat Weight'].default_value=.38
    p.inputs['Coat Roughness'].default_value=.126
    p.inputs['IOR'].default_value=1.49
    p.inputs['Roughness'].default_value=.272
    p.inputs['Metallic'].default_value=.012
    transmission=opal(m.node_tree,p)
    ob.data=mesh
    assert ob.active_material==m and old==p.inputs['Emission Strength']
    dome=np.asarray([v[i]for face,j in zip(f,t) if j==0 for i in face])
    err=float(np.max(abs(np.linalg.norm(dome,axis=1)-radius)))
    assert err<1.e-7
    return dict(original=len(raw.vertices),vertices=len(v),faces=len(f),arc=128,lens=42,
                radius=radius,error=err,material=m.name,volume_m3=volume(v,f),
                seal=seat,rim=-.068,extents=[min(q[2] for q in v),radius],transmission=transmission)
