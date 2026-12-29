"""月窓の書斎。支給された骨・顔・指節の動き、色、照明を変更せず、部位別の反射を重ねる。"""
import hashlib
from pathlib import Path
import bpy,numpy as np
from designer_source import BODY,RIG
from materials import Shader
from workshop import drive
import craft

def layer(s,coord,size,detail=2.,seed=0.):
    return craft._noise(s.tree,size,detail=detail,coords=coord,rough=.49,seed=seed).outputs['Fac']

def blend(s,t,a,b):
    return s.add(s.mul(s.add(1.,s.mul(-1.,t)),a),s.mul(t,b))

def bump(s,normal,height,depth):
    node=s.node('Bump')
    s.set(node,Height=height,Distance=depth,Strength=.72,Normal=normal)
    return node.outputs[0]

def attribute(s,name):
    return s.node('Attribute',attribute_name=name)

def coordinates(sc,body):
    # 支給の腕の骨軸に沿う変形前のmm座標。布は元の袖領域、肌は手首と前腕に限定。
    mesh=body.data
    rig=sc.objects[RIG]
    groups=[g.name for g in body.vertex_groups]
    n=len(mesh.vertices)
    names=np.array([groups[max(v.groups,key=lambda g:g.weight).group] if v.groups else '' for v in mesh.vertices])
    xyz=np.empty((n,3),'f')
    mesh.vertices.foreach_get('co',xyz.ravel())
    rest=np.c_[xyz,np.ones(n)]@np.array(rig.matrix_world.inverted()@body.matrix_world).T
    scale=1000*rig.matrix_world.to_scale().x
    uv=np.zeros((n,3),'f')
    mask=np.zeros(n,'f')
    for side in ['L','R']:
        ids=np.isin(names,[side+'_Hand',side+'_Forearm',side+'_Upperarm'])
        fore=rig.data.bones[side+'_Forearm']
        q=rest[ids]@np.array(fore.matrix_local.inverted()).T
        q[:,1]-=fore.length
        uv[ids]=q[:,:3]*scale
        mask[np.isin(names,[side+'_Hand',side+'_Forearm'])]=1.
    sleeve=np.empty(n,'f')
    mesh.attributes['Cuff weave'].data.foreach_get('value',sleeve)
    mask*=1.-np.clip(3.*sleeve,0.,1.)
    safe=np.isin(names,['Head','Neck','Spine'])
    assert not mask[safe].any()
    for key,data in [('Bench arm',uv),('Bench skin',mask)]:
        field=mesh.attributes.new(key,'FLOAT_VECTOR' if data.ndim==2 else 'FLOAT','POINT')
        field.data.foreach_set('vector' if data.ndim==2 else 'value',data.ravel())
    mesh.update()
    return dict(skin=int((mask>.95).sum()),linen=int((sleeve>.8).sum()),overlap=int(((mask>.01)&(sleeve>.34)).sum()))

def weave(s,coord):
    # 二方向の細い糸と、離れても見える不揃いな糸束。法線だけに作用。
    yarn=layer(s,s.vec('MULTIPLY',coord,(1.,.086,1.)),1.52,2.,13.)
    weft=layer(s,s.vec('MULTIPLY',coord,(.12,1.,.12)),1.23,2.,15.)
    slub=layer(s,s.vec('MULTIPLY',coord,(1.,.23,1.)),.36,2.,19.)
    return s.add(s.mul(.34,yarn),s.add(s.mul(.29,weft),s.mul(.37,slub)))

def arm(sc):
    body=sc.objects[BODY]
    report=coordinates(sc,body)
    s=Shader(body.active_material.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED' and n.label!='NB middle dermis')
    uv=attribute(s,'Bench arm').outputs['Vector']
    rest=attribute(s,'NB rest').outputs['Vector']
    skin=s.range(attribute(s,'Bench skin').outputs['Fac'],.04,.99)
    cloth=s.range(attribute(s,'Cuff weave').outputs['Fac'],.38,.94)
    grain=layer(s,rest,.38,3.,8.)
    pore=layer(s,rest,1.67,2.,3.)
    # 小さい起伏と若干の異方性。伸び方向を腕軸に固定し、手首へ緩く収束させる。
    brush=layer(s,s.vec('MULTIPLY',uv,(1.,.32,1.)),.71,2.,5.)
    h=s.add(s.mul(.49,grain),s.add(s.mul(.23,pore),s.mul(.28,brush)))
    old=drive(p,'Normal')
    base=s.plus(s.scale(old,s.add(1.,s.mul(-.39,skin))),s.scale(s.node('NewGeometry').outputs['Normal'],s.mul(.39,skin)))
    relief=bump(s,base,h,.000118)
    linen=bump(s,old,weave(s,uv),.000176)
    normal=s.plus(s.scale(old,s.add(1.,s.mul(-1.,s.add(skin,cloth)))),s.plus(s.scale(linen,cloth),s.scale(relief,skin)))
    rough=blend(s,skin,drive(p,'Roughness'),s.range(grain,.23,.79,.482,.636))
    rough=blend(s,cloth,rough,s.range(brush,.16,.82,.604,.79))
    sheen=blend(s,cloth,drive(p,'Sheen Weight'),.206)
    s.set(p,Normal=normal,Roughness=rough,Sheen_Weight=blend(s,skin,sheen,.045),
          Specular_IOR_Level=blend(s,skin,drive(p,'Specular IOR Level'),s.range(brush,.25,.8,.235,.307)))
    # 独立した右袖折返しは固有の位置属性を使い、頂点順には触れない。
    c=Shader(sc.objects['Sleeve turnback'].active_material.node_tree)
    q=next(n for n in c.tree.nodes if n.type=='BSDF_PRINCIPLED')
    fabric=c.scale(attribute(c,'Weave').outputs['Vector'],1000.)
    c.set(q,Normal=bump(c,drive(q,'Normal'),weave(c,fabric),.000147),Sheen_Weight=.206)
    return report

def eye(sc):
    film=next(m for o in sc.objects if o.type=='MESH' for m in o.data.materials if m and m.name.startswith('Mat_S04_CorneaFilm'))
    s=Shader(film.node_tree)
    mix,=[n for n in s.tree.nodes if n.type=='MIX_SHADER']
    wet=mix.inputs[2].links[0].from_node
    fac=mix.inputs[0].links[0].from_socket
    # 既存のまぶたのマスクを保ち、角膜の反射の裾をわずかに広げる。
    fres=next(n for n in s.tree.nodes if n.type=='FRESNEL').outputs[0]
    s.set(wet,Roughness=s.range(fres,.02,.39,.043,.082))
    s.tree.links.new(s.mul(fac,s.range(fres,.02,.5,1.17,1.)),mix.inputs[0])
    return film

def shade(sh):
    ob=next(o for o in sh.sc.objects['WS_Bankers_Lamp'].children_recursive if o.type=='MESH' and any(m and m.name.startswith('Rolled emerald') for m in o.data.materials))
    m=next(m for m in ob.data.materials if m and m.name.startswith('Rolled emerald'))
    s=Shader(m.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED' and n.inputs['Transmission Weight'].is_linked)
    vol=next(n for n in s.tree.nodes if n.type=='VOLUME_ABSORPTION')
    # ガラスの成形方向で長波のうねりを表現。実寸で体積と表面を同じ領域に合わせる。
    v=s.node('TexCoord').outputs['Object']
    c,t=np.cos(np.radians(38)),np.sin(np.radians(38))
    mat=np.array(sh.study.room.matrix_world.inverted()@ob.matrix_world)
    a=np.array([[t,c,0.],[c,-t,0.],[0.,0.,1.]])@mat[:3,:3]*1000.
    local=s.node('CombineXYZ',*[s.vec('DOT_PRODUCT',v,tuple(row)) for row in a]).outputs[0]
    flow=layer(s,s.vec('MULTIPLY',local,(.31,1.,1.)),.031,3.,2.)
    wave=layer(s,s.vec('MULTIPLY',local,(.26,1.,1.)),.123,2.,4.)
    roll=s.range(attribute(s,'Rolled edge').outputs['Fac'],.027,.66)
    # 緑層を透過する距離は支給メッシュで決定。巻いた縁の密度を少し高くし、厚みを残す。
    density=s.add(s.range(flow,.235,.79,785.,928.),s.mul(64.,roll))
    s.set(vol,Density=density)
    gloss=s.range(flow,.22,.76,.062,.148)
    s.set(p,Roughness=s.add(gloss,s.mul(.188,roll)),
          Normal=bump(s,drive(p,'Normal'),s.add(s.mul(.71,flow),s.mul(.29,wave)),.000249))
    assert p.inputs['Emission Strength'].default_value==0 and not p.inputs['Emission Strength'].is_linked
    return ob,m

def install(shot):
    assert hashlib.sha256(Path(craft.__file__).read_bytes()).hexdigest()=='f91fc92b2a365e4d200682f606d1c41963cdd860e387686ed4e5e20ec1d021cb'
    sc=shot.sc
    stats=arm(sc)
    film=eye(sc)
    lamp,glass=shade(shot)
    for m in [sc.objects[BODY].active_material,sc.objects['Sleeve turnback'].active_material,film,glass]:
        m.node_tree.update_tag()
        assert all(l.is_valid for l in m.node_tree.links)
    print('VERIFIED bench29',stats,lamp.name,flush=True)
    return stats
