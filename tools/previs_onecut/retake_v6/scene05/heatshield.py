"""噴流に向く翼根の遮熱板と、射点離脱時の蒸気の内部構造。"""
import bpy
from materials import Shader
from ascent import smooth


def bottom(s,bs,pos,patina,fire):
    # 翼根下面は各エンジンの外側にある。円筒の黒帯や、上を向くフランジには掛けない。
    normal=s.node('NewGeometry').outputs['True Normal']
    local=s.node('VectorTransform',normal,vector_type='NORMAL',convert_from='WORLD',convert_to='OBJECT')
    down=s.node('SeparateXYZ',local.outputs[0]).outputs[2]
    x,y,z=s.node('SeparateXYZ',pos).outputs[:3]
    a,b=s.calc('ABSOLUTE',x),s.calc('ABSOLUTE',y)
    r=s.calc('MAXIMUM',a,b)
    edge=s.calc('MINIMUM',a,b)
    flat=s.mul(s.range(down,-.60,-.965),s.range(z,4.71,4.38))
    apron=s.mul(s.range(r,5.86,6.36),s.range(edge,1.535,1.27))
    face=s.mul(patina,s.mul(apron,flat))
    oxide=s.noise(pos,3.18,4.,.624,.121)
    grain=s.noise(s.node('CombineXYZ',r,s.mul(edge,6.),z).outputs[0],9.46,3,.581,.04)
    # 折り曲げた板の目地、重ね部分の熱色と二列の止め具。
    axial=s.calc('PINGPONG',s.add(r,.06),.503)
    near=s.range(axial,.006,.047,1.,0.)
    ridge=s.range(s.calc('ABSOLUTE',s.add(axial,-.073)),.010,.045,1.,0.)
    row=s.range(s.calc('PINGPONG',edge,.155),.009,.048,1.,0.)
    bolt=s.mul(ridge,row)
    tone=s.range(s.add(s.mul(.8,oxide),s.mul(.2,grain)),.15,.78)
    metal=s.mix(tone,(.166,.159,.143),(.330,.307,.282))
    warm=s.mul(fire,s.range(r,6.30,8.86,.68,.06))
    oxide=s.mix(warm,metal,(.185,.122,.081))
    surface=s.mix(near,oxide,(.050,.038,.028))
    surface=s.mix(bolt,surface,(.487,.444,.371))
    def prior(k):return bs.inputs[k].links[0].from_socket if bs.inputs[k].is_linked else bs.inputs[k].default_value
    rough=s.add(s.range(grain,.28,.76,.55,.37),s.mul(.08,near))
    bump=s.set(s.node('Bump'),Strength=s.mul(.39,face),Distance=.008,
               Height=s.add(s.mul(-.51,near),s.add(bolt,s.mul(.16,grain))),Normal=prior('Normal'))
    s.set(bs,Base_Color=s.mix(face,prior('Base Color'),surface),
          Metallic=s.mix(face,prior('Metallic'),.41),Roughness=s.mix(face,prior('Roughness'),rough),
          Coat_Weight=s.mix(face,prior('Coat Weight'),.012),Normal=bump.outputs['Normal'])


def lock(shot):
    # 腕端の鋳鋼面と擦れた側板を分離する。冷却水が流れ落ちる向きに鈍い磨耗を残す。
    mat=shot.sc.objects['Pad_Clamp_01'].active_material
    assert mat.name.startswith('Worn locking shoe')
    s=Shader(mat.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    old=p.inputs['Roughness'].links[0].from_socket
    x=s.node('SeparateXYZ',s.node('TexCoord').outputs['Object']).outputs[0]
    # F348の反射は爪側でなく、取付ピン側の端面。両端のショットブラストを再現。
    tip=s.range(s.calc('ABSOLUTE',x),1.11,1.63)
    amount=shot.tip_roughness=s.value('Open hinge',0.)
    rough=s.noise(s.node('TexCoord').outputs['Object'],7.5,3,.61,.265)
    dull=s.add(s.range(old,.23,.53,.542,.675),s.mul(.082,rough))
    s.set(p,Roughness=s.mix(s.mul(amount,tip),old,dull))


def steam(shot):
    # 同じ流体格子の中で、大きい渦の内側と薄い縁のちぎれを別の尺度で移流する。
    water=shot.burn.water
    m=water.field.data.materials[0]
    s=Shader(m.node_tree)
    vol=next(o for o in s.tree.nodes if o.bl_idname=='ShaderNodeVolumePrincipled')
    prev=vol.inputs['Density'].links[0].from_socket
    first=vol.inputs['Color'].links[0].from_socket
    mass=s.node('Attribute',attribute_name='density').outputs['Fac']
    fog=s.node('Attribute',attribute_name='mist').outputs['Fac']
    p=s.node('TexCoord',object=water.field.parent).outputs['Object']
    drift=s.plus(p,s.scale((.81,.43,-1.8),water.wave))
    fold=s.noise(s.vec('MULTIPLY',drift,(.83,1.21,1.)),.174,4,.631,.395)
    slip=s.plus(drift,s.scale((1.387,-.323,.827),fold))
    mist=s.noise(slip,1.57,3,.598,.21)
    skin=s.range(fold,.315,.692,.209,1.47)
    flake=s.range(mist,.372,.668,.046,1.66)
    dens=s.mul(water.gain,s.add(s.mul(.764,mass),s.mul(.264,fog)))
    edge=s.mul(skin,s.add(s.mul(.704,flake),.296))
    column=s.mul(dens,edge)
    blend=shot.steam_front=s.value('Advection across cloud edge',0.)
    body=s.add(s.mul(prev,s.add(1.,s.mul(-1.,blend))),s.mul(column,blend))
    # Cycles 5.3.1の体積最適化でMixNodeを辿ったときの終了を避ける。
    # 下地+係数×(上色−下地)のまま、RGBをベクトルとしてつなぐ。
    tint=s.plus((.485,.519,.567),s.scale((.428,.406,.383),s.range(fold,.271,.743)))
    tone=s.plus(first,s.scale(s.vec('SUBTRACT',tint,first),s.mul(blend,.59)))
    # 凝結水の量は流体格子から取る。射点座標の中で排炎路を離れる側と
    # 奥から上昇する側に速度差がある。F478と505の列密度・平均速度は
    # steam_depth.pyで測った。レンズを振っても渦は水の側に留まる。
    x,y,z=s.node('SeparateXYZ',p).outputs[:3]
    region=shot.quench_side=s.value('Steam carried out of the trench',0.)
    clock=shot.quench_clock=s.value('Seconds from first free plume',0.)
    bank=s.mul(s.range(x,-6.,-12.),s.range(z,3.9,8.5))
    active=s.mul(region,bank)
    forward=s.range(y,-5.4,2.6)
    wind=s.plus((1.66,.87,-2.31),s.scale((-.96,-.72,1.64),forward))
    track=s.plus(p,s.scale(wind,clock))
    # 風上のゆるいひだで外周を巻き、同じ渦の下で光学厚さを増す。
    crest=s.noise(s.vec('MULTIPLY',track,(.714,1.04,.873)),.176,2,.543,.286)
    roll=s.plus(track,s.scale((-3.04,.81,2.36),crest))
    filament=s.noise(s.vec('MULTIPLY',roll,(1.21,.705,1.437)),.439,2,.561,.192)
    layer=s.add(s.mul(.498,crest),s.add(s.mul(.339,filament),s.mul(.163,mist)))
    wet=s.range(fog,.004,.105)
    # 手前ではちぎれた吹き返しの間から、後ろの湿った濃い芯がのぞく。
    lip=s.add(layer,s.mul(.053,wet))
    veil=s.range(lip,.524,.619,.022,4.83)
    plume=s.range(lip,.441,.592,.105,2.73)
    part=s.add(plume,s.mul(forward,s.calc('SUBTRACT',veil,plume)))
    torn=s.mul(dens,s.mul(part,s.range(mist,.338,.64,.411,1.36)))
    scatter=s.add(body,s.mul(active,s.calc('SUBTRACT',torn,body)))
    # 逆光を受ける薄い水滴と奥の煤。光は既存の空、太陽、噴射から受ける。
    lit=s.range(lip,.424,.597)
    salt=s.add(s.mul(.64,forward),s.mul(.36,lit))
    vapor=s.plus((.177,.193,.217),s.scale((.802,.798,.762),salt))
    shade=s.plus(tone,s.scale(s.vec('SUBTRACT',vapor,tone),active))
    s.set(vol,Density=scatter,Color=shade)


def advance(shot,f):
    shot.tip_roughness.default_value=smooth(f,60,187)
    shot.steam_front.default_value=.812*smooth(f,369,477)
    shot.quench_side.default_value=smooth(f,406,462)*(1.-smooth(f,521,544))
    shot.quench_clock.default_value=(f-478)/30.
