"""塔と機体。風雨を受けた塔と低温の機体で塗膜と荒れの起きる位置を変える。"""
import sys
import hashlib
from pathlib import Path
import bpy
from materials import Shader
from skin_metal import relief
from ascent import smooth,ENGINE,RELEASE

KIT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/reference/kit'
PIN='f91fc92b2a365e4d200682f606d1c41963cdd860e387686ed4e5e20ec1d021cb'
assert hashlib.sha256((KIT/'craft.py').read_bytes()).hexdigest()==PIN
sys.path.insert(0,str(KIT))
import craft
import structure
import heatshield

def current(s,p,name):
    return craft._source(s.tree,p.inputs[name],'RGBA'if name=='Base Color'else 'VALUE')

def weather(material,anchor,kind):
    s=Shader(material.node_tree)
    p=craft.principled(material)
    loc=s.node('TexCoord',object=anchor).outputs['Object']
    x,y,z=s.node('SeparateXYZ',loc).outputs[:3]
    patina=s.value('Assembled finish',0.)
    fire=s.value('Smoke column',0.)
    color=current(s,p,'Base Color')
    rough=current(s,p,'Roughness')
    metal=current(s,p,'Metallic')
    old=p.inputs['Normal'].links[0].from_socket if p.inputs['Normal'].is_linked else None
    dust=s.noise(s.vec('MULTIPLY',loc,(5.2,5.2,.45)),1.88,4,.62,.184)
    roughen=s.noise(loc,36.,3,.72,.29)
    if kind=='gantry':
        top=s.range(s.node('SeparateXYZ',s.node('NewGeometry').outputs['Normal']).outputs[2],.21,.91)
        peel=s.noise(s.vec('MULTIPLY',loc,(1.25,1.25,.483)),5.,4,.608,.23)
        join=s.range(s.add(peel,s.mul(.23,roughen)),.46,.84,.01,.48)
        rust=s.range(s.add(dust,s.mul(.211,join)),.517,.842,.026,.873)
        chipped=s.mul(patina,s.mul(s.range(peel,.509,.754),s.add(.26,s.mul(.73,top))))
        steel=s.mix(s.range(roughen,.199,.791),(.067,.057,.046),(.253,.232,.201))
        shade=s.mix(chipped,color,steel)
        shade=s.mix(s.mul(patina,rust),shade,(.093,.032,.012))
        soot=s.mul(s.mul(fire,s.range(z,.9,17.,.36,.0)),s.range(dust,.18,.67))
        shade=s.mix(soot,shade,(.033,.029,.025))
        s.set(p,Base_Color=shade,Metallic=s.mix(chipped,metal,.814),
              Roughness=s.mix(patina,rough,s.add(.234,s.mul(.573,peel))))
        relief(s,p,s.add(s.mul(.214,roughen),rust),s.mul(.47,patina),.010,old)
    elif kind=='nozzle':
        band=s.range(z,.012,2.76,1.,0.)
        oxidation=s.mul(patina,s.range(dust,.29,.776,.08,.54))
        tint=s.mix(roughen,(.053,.090,.179),(.314,.153,.082))
        glaze=s.mix(oxidation,color,tint)
        rim=s.mul(fire,s.mul(band,s.range(dust,.28,.65)))
        s.set(p,Base_Color=s.mix(rim,glaze,(.021,.013,.012)),Roughness=s.mix(oxidation,rough,.612))
        relief(s,p,roughen,s.mul(.29,patina),.0024,old)
    else:
        cold=s.mul(s.range(z,8.,23.),s.range(z,35.,42.,1.,0.))
        edge=s.range(s.calc('PINGPONG',z,1.90),.011,.093,.82,.0)
        hoar=s.mul(cold,s.range(s.add(dust,s.mul(.39,edge)),.633,.849))
        frost=s.mul(hoar,s.mul(patina,.77))
        smoke=s.range(z,4.,12.8,.68,.0)
        marks=s.mul(patina,s.mul(s.add(s.mul(smoke,fire),.34),s.range(dust,.491,.79)))
        streak=s.mix(marks,color,(.056,.041,.033))
        s.set(p,Base_Color=s.mix(frost,streak,(.72,.77,.812)),
              Roughness=s.mix(frost,s.mix(marks,rough,.684),.871),Metallic=s.mix(frost,metal,.057))
        relief(s,p,s.mul(roughen,s.add(.27,hoar)),s.mul(.44,patina),.0039,old)
        heatshield.bottom(s,p,loc,patina,fire)
    return patina,fire

def wet_surface(shot):
    mat=shot.sc.objects['Pad_DeckTop'].active_material
    p=craft.principled(mat)
    s=Shader(mat.node_tree)
    xy=s.node('TexCoord',object=shot.cape.root).outputs['Object']
    drift=s.value('Time from ignition',0.)
    wet=s.value('Spray on top coat',0.)
    a=s.plus(xy,s.scale((-.61,.33,0.),drift))
    b=s.plus(xy,s.scale((.321,.58,0.),drift))
    waves=s.noise(s.vec('MULTIPLY',a,(.82,2.3,1.)),2.38,3,.63,.205)
    ripples=s.noise(b,11.61,3,.571,.234)
    coat=s.node('Bump')
    s.set(coat,Strength=s.mul(.47,wet),Distance=.007,Height=s.add(waves,s.mul(.219,ripples)))
    r=current(s,p,'Coat Roughness')
    s.set(p,Coat_Normal=coat.outputs[0],Coat_Roughness=s.mix(wet,r,s.range(waves,.257,.783,.061,.196)))
    shot.water_skin=(drift,wet)

def build(shot):
    sc=shot.sc
    wet_surface(shot)
    # 噴口下流の発光帯から機体底面と鉄骨を照らす。ベル内の主光源と分離。
    import plume
    shot.indirect=plume.light(sc,shot.cape.hero,'Radiation from common plume',(1.,.512,.237),5.8,(.0,.0,-8.8))
    shot.indirect.visible_glossy=False
    shot.indirect.data.specular_factor=.0
    steel=sc.objects['S04_Red_LUT_Tower'].active_material
    hull=list(sc.objects['Section 1 1'].data.materials)[:3]
    bell=sc.objects['Inconel wall'].active_material
    shot.finish=[weather(steel,shot.cape.root,'gantry'),weather(bell,shot.cape.hero,'nozzle')]
    shot.finish.extend(weather(m,shot.cape.hero,'body')for m in hull)
    heatshield.lock(shot)
    heatshield.steam(shot)
    # 支持具の塗装を個別に変え、散水膜を受けるヒンジの摩耗面と分ける。
    surfaces=set()
    for obj in shot.detail.detail:
        for slot in obj.material_slots:
            m=slot.material
            if m and m not in surfaces and any(n.type=='BSDF_PRINCIPLED' for n in m.node_tree.nodes):
                craft.vary(m,hue=.008,value=.16,rough=.151,scale=1.36,seed=14+len(surfaces))
                surfaces.add(m)
    return dict(structure=structure.fittings(shot),cladding=[m.name for m in [steel,bell,*hull]],kit=PIN,feeds=sorted(m.name for m in surfaces))

def nozzles(shot):
    # 各外周ベル直下に分布する放射の近似。床への光は既存の灯具と水膜で評価済み。
    import plume
    import bpy
    targets=bpy.data.collections.new('LUT | skirt radiance')
    sc=shot.sc
    armature=[sc.objects['Section 1 '+str(s)] for s in (-1,1)]
    armature.extend(o for o,k in shot.straps)
    armature.extend((sc.objects['S04_Red_LUT_Tower'],shot.structural[0]))
    for o in armature:targets.objects.link(o)
    shot.crossfeed=[]
    for x,y in ((5.135,0.),(0.,5.135),(-5.135,0.),(0.,-5.135)):
        spot=plume.light(sc,shot.cape.hero,'Skirt | outer jet',(.992,.532,.272),2.02,(x,y,-3.9))
        spot.light_linking.receiver_collection=targets
        spot.data.specular_factor=.72
        shot.crossfeed.append(spot)
    return dict(targets=[o.name for o in armature],centers=[list(o.location) for o in shot.crossfeed])

def update(shot,f):
    heatshield.advance(shot,f)
    shot.water_skin[0].default_value=(f-ENGINE)/30.
    shot.water_skin[1].default_value=smooth(f,141.,247.)*(1.-smooth(f,410.,586.))
    obj,morph=shot.structural
    k=smooth(f,17.,51.)
    morph.value=1.-k
    obj.hide_viewport=obj.hide_render=k<.02
    # 幅ゼロでは面取りが丸ごと消えて法線が箱の反対面に回る。
    # 初回もF18と同じ最小の丸み（実寸約9 µm）で軟らかい角の接続を保つ。
    shot.tower_bevel.width=max(k,smooth(18.,17.,51.))*shot.tower_width
    for gain,warm in shot.finish:
        gain.default_value=smooth(f,26,63)
        warm.default_value=smooth(f,ENGINE,RELEASE)
