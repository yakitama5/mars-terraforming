"""草原の薄明から設計室までの共通天空。月面と雲層の遮蔽順を奥行きで決める。"""
from math import radians,sin,cos,pi
from pathlib import Path
import hashlib
import json
import bpy
from mathutils import Matrix,Vector,Quaternion
from flight import axis,basis,curve,key
from camera_path import linear,mix
from materials import Shader,material,connect
from weather_grid import folder,NAMES
from ocean import AZ,ORIGIN
from look import SKY

PHOTO=Path(__file__).resolve().parents[1]/'assets/planets/moon.jpg'
HOME=ORIGIN+Vector((0.,0.,10.4))
LUNAR_RANGE=9800.
EXTENT=.0481
MOON_POWER=.365
LUNAR_RGB=(.46,.691,1.)
SILVER=(.57,.72,1.)


def angles(n):
    az=118.6-12.6*curve(n,42,98)
    el=17.6+2.8*curve(n,47,58)-12.8*curve(n,109,155)
    return az,el


def bearing(n):
    return axis(*angles(n))


def grow(n):
    return .55+.45*curve(n,22,38)


def night(n):
    return curve(n,17,52)


def dusk(n):
    return curve(n,3,39)


def star(n):
    return curve(n,29,34)


def valley_sun(sc):
    """草原の低い逆光を、崖専用の4灯で照らす遠山から分ける。"""
    sun=sc.objects['Savanna • warm sunlight']
    ridges=sc.objects['Cliff faces • east light'].light_linking.receiver_collection
    if sun.light_linking.receiver_collection or not ridges:
        raise ValueError('昼の光源グループが原本と異なる')
    hills=list(ridges.all_objects)
    expected={'Scrub-covered folds in the western valley','Low eastern spur above the morning mist',
              'Ochre talus at the valley head','Central • sandstone tableland'}
    if not expected.issubset(o.name for o in hills):
        raise ValueError('山麓の稜線検査対象がない')
    shield=bpy.data.collections.new('Valley sunlight • exclude the far ridge')
    for obj in hills:
        shield.objects.link(obj)
    for link in shield.collection_objects:
        link.light_linking.link_state='EXCLUDE'
    sun.light_linking.receiver_collection=shield
    print('VALLEY_SUN',len(hills),flush=True)


def drop_daylight(sc,offset):
    """在来のセット全体を同時に減光。葉や土煙の自発光にも同じ時刻を渡す。"""
    valley_sun(sc)
    def stamp(dst,factor,frames):
        if dst.is_linked:
            socket=dst.links[0].from_socket
        elif dst.default_value==0:
            return
        else:
            socket=dst.default_value
        s=Shader(dst.id_data)
        gain=s.value('End of daylight',1.)
        for n in frames:
            key(gain,n+offset,default_value=factor(n))
        connect(s.tree,dst,s.mul(socket,gain))
    for lamp in [o for o in sc.objects if o.type=='LIGHT' and not o.hide_render]:
        data=lamp.data
        energy=data.energy
        color=Vector(data.color)
        if not energy:
            continue
        data.animation_data_clear()
        rim=('along the coat' in lamp.name or 'raking' in lamp.name or 'fringe across' in lamp.name)
        scatter='Dust' in lamp.name
        for n in (0,3,9,16,24,31,40,47,54,68,76):
            fade=curve(n,3,51 if rim else 46 if scatter else 38)
            evening=curve(n,5,24)
            tone=Vector((1.,.398,.119)) if rim else Vector((1.,.525,.264))
            c=color.lerp(tone,evening*.84).lerp(Vector(LUNAR_RGB),night(n))
            gain=1.-fade
            if rim:
                gain+=.364*curve(n,21,24)
            elif scatter:
                gain+=.125*curve(n,19,23)
            elif 'Grass' in lamp.name or 'through the seed' in lamp.name:
                gain+=.094*curve(n,20,23)
            elif 'ridge' in lamp.name or 'Cliff' in lamp.name or 'Eastern sandstone' in lamp.name:
                gain+=.069*curve(n,17,25)
            elif 'Actors • open shade' in lamp.name:
                # 被写体にリンクした空の広い反射。地面全体に光を戻さず毛の束を分ける。
                gain+=2.75*curve(n,16,23)
                c=c.lerp(Vector((.55,.704,.935)),curve(n,15,18)*.79)
            elif 'shoulder bounce' in lamp.name:
                gain+=.205*curve(n,18,20)
            elif 'bounce' in lamp.name or 'exposed arms' in lamp.name:
                gain+=.093*curve(n,15,24)
            key(data,n+offset,energy=energy*gain,color=c)
    for mat in list(bpy.data.materials):
        if not mat.node_tree:
            continue
        for node in list(mat.node_tree.nodes):
            if node.type in ('EMISSION','PRINCIPLED_VOLUME','BSDF_PRINCIPLED'):
                dst=node.inputs.get('Strength' if node.type=='EMISSION' else 'Emission Strength')
                if dst is not None:
                    # 山の空気遠近と谷底の霧は、夜にも月と地平からの光を受ける。
                    back=(node.type=='EMISSION' and not mat.name.startswith(('MARS_','title'))
                          and any(e.to_node.type=='MIX_SHADER' for e in node.outputs[0].links))
                    fog='low mist' in mat.name or 'drifting mist' in mat.name
                    if back:
                        colour=node.inputs['Color']
                        s=Shader(mat.node_tree)
                        c=colour.links[0].from_socket if colour.is_linked else tuple(colour.default_value)
                        factor=s.value('Blue hour on the ridges',0.)
                        for n in (0,3,20,33,47,70):
                            key(factor,n+offset,default_value=curve(n,13,42)*.91)
                        connect(s.tree,colour,s.mix(factor,c,(.199,.338,.662)))
                    floor=.111 if back else .286 if fog else .053 if 'Dust' in mat.name else .004
                    stamp(dst,lambda n:1.-(1.-floor)*curve(n,3,43),(0,3,13,23,32,40,46))
            if node.type in ('PRINCIPLED_VOLUME','VOLUME_SCATTER','VOLUME_ABSORPTION'):
                if 'loud' in mat.name or 'Haze' in mat.name:
                    stamp(node.inputs['Density'],lambda n:1.-curve(n,9,78),(0,9,26,46,64,87))


def corona(sc,old):
    if not old:
        sc.world=bpy.data.worlds.new('Stratosphere')
        sc.world.use_nodes=True
    world=sc.world
    s=Shader(world.node_tree)
    out=next(n for n in s.tree.nodes if n.type=='OUTPUT_WORLD')
    sky=out.inputs['Surface']
    color=s.node('TexCoord').outputs['Generated']
    v=s.node('VectorMath',color,operation='NORMALIZE').outputs[0]
    z=s.node('SeparateXYZ',v).outputs['Z']
    # 遠い水平線のレイリー散乱と、山の向こうに残る夕陽。
    haze=s.range(z,-.019,.237,1.,0.)
    horizon=s.range(z,-.011,.058,1.,0.)
    lunar=s.node('CombineXYZ')
    dist=s.vec('DISTANCE',v,lunar.outputs[0])
    radius=s.value('Angular size',EXTENT)
    warm=s.value('Afterglow',1.)
    turn=s.value('Sun to Moon',0.)
    opening=s.value('Last sun',0.)
    dark=s.value('Civil twilight',0.)
    evening=s.mix(haze,(.012,.050,.133),(.223,.238,.393))
    amber=s.scale((3.65,.816,.125),s.mul(warm,s.calc('POWER',s.range(z,.019,.24,1.,0.),2.8)))
    sky_night=s.mix(haze,(.0017,.0057,.019),(.013,.033,.067))
    sky_night=s.plus(sky_night,s.scale((.015,.029,.044),horizon))
    background=s.plus(s.mix(dark,evening,sky_night),amber)
    env=s.node('TexEnvironment',v)
    env.image=bpy.data.images.load(str(SKY),check_existing=True)
    stars=s.scale(s.vec('MULTIPLY',env.outputs[0],(.030,.046,.062)),s.mul(dark,s.range(z,.03,.32)))
    # 星の角直径は望遠で数画素に達する大きさを上限にする。
    starpos=s.node('TexVoronoi')
    s.set(starpos,Vector=v,Scale=93.,Randomness=1.)
    pin=s.range(starpos.outputs['Distance'],.009,.062,1.,0.)
    colorv=s.node('SeparateXYZ',starpos.outputs['Color']).outputs['Y']
    pin=s.mul(pin,s.mul(s.calc('POWER',colorv,4.),s.mul(dark,s.range(z,.043,.22))))
    stars=s.plus(stars,s.scale((.45,.57,.75),pin))
    background=s.plus(background,stars)
    # 角距離に対する光輪。天体像本体は手前のVDBで遮蔽する。
    r=s.calc('MAXIMUM',s.calc('SUBTRACT',dist,radius),0.)
    def falloff(rate):
        return s.calc('EXPONENT',s.mul(r,-rate))
    power=s.add(s.add(s.mul(.032,falloff(12.3)),s.mul(.126,falloff(106.))),s.mul(1.12,falloff(496.)))
    halo=s.mix(turn,(1.,.46,.105),(.48,.69,1.))
    # 水蒸気の濃淡で散乱光を変える。光輪が月のテクスチャに貼り付かないよう方向で参照。
    humidity=s.noise(v,17.,4,.65,.7)
    variable=s.range(humidity,.33,.68,.19,1.19)
    aura=s.scale(halo,s.mul(power,s.mix(turn,5.8,variable)))
    light=s.plus(background,aura)
    # 天空の明るさを鏡面に保ちながら、前景に回る拡散光だけを減衰。
    paths=s.node('LightPath')
    muted=s.scale(background,.33)
    final=s.mix(paths.outputs['Is Diffuse Ray'],light,muted)
    emitter=s.node('Background',final,1.)
    feed=emitter.outputs[0]
    if old:
        feed=s.node('MixShader',opening,sky.links[0].from_socket,feed).outputs[0]
    connect(s.tree,sky,feed)
    return dict(warm=warm,turn=turn,opening=opening,dark=dark,lunar=lunar,radius=radius)


def moon(sc):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=192,ring_count=112,radius=1.)
    obj=bpy.context.object
    obj.name='Tycho • refracted limb'
    obj.rotation_mode='QUATERNION'
    obj.visible_shadow=False
    obj.visible_diffuse=False
    obj.visible_volume_scatter=False
    for poly in obj.data.polygons:
        poly.use_smooth=True
    m,s,out=material('Moon • maria and highlands')
    uv=s.node('TexCoord').outputs['Generated']
    p=s.plus(s.vec('MULTIPLY',uv,(.769,.769,0.)),(.146,.111,0.))
    image=s.node('TexImage',p,interpolation='Cubic')
    image.image=bpy.data.images.load(str(PHOTO),check_existing=True)
    gray=s.node('RGBToBW',image.outputs['Color']).outputs[0]
    value=s.range(gray,.141,.829,.02,1.27)
    relief=s.add(value,s.mul(s.noise(p,339.,3,.59),.06))
    rim=s.node('Fresnel',1.37).outputs[0]
    phase=s.value('Solar spectrum',1.)
    depth=s.range(s.node('SeparateXYZ',uv).outputs['Y'],.14,.98,.75,1.09)
    silver=s.scale((.685,.792,1.),s.mul(depth,s.add(s.mul(relief,1.23),s.mul(rim,2.3))))
    amber=s.scale((1.,.625,.217),s.add(6.58,s.mul(relief,.675)))
    orb=s.mix(phase,amber,silver)
    emit=s.node('Emission',orb,1.).outputs[0]
    clear=s.node('BsdfTransparent').outputs[0]
    visible=s.value('Apparent photosphere',0.)
    connect(s.tree,out.inputs['Surface'],s.node('MixShader',visible,clear,emit).outputs[0])
    obj.data.materials.append(m)
    return obj,phase,visible


def scatter(o,scale,strength,depth):
    m,s,out=material('Cirrus • forward scattering '+o.name)
    sigma=s.node('Attribute',attribute_name='density').outputs['Fac']
    silver=s.node('Attribute',attribute_name='silver').outputs['Fac']
    volume=s.node('VolumePrincipled')
    volume.inputs['Density Attribute'].default_value=''
    gain=s.value('Back illumination',0.)
    cover=s.value('Extinction',0.)
    tint=s.node('RGB').outputs[0]
    # 地平と雲の間に空気の層を残す。雲の下端は海面より常に高い。
    alt=s.node('SeparateXYZ',s.node('NewGeometry').outputs['Position']).outputs['Z']
    bottom=s.value('Air below cloud base',0.)
    height=s.mul(s.calc('SUBTRACT',alt,bottom),1./depth)
    vapour=s.mul(cover,s.range(height,0.,.044))
    direction=s.node('CombineXYZ')
    cos_angle=s.vec('DOT_PRODUCT',s.node('NewGeometry').outputs['Incoming'],direction.outputs[0])
    beam=s.range(s.calc('ABSOLUTE',cos_angle),.988,.9984,1.,4.7)
    scattered=s.mul(s.mul(silver,beam),s.mul(s.mul(gain,vapour),strength/scale))
    s.set(volume,Color=(.73,.844,.99),Density=s.mul(sigma,s.mul(vapour,strength/scale)),
          Anisotropy=.34,Emission_Strength=scattered,Emission_Color=tint)
    connect(s.tree,out.inputs['Volume'],volume.outputs[0])
    o.data.materials.append(m)
    return gain,cover,tint,bottom,direction


# 距離、月を横切る高さ、傾斜、横ずれ、奥行きの倍率、風速、密度を層ごとに変える。
BANKS=(
    (0,1580.,-.037,.220,-.027,.00082,9.26,.53),
    (1,1180.,.068,.336,-.013,.00078,9.65,.76),
    (2,2010.,-.069,.068,.122,.00112,13.5,.79),
    (1,1790.,-.136,.236,-.216,.00108,7.55,.72),
    (0,1950.,.135,.164,-.133,.00153,15.5,.87),
    (2,1450.,.066,.292,-.51,.00117,7.11,.86),
)


def weather(idx,sc,path):
    kind,depth,z,roll,x,ratio,speed,tau=BANKS[idx]
    data=bpy.data.volumes.new('Cirrus '+str(idx))
    data.filepath=str(path)
    if hasattr(data.render,'space'):
        data.render.space='WORLD'
    data.grids.load()
    if not {'silver','density'}.issubset({g.name for g in data.grids}):
        raise ValueError(str(path))
    o=bpy.data.objects.new('High cloud '+str(idx),data)
    sc.collection.objects.link(o)
    o.rotation_mode='QUATERNION'
    h=depth*ratio
    o.scale=(h,h*.77,h*.92)
    o.visible_diffuse=False
    o.visible_shadow=False
    return o,scatter(o,h*.77,tau,depth)


def orientation(n,index,center):
    kind,depth,z,roll,x,ratio,speed,tau=BANKS[index]
    # 遠方の雲が手前より緩く動き、縁が月に対して異なる速度でずれる。
    f=axis(106.,7.6+12.8*(1.-curve(n,109,155)))
    r,u=basis(f,0.)
    wind=(n-220)/30*speed
    loc=center+f*depth+r*(x*depth+wind)+u*(z*depth+.036*wind)
    q=Matrix((r,f,u)).transposed().to_quaternion()@Quaternion((0.,1.,0.),-roll)
    return loc,q


def lighting(sc):
    data=bpy.data.lights.new('Earthshine','SUN')
    lamp=bpy.data.objects.new('Earthshine • silver water',data)
    sc.collection.objects.link(lamp)
    data.color=LUNAR_RGB
    data.angle=radians(1.05)
    data.specular_factor=.51
    lamp.rotation_mode='QUATERNION'
    return lamp


class Night:
    def __init__(self,sc,old,first,last,offset,center):
        self.center=center
        self.files=[folder()/(k+'.vdb') for k in NAMES]
        self.inputs=[PHOTO,*self.files]
        for path in self.files:
            if hashlib.sha256(path.read_bytes()).hexdigest()!=json.loads(path.with_suffix('.json').read_text())['sha256']:
                raise ValueError(path)
        self.world=corona(sc,old)
        self.orb,self.phase,self.alpha=moon(sc)
        self.lamp=lighting(sc)
        self.banks=[weather(i,sc,self.files[row[0]]) for i,row in enumerate(BANKS)]
        for n in range(first-2,last+4,2):
            f=offset+n
            pos=center(n)+LUNAR_RANGE*bearing(n)
            q=(-bearing(n)).to_track_quat('Z','Y')
            key(self.orb,f,location=pos,rotation_quaternion=q,scale=(EXTENT*grow(n)*LUNAR_RANGE,)*3)
            key(self.lamp,f,rotation_quaternion=(-bearing(n)).to_track_quat('-Z','Y'))
            for i,(o,_) in enumerate(self.banks):
                pos,q=orientation(n,i,center(n))
                key(o,f,location=pos,rotation_quaternion=q)
        for obj in [self.orb,self.lamp]+[o for o,slots in self.banks]:
            linear(obj)
        self.orb.data.update()
        self.old=old

    def update(self,n):
        w=self.world
        turn=star(n)
        daylight=1.-turn
        w['warm'].default_value=1.-curve(n,28,78)
        w['turn'].default_value=turn
        w['dark'].default_value=night(n)
        w['opening'].default_value=dusk(n)
        w['radius'].default_value=EXTENT*grow(n)
        for socket,value in zip(w['lunar'].inputs,bearing(n)):
            socket.default_value=value
        self.phase.default_value=turn
        self.alpha.default_value=curve(n,9,21)
        self.orb.hide_render=n<9
        self.lamp.data.energy=MOON_POWER*curve(n,28,32)
        for idx,(o,(gain,cover,tint,bottom,direction)) in enumerate(self.banks):
            for dst,v in zip(direction.inputs,bearing(n)):
                dst.default_value=v
            cover.default_value=curve(n,3,44)
            gain.default_value=.24+.48*daylight
            bottom.default_value=self.center(n).z+BANKS[idx][1]*(.015+.066*(1.-curve(n,72,159)))
            tint.default_value=(*Vector((1.,.55,.27)).lerp(Vector(SILVER),turn),1.)
        return dict(dusk=dusk(n),night=night(n),moon=turn,sun=daylight)

    def state(self,n):
        banks=[]
        for j in range(len(BANKS)):
            xyz,q=orientation(n,j,self.center(n))
            banks.append(dict(position=list(xyz),rotation=list(q),motion=list(BANKS[j])))
        return dict(frame=n,direction=list(bearing(n)),orb=list(self.center(n)+LUNAR_RANGE*bearing(n)),
                    radius_rad=EXTENT*grow(n),power=MOON_POWER,colour=LUNAR_RGB,clouds=banks,
                    night=night(n),moon=star(n))
