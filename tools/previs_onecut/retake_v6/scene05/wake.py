"""F-1の出口の5本の芯と、空気を巻き込む共通の下流。散水の粒と煤は別の時計。"""
import bpy
import numpy as np
from materials import Shader,material
from base05 import read,sha
import rake as grid
import axial
from ascent import RELEASE,smooth,height
import spray
import drizzle


def hot_core(shot):
    lamp=shot.burn.cells.shaders['fuel'][0]
    s=Shader(lamp.node_tree)
    hot=next(n for n in s.tree.nodes if n.type=='BLACKBODY')
    vol=next(n for n in s.tree.nodes if n.bl_idname=='ShaderNodeVolumePrincipled')
    temp=hot.inputs[0].links[0].from_socket
    strength=vol.inputs['Emission Strength'].links[0].from_socket
    pos=s.node('TexCoord',object=shot.cape.hero).outputs['Object']
    z=s.node('SeparateXYZ',pos).outputs[2]
    # ベル底近くの薄い暗線、続く短い衝撃波。出口を浮かせないよう微量の放射は残す。
    shroud=s.range(z,-.18,-2.03,.091,.987)
    ripple=s.add(1.,s.mul(.154,s.calc('SINE',s.mul(z,4.31))))
    s.out(hot,0,s.range(temp,1370,4210,1534.,4518.))
    s.set(vol,Emission_Strength=s.mul(s.mul(strength,shroud),ripple))


def veil(shot):
    # 青をベタ面にしない。噴煙の背後にも高度方向の小さな薄雲と、水平線からの散乱が残る。
    tree=shot.cape.sky.node_tree
    s=Shader(tree)
    out=next(n for n in tree.nodes if n.type=='OUTPUT_WORLD')
    fade=out.inputs[0].links[0].from_node
    assert fade.type=='MIX_SHADER'
    source=fade.inputs[2].links[0].from_socket
    co=s.node('TexCoord').outputs['Normal']
    cirrus=s.noise(s.vec('MULTIPLY',co,(1.3,4.4,1.5)),2.7,5,.593,.257)
    streak=s.noise(s.vec('MULTIPLY',co,(3.3,10.7,1.1)),3.12,3,.624,.259)
    mask=s.mul(s.range(cirrus,.36,.74,.131,1.),s.range(streak,.22,.63,.351,1.19))
    gleam=s.node('Background',(.37,.508,.712,1.),1.14).outputs[0]
    dial=s.value('Diffused daylight',0.)
    s.out(fade,2,s.node('MixShader',s.mul(dial,s.add(.41,mask)),source,gleam).outputs[0])
    return dial


def exhaust(shot):
    m,s,out=material('Sooty kerosene | inflow and secondary combustion')
    m.cycles.emission_sampling='NONE'
    coeff=[s.node('Attribute',attribute_name=name).outputs['Fac'] for name in grid.TAGS]
    den,heat,rim=coeff
    mask=s.value('Hot gas aperture',0.)
    emit=s.value('Release luminosity',1.)
    absorb=s.value('Extinction with travel',1.)
    shift=s.value('Convection',0.)
    pos=s.node('TexCoord',object=shot.cape.hero).outputs['Object']
    z=s.node('SeparateXYZ',pos).outputs[2]
    adv=s.plus(pos,s.scale((-.957,1.624,35.1),shift))
    shear=s.vec('MULTIPLY',adv,(1.129,1.056,.37))
    n=s.noise(shear,.466,4,.67,.213)
    fine=s.noise(adv,1.23,3,.618,.24)
    swirl=s.node('TexVoronoi',feature='F1')
    s.set(swirl,Vector=shear,Scale=.541,Randomness=1.)
    peel=s.range(swirl.outputs['Distance'],.19,.83,1.,0.)
    churn=s.add(s.mul(n,.612),s.add(s.mul(.283,fine),s.mul(.105,peel)))
    vapor=s.mul(den,s.range(churn,.292,.67,.076,1.091))
    # 低密度の混合部は暗い谷を残し、濃い縦渦だけに二次燃焼を回す。
    streak=s.noise(s.vec('MULTIPLY',adv,(.74,.74,.173)),.868,3,.662,.17)
    plume=s.add(s.mul(churn,.701),s.mul(.299,streak))
    # 軸方向に長く引き伸ばされた外縁の乱れ。高温の芯から外へ向かい、
    # 低温の筋が入った巻き込み層、未燃分、再点火域に分ける。
    # 削れ方は密度にも反映する。大きな熱斑を筋によって分け、広範囲が同じ温度にならないようにする。
    tail=s.range(streak,.289,.698,.74,1.117)
    burn=s.mul(tail,s.mul(heat,s.range(plume,.351,.622,.237,1.266)))
    core=s.range(burn,.048,.916,970.,3690.)
    temp=s.add(core,s.mul(200.,peel))
    outer=s.mul(rim,s.range(churn,.28,.642,.041,1.39))
    # 下流は高温域から煤が混ざる層へ切り替える。低い所の白い板状の二次燃焼を防ぐ。
    hot=s.mul(burn,s.range(streak,.364,.653,.264,1.307))
    field=s.mul(s.add(hot,s.mul(.008,outer)),s.range(z,-14.,-82.,.497,.041))
    envelope=s.range(z,-66.,-116.,1.,0.)
    emissive=s.mul(field,envelope)
    absorption=s.mul(s.add(s.mul(vapor,.084),s.mul(.288,outer)),s.range(z,-51.,-125.,1.,.046))
    vol=s.node('VolumePrincipled')
    vol.inputs['Density Attribute'].default_value=''
    # 5.3.1のGPUコンパイルでVolume内のMixRGBが落ちるため、同じ線形補間をベクトル演算で構成。
    tone=s.plus((.253,.196,.133),s.scale((-.205,-.162,-.111),s.range(outer,.04,.52)))
    s.set(vol,Color=tone,Density=s.mul(absorb,s.mul(mask,absorption)),Anisotropy=.238,
          Emission_Color=s.node('Blackbody',temp).outputs[0],Emission_Strength=s.mul(emit,s.mul(mask,emissive)))
    s.out(out,'Volume',vol.outputs[0])
    return m,mask,shift,emit,absorb

class Wake:
    def __init__(self,shot):
        self.manifest=info=read(grid.VDB.with_suffix('.json'))
        assert info['sha256']==sha(grid.VDB) and info['source']==sha(grid.Path(grid.__file__))
        hot_core(shot)
        self.sky=veil(shot)
        vol=bpy.data.volumes.new('Common turbulent wake')
        vol.filepath=str(grid.VDB)
        vol.render.space='WORLD'
        vol.render.step_size=1.27
        vol.grids.load()
        assert set(grid.TAGS)=={g.name for g in vol.grids}
        m,self.mask,self.drift,self.emit,self.absorb=exhaust(shot)
        shot.shear=[axial.attach(shot,shot.burn.cells.shaders['fuel'][0],True),axial.attach(shot,m,False)]
        vol.materials.append(m)
        self.stream=obj=bpy.data.objects.new('Column | five nozzles',vol)
        shot.sc.collection.objects.link(obj)
        obj.location=(0,0,-.5*grid.L)
        obj.scale=grid.STEP
        obj.parent=shot.cape.hero
        obj.visible_diffuse=False
        obj.visible_glossy=True
        self.water=shot.deluge
        self.jet=shot.burn.cells
        self.bump=shot.burn.water.gain
        # 一旦飛び出した水は空間で減速し、急な散水停止で消さない。
        self.pressure=drizzle.pressure
        spray.wet=drizzle.pressure

    def steam(self,f):
        n=f+97
        w=self.water
        self.droplets={}
        # 最長2.19秒の粒まで水が戻った後に表示を外す。
        if n<=161 or n>624:return w.update(n)
        # 高圧水の残りを飛沫として撮影し、機体が離れた後も水が地表へ戻る。
        ice=drizzle.frost(spray,w,f)
        amount=float(self.pressure(n))
        w.sheet.obj.hide_render=w.sheet.obj.hide_viewport=amount<.004
        w.fan.obj.hide_render=w.fan.obj.hide_viewport=amount<.004
        if amount>=.004:
            w.fan.time.default_value=n/30.
            spray.animate(w.fan.obj,f,w.fan.mesh(n),30.*(w.fan.mesh(n+.5)-w.fan.mesh(n-.5)))
            pos=w.sheet.mesh(n)
            v=30.*(w.sheet.mesh(n+.5)-w.sheet.mesh(n-.5))
            spray.animate(w.sheet.obj,f,pos,v)
        p,v,sizes,t=drizzle.drops(spray,w,f)
        self.droplets['primary']=drizzle.sample(p,v,sizes,t)
        drops=w.cloud.show(f,p,v,sizes,1.7+5.*np.exp(-3.2*t))
        p,v,splashes,t=drizzle.splinters(spray,w,f)
        self.droplets['secondary']=drizzle.sample(p,v,splashes,t)
        return [drops,ice,w.splash.show(f,p,v,splashes,1.81)]

    def update(self,f):
        self.sky.default_value=.182*smooth(f,231,532)
        radiance=smooth(height(f),3.67,13.)*(1.-smooth(f,718,740))
        self.stream.hide_viewport=self.stream.hide_render=radiance<=.00001
        self.mask.default_value=radiance
        self.drift.default_value=(f-RELEASE)/30.
        return dict(weight=radiance,clock=self.drift.default_value,file=self.manifest['sha256'])
