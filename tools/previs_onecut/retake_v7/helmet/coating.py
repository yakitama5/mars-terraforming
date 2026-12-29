"""低い月面が金に映る寄り。粗い傷を残し、入射角で反射色と透明保護膜の光沢を分ける。"""
from materials import Shader

START, END = 16, 111


def ramp(t,a,b):
    u = min(1.,max(0.,(t-a)/(b-a)))
    return u*u*u*(10.+u*(-15.+u*6.))


def strength(t):
    return ramp(t,START,45.)*(1.-ramp(t,72.,END))


def modulation(s):
    # 前章とつながる露光前後の16コマは保護する。船内へ切り替わる手前で元の応答へ戻す。
    k=s.value('S7 | surface to cabin',0.)
    for f in range(START-1,END+2):
        k.default_value=strength(f)
        k.keyframe_insert('default_value',frame=f)
    return k


def pin(node,name):
    socket=node.inputs[name]
    return socket.links[0].from_socket if socket.is_linked else socket.default_value


def principal(material):
    s=Shader(material.node_tree)
    shader,=[node for node in s.tree.nodes if node.type=='BSDF_PRINCIPLED']
    return s,shader


def gold(layer):
    s,p=principal(layer)
    old={name:pin(p,name) for name in (
            'Base Color','Roughness','Coat Roughness','Coat Weight','Thin Film Thickness','Normal')}
    k=modulation(s)
    u=s.node('TexCoord').outputs['Generated']
    eye=s.node('LayerWeight',.327).outputs['Facing']
    sweep=s.range(eye,.059,.709)
    polish=s.noise(s.vec('MULTIPLY',u,(.87,.65,1.19)),5.63,3,.63,.24)
    # 清掃で残った緩い研磨むら。太陽像の色を保つよう表面の全面には使わない。
    ground=s.range(s.node('SeparateXYZ',u).outputs[2],.194,.477,1.,0.)
    zone=s.mul(s.range(polish,.311,.709),s.add(.27,s.mul(.73,ground)))
    glass=s.mix(sweep,(.991,.665,.193),(.963,.889,.635))
    tint=s.mix(s.mul(.654,k),old['Base Color'],glass)
    # 光学面は元の傷を通しながら平滑に。塗膜厚にはわずかな差をつける。
    rough=s.mul(old['Roughness'],s.add(1.,s.mul(k,s.add(-.271,s.mul(.169,zone)))))
    shield=s.mul(old['Coat Roughness'],s.add(1.,s.mul(k,-.197)))
    film=s.add(old['Thin Film Thickness'],s.mul(k,s.add(27.,s.mul(15.,polish))))
    normal=s.mix(s.mul(k,.304),old['Normal'],s.node('NewGeometry').outputs['Normal'])
    s.set(p,Base_Color=tint,Normal=normal,Roughness=rough,Coat_Roughness=shield,
          Coat_Weight=s.add(old['Coat Weight'],s.mul(.125,k)),Thin_Film_Thickness=film)
    return dict(material=layer.name,nodes=len(s.tree.nodes),gold=.654,coat=.125)


def casing(layer):
    s,p=principal(layer)
    k=modulation(s)
    u=s.node('TexCoord').outputs['Generated']
    r=s.noise(s.vec('MULTIPLY',u,(.62,1.46,.84)),8.91,3,.668,.138)
    petal=s.range(r,.466,.664)
    base=pin(p,'Base Color')
    white=s.range(s.node('RGBToBW',base).outputs[0],.214,.743)
    guide=s.mul(k,white)
    # 帽体の白い樹脂と暗いゴムの境。微小な凹みと研磨目は接合部には追加しない。
    grain=s.noise(s.vec('MULTIPLY',u,(1.413,.32,1.05)),201.,2,.644,.109)
    n=pin(p,'Normal')
    assert hasattr(n,'is_output')
    bump=s.node('Bump')
    s.set(bump,Height=grain,Normal=n,Distance=.00061,Strength=.415)
    tint=s.mix(s.mul(.253,petal),base,(.773,.771,.762),'MULTIPLY')
    s.set(p,Normal=s.mix(guide,n,bump.outputs['Normal']),Base_Color=s.mix(guide,base,tint),
          Coat_Weight=s.add(pin(p,'Coat Weight'),s.mul(.198,guide)),
          Coat_Roughness=s.mix(guide,pin(p,'Coat Roughness'),s.range(r,.291,.702,.183,.414)))
    return dict(material=layer.name,nodes=len(s.tree.nodes))


def apply(actor):
    import lunar_detail
    # 同じ布の局所変形・織りを第7章の時刻で評価する。
    original=lunar_detail.fade
    lunar_detail.fade=modulation
    try:
        lunar_detail.overgarment(actor)
    finally:
        lunar_detail.fade=original
    return dict(visor=gold(actor.glass.data.materials[0]),cover=casing(actor.shell.data.materials[0]),
                sleeves=actor.body.data.materials[0].name,
                gain={str(f):strength(f) for f in range(START,END+1)})
