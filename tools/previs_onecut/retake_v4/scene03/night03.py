"""月と雲は別の奥行きと運動。夜の空の散乱は高度にだけ依存させる。"""
from rail03 import *
from clouds03 import weather
from weather_grid import NAMES
from materials import Shader,material,connect
from camera_path import linear
import moonlight as old
import cirrus_audit,ocean
# 種類、距離、仰角、傾き、横ずれ、幅・奥行き・高さのセル間隔、風速、光学厚
BANKS=[
    (0,1200., 9.57,.256,-.035,1.10,1.39,.92,1.30,.185),
    (1,2100., 8.46,.057,-.292,1.54,3.06,3.45,1.70,3.22),
    (2,3400., 2.31,-.005,-.025,3.32,4.86,2.31,2.10,1.55),
    (0,1800.,15.14,.333,-.158,1.69,2.36,1.63,1.65,.77),
    (1,2450.,5.27,.165,.304,1.64,2.58,2.31,1.88,2.15)]
ANGLE=169.
TURN=Quaternion(U,math.radians(ANGLE))

def moon_dir(f):return axis(AZ,12.8-5.2*curve(f,148,127))

def center(f):
    return H+moon_dir(f)*old.LUNAR_RANGE

def radius(f):return old.EXTENT*(.59+.41*curve(f,26,36))*old.LUNAR_RANGE

def drift(f,row):
    kind,depth,elev,roll,x,sx,sy,sz,velocity,tau=row
    ray=axis(AZ,elev)
    r,u=basis(ray,0.)
    advect=velocity*(f-124)/30
    p=H+depth*ray+r*(depth*x+advect)+u*(advect*.072)
    q=Matrix((r,ray,u)).transposed().to_quaternion()@Quaternion((0.,1.,0.),-roll)
    return p,q

def atmosphere(sc):
    s=Shader(sc.world.node_tree)
    surface=next(n for n in s.tree.nodes if n.type=='OUTPUT_WORLD').inputs['Surface']
    opening=s.value('Last sun',0.)
    dark=s.value('Civil twilight',0.)
    warm=s.value('Afterglow',1.)
    v=s.node('VectorMath',s.node('TexCoord').outputs['Generated'],operation='NORMALIZE').outputs[0]
    z=s.node('SeparateXYZ',v).outputs['Z']
    haze=s.range(z,-.019,.259,1.,0.)
    horizon=s.range(z,-.011,.058,1.,0.)
    day=s.mix(haze,(.012,.050,.133),(.223,.238,.393))
    amber=s.scale((3.27,.593,.113),s.mul(warm,s.calc('POWER',s.range(z,.016,.214,1.,0.),2.8)))
    night=s.mix(haze,(.0046,.0126,.034),(.014,.035,.073))
    night=s.plus(night,s.scale((.015,.029,.044),horizon))
    sky=s.plus(s.mix(dark,day,night),amber)
    env=s.node('TexEnvironment',v)
    env.image=bpy.data.images.load(str(look.SKY),check_existing=True)
    stars=s.scale(s.vec('MULTIPLY',env.outputs[0],(.032,.049,.068)),s.mul(dark,s.range(z,.03,.32)))
    cells=s.node('TexVoronoi')
    s.set(cells,Vector=v,Scale=93.,Randomness=1.)
    pin=s.range(cells.outputs['Distance'],.009,.062,1.,0.)
    tint=s.node('SeparateXYZ',cells.outputs['Color']).outputs['Y']
    pin=s.mul(pin,s.mul(s.calc('POWER',tint,4.),s.mul(dark,s.range(z,.043,.22))))
    sky=s.plus(sky,s.plus(stars,s.scale((.45,.57,.75),pin)))
    sky=s.mix(s.node('LightPath').outputs['Is Diffuse Ray'],sky,s.scale(sky,.33))
    connect(s.tree,surface,s.node('MixShader',opening,surface.links[0].from_socket,s.node('Background',sky,1.).outputs[0]).outputs[0])
    return opening,dark,warm

def globe(sc):
    orb,phase,alpha=old.moon(sc)
    nt=orb.active_material.node_tree
    fresnel=next(n for n in nt.nodes if n.type=='FRESNEL')
    for link in list(fresnel.outputs[0].links):
        dst=link.to_socket
        nt.links.remove(link)
        dst.default_value=0.
    nt.nodes.remove(fresnel)
    # 球のテクスチャの暗部まで海と区別する。輪郭で輝度を足さない。
    for node in nt.nodes:
        if node.type=='MATH' and node.operation=='MULTIPLY' and abs(node.inputs[1].default_value-1.23)<.001:
            node.inputs[1].default_value=1.54
    return orb,phase,alpha

def bank(sc,idx,file):
    kind,depth,el,tilt,x,sx,sy,sz,speed,tau=BANKS[idx]
    data=bpy.data.volumes.new('Vapour '+str(idx))
    data.filepath=str(file)
    data.render.space='WORLD'
    data.grids.load()
    assert {'density','silver'}.issubset({g.name for g in data.grids})
    obj=bpy.data.objects.new('Evening cloud '+str(idx),data)
    sc.collection.objects.link(obj)
    obj.scale=(sx,sy,sz)
    obj.rotation_mode='QUATERNION'
    obj.visible_diffuse=obj.visible_shadow=False
    mat,s,out=material('Depth through cloud '+str(idx))
    density=s.node('Attribute',attribute_name='density').outputs['Fac']
    silver=s.node('Attribute',attribute_name='silver').outputs['Fac']
    volume=s.node('VolumePrincipled')
    volume.inputs['Density Attribute'].default_value=''
    gain=s.value('Light through water vapour',.18)
    cover=s.value('Optical depth',0.)
    tint=s.node('RGB').outputs[0]
    altitude=s.node('SeparateXYZ',s.node('NewGeometry').outputs['Position']).outputs['Z']
    bottom=s.value('Lowest cloud',-17.+depth*.003)
    vapour=s.mul(cover,s.range(s.mul(s.calc('SUBTRACT',altitude,bottom),1/depth),0.,.044))
    scale=s.mul(vapour,tau/sy)
    # 天空からの拡散光を残す。近景の薄い雲と銀縁で月を切り欠かない。
    silver=s.calc("ADD",silver,s.mul(density,(.098,.068,.065,.068,.067)[idx]))
    s.set(volume,Color=(0.,0.,0.),Density=s.mul(density,scale),Anisotropy=.36,
          Emission_Strength=s.mul(gain,s.mul(silver,scale)),Emission_Color=tint)
    connect(s.tree,out.inputs['Volume'],volume.outputs[0])
    data.materials.append(mat)
    return obj,(gain,cover,tint,bottom,None)

class Sky:
    def __init__(self,sc):
        self.files=[weather()/(name+'.vdb')for name in NAMES]
        for p in self.files:assert sha(p)==read(p.with_suffix('.json'))['sha256']
        self.world=atmosphere(sc)
        self.orb,self.phase,self.alpha=globe(sc)
        self.lamp=old.lighting(sc)
        self.banks=[bank(sc,i,self.files[r[0]])for i,r in enumerate(BANKS)]
        for n in range(-18,N+24):
            f=OFFSET+n
            direction=moon_dir(n)
            key(self.orb,f,location=center(n),rotation_quaternion=(-direction).to_track_quat('Z','Y'),scale=(radius(n),)*3)
            key(self.lamp,f,rotation_quaternion=(-direction).to_track_quat('-Z','Y'))
        for n in (-18,N+23):
            for (o,_),spec in zip(self.banks,BANKS):
                p,q=drift(n,spec)
                key(o,n+OFFSET,location=p,rotation_quaternion=q)
        for ob in [self.orb,self.lamp]+[o for o,_ in self.banks]:linear(ob)
    def update(self,n,variant):
        star=curve(n,32,30)
        evening=curve(n,4,34)
        night=curve(n,32,42)
        warm=1-curve(n,33,66)
        for socket,val in zip(self.world,(evening,night,warm)):socket.default_value=val
        self.phase.default_value=star
        self.alpha.default_value=curve(n,9,19)
        self.orb.hide_render=n<9 or variant in ('clear_sky','no_orb')
        self.lamp.hide_render=n<38
        self.lamp.data.energy=.47*curve(n,38,38)
        for i,(o,(gain,cover,tint,bottom,_)) in enumerate(self.banks):
            o.hide_render=n<=6 or variant in ('clear_sky','clear_moon')
            cover.default_value=curve(n,6,38)
            gain.default_value=(.385,.315,.28,.335,.29)[i]+.34*(1-star)
            tint.default_value=(*Vector((1.,.55,.27)).lerp(Vector(old.SILVER),star),1.)
        return dict(opening=evening,night=night,glow=warm,moon=star,lamp=self.lamp.data.energy)
    def state(self,n):
        return dict(frame=n,center=list(center(n)),radius=radius(n),direction=list(moon_dir(n)),
          clouds=[dict(position=list(drift(n,r)[0]),rotation=list(drift(n,r)[1]),settings=r)for r in BANKS])

def sea(sc):
    water=ocean.Water(sc)
    obj=water.obj
    obj.location=H-U*10.4
    obj.rotation_euler.z=-math.radians(AZ)
    nt=obj.active_material.node_tree
    s=Shader(nt)
    # シェーダーの世界入力を旧海岸軸に戻し、法線の乱れだけを新しい世界に回す。
    def rotate(v,angle):
        node=s.node('VectorRotate',rotation_type='Z_AXIS')
        s.set(node,Vector=v,Angle=math.radians(angle))
        return node.outputs[0]
    position=next(n for n in nt.nodes if n.type=='NEW_GEOMETRY').outputs['Position']
    sockets=[link.to_socket for link in position.links]
    local=s.plus(rotate(s.vec('SUBTRACT',position,tuple(H)),-ANGLE),tuple(old.HOME))
    for dst in sockets:connect(nt,dst,local)
    bump=next(n for n in nt.nodes if n.type=='BUMP')
    add=bump.outputs[0].links[0].to_node
    delta=add.inputs[1].links[0].from_socket
    connect(nt,add.inputs[1],rotate(delta,ANGLE))
    direct=next(n for n in nt.nodes if n.type=='VECT_MATH' and n.operation=='DOT_PRODUCT')
    direct.inputs[1].default_value=TURN@Vector((.877,-.302,.256))
    return water
