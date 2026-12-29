"""ベルの出口は煤で暗く、酸素と混合して着火した領域だけが空気と濡れ面を照らす。"""
from math import sin, cos
import numpy as np
import bpy
from materials import Shader
from ignition26.countdown import SHIFT,IGNITION,STAGGER,HIGH,pressure,thrust
from ascent import smooth,height
import plume

def attach(shot,material,primary):
    s=Shader(material.node_tree)
    v=next(n for n in s.tree.nodes if n.bl_idname=='ShaderNodeVolumePrincipled')
    xyz=s.node('TexCoord',object=shot.cape.hero).outputs['Object']
    depth=s.mul(-1.,s.node('SeparateXYZ',xyz).outputs[2])
    tick=s.value('Entrainment clock',0.)
    fade=s.value('Mixture gate',0.)
    convection=s.plus(xyz,s.scale((-.48,.74,42.6),tick))
    streak=s.noise(s.vec('MULTIPLY',convection,(.942,1.1,.051)),1.23,2,.575,.168)
    eddy=s.noise(s.vec('MULTIPLY',convection,(.366,.341,.127)),1.44,3,.642,.372)
    tongue=s.add(s.mul(.432,streak),s.mul(.568,eddy))
    valley=s.range(tongue,.286,.681,.52,1.484)
    # 噴口のすぐ下に暗部を残し、その先の混合層を明るくする。
    ignition=s.range(s.add(depth,s.mul(1.21,s.add(tongue,-.5))),.12,3.92,.23,1.)
    kelvin=s.range(ignition,.226,1.,1630.,4510.)
    strength=v.inputs['Emission Strength'].links[0].from_socket
    color=v.inputs['Emission Color'].links[0].from_socket
    def blend(a,b,w):return s.add(a,s.mul(w,s.calc('SUBTRACT',b,a)))
    if primary:
        # 既存の大きな球状の発光斑は、軸沿いに引き伸ばした混合気で弱める。
        energy=s.mul(strength,s.mul(ignition,s.mul(valley,s.range(depth,5.,16.,1.28,.91))))
        kelvin=s.add(kelvin,s.mul(s.add(streak,-.516),682.))
    else:
        # 五つの流路を過ぎ、相互に合流する部分。白い中心から周囲の橙色の混合層へ。
        energy=s.mul(strength,s.mul(valley,s.range(depth,9.,56.,3.74,1.72)))
        kelvin=s.range(tongue,.234,.668,2720.,4950.)
    white=s.node('Blackbody',kelvin).outputs[0]
    ratio=s.mul(fade,.756 if primary else .625)
    tint=s.plus(color,s.scale(s.vec('SUBTRACT',white,color),ratio))
    s.set(v,Emission_Color=tint,Emission_Strength=blend(strength,energy,fade))
    return tick,fade

def build(shot):
    fuel=shot.burn.cells.shaders['fuel'][0]
    col=shot.wake.stream.data.materials[0]
    shot.temperature=[attach(shot,fuel,True),attach(shot,col,False)]
    # 背後の点火は遮蔽される。排気で白熱する溝の縁側に保存された照り返しの光源。
    shot.lip=[]
    for x,y,z in ((-4.9,4.8,.925),(1.98,6.82,.911),(5.38,3.11,.697),(-2.26,-3.86,.918)):
        lamp=plume.light(shot.sc,shot.cape.root,'Reflected light in the trench',(1.,.436,.128),2.48,(x,y,z))
        lamp.visible_camera=False
        lamp.visible_glossy=False
        lamp.data.specular_factor=0.
        shot.lip.append(lamp)
    shot.dawn.update()

def update(shot,f):
    a=f-SHIFT
    value=thrust(a)
    burn=shot.burn
    y=height(f)
    development=smooth(a,IGNITION,IGNITION+13.)
    early=.316*development+.684*value
    late=1.-smooth(f,643.,695.)
    tail=1.-smooth(y,1.,32.)
    def flicker(i):
        return 1.+.046*sin(a*.619+i*1.89)+.028*sin(a*1.21-i*4.25)+.011*cos(i*.751+a*.315)
    # 既存照明の光束と光源の位置は毎露光時に再評価済み。新しい点火の立ち上がりを個別に移す。
    for i,o in enumerate(burn.fires):
        start=IGNITION+STAGGER[i]
        opening=smooth(a,start,start+7.)
        amt=.31*opening+.69*pressure(a,i)
        spark=opening*(1.-smooth(a,start+7,start+21))
        power=(8820.*amt+3490.*spark)*flicker(i)
        o.data.energy+=late*(power-o.data.energy)
    burn.trench.data.energy=45000.*early*tail
    for i,o in enumerate(burn.kickers):
        o.data.energy=13600.*early*tail*flicker(i+5)
        o.visible_glossy=False
        o.data.specular_factor=0.
    for i,o in enumerate(shot.lip):
        o.data.energy=(7110.+i*467.)*early*(1.-smooth(y,.85,14.7))*flicker(7+i)
    for sec,weight in shot.temperature:
        sec.default_value=(f-345)/30.
        weight.default_value=late
    # 各ノズルに別々のバルブ、排気溝からの返りは数コマ遅れて成長。
    m,s,g,c=burn.cells.shaders['fuel']
    s.default_value=early
    for i,o in enumerate([obj for obj,*_,kind in burn.cells.list if kind=='fuel']):
        start=IGNITION+STAGGER[i]
        o.color[3]=smooth(a,start,start+7.)
    q=burn.water.gain
    if a<146:
        q.default_value*=.116*smooth(a,51,75)+.884*smooth(a,75,143)
    mist=burn.cells.shaders['runoff'][1]
    mist.default_value*=smooth(a,IGNITION+3,IGNITION+41)
    if y>0:
        for lamp in [shot.indirect,*shot.crossfeed]:
            lamp.data.energy*=1.+.344*late
    shot.dawn.update()
    return dict(flux=[o.data.energy for o in burn.fires],pressure=value,gas=early,deflector=burn.trench.data.energy,
                reflection=[o.data.energy for o in shot.lip],quench=q.default_value,upper_weight=late)
