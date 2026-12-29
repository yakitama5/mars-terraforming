"""噴口を追った後で、打上げ台を回り込む冷たい低層の蒸気を通過。"""
from math import radians
import bpy
import pressure
from materials import material
from flight import key
from camera_path import linear
from base05 import sha
from ascent import smooth


class Bank:
    def __init__(self,shot):
        # 蒸気を画面に貼らず、終端まで残る別の煙の約4m奥で横切らせる。
        root=shot.eclipse.ash.root
        m,s,out=material('Ground return | pressure water')
        m.cycles.emission_sampling='NONE'
        volume=bpy.data.volumes.new('Settling plume')
        volume.filepath=str(pressure.volume(323))
        volume.grids.load()
        volume.velocity_grid='velocity'
        volume.velocity_unit='SECOND'
        volume.velocity_scale=1.
        volume.render.space='WORLD'
        volume.render.step_size=.72
        volume.materials.append(m)
        self.v=volume
        o=self.bank=bpy.data.objects.new('Apron | curling steam',volume)
        shot.sc.collection.objects.link(o)
        o.parent=root
        o.scale=(1.48,1.35,1.17)
        o.rotation_euler.z=radians(-47.)
        o.visible_glossy=False
        o.visible_diffuse=False
        for f in range(686,743):
            t=(f-715.)/30.
            key(o,f,location=(2.37-4.9*t,-1.56+1.816*t,-9.842+1.08*t))
        linear(o)
        self.strength=s.value('Cooling water',0.)
        self.time=s.value('Time in ground fog',0.)
        sigma,water=[s.node('Attribute',attribute_name=k).outputs['Fac']for k in ('density','mist')]
        x=s.node('TexCoord',object=o).outputs['Object']
        adv=s.plus(x,s.scale((.51,.373,-.554),self.time))
        chop=s.noise(adv,3.24,4,.639,.227)
        fume=s.mul(sigma,s.range(chop,.362,.684,.126,1.64))
        den=s.mul(self.strength,s.mul(fume,.776))
        mix=s.calc('DIVIDE',water,s.add(.01,sigma))
        color=s.plus((.523,.546,.583),s.scale((.328,.345,.36),mix))
        vol=s.node('VolumePrincipled')
        vol.inputs['Density Attribute'].default_value=''
        # 光学厚の薄い部分には空と排気の逆光。燃焼域そのものは別の格子で解く。
        s.set(vol,Density=den,Color=color,Anisotropy=.514,Emission_Color=(.848,.764,.694),
              Emission_Strength=s.mul(den,s.range(chop,.331,.696,1.017,.245)))
        s.out(out,'Volume',vol.outputs[0])

    def update(self,f,visible):
        t=f-366
        mass=(.15*smooth(f,697,710)+.85*smooth(f,705,725))*(1.-smooth(f,725,739)) if visible else 0.
        self.bank.hide_render=self.bank.hide_viewport=mass==0.
        self.strength.default_value=1.358*mass
        self.time.default_value=(f-715)/30.
        if mass>0:
            assert 323<=t<=391 and pressure.validate(t)
            src=pressure.volume(t)
            self.v.filepath=str(src)
            self.v.grids.load()
            return dict(t=t,mass=mass,before_evaluation=list(self.bank.location),hash=sha(src))
        return dict(t=t,mass=0.)


def front(shot,f,group):
    from ascent import DELTA
    ash=shot.eclipse.ash
    # 露光で重なる59番と257番の火の粉。発生面の未使用の座標に一方の始点だけを移す。
    # 745.016fで消滅し、煙幕の受け渡しでは全粒子の初期値を復元する。
    origin=(.8223389173490105,-.07057134642706542,-1.2364959318960698)
    ash.sparks.base[59]=origin
    displaced=737<=f<=745
    if displaced:ash.sparks.base[59]+=(-.08,-.128,0.)
    meta=shot.eclipse.front(f-DELTA)
    # 密度と無関係に未燃分が強く発光していた。火炎面の厚みと光学厚から光路を結ぶ。
    # 先に冷たい蒸気へ暖色が反射し、後から高温の渦が近づく。
    tau=meta['actual_density']
    blend=smooth(f,713.,724.)*(1.-smooth(f,728.,741.))
    dense=meta['actual_density']
    if blend>0.:
        # 薄い煤を蒸気の奥から先に通す。F724〜726だけに偏った旧来の増加を20コマに分散。
        dense=.132*smooth(f,713.,729.)+.868*smooth(f,723.,742.)
        tau=dense
        if not meta['active']:
            t=meta['frame']
            assert 323<=t<=391 and pressure.validate(t)
            ash.sheet.data.filepath=str(pressure.volume(t))
            ash.sheet.data.grids.load()
            ash.sheet.hide_render=ash.sheet.hide_viewport=False
        ash.weight.default_value=dense
    shot.cooling.default_value=blend
    ash.sheet.data.render.step_size=shot.base_step*(1.-.27*blend)if group!='coarse'else shot.base_step
    meta.update(original_density=meta['actual_density'],actual_density=ash.weight.default_value,
                active=not ash.sheet.hide_render,water_scatter=blend,step=ash.sheet.data.render.step_size)
    wet=smooth(f,721,742)
    heat=wet**3.35*tau**1.62
    if group=='noheat':heat=0.
    ash.hot.default_value*=heat
    ash.rim.data.energy*=.19+.81*wet
    ash.sun.data.energy*=.32+.68*wet
    ash.bounce.data.energy*=1.+.311*(1.-wet)
    meta.update(hot=ash.hot.default_value,heat_gain=heat,displaced=displaced,
                lamps=[x.data.energy for x in (ash.sun,ash.bounce,ash.rim)])
    return meta
