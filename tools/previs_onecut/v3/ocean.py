"""設計室の窓から続く海。水塊は閉じ、白泡・露光内の変位は波ごとの速度場から得る。"""
from math import radians
import bpy
import numpy as np
from mathutils import Vector
from materials import material
from swell import Ocean, seconds, SEED
from retime import curves

ORIGIN=Vector((-25.3525,16.5572,240.))
AZ=106.


def surface():
    m,s,out=material('Pacific • capillary waves, breaking ridges and extinction')
    geom=s.node('NewGeometry')
    pos=geom.outputs['Position']
    advect=s.node('CombineXYZ')
    p=s.plus(pos,advect.outputs[0])
    foam=s.node('Attribute',attribute_name='windrows').outputs['Fac']
    layer=s.noise(s.vec('MULTIPLY',p,(1.46,.93,1.)),1.15,5,.63,.31)
    streak=s.noise(s.vec('MULTIPLY',p,(2.71,1.,1.)),2.65,4,.58,.15)
    mist=s.noise(p,13.,2.6,.65,.22)
    sparkle=s.add(s.mul(layer,.46),s.mul(streak,.54))
    froth=s.mul(s.range(foam,.018,.39),s.range(sparkle,.43,.6,.16,1.))
    tip=s.add(s.range(foam,.24,.85,0.,.56),s.mul(.54,froth))
    bubbles=s.mul(tip,s.range(mist,.19,.53,.32,1.))
    tint=s.mix(s.range(layer,.2,.77),(.005,.036,.077),(.019,.123,.155))
    base=s.mix(bubbles,tint,(.78,.86,.94))
    gloss=s.add(s.add(.042,s.mul(streak,.074)),s.mul(.32,bubbles))
    dist=s.node('CameraData').outputs['View Distance']
    # 一番細かいうねりは投影サイズに応じて傾斜分布に移す。風下に並ぶ毛細波、
    # 主波を斜めに横切る短い風波を、別の波長と移流で合成する。
    near=s.range(dist,70.,416.,1.,0.)
    middle=s.range(dist,136.,1760.,1.,0.)
    waves=s.mul(middle,s.add(sparkle,s.mul(mist,.135)))
    bump=s.node('Bump')
    s.set(bump,Strength=.33,Distance=.058,Height=waves)
    def slope(coord,freq,ratio,amount):
        n=s.node('TexNoise')
        s.set(n,Vector=s.vec('MULTIPLY',coord,ratio),Scale=freq,Detail=3.1,Roughness=.54,Distortion=.31)
        dev=s.vec('SUBTRACT',n.outputs['Color'],(.5,.5,.5))
        return s.scale(s.vec('MULTIPLY',dev,(1.,.71,.0)),amount)
    capillary=slope(p,2.85,(1.22,.83,1.),s.mul(.52,near))
    wind=slope(s.plus(p,s.scale(advect.outputs[0],-.73)),.67,(2.6,.84,1.),s.add(.035,s.mul(.415,middle)))
    normal=s.node('VectorMath',s.plus(bump.outputs[0],s.plus(wind,capillary)),operation='NORMALIZE').outputs[0]
    angle=s.node('Fresnel',1.333,normal).outputs[0]
    glass=s.node('BsdfPrincipled')
    s.set(glass,Base_Color=base,Metallic=0.,IOR=1.333,Roughness=gloss,Normal=normal,
          Transmission_Weight=s.mul(.91,s.calc('SUBTRACT',1.,bubbles)))
    # 月光を受けた半透明の薄い峰の体積散乱。泡と同じ圧縮場を使う。
    through=s.mul(foam,s.calc('SUBTRACT',1.,angle))
    # 天空の広い光源からの散乱は水の深い側で青く沈む。
    slope_lit=s.vec('DOT_PRODUCT',normal,(.877,-.302,.256))
    face=s.range(slope_lit,.018,.514,.109,.471)
    crest=s.scale((.024,.065,.121),s.add(face,s.mul(through,.373)))
    skim=s.scale((.11,.197,.288),s.mul(bubbles,1.03))
    s.set(glass,Emission_Color=s.plus(crest,skim),Emission_Strength=1.)
    # 大気による遠方のコントラスト低下。水平線に鏡面の白い帯を立てない。
    haze=s.range(dist,229.,1840.,0.,.959)
    distant=s.node('Emission',(.027,.055,.106),1.)
    s.out(out,'Surface',s.node('MixShader',haze,glass.outputs[0],distant.outputs[0]).outputs[0])
    absorb=s.node('VolumeAbsorption',(.13,.68,.88,1),.29)
    s.out(out,'Volume',absorb.outputs[0])
    return m,advect


def box(ocean):
    ny,nx=ocean.size
    ids=np.arange(nx*ny,dtype=np.int32).reshape(ny,nx)
    rim=np.concatenate([ids[0,:-1],ids[:-1,-1],ids[-1,:0:-1],ids[:0:-1,0]])
    origin=ocean.rest.reshape(-1,3)
    depth=origin[rim].copy()
    depth[:,2]=-58.
    depth_ids=len(origin)+np.arange(len(depth),dtype=np.int32)
    points=np.concatenate([origin,depth])
    surface=np.stack([ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1]],axis=-1).reshape(-1,4)
    walls=np.stack([rim,depth_ids,np.roll(depth_ids,-1),np.roll(rim,-1)],axis=-1)
    index=np.concatenate([surface.ravel(),walls.ravel(),depth_ids[::-1]])
    nfaces=len(surface)+len(walls)+1
    mesh=bpy.data.meshes.new('Closed water column')
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set('co',points.ravel())
    mesh.loops.add(len(index))
    mesh.loops.foreach_set('vertex_index',index)
    mesh.polygons.add(nfaces)
    mesh.polygons.foreach_set('loop_start',np.arange(nfaces,dtype=np.int32)*4)
    mesh.polygons.foreach_set('use_smooth',np.arange(nfaces)<len(surface))
    mesh.update(calc_edges=True)
    return mesh,len(origin),points


class Water:
    def __init__(self,sc):
        self.wave=Ocean(nx=780,ny=660)
        self.mesh,self.limit,self.xyz=box(self.wave)
        obj=bpy.data.objects.new('Offshore • progressive swell',self.mesh)
        sc.collection.objects.link(obj)
        self.obj=obj
        obj.rotation_euler.z=-radians(AZ)
        obj.location=ORIGIN
        m,self.drift=surface()
        self.mesh.materials.append(m)
        self.foam=self.mesh.attributes.new('windrows','FLOAT','POINT')
        self.mask=np.zeros(len(self.xyz),'f')
        self.rest=obj.shape_key_add(name='Basis')
        self.next=obj.shape_key_add(name='Lagrangian velocity')
        self.next.slider_min=-1.
        self.next.value=0.
        self.next.keyframe_insert('value',frame=0.)
        self.next.value=1.
        self.next.keyframe_insert('value',frame=1.)
        self.speed=next(iter(curves(self.mesh.shape_keys.animation_data.action)))
        for k in self.speed.keyframe_points:
            k.interpolation='LINEAR'
        obj.cycles.use_deform_motion=True
        obj.cycles.motion_steps=1
        obj.hide_render=obj.hide_viewport=True

    def update(self,n,f,visible):
        self.obj.hide_render=self.obj.hide_viewport=not visible
        if not visible:
            return None
        t=seconds(n)
        p,v,foam,jac=self.wave.solve(t)
        if not np.isfinite(p).all() or np.min(jac)<.18:
            raise ValueError(('水面の自己交差',n))
        self.mask[:self.limit]=foam.ravel()
        self.foam.data.foreach_set('value',self.mask)
        self.xyz[:self.limit]=p.reshape(-1,3)
        self.mesh.vertices.foreach_set('co',self.xyz.ravel())
        self.rest.data.foreach_set('co',self.xyz.ravel())
        self.xyz[:self.limit]+=v.reshape(-1,3)/30
        self.next.data.foreach_set('co',self.xyz.ravel())
        a,b=self.speed.keyframe_points
        a.co=(f-1,-1)
        b.co=(f+1,1)
        self.speed.update()
        self.mesh.shape_keys.animation_data.action.update_tag()
        self.mesh.shape_keys.update_tag()
        self.mesh.update()
        for socket,value in zip(self.drift.inputs,(t*.38,-t*.116,0.)):
            socket.default_value=value
        return dict(time_s=t,minimum=float(jac.min()),whitecaps=float((foam>.2).mean()))

    def handoff(self,n):
        return dict(seed=SEED,origin=list(ORIGIN),azimuth=AZ,grid=self.wave.size,
                    profile=[self.wave.profile(seconds(f)) for f in (n-1,n,n+1)])
