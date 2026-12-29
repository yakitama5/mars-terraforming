"""機体に貼り付いた外被。窓枠の研磨と白い熱制御塗膜、タンク断熱箔を別々に仕上げる。"""
from materials import Shader
from canvas import craft,PIN
from base06 import S
import laminate07 as canopy


def protect(m,cladding,seed,gold=False):
    craft.vary(m,hue=.002,value=.086 if not cladding else .158,rough=.142,scale=4.7,seed=seed)
    s=Shader(m.node_tree)
    bs=craft.principled(m)
    def get(k,kind='VALUE'):return craft._source(s.tree,bs.inputs[k],kind)
    base=get('Base Color','RGBA')
    rough=get('Roughness')
    metallic=get('Metallic')
    u=s.node('TexCoord').outputs['Generated']
    # 箔を等間隔に貼り合わせた覆いと、局所補修のある吹き付け塗膜。全て変形前の座標。
    broad=s.noise(s.vec('MULTIPLY',u,(.78,1.68,1.6)),8.,4,.66,.39)
    scratch=s.noise(s.vec('MULTIPLY',u,(1.,.083,.91)),198.,3,.61,.315)
    brushed=s.range(scratch,.567,.69)
    pressure=s.range(broad,.307,.671)
    patch=s.mul(pressure,s.range(scratch,.443,.69))
    value=s.node('RGBToBW',base).outputs[0]
    paint=s.range(value,.105,.522)
    hardware=s.range(value,.077,.298,.914,.076)
    if cladding:
        crease=s.noise(s.vec('MULTIPLY',u,(1.21,.567,1.45)),38.,4,.6,.54)
        leaves=s.node('TexVoronoi',feature='DISTANCE_TO_EDGE')
        s.set(leaves,Vector=s.vec('MULTIPLY',u,(1.,1.5,.833)),Scale=6.45,Randomness=.082)
        rolled=s.range(leaves.outputs['Distance'],.002,.037,1.,0.)
        cap=s.range(crease,.36,.645,.31,.674)
        sheen=s.mix(rolled,cap,.29)
        welt=s.add(cap,s.mul(.614,rolled))
        strength=.713
        distance=.0114*S
        color=s.mix(s.mul(.46,patch),base,(.57,.514,.437),'MULTIPLY')
        gloss=s.mix(.82,rough,sheen)
        metal=s.mix(.61,metallic,.903)
        coat=.084
        if gold:
            # 小さい皺に加え、折り込んだ金箔の谷を暗くする。銀の拡散範囲とは分ける。
            pinch=s.range(crease,.302,.621,.197,1.12)
            color=s.scale(base,s.mul(pinch,s.range(rolled,.26,.871,1.,.289)))
            gloss=s.mix(.27,rough,s.range(crease,.28,.649,.08,.359))
            metal=s.mix(.22,metallic,.985)
            coat=.027
            distance=.0058*S
            strength=.52
    else:
        # 塗膜と窓枠は原板の明度で分ける。
        # 刻印はマスクの外に残し、粗さがどの部品も一様にならないようにする。
        grain=s.noise(u,292.,2,.646,.02)
        raised=s.range(grain,.378,.631)
        orange=s.mix(.72,raised,scratch)
        welt=s.mix(paint,s.mul(brushed,pressure),orange)
        strength=.59
        distance=.00057*S
        # 露出した下地はわずかに寒色。橙色は火星の跳ね返り光で残す。
        patina=s.mix(s.mul(.883,paint),base,(.868,.988,1.197),'MULTIPLY')
        buff=s.mix(s.mul(.252,hardware),patina,(.15,.166,.18),'SCREEN')
        color=s.mix(s.mul(.329,patch),buff,(.405,.39,.349),'MULTIPLY')
        gloss=s.mix(.52,rough,s.mix(paint,s.mix(brushed,.263,.458),s.mix(pressure,.673,.386)))
        metal=s.mix(s.mul(.341,hardware),metallic,.747)
        coat=s.add(.024,s.mul(.133,s.mul(pressure,paint)))
    b=s.node('Bump')
    s.set(b,Height=welt,Strength=strength,Distance=distance)
    if bs.inputs['Normal'].is_linked:s.out(b,'Normal',bs.inputs['Normal'].links[0].from_socket)
    s.set(bs,Base_Color=color,Metallic=metal,Roughness=gloss,Normal=b.outputs['Normal'],
          Coat_Weight=coat,Coat_Roughness=s.mix(.4,gloss,.316))


def skin(ship,take=''):
    result={}
    items=ship.items
    window=canopy.reflection(ship)
    pane=next(o for o in items['cockpit_hull'].children_recursive if o.type=='MESH')
    import beacon07
    dome=beacon07.fit(items['strobe_top'],pane)
    rails=canopy.contours(ship,pane,take)
    # 斜めの窓だけ光が増える二重面の反射。操縦士への光と影は透明を通す元の経路のまま。
    glazing=items['AUR_glass_aft_flank_1'].active_material
    s=Shader(glazing.node_tree)
    coat=next(node for node in s.tree.nodes if node.type=='MIX_SHADER' and
             node.inputs[1].is_linked and node.inputs[1].links[0].from_node.type=='BSDF_TRANSPARENT')
    front=coat.inputs[0].links[0].from_socket
    incoming=s.node('LayerWeight',.412).outputs['Facing']
    # 二つの反射面で反射されなかった分だけ裏面で反射する。
    inner=s.mul(s.mul(front,s.add(1.,s.mul(front,-1.))),s.add(.72,s.mul(incoming,.827)))
    s.out(coat,0,s.add(front,inner))
    plate=coat.inputs[1].links[0].from_node
    original=plate.inputs[0].links[0].from_socket
    _,tint=ship.controls
    u=s.node('TexCoord').outputs['Generated']
    edge=s.noise(s.vec('MULTIPLY',u,(1.1,.13,.94)),4.,3,.534,.134)
    mask=s.mul(tint.outputs[0]if hasattr(tint,'outputs')else tint,s.add(.213,s.mul(.562,incoming)))
    cold=s.mix(edge,(.567,.803,.902),(.785,.885,.961))
    s.out(plate,0,s.mix(mask,original,cold,'MULTIPLY'))
    target=['cockpit_hull','hab_A','hab_B','dock_collar','AUR_hab_collar','AUR_hab_collar.001',
            'gold_ring','AUR_silver_MLI','AUR_thrust_plate','cabin_seat','cabin_console']
    for name in target:
        source=items[name]
        for ob in sorted([source,*source.children_recursive],key=lambda obj:obj.name):
            for slot in ob.material_slots:
                m=slot.material
                if not m or m.name in result or not m.node_tree:continue
                if not any(n.type=='BSDF_PRINCIPLED'for n in m.node_tree.nodes):continue
                if m.name.startswith(('Viewport','Approach guidance')):continue
                foil=name in ('gold_ring','AUR_silver_MLI')
                if name=='cockpit_hull':
                    canopy.paint(m,lambda:protect(m,False,622+len(result)),rails['press']['chart'],take)
                else:
                    protect(m,foil,622+len(result),name=='gold_ring')
                result[m.name]=dict(part=ob.name,kind='foil'if foil else 'finish',unit=name)
    print('VERIFIED AURORA',result,flush=True)
    assert any(v['unit']=='cockpit_hull'for v in result.values())
    assert any(v['kind']=='foil'for v in result.values())
    import outer07,interior
    inner=outer07.liner(ship,pane,canopy.STUDS)
    lining=interior.finish(ship)
    return dict(kit=PIN,parts=result,window=glazing.name,rail=rails,reflection=window,dome=dome,
                gasket=inner,lining=lining)
