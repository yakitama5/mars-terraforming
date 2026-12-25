"""音響抑制用の散水が溝から噴出するガスに巻き込まれる体積。"""
import bpy
from materials import material
from flight import curve
import pressure


def shader(root):
    m,s,out=material('Thermal quench')
    vol=s.node('VolumePrincipled')
    vol.inputs['Density Attribute'].default_value=''
    s.out(out,'Volume',vol.outputs[0])
    def grid(name):
        return s.node('Attribute',attribute_name=name).outputs['Fac']
    d,v,fire=grid('density'),grid('mist'),grid('fire')
    wet=s.calc('DIVIDE',v,s.add(.0006,d))
    pos=s.node('TexCoord',object=root).outputs['Object']
    wave=s.value('Vertical drift',0.)
    amount=s.value('Water system',0.)
    point=s.plus(pos,s.scale((.81,.43,-1.8),wave))
    roll=s.noise(point,.873,4,.685,.467)
    ribs=s.noise(point,3.715,3,.67)
    weight=s.range(s.add(s.add(roll,s.mul(.239,ribs)),s.mul(.097,d)),.579,.821,.018,2.116)
    sigma=s.mul(s.mul(d,weight),amount)
    tint=s.range(wet,.19,.93)
    rgb=s.plus((.172,.159,.149),s.scale((.754,.825,.851),s.mul(tint,s.range(roll,.36,.652,.52,1.))))
    furnace=s.range(fire,.025,.158,0.,.724)
    s.set(vol,Density=sigma,Color=rgb,Anisotropy=.246,Emission_Color=(1.,.267,.063),
          Emission_Strength=s.mul(amount,s.mul(d,furnace)))
    return m,amount,wave


class Quench:
    def __init__(self,sc,root):
        self.inputs=[pressure.volume(i,True).with_suffix('.json') for i in range(163,345)]
        if not all(p.exists() for p in self.inputs):
            raise ValueError('散水の軌跡に欠測')
        v=bpy.data.volumes.new('Superheated water')
        v.filepath=str(pressure.volume(202,True))
        v.grids.load()
        v.velocity_grid='velocity'
        v.velocity_unit='SECOND'
        v.velocity_scale=1.
        v.render.space='WORLD'
        v.render.step_size=1.46
        self.field=o=bpy.data.objects.new('Deluge condensation',v)
        sc.collection.objects.link(o)
        o.parent=root
        o.location=(0.,-5.,12.)
        m,self.gain,self.wave=shader(root)
        v.materials.append(m)

    def update(self,n):
        o=self.field
        # 同じ60 Hzキャッシュを点火と排炎路への到達時刻にそろえる。
        n-=11
        o.hide_render=o.hide_viewport=not 163<=n<344
        if o.hide_render:
            return {}
        if not pressure.validate(n,True):
            raise ValueError('散水データに欠落')
        o.data.filepath=str(pressure.volume(n,True))
        o.data.grids.load()
        if not {'density','mist','fire','velocity'}.issubset({g.name for g in o.data.grids}):
            raise ValueError('水蒸気格子')
        self.wave.default_value=(n-162.)/30.
        self.gain.default_value=(.553+1.16*curve(n,229,23))*(1.-curve(n,311,21))
        return dict(frame=n,gain=self.gain.default_value,source=o.data.name)
