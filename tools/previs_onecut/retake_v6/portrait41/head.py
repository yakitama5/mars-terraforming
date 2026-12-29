"""支給の視線・上瞼と同じサンプル位置に虹彩の層を置く。"""
import bpy
import numpy as np
from designer_source import BODY
from materials import Shader
from workshop import drive
from finish29 import layer, bump, blend


def contours():
    # 支給8Kの正面を上下左右反転した原寸座標。R 毛束、G 眉の地肌、B 血色と細い陰。
    y,x=np.mgrid[:960,:900].astype('f')+.5
    data=np.zeros((*x.shape,4),'f')
    fibers,bed,tone,alpha=data.transpose(2,0,1)
    alpha[:]=1
    rng=np.random.default_rng(4129)
    for sign,root,end in [(1,504,750),(-1,375,122)]:
        u=(x-root)/(end-root)
        def line(t):
            if sign>0:
                return np.interp(t,[0,.24,.50,.62,.75,1],[481,464,449,443,450,477])
            return np.interp(t,[0,.22,.48,.60,.76,1],[473,468,450,437,439,454])
        dy=y-line(u)
        bed+=np.exp(-((u-.42)/.54)**6-(dy/29)**4)
        # 一束ずつ向きを変える。眉頭は立ち、眉尻は垂れながら細くなる。
        for _ in range(185):
            a=rng.uniform(-.035,.91)
            spread=np.interp(a,[0,.17,.55,.92],[10,15,11,4])
            v=rng.normal(0,spread*.63)
            size=rng.uniform(.7,1.32)
            length=size*np.interp(a,[0,.25,.65,.92],[9,31,42,22])
            lift=size*np.interp(a,[0,.27,.6,.92],[23,12,5,-1])+v*.45
            seed=root+(end-root)*a
            for j in range(rng.integers(2,6)):
                dx=length*rng.uniform(.76,1.2)
                rise=lift+rng.normal(0,3)
                t=np.linspace(0,1,54)
                px=seed+sign*t*dx+rng.normal(0,2)
                py=line(a+t*dx/abs(end-root))+v+lift*.45-rise*t-17*t*(1-t)+rng.normal(0,2)
                width=rng.uniform(.55,1.1)*(1-.68*t)
                power=rng.uniform(.22,.74)
                for k in range(-2,3):
                    cy=np.floor(py).astype(int)+k
                    weight=power*np.exp(-((cy+.5-py)/width)**2)
                    np.maximum.at(fibers,(cy,np.floor(px).astype(int)),weight)
        # 眼窩下縁は頬骨よりも冷たく、上唇の周りは彩度を抑える。
        cx=613 if sign>0 else 258
        d=(x-cx)*sign
        z=y+(d*.37 if sign>0 else d*.30)
        tone+=.92*np.exp(-((d-41)/106)**2-((y-660)/80)**2)
        tone-=.76*np.exp(-(d/85)**4-((z-583+.003*d*d)/17)**2)
        tone-=.52*np.exp(-((x-(439+sign*85))/76)**2-((y-824)/38)**2)
        tone-=.54*np.exp(-(d/72)**4-((z-514+.002*d*d)/6)**2)
    data[:,:,:3]*=np.clip(np.minimum.reduce([x,900-x,y,960-y])/56,0,1)[:,:,None]
    assert np.max(fibers)>.65 and np.max(bed)<=1.001 and np.isfinite(data).all()
    return data


def eyes(s,base,face):
    # 視線移動後のUVと原版の眼裂・瞼の混合率をそのまま読む。
    maps=[n for n in s.tree.nodes if n.type=='TEX_IMAGE' and n.image and
          n.image.name.startswith('tripo_image_fda613f5_0') and
          getattr(drive(n,'Vector').node,'operation','')=='SUBTRACT']
    assert len(maps)==2
    for n,(x,y,rx,ry,tilt) in zip(maps,[(613,550,22,21,.36),(258,542,25,23,-.31)]):
        inner,=[l.to_node for l in n.outputs[0].links]
        lid,=[l.to_node for l in inner.outputs[0].links]
        assert inner.type==lid.type=='MIX_RGB'
        aperture=s.mul(drive(inner,0),s.add(1,s.mul(-1,drive(lid,0))))
        uv=drive(n,'Vector')
        q=s.plus(s.vec('MULTIPLY',uv,(-8192/rx,8192/ry,0)),((5250-x)/rx,(-6312-y)/ry,0))
        radius=s.vec('DISTANCE',q,(0,0,0))
        down=s.vec('DOT_PRODUCT',q,(tilt,1,0))
        spokes=s.node('VectorMath',q,operation='NORMALIZE').outputs[0]
        grain=layer(s,spokes,7.4,2.,27.)
        light=s.range(down,-.73,.69,.43,1.12)
        fiber=s.range(grain,.2,.78,.63,1.24)
        iris=s.scale((.156,.079,.035),s.mul(light,fiber))
        iris=s.mix(s.range(radius,.70,.99),iris,(.020,.011,.007))
        iris=s.mix(s.range(radius,.33,.51),(.005,.003,.002),iris)
        # 限定した寄与で原画の反射を抑え、動く角膜のハイライトを残す。
        weight=s.mul(s.mul(face,aperture),s.range(radius,.81,1.07,.89,0))
        base=s.mix(weight,base,iris)
    return base


def install(shot):
    body=shot.sc.objects[BODY]
    mesh=body.data
    groups=[g.name for g in body.vertex_groups]
    head=np.array([bool(v.groups) and groups[max(v.groups,key=lambda w:w.weight).group]=='Head'
                   for v in mesh.vertices],'f')
    assert head.any() and 'Portrait head' not in mesh.attributes
    arm=np.empty_like(head)
    mesh.attributes['Bench skin'].data.foreach_get('value',arm)
    assert not np.any(head*arm)
    mesh.attributes.new('Portrait head','FLOAT','POINT').data.foreach_set('value',head)
    mesh.update()
    s=Shader(body.active_material.node_tree)
    p=s.tree.nodes['Principled BSDF']
    face=s.range(s.node('Attribute',attribute_name='Portrait head').outputs['Fac'],.55,.98)
    field=contours()
    im=bpy.data.images.new('Portrait local masks',900,960,float_buffer=True,is_data=True)
    im.pixels.foreach_set(field.ravel())
    im.update()
    uv=s.node('TexCoord').outputs['UV']
    px=s.plus(s.vec('MULTIPLY',uv,(-8192,8192,0)),(5250,-6312,0))
    coords=s.vec('MULTIPLY',px,(1/900,1/960,0))
    mask=s.node('TexImage',coords,image=im,extension='CLIP')
    strands,bed,tone=s.node('SeparateXYZ',mask.outputs[0]).outputs
    rest=s.node('Attribute',attribute_name='NB rest').outputs['Vector']
    flush=layer(s,rest,.104,3.,22.)
    pores=layer(s,rest,.86,2.,16.)
    cheeks=s.range(tone,.01,.76)
    shadow=s.range(tone,-.015,-.54)
    skin=s.calc('MAXIMUM',shadow,cheeks)
    area=s.mul(face,s.calc('MAXIMUM',skin,bed))
    old=drive(p,'Base Color')
    color=s.mix(s.mul(cheeks,s.range(flush,.18,.8,.36,.91)),old,(1.026,.793,.769),op='MULTIPLY')
    color=s.mix(shadow,color,(.726,.759,.849),op='MULTIPLY')
    color=s.scale(color,s.range(pores,.16,.83,.915,1.072))
    color=s.mix(s.mul(.43,bed),color,(.348,.145,.081))
    color=s.mix(s.range(strands,.018,.47,0,.97),color,(.033,.016,.009))
    color=eyes(s,s.mix(area,old,color),face)
    rough=blend(s,area,drive(p,'Roughness'),s.range(flush,.18,.79,.436,.619))
    normal=drive(p,'Normal')
    # 保持された眉弓の角で強い照り返しを抑える。
    detail=bump(s,normal,s.add(s.mul(.37,pores),strands),.000152)
    effect=s.plus(s.scale(normal,s.add(1,s.mul(-1,area))),s.scale(detail,area))
    spec=blend(s,s.mul(face,bed),drive(p,'Specular IOR Level'),.129)
    s.set(p,Base_Color=color,Normal=effect,Roughness=rough,Specular_IOR_Level=spec)
    s.tree.update_tag()
    assert all(l.is_valid for l in s.tree.links)
    return dict(head=int(head.sum()),hair_pixels=int((field[:,:,0]>.14).sum()))
