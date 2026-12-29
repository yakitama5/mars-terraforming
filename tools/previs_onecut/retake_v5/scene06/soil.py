"""接写用のつや消し堆積層。幅数mmの濃淡を抑え、粒自身の斜光と法線に渡す。"""
import numpy as np
from materials import Shader
import surface06
from base06 import S

substrate=surface06.powder


def powder(root):
    m=substrate(root)
    m.name='Regolith | friable crust over compacted bed'
    s=Shader(m.node_tree)
    output=next(n for n in s.tree.nodes if n.type=='OUTPUT_MATERIAL')
    old=output.inputs['Surface'].links[0].from_socket
    p=s.node('BsdfPrincipled')
    u=s.node('TexCoord',object=root).outputs['Object']
    d=s.node('VectorMath',u,operation='LENGTH').outputs['Value']
    coverage=s.range(d,.55,1.86,1.,0.)
    settle=s.noise(u,5.25,3,.56,.17)
    layer=s.noise(u,40.,3,.61,.25)
    grit=s.noise(u,945.,3,.56,.125)
    dust=s.noise(u,2588.,2,.53,.057)
    bed=s.mix(s.range(settle,.21,.78),(.314,.309,.299),(.444,.434,.418))
    pit=s.node('TexVoronoi',feature='F1')
    s.set(pit,Vector=u,Scale=1265.,Randomness=1.)
    facet=s.range(pit.outputs['Distance'],.09,.648,1.,0.)
    density=s.range(layer,.24,.69,.79,1.07)
    # 未圧密の表面に散った明暗。白い点を均一に撒かず、鉱粒の位置と面の傾斜を対応させる。
    sparkle=s.node('SeparateXYZ',pit.outputs['Color']).outputs[0]
    albedo=s.range(s.add(s.mul(.62,grit),s.mul(.38,dust)),.29,.716,.64,1.36)
    dark=s.add(1.,s.mul(facet,s.range(sparkle,.15,.81,-.47,.45)))
    attr=s.node('Attribute',attribute_name='Disrupted soil').outputs['Fac']
    base=s.scale(bed,s.mul(s.add(1.,attr),s.mul(dark,albedo)))
    normal=None
    for pattern,depth,strength in [(layer,.000193,.25),(grit,.000192,.69),(facet,.000131,.63),(dust,.000073,.71)]:
        node=s.node('Bump')
        s.set(node,Height=pattern,Distance=depth*S,Strength=s.mul(strength,density))
        if normal is not None:
            s.out(node,'Normal',normal)
        normal=node.outputs['Normal']
    s.set(p,Base_Color=base,Normal=normal,Roughness=s.range(grit,.17,.84,.94,.78),
          IOR=1.34,Specular_IOR_Level=.061,Metallic=0.)
    s.out(output,'Surface',s.node('MixShader',coverage,old,p.outputs[0]).outputs[0])
    return m
