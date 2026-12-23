"""AURORAの真空噴流。ベルの内壁から、希薄になる外縁と高温の軸を別々に積分。"""
from math import pi,sin,cos
import bpy
from mathutils import Vector as V
from orbital_ship import lamp
from moon_path import SCALE
from materials import material
from flight import curve

LENGTH=24.
RING=-18.
START=-1.411


def beam(s,point,j):
    velocity=s.value('Axial advection',0.)
    flicker=s.value('Flux',1.)
    co=s.plus(s.node('TexCoord').outputs['Object'],(-point[0],0.,-point[2]))
    p=s.node('SeparateXYZ',co).outputs
    d=s.mul(p[1],-1.)
    u=s.calc('MAXIMUM',d,0.)
    r=s.calc('SQRT',s.add(s.mul(p[0],p[0]),s.mul(p[2],p[2])))
    field=s.plus(s.vec('MULTIPLY',co,(2.17,.326,2.17)),s.node('CombineXYZ',0.,velocity,0.).outputs[0])
    fine=s.noise(field,4.22,3,.513,.084)
    flow=s.noise(field,.961,3,.651,.266)
    turbulence=s.add(.671,s.add(s.mul(fine,.179),s.mul(flow,.477)))
    def fall(rate):
        return s.calc('EXPONENT',s.mul(u,-rate))
    def column(start,divergence,strength):
        width=s.add(start,s.mul(divergence,u))
        rr=s.calc('DIVIDE',r,s.mul(width,turbulence))
        radial=s.calc('EXPONENT',s.mul(s.mul(rr,rr),-2.817))
        return s.mul(radial,s.calc('DIVIDE',strength,s.mul(width,width)))
    # 高温部→淡青の中心→拡散する外縁。真空中なので衝撃波の菱形や煙の浮力は加えない。
    halo=s.mul(column(.928,.235,.131),fall(.098))
    core=s.mul(column(.291,.027,.366),fall(.163))
    hot=s.mul(column(.454,.147,1.304),fall(2.332))
    mix=s.plus(s.scale((.127,.265,1.),halo),s.scale((.233,.478,1.),core))
    mix=s.plus(mix,s.scale((1.,.295,.053),hot))
    fade=s.mul(s.range(d,START,START+.056),s.range(d,LENGTH*.42,LENGTH,1.,0.))
    energy=s.mul(s.mul(flicker,s.mul(turbulence,fade)),1./SCALE)
    return s.scale(mix,energy),velocity,flicker


def plume(axes):
    # 同一の密度場で加算。別の閉曲面を横切るたびに積分が始まり直す境界を取り除く。
    m,s,out=material('Vacuum | three nozzles')
    jets=[beam(s,p,j) for j,p in enumerate(axes)]
    v=s.node('VolumePrincipled')
    mix=s.plus(jets[0][0],s.plus(jets[1][0],jets[2][0]))
    s.set(v,Density=0.,Emission_Strength=1.,Emission_Color=mix,Blackbody_Intensity=0.)
    s.out(out,'Volume',v.outputs[0])
    return m,jets


def shell(group,root,name,axes):
    # 三つの軸と端の希薄域をまとめて包む。向きは外側が正。
    vertices=[]
    faces=[]
    count=48
    for d,radius in [(START,3.453),(LENGTH,13.789)]:
        k=len(vertices)
        for i in range(count):
            t=i*2*pi/count
            vertices.append((radius*cos(t),-d,radius*sin(t)))
            if k:
                j=k+(i+1)%count
                faces.append((k+i-count,j-count,j,k+i))
    faces.append(tuple(reversed(range(count))))
    faces.append(tuple(range(k,k+count)))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    o=bpy.data.objects.new(name,mesh)
    group.objects.link(o)
    o.parent=root
    o.scale=[1./root.scale.x]*3
    o.location=V((0.,RING,0.))/root.scale.x
    mat,jets=plume(axes)
    mesh.materials.append(mat)
    o.visible_shadow=False
    return o,jets


class Engines:
    def __init__(self,group,root,objects):
        self.lights=[]
        self.axes=[]
        self.tolerance=[]
        for j in range(3):
            bell=objects[f'bell_{j}']
            p=bell.location*root.scale.x
            mouth=V((p.x,RING,p.z))
            self.tolerance.append(abs(p.y-RING))
            self.axes.append(list(mouth))
            pool=lamp(group,root,'Nozzle glow '+str(j+1),19.,(1.,.259,.056),
                      mouth-V((0.,.33,0.)),mouth+V((0.,1.,0.)),.54,.54,spec=.481)
            pool.data.shape='DISK'
            self.lights.append(pool)
        self.volume,self.jets=shell(group,root,'Magnetic exhaust',self.axes)

    def update(self,n,seen,disable=False):
        for j,(pool,(_,v,flux)) in enumerate(zip(self.lights,self.jets,strict=True)):
            strength=1.+.036*sin(.546*n+j*2.12)+.027*sin(.293*n+j*2.791)
            v.default_value=.134*n+4.179*j
            flux.default_value=strength*(1.-.335*curve(n,412,139))
            pool.data.energy=19.*SCALE**2*strength
            # 3灯を同時に除くと機内の固定環に落ちる陰が変わる。光路を保ち体積だけ外す。
            pool.hide_render=pool.hide_viewport=disable
        self.volume.hide_render=self.volume.hide_viewport=disable or not seen
        return dict(count=3,lit=bool(seen and not disable),lights=0 if disable else 3,
                    axis=self.axes,offset_m=self.tolerance)
