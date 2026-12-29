"""紙の上の射場と1対1まで拡大される射場に、同じ海霧と波の時間を渡す。"""
from pathlib import Path
import hashlib
import json
import sys

import bpy
from materials import Shader

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from quay import Parts


def read_socket(pin):
    return pin.links[0].from_socket if pin.is_linked else pin.default_value


def marine_air(s,node,pad):
    # 増設部分は組立棟と同じ塩霧を通す。
    from projection import ORBIT
    from mathutils import Vector
    pos=s.node('TexCoord',object=pad).outputs['Object']
    d=s.vec('DISTANCE',pos,(0.,-96.,26.))
    drift=s.noise(s.vec('MULTIPLY',pos,(.002,.006,.012)),1.,5,.62)
    warm=s.vec('DOT_PRODUCT',s.node('NewGeometry').outputs['Incoming'],tuple(ORBIT@Vector((1.,0.,0.))))
    c=s.mix(s.range(warm,-.41,.56),(.524,.526,.587),(1.645,1.101,.589))
    haze=s.node('Emission',c,s.range(drift,.25,.75,.8,1.)).outputs[0]
    distance=s.calc('MAXIMUM',s.calc('SUBTRACT',d,203.),0.)
    density=s.add(.00035,s.mul(.000214,drift))
    throughput=s.calc('EXPONENT',s.mul(-1.,s.mul(distance,density)))
    tau=s.mul(s.node('LightPath').outputs['Is Camera Ray'],s.calc('SUBTRACT',1.,throughput))
    mix=s.node('MixShader',tau,read_socket(node.inputs['Surface']),haze)
    s.out(node,'Surface',mix.outputs[0])
    return mix


def air(mat,pad):
    # V3の遠景散乱だけを薄くする。色温度とサンライトの向きは元の値を残す。
    s=Shader(mat.node_tree)
    output=next(n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
    node=read_socket(output.inputs['Surface']).node
    if mat.name.startswith('Quay '):
        node=marine_air(s,output,pad)
    if 'MorningSea' in mat.name:
        assert read_socket(node.inputs[2]).node.type=='BSDF_TRANSPARENT'
        node=read_socket(node.inputs[1]).node
    assert node.type=='MIX_SHADER', (mat.name,node.name)
    assert read_socket(node.inputs[2]).node.type=='EMISSION',mat.name
    pos=s.node('TexCoord',object=pad).outputs['Object']
    xyz=s.node('SeparateXYZ',pos).outputs
    h=s.range(xyz[2],-18.,43.)
    patches=s.noise(s.vec('MULTIPLY',pos,(.009,.012,.026)),1.,3.6,.6)
    if 'MorningSea' in mat.name:
        alpha=s.range(patches,.24,.81,.64,.92)
    elif 'Coastal' in mat.name:
        alpha=s.range(patches,.19,.82,.45,.91)
    elif 'VAB' in mat.name or 'Tel' in mat.name or 'Quay' in mat.name:
        alpha=s.mul(s.range(patches,.15,.91,.61,.82),s.range(h,0.,1.,.856,.49))
    else:
        alpha=.88
    s.out(node,0,s.mul(read_socket(node.inputs[0]),alpha))


def waves(cape):
    mat=cape.channel.sea.active_material
    s=Shader(mat.node_tree)
    loc=s.node('TexCoord',object=cape.root).outputs['Object']
    time=s.value('Wind over the Atlantic',0.)
    scale=s.value('Cape unit',1.)
    a=s.plus(loc,s.scale((-.87,-.472,0.),time))
    b=s.plus(loc,s.scale((-.17,.359,0.),time))
    drift=s.noise(s.vec('MULTIPLY',a,(.013,.082,.032)),1.,4.,.56,.212)
    chop=s.noise(s.vec('MULTIPLY',b,(.12,.31,.125)),1.,3.,.608,.316)
    foam=s.mul(s.range(drift,.41,.76),s.range(chop,.52,.78))
    # 平均海面は変えず、微波の法線と白波の細い切れ目を付加する。
    for p in [n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED']:
        prior=read_socket(p.inputs['Normal'])
        bump=s.node('Bump')
        s.set(bump,Distance=s.mul(.22,scale),Strength=.46,
              Height=s.add(chop,s.mul(drift,1.47)))
        if p.inputs['Normal'].is_linked:
            s.set(bump,Normal=prior)
        rough=read_socket(p.inputs['Roughness'])
        base=read_socket(p.inputs['Base Color'])
        s.set(p,Normal=bump.outputs['Normal'],Roughness=s.mul(rough,s.range(chop,.23,.73,.84,1.18)),
              Base_Color=s.mix(s.mul(.146,foam),base,(.48,.63,.68)))
    return time,scale


def salt(cape):
    # 既存のプレートと扉が横から光を受けるよう塗装と錆垂れを分ける。
    for m in (bpy.data.materials['Mat_S04_VAB_Cladding'],bpy.data.materials['Mat_S04_VAB_BayDoor'],
              bpy.data.materials['Mat_S04_VAB_Trim'],bpy.data.materials['Mat_S04_CoastalCape']):
        s=Shader(m.node_tree)
        loc=s.node('TexCoord',object=cape.root).outputs['Object']
        p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
        color=read_socket(p.inputs['Base Color'])
        if 'Coastal' in m.name:
            n=s.noise(s.vec('MULTIPLY',loc,(.052,.092,.123)),1.,5.,.59,.084)
            amount=s.range(n,.22,.793)
            mottling=s.mix(amount,(.369,.488,.426),(1.32,1.19,1.03))
            s.set(p,Base_Color=s.mix(.69,color,mottling,op='MULTIPLY'))
        else:
            wash=s.noise(s.vec('MULTIPLY',loc,(.38,.243,.049)),1.,4.,.65,.082)
            change=s.range(wash,.294,.765)
            tinted=s.mix(change,(.532,.491,.478),(1.37,1.27,1.21))
            s.set(p,Base_Color=s.mix(.72,color,tinted,op='MULTIPLY'),
                  Roughness=s.range(wash,.192,.823,.37,.728))


class Gulf:
    def __init__(self,shot,folder):
        self.shot=shot
        c=shot.cape
        site=Parts(shot.sc,c)
        site.apron()
        site.dock()
        site.telemetry()
        _,counts=site.realize()
        mats={s.material for o in c.coast.objects
              if o.name.startswith(('Pad_MorningSea','Pad_Coastal','Pad_VAB','Pad_Telemetry',
                                    'S04_Coastal','Pad_GrassField','Pad_AccessRoad'))
              for s in o.material_slots if s.material}
        for mat in sorted(mats,key=lambda m:m.name):
            air(mat,c.root)
        salt(c)
        self.time,self.scale=waves(c)
        receipt=dict(shore=counts,materials=sorted(m.name for m in mats),
                     programs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
                               [Path(__file__),HERE/'quay.py']})
        self.identifier=hashlib.sha256(json.dumps(receipt,sort_keys=True).encode()).hexdigest()
        marker=folder/'marine.json'
        if marker.exists():
            assert json.loads(marker.read_text())==json.loads(json.dumps(receipt))
        else:
            marker.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
        print('STEP QUAY',counts['vertices'],len(mats),self.identifier,flush=True)

    def update(self,k):
        self.shot.dawn.update()
        actual=self.shot.cape.root.evaluated_get(self.shot.dawn.depsgraph).matrix_world
        scale=actual.to_scale()
        assert .003<scale.x<1.01 and max(scale)-min(scale)<.00005
        self.time.default_value=(k-636)/30.
        self.scale.default_value=scale.x
        self.shot.dawn.update()
        return dict(reference=self.identifier,K=k,scale=scale.x,wind=self.time.default_value)
