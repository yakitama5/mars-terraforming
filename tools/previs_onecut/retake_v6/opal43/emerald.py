"""支給の二重ガラスに留まる磨き目、青の吸収差、被せガラスの透けを実寸で定着。"""
import numpy as np
import glassmap,shadeJ
from materials import Shader
from workshop import drive
from finish29 import layer,bump,blend,attribute

def install(shot):
    sc=shot.sc
    lamp=sc.objects['WS_Bankers_Lamp']
    ob=next(o for o in lamp.children_recursive if o.type=='MESH' and any(m and m.name.startswith('Rolled emerald')for m in o.data.materials))
    m=next(m for m in ob.data.materials if m and m.name.startswith('Rolled emerald'))
    mesh=ob.data
    xyz=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',xyz.ravel())
    matrix=np.array(shot.study.room.matrix_world.inverted()@ob.matrix_world)
    q=glassmap.local(xyz@matrix[:3,:3].T+matrix[:3,3])
    # ガラス長軸からの高さ。傾いた巻き縁にアニメーション中も追従させる。
    q[:,2]+=4.16974-q[:,:2]@shadeJ.TILT
    attr=mesh.attributes.new('Glass coordinates','FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',q.astype('f').ravel())
    mesh.update()
    s=Shader(m.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED' and n.inputs['Transmission Weight'].is_linked)
    milk=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED' and n!=p)
    vol=next(n for n in s.tree.nodes if n.type=='VOLUME_ABSORPTION')
    uv=attribute(s,'Glass coordinates').outputs['Vector']
    roll=attribute(s,'Rolled edge').outputs['Fac']
    z=s.node('SeparateXYZ',uv).outputs[2]
    # 研磨むらを残した裾は広く曇らせる。頂部には窓の反射が流れる。
    hem=s.range(z,9.,54.,1.,0.)
    body=layer(s,s.vec('MULTIPLY',uv,(.50,1.,1.77)),.021,2.,7.)
    seam=layer(s,s.vec('MULTIPLY',uv,(.075,.23,1.)),.132,2.,15.)
    mottled=layer(s,s.vec('MULTIPLY',uv,(.56,1.,.64)),.033,3.,3.)
    polish=s.add(s.mul(.53,body),s.mul(.47,seam))
    rough=blend(s,hem,s.range(polish,.234,.819,.052,.142),s.range(polish,.26,.763,.169,.273))
    # 反射由来の三角形をぼかす一方、肉厚の縁で緑層と被せ層を分ける。
    normal=bump(s,drive(p,'Normal'),s.add(s.mul(.57,body),s.mul(.43,seam)),.000406)
    s.set(p,Normal=normal,Roughness=s.add(rough,s.mul(.071,roll)))
    # 同じ光路長でも古い緑ガラスの酸化物濃度は一様でない。乳白の内側は暖色を維持。
    tint=s.range(mottled,.226,.787)
    # Cycles 5.3.1の体積最適化がMixNodeで止まるため、同じ両端をベクトル加算で補間する。
    absorption=s.plus((.033,.736,.382),s.scale((.026,.108,.099),tint))
    stripe=s.add(s.mul(.73,body),s.mul(.27,seam))
    density=s.add(s.range(stripe,.26,.79,739.,1074.),s.mul(119.,roll))
    s.set(vol,Color=absorption,Density=density)
    prior=drive(milk,'Emission Strength')
    s.set(milk,Emission_Strength=s.mul(prior,s.range(mottled,.204,.752,1.086,.924)),
          Roughness=s.range(body,.218,.783,.36,.49))
    assert p.inputs['Emission Strength'].default_value==0. and not p.inputs['Emission Strength'].is_linked
    assert not any(not l.is_valid for l in s.tree.links)
    m.node_tree.update_tag()
    shot.office.update()
    report=dict(name=ob.name,coordinates=len(q),density=[739.,1074.],edge=119.,wall_mm=shadeJ.G)
    print('VERIFIED opal43',report,flush=True)
    return report
