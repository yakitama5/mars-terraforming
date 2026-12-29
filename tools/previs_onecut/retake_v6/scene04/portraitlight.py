"""窓側の髪・肩に青みを残し、素肌と爪を部位ごとに描き分ける。"""
from math import radians
from mathutils import Vector
import bpy
import numpy as np
from designer_source import RIG,BODY
from materials import Shader
from workshop import drive

def zones(sc,s):
    body=sc.objects[BODY]
    rig=sc.objects[RIG]
    mesh=body.data
    groups=[g.name for g in body.vertex_groups]
    names=np.array([groups[max(v.groups,key=lambda g:g.weight).group]if v.groups else ''for v in mesh.vertices])
    # 原型のローカル姿勢のまま測る。左右で指の屈曲軸が逆。
    m=np.array(rig.matrix_world.inverted()@body.matrix_world)
    verts=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',verts.ravel())
    pts=np.c_[verts,np.ones(len(verts))]@m.T
    nails=np.tile(np.array([0.,-4.,-2.],'f'),(len(verts),1))
    flush=np.zeros(len(verts),'f')
    for side,d in [('L',1),('R',-1)]:
        for digit in ['Index','Mid','Ring','Pinky','Thumb']:
            tag=side+'_'+digit
            for n in range(1,4):
                key=tag+str(n)
                ix=np.where(names==key)[0]
                if len(ix)<4:continue
                space=np.array(rig.data.bones[key].matrix_local.inverted())
                x,y,z=(pts[ix]@space.T)[:,:3].T
                longitudinal=y/max(1e-6,y.max())
                flush[ix]=np.maximum(np.exp(-(longitudinal/.39)**2),.16)
                if n!=3:continue
                u=(x-x.mean())/max(1e-5,np.ptp(x)*.38)
                v=(longitudinal-.636)/.412
                radial=(z-z.mean())*d/max(1e-5,np.ptp(z)*.5)
                nails[ix]=np.column_stack([u,v,radial])
                flush[ix]=.69+.29*longitudinal
        fore=np.flatnonzero(names==side+'_Forearm')
        mat=np.array(rig.data.bones[side+'_Forearm'].matrix_local.inverted())
        y=(pts[fore]@mat.T)[:,1]
        flush[fore]=.56*np.exp(-((y/max(y.max(),.001))/.28)**2)
    attr=mesh.attributes.new('Cuticle','FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',nails.ravel())
    red=mesh.attributes.new('Knuckles','FLOAT','POINT')
    red.data.foreach_set('value',flush)
    pulse=s.node('Attribute',attribute_name=red.name).outputs['Fac']
    u,v,z=s.node('SeparateXYZ',s.node('Attribute',attribute_name=attr.name).outputs['Vector']).outputs[:3]
    bed=s.range(s.add(s.mul(u,u),s.mul(v,v)),.49,1.,1.,0.)
    plate=s.mul(bed,s.range(z,.21,.6))
    # 先端の遊離縁と甘皮の色は別。爪甲の縦筋は指ごとの局所座標に固定する。
    lip=s.mul(plate,s.range(v,.515,.761))
    edge=s.range(s.add(s.mul(u,u),s.mul(v,v)),.53,.92)
    ridge=s.noise(s.node('CombineXYZ',s.mul(17.,u),v,z).outputs[0],2.5,3,.48)
    return pulse,plate,lip,s.mul(edge,plate),ridge

def texture(sc):
    m=sc.objects[BODY].active_material
    s=Shader(m.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    skin=s.range(drive(p,'Subsurface Weight'),.018,.135)
    pulse,nail,tip,edge,ridge=zones(sc,s)
    uv=s.node('TexCoord').outputs['UV']
    pigment=s.noise(uv,53,4,.66)
    pores=s.noise(uv,407,3,.65)
    flecks=s.range(s.noise(uv,280,3,.56),.642,.775)
    mask=s.mul(skin,s.add(1.,s.mul(-1.,nail)))
    shade=s.mix(pigment,(.626,.724,.861),(.973,1.,1.131))
    tone=s.mix(pulse,shade,(1.031,.628,.725))
    tone=s.mix(flecks,tone,(.405,.342,.286))
    base=drive(p,'Base Color')
    color=s.vec('MULTIPLY',base,s.mix(mask,(1.,1.,1.),tone))
    bed=s.mix(tip,(.497,.224,.198),(.82,.639,.512))
    bed=s.vec('MULTIPLY',bed,s.range(ridge,.23,.75,.872,1.047))
    color=s.mix(nail,color,s.mix(edge,bed,(.296,.092,.061)))
    contour=s.node('Bump')
    s.set(contour,Height=s.add(s.mul(nail,s.range(ridge,.1,.86,.71,1.)),s.mul(mask,s.mul(pores,.047))),Strength=.51,Distance=.00029)
    if p.inputs['Normal'].is_linked:s.set(contour,Normal=drive(p,'Normal'))
    s.set(p,Normal=contour.outputs[0])
    skin_rough=s.add(s.range(pores,.252,.737,.302,.632),s.mul(pulse,.078))
    rough=s.add(s.mul(mask,skin_rough),s.mul(s.add(1.,s.mul(-1.,mask)),drive(p,'Roughness')))
    s.set(p,Base_Color=color,Roughness=s.add(s.mul(nail,.294),s.mul(rough,s.add(1.,s.mul(nail,-1.)))),
          Subsurface_Scale=.0031,Sheen_Weight=s.add(drive(p,'Sheen Weight'),s.mul(mask,.157)),
          Sheen_Roughness=.62,Specular_IOR_Level=s.add(drive(p,'Specular IOR Level'),s.mul(mask,.141)),
          Coat_Weight=s.mul(nail,.31),Coat_Roughness=.233)

def relight(shot):
    sc=shot.sc
    rec=bpy.data.collections.new('Window return • portrait')
    for name in (BODY,'Brushed hair'):
        rec.objects.link(sc.objects[name])
    lamps=shot.study.lamps
    for name,power,loc,target,width,color in [
            ('Temple',72.,(.168,1.658,1.902),(.397,.484,1.294),24.,(.298,.54,1.)),
            ('Crown',186.,(.851,1.218,2.03),(.516,.482,1.269),23.,(.186,.399,1.))]:
        ob=lamps[name][0]
        ob.light_linking.receiver_collection=rec
        ob.location=loc
        ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
        ob.data.color=color
        ob.data.spot_size=radians(width)
        ob.data.spot_blend=.64
        ob.data.shadow_soft_size=.088
        ob.visible_glossy=True
        ob.data.specular_factor=1.
        lamps[name]=(ob,power)
    hair=sc.objects['Brushed hair'].active_material
    tree=Shader(hair.node_tree)
    hair_bsdf=next(n for n in tree.tree.nodes if n.type=='BSDF_PRINCIPLED')
    strand=tree.node('Attribute',attribute_name='pigment').outputs['Fac']
    tree.set(hair_bsdf,Specular_IOR_Level=.39,Sheen_Weight=.31,
             Sheen_Tint=(.526,.712,1.),Sheen_Roughness=.38,
             Roughness=tree.range(strand,.11,.78,.498,.334))
    pencil=next(o for o in sc.objects['WS_Tripo_Pencil4K'].children_recursive if o.type=='MESH')
    cedar=next(m for m in pencil.data.materials if m.name.startswith('Cedar'))
    s=Shader(cedar.node_tree)
    paint=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    grain=s.noise(s.vec('MULTIPLY',s.node('TexCoord').outputs['Object'],(1.,1.,.14)),1200.,3,.6)
    s.set(paint,Base_Color=s.mix(grain,(.235,.074,.026),(.621,.352,.157)),Roughness=.608)
    texture(sc)
    print('VERIFIED portrait receivers',list(rec.objects.keys()),flush=True)
