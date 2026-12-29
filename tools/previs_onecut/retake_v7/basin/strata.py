"""夕陽の当たる砂岩、盆地の朝霧と低層雲。すべてカメラの外の3D位置で評価。"""
import bpy
from v4.s02_skies import mix_colors, vector_node
from v4.s02_terrain import direction, math_node, map_texture, noise_texture, ramp_texture

STONE = (
    'Blue air on distant cliffs',
    'Muted scrub across the low saddles',
    'Ochre eastern shelves above the acacias',
    'Sandstone crowns in sunlight',
    'Weathered sandstone and brush',
    'Slate and olive in the western folds',
    'Hazy folds above the grass',
    'Weathered olive talus beneath the escarpment',
)
CLOUDS=('Low cumulus • scattered cloud bank', 'Low cumulus • split cloud bank',
        'Cumulus • nearest to the descending camera')
MIST='Savanna • low mist across the far basin'


def node(t,kind):
    only,=[n for n in t.nodes if n.type==kind]
    return only


def upstream(pin):
    link,=pin.links
    return link.from_socket


def rocks(index,name):
    # 日射面の鉄分、雨の抜け道と層理の剥離。陰の青い傾斜と緑の段丘を分ける。
    t=bpy.data.materials[name].node_tree
    geo=node(t,'NEW_GEOMETRY')
    stone=node(t,'BSDF_PRINCIPLED')
    mix=node(t,'MIX_SHADER')
    air=node(t,'EMISSION')
    height=node(t,'BUMP')
    position=geo.outputs['Position']
    normal=geo.outputs['Normal']
    low=index in (1,2,6,7)
    far=index==0
    axis=vector_node(t,'DOT_PRODUCT',normal,(0.,0.,1.))
    upright=map_texture(t,axis,.35,.85)
    rain=noise_texture(t,vector_node(t,'MULTIPLY',position,(1.,1.,.26)),.078,4.5,.59)
    drift=vector_node(t,'SCALE',rain.outputs['Color'],5.6)
    stagger=vector_node(t,'ADD',position,drift)
    beds=vector_node(t,'MULTIPLY',stagger,(.058,.061,.273))
    layers=noise_texture(t,beds,1.,3.3,.57)
    layers.inputs['Distortion'].default_value=.45
    veins=math_node(t,'ADD',math_node(t,'MULTIPLY',layers.outputs[0],.61),
                    math_node(t,'MULTIPLY',rain.outputs[0],.39))
    pigment=ramp_texture(t,veins,(
        (.23,(.28,.30,.32)),(.42,(.62,.59,.56)),(.492,(.89,.85,.78)),
        (.52,(1.14,1.09,.98)),(.56,(.84,.77,.70)),(.66,(1.24,1.1,.91)),
        (.79,(1.37,1.29,1.13))))
    cover=ramp_texture(t,rain.outputs[0],(
        (.22,(.24,.31,.24)),(.38,(.42,.52,.40)),(.49,(.73,.79,.67)),
        (.57,(1.02,1.01,.87)),(.73,(1.26,1.2,1.01))))
    tint=mix_colors(t,'MIX',upright,pigment,cover)
    base=stone.inputs['Base Color']
    t.links.new(mix_colors(t,'MULTIPLY',.84,upstream(base),tint),base)
    height.inputs['Strength'].default_value=.57
    height.inputs['Distance'].default_value=.76
    relief=t.nodes.new('ShaderNodeBump')
    relief.inputs['Strength'].default_value=.42
    relief.inputs['Distance'].default_value=2.1 if low else 3.65
    t.links.new(veins,relief.inputs['Height'])
    t.links.new(height.outputs[0],relief.inputs['Normal'])
    t.links.new(relief.outputs[0],stone.inputs['Normal'])

    # 窪みの明るい散乱を尾根まで一様に被せない。距離と高さに別々の係数を持つ。
    z=vector_node(t,'DOT_PRODUCT',position,(0.,0.,1.))
    floor=math_node(t,'SUBTRACT',1.,map_texture(t,z,-17.,40.))
    # 窪地は別の霧の体積も通る。手前の山腹はそちらへ配分を移す。
    cover=math_node(t,'ADD',.62 if far else .47,math_node(t,'MULTIPLY',floor,.09))
    haze=math_node(t,'MULTIPLY',upstream(mix.inputs[0]),cover)
    view=node(t,'CAMERA').outputs['View Distance']
    path=map_texture(t,view,235.,1880.)
    remote=math_node(t,'MULTIPLY',path,.20 if far else .116)
    haze=math_node(t,'ADD',haze,remote)
    t.links.new(math_node(t,'MINIMUM',haze,.71 if far else .49),mix.inputs[0])
    sky=(.202,.336,.509,1.) if far else (.145,.213,.355,1.)
    tint=mix_colors(t,'MIX',floor,sky,(.247,.293,.36,1.))
    t.links.new(mix_colors(t,'MIX',.81,upstream(air.inputs[0]),tint),air.inputs[0])
    # 西斜面の空の反射と、朝日を受ける東の草地の色温度を分ける。
    incidence=vector_node(t,'DOT_PRODUCT',normal,direction(.74,-.57,.37))
    direct=map_texture(t,incidence,-.23,.65)
    bounce=mix_colors(t,'MIX',direct,(.34,.49,.8,1.),(1.,.823,.55,1.))
    light=mix_colors(t,'MULTIPLY',.78,bounce,upstream(base))
    t.links.new(light,stone.inputs['Emission Color'])
    stone.inputs['Emission Strength'].default_value=.16 if far else .37


def edges(scene):
    # 標高データを一段細分化し、崩落の跡を稜線にも落とす。
    count=0
    texture=bpy.data.textures.new('Scree and exfoliation',type='CLOUDS')
    texture.noise_scale=7.1
    texture.noise_depth=3
    texture.noise_basis='IMPROVED_PERLIN'
    for obj in scene.objects:
        if obj.type!='MESH' or obj.active_material is None:
            continue
        mat=obj.active_material.name
        if mat not in STONE[1:]:
            continue
        sub=obj.modifiers.new('Eroded rim','SUBSURF')
        sub.levels=sub.render_levels=1
        sub.quality=2
        shift=obj.modifiers.new('Loose sandstone','DISPLACE')
        shift.texture=texture
        shift.direction='Z'
        shift.texture_coords='LOCAL'
        shift.strength=2.35 if mat in STONE[3:6] else 1.3
        count+=1
    assert count>=22
    return count


def scatter(name,fog):
    t=bpy.data.materials[name].node_tree
    shader=node(t,'PRINCIPLED_VOLUME')
    density=shader.inputs['Density']
    fill=shader.inputs['Emission Strength']
    # VDBの空の箇所は透過のまま。元の濃度と間接光の両方に掛ける。
    geo=t.nodes.new('ShaderNodeNewGeometry')
    pos=geo.outputs['Position']
    space=vector_node(t,'MULTIPLY',pos,(.81,1.31,6.5 if fog else 2.1))
    flow=noise_texture(t,space,.022 if fog else .012,3.5,.63)
    zones=map_texture(t,flow.outputs[0],.34,.72)
    variation=math_node(t,'MULTIPLY',zones,1.07 if fog else .36)
    amount=math_node(t,'ADD',.14 if fog else .34,variation)
    t.links.new(math_node(t,'MULTIPLY',upstream(density),amount),density)
    if fog:
        factor=math_node(t,'MULTIPLY',amount,.69)
        shader.inputs['Color'].default_value=(.86,.923,.98,1.)
        shader.inputs['Anisotropy'].default_value=.46
    else:
        # 雲底は青い間接光、薄い上縁にだけ暖色を載せる。VDBの濃い芯では多重散乱を抑制。
        core=map_texture(t,node(t,'VOLUME_INFO').outputs['Density'],.12,.88)
        fraction=math_node(t,'SUBTRACT',1.,core)
        # Cycles 5.3.1 のボリューム最適化で定数2色の MixRGB が停止する。
        # 同じ線形補間を起点の色と差分ベクトルから直接計算する。
        lift=vector_node(t,'SCALE',(.335,.102,-.268),fraction)
        color=vector_node(t,'ADD',(.665,.782,1.),lift)
        t.links.new(color,shader.inputs['Emission Color'])
        factor=math_node(t,'ADD',2.59,math_node(t,'MULTIPLY',fraction,1.42))
        shader.inputs['Anisotropy'].default_value=.49
    t.links.new(math_node(t,'MULTIPLY',upstream(fill),factor),fill)


def build(scene):
    for index,name in enumerate(STONE):
        rocks(index,name)
    scatter(MIST,True)
    for name in CLOUDS:
        scatter(name,False)
    return dict(outcrops=edges(scene),stones=list(STONE),clouds=list(CLOUDS),mist=MIST)
