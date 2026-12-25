"""火の粉の中のシーン境界。月面の冒頭でも同じ世界空間を連続使用する。"""
from math import sin
import bpy
import numpy as np
from mathutils import Vector
from materials import material
from flight import curve
from liftoff import end
from plume import light
from optical_flare import Glass
from blackout import Eddy
import pressure
from spray import Flecks,value_noise


def particle_material(name,hot):
    m,s,out=material(name)
    if hot:
        inc=s.node('Emission',(1.,.252,.041,1.),9.47)
        s.out(out,'Surface',inc.outputs[0])
    else:
        p=s.node('BsdfPrincipled')
        s.set(p,Base_Color=(.083,.058,.047),Roughness=.726,Metallic=.209)
        s.out(out,'Surface',p.outputs[0])
    return m


class Cinders:
    def __init__(self,sc,root,count,hot):
        name='Sparks' if hot else 'Soot flakes'
        self.particles=Flecks(sc,root,name,count,particle_material(name,hot))
        rng=np.random.default_rng(75+int(hot))
        self.depth=rng.uniform(.73,6.82,count)
        self.depth[::9]=rng.uniform(.164,.82,len(self.depth[::9]))
        self.born=rng.uniform(303.,366.,count)
        self.life=rng.uniform(7.,28.,count)
        self.glow=rng.uniform(.0016,.013,count)
        self.glow[::9]*=.43
        self.hot=hot
        self.base=np.stack([rng.uniform(-1.,1.41,count)*self.depth,
                            rng.uniform(-.81,.27,count)*self.depth+np.maximum(0.,344.-self.born)*.25,
                            -self.depth],axis=1)
        self.v=rng.normal(size=(count,3))*[1.31,1.37,.378]+[-2.31,2.04,.51]
        self.v[::9]*=.32
        self.g=np.array([1.11,-.66,2.91])

    def update(self,n,offset):
        if n<=304 or n>=381:
            return self.particles.show(n-offset)
        t=(n-self.born)/30.
        u=t*30./self.life
        phase=value_noise(u*7.)*value_noise(2.1*(1.-u))
        h=self.base+t[:,None]*self.v+t[:,None]**2*(self.g*.5)
        velocity=self.v+t[:,None]*self.g
        size=self.glow*phase*value_noise(-h[:,2]*8.)*(1.-curve(n,361,20))
        return self.particles.show(n-offset,h,velocity,size,1.76 if self.hot else 1.194)


def turbulent(root):
    m,s,out=material('Advected soot and droplets')
    vol=s.node('VolumePrincipled')
    vol.inputs['Density Attribute'].default_value=''
    s.out(out,'Volume',vol.outputs[0])
    def grid(name):
        return s.node('Attribute',attribute_name=name).outputs['Fac']
    sigma=grid('density')
    steam=grid('mist')
    flame=grid('fire')
    cover=s.value('Smoke edge',0.)
    fire=s.value('Unburnt fuel',0.)
    mix=s.calc('DIVIDE',steam,s.add(.001,sigma))
    flow=s.value('Advected vortices',0.)
    pos=s.node('TexCoord',object=root).outputs['Object']
    advect=s.plus(pos,s.scale((.48,-.78,.26),flow))
    grain=s.noise(advect,6.771,4,.671,.135)
    core=s.add(s.mul(.751,s.noise(advect,2.14,4,.675,.446)),s.mul(.249,grain))
    shred=s.range(s.add(core,s.mul(.072,sigma)),.454,.667,.145,1.881)
    den=s.mul(shred,s.mul(cover,s.mul(sigma,s.range(mix,.0,.68,4.23,1.018))))
    # Cycles 5.3.1 の体積最適化が旧MixRGBの未接続入力を辿らないよう線形和で記述。
    soot=s.plus((.446,.451,.523),s.scale((-.355,-.364,-.419),s.range(sigma,.09,1.37)))
    color=s.plus(soot,s.scale(s.vec('SUBTRACT',(.894,.912,.934),soot),mix))
    # 数値流体の火炎面で周囲の冷たい空気が混入する領域を分ける。
    T=s.range(flame,.051,1.47,1040.,2770.)
    peel=s.range(core,.418,.556,1.62,.002)
    bright=s.mul(peel,s.mul(fire,s.mul(flame,s.range(flame,.124,1.32,.018,1.31))))
    warm=s.node('Blackbody',T).outputs[0]
    s.set(vol,Color=color,Density=den,Anisotropy=.214,Emission_Color=warm,Emission_Strength=bright)
    return m,cover,fire,flow


def motion(n):
    late=curve(n,361,27)
    return Vector((-6.04*late,1.76*late,-4.88))


def density(n):
    return curve(n,335,13)*(1.-curve(n,364,25))


def lighting(n):
    power=curve(n,334.,14.)*(1.-curve(n,360.,16.))
    return power*(1.+.069*sin(n*.646)+.036*sin(n*.911))


class Veil:
    def __init__(self,sc,offset=0):
        self.sc=sc
        self.glass=None
        self.offset=offset
        p,q,*rest=end(360)
        self.root=bpy.data.objects.new('Smoke reference',None)
        sc.collection.objects.link(self.root)
        self.root.rotation_mode='QUATERNION'
        self.root.rotation_quaternion=q
        self.root.location=p
        self.sparks=Cinders(sc,self.root,974,True)
        self.ash=Cinders(sc,self.root,1087,False)
        self.sun=light(sc,self.root,'Exhaust behind the vapour',(1.,.571,.227),.221,(-1.74,.341,-4.17))
        self.rim=light(sc,self.root,'Burning lip',(1.,.241,.073),.29,(1.71,-.767,-3.744))
        self.bounce=light(sc,self.root,'Scattered by steam',(.511,.734,1.),.663,(2.414,1.925,-2.02))
        self.coal=Eddy(sc,self.root,offset)
        self.inputs=self.coal.inputs+[pressure.volume(i).with_suffix('.json') for i in range(323,392)]
        if not all(path.exists() for path in self.inputs):
            raise ValueError('流体シーケンスが不足')
        shader,self.weight,self.hot,self.clock=turbulent(self.root)
        v=bpy.data.volumes.new('Metal fluid')
        if not pressure.validate(323):
            raise ValueError('先頭の流体データが変化')
        v.filepath=str(pressure.volume(323))
        v.grids.load()
        if not {'density','mist','fire','velocity'}.issubset({g.name for g in v.grids}):
            raise ValueError('流体格子')
        v.velocity_grid='velocity'
        v.velocity_unit='SECOND'
        v.velocity_scale=1.
        v.render.space='WORLD'
        v.render.step_size=.47
        self.sheet=o=bpy.data.objects.new('Steam front',v)
        o.parent=self.root
        sc.collection.objects.link(o)
        o.data.materials.append(shader)
        from flight import key
        from camera_path import linear
        for n in range(322,394):
            key(o,n-offset,location=motion(n))
        linear(o)

    def update(self,n):
        t=n+self.offset
        high=lighting(t)
        if self.glass is None:
            self.glass=Glass(self.sc)
        flare=self.glass.update(self.sun,high*curve(t,336.,13.)*.811)
        self.sun.data.energy=1374.*high
        self.rim.data.energy=33.*high
        self.bounce.data.energy=381.*high
        flow=self.weight.default_value=density(t)
        self.hot.default_value=high*13.3
        self.clock.default_value=(t-360)/30.
        obj=self.sheet
        obj.hide_viewport=obj.hide_render=flow<=0.
        if flow>0.:
            if not pressure.validate(t):
                raise ValueError('撮影対象の流体データが変化')
            obj.data.filepath=str(pressure.volume(t))
            obj.data.grids.load()
        return dict(active=flow>0.,mass=flow,fire=high,frame=t,flare=flare,
                    sparks=self.sparks.update(t,self.offset),ash=self.ash.update(t,self.offset),
                    foreground=self.coal.update(t))

    def state(self):
        import json
        track=[]
        for t in (359,360,361):
            grid=json.loads(pressure.volume(t).with_suffix('.json').read_text())
            track.append(dict(frame=t,grid=grid,center=list(motion(t)),mass=density(t),light=lighting(t)))
        return dict(origin=list(self.root.location),orientation=list(self.root.rotation_quaternion),track=track,
                    particles=dict(seed=[76,75],totals=[974,1087],fps=30),daylight=0.,extinction_per_m=7.2)
