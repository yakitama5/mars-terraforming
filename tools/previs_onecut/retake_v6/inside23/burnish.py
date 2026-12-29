"""第2走者だけ。実寸座標で木目、巻き革の浮き、石刃、前腕、毛皮を分ける。"""
import numpy as np
import grip
from materials import Shader
from footing import get_xyz
from daylight import feed
from pad_check import millimeters
from underfur import scalar,step


def attribute(obj,name,pts):
    attr=obj.data.attributes.new(name,'FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',np.asarray(pts,'f').ravel())
    return attr.name


def layer(s,node,mask,tint,height,scale,rough,spec):
    """元の法線と貼り込みを維持。発光、頂点変位、鏡面の白塗りはしない。"""
    bump=s.set(s.node('Bump'),Height=height,Strength=s.mul(.56,mask),
               Distance=scale,Normal=feed(node,'Normal'))
    old=feed(node,'Base Color')
    def blend(key,target):
        return s.add(s.mul(mask,target),s.mul(s.add(1.,s.mul(mask,-1.)),feed(node,key)))
    s.set(node,Base_Color=s.mix(mask,old,s.vec('MULTIPLY',old,tint)),
          Normal=bump.outputs[0],Roughness=blend('Roughness',rough),Specular_IOR_Level=blend('Specular IOR Level',spec))


def start(obj,pts):
    assert obj.data.users==1
    mat=obj.active_material
    assert mat.users==1
    s=Shader(mat.node_tree)
    nodes=[n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED']
    xyz=s.node('Attribute',attribute_name=attribute(obj,'Material mm',pts)).outputs['Vector']
    # 4 m 以遠は遠景でサブピクセルの凹凸になり、画のざわつきを防ぐため漸減。
    lod=s.range(s.node('CameraData').outputs['View Distance'],3.1,5.7,1.,0.)
    return s,nodes,xyz,lod


def haft(staff,wood):
    p=millimeters(grip.xyz(wood,staff),staff['holds']['R'])
    x,y,z=p.T
    a=step((x-173.)/40)
    blade=step((x-437.)/36)
    band=a*(1.-blade)
    color=np.c_[1.-a,band,blade]
    s,nodes,xyz,lod=start(wood,p)
    bs=nodes[0]
    fields=s.node('Attribute',attribute_name=attribute(wood,'Blade lashing wood',color)).outputs['Vector']
    shaft,cord,stone=s.node('SeparateXYZ',fields).outputs[:3]
    def sw(scale,distort):
        return s.noise(s.vec('MULTIPLY',xyz,scale),1.,3,.57,distort)
    # 柄を削った木理は穂先方向へ。握りの皮脂と乾いた導管で反射を分ける。
    pore=sw((.022,.164,.19),.33)
    grain=sw((.013,.061,.067),.13)
    streak=s.range(s.add(grain,s.mul(.55,pore)),.58,.956)
    timber=s.mix(streak,(.49,.422,.355),(1.36,1.285,1.16))
    layer(s,bs,s.mul(shaft,lod),timber,pore,.00081,s.range(grain,.32,.69,.71,.40),.31)
    # 巻き革の断面半径を読む。山の摩耗は淡く、浮いた縁に隣接する谷だけ暗い。
    radius=np.hypot(y,z)
    scalar(wood.data,'Lash ridge',step((radius-13.)/6.8))
    crest=s.node('Attribute',attribute_name='Lash ridge').outputs['Fac']
    scored=sw((.17,.056,.063),.48)
    wear=s.range(s.add(s.mul(.73,crest),s.mul(.52,scored)),.27,.975)
    thong=s.mix(wear,(.41,.32,.26),(1.31,1.21,1.14))
    layer(s,bs,s.mul(cord,lod),thong,scored,.00134,s.range(wear,.26,.78,.78,.48),.245)
    # 剥片の割れ面を長手の木目と区別。元の焼き込みに半透明の鉱物色を加える。
    facets=sw((.033,.069,.042),.15)
    dark=s.range(facets,.32,.685)
    chip=s.mix(dark,(.52,.58,.68),(1.23,1.33,1.41))
    layer(s,bs,s.mul(stone,lod),chip,facets,.0029,s.range(facets,.35,.68,.63,.32),.39)
    return dict(regions=(color>.5).sum(0).tolist(),bsdf=len(nodes))


def pursuit(body):
    pts=get_xyz(body.data.vertices)*np.array(body.matrix_world.to_scale())*1000.
    s,nodes,xyz,lod=start(body,pts)
    # 均一な肌に見える前腕・上腕と肩の革だけ。爪・手指に重ねない。
    arm=scalar(body.data,'Arm only')
    pelt=scalar(body.data,'Pelt only')
    blocked=scalar(body.data,'Knuckle skin')
    hand=body.vertex_groups['R_Hand'].index
    wrist=np.array([sum(a.weight for a in v.groups if a.group==hand) for v in body.data.vertices])
    arm*=step((.48-wrist)/.38)*step((.65-pelt)/.48)*step((.1-blocked)/.1)
    scalar(body.data,'Sweat and earth',arm)
    def mask(name):return s.mul(lod,s.node('Attribute',attribute_name=name).outputs['Fac'])
    # 起毛の方向を残して、土が溜まる筋と革の擦れを同じ場で変化させる。
    fold=s.noise(s.vec('MULTIPLY',xyz,(.11,.089,.027)),1.,3,.56,.46)
    tuft=s.range(fold,.33,.712)
    leather=s.mix(tuft,(.49,.45,.396),(1.39,1.31,1.22))
    layer(s,nodes[0],mask('Pelt only'),leather,fold,.0022,s.range(tuft,.27,.74,.79,.55),.22)
    # 柔らかく広い発汗と局所の乾燥を分離する。毛穴の元法線を維持する。
    dust=s.noise(s.vec('MULTIPLY',xyz,(.049,.036,.023)),1.,4,.61,.32)
    fine=s.noise(s.vec('MULTIPLY',xyz,(.161,.126,.099)),1.,3,.57,.19)
    dry=s.range(s.add(dust,s.mul(.42,fine)),.53,.875)
    earth=s.mix(dry,(.714,.647,.611),(1.135,1.142,1.104))
    for bs in nodes:
        layer(s,bs,mask('Sweat and earth'),earth,fine,.00049,s.range(dry,.08,.93,.42,.728),s.range(dry,.16,.84,.293,.15))
    return dict(skin=int((arm>.01).sum()),pelt=int((pelt>.01).sum()),overlap=int(((arm>0)&(blocked>0)).sum()),bsdf=len(nodes))


def install(staff,body,wood):
    result=dict(spear=haft(staff,wood),pursuer=pursuit(body))
    for obj in (wood,body):
        tree=obj.active_material.node_tree
        assert all(link.is_valid for link in tree.links)
    return result
