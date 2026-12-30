"""太陽方向を一つに保ち、折れ目の遮蔽と地面からの弱い返りを足す。"""
from base06 import S,seal
from lunar_detail import fade,shader,source


def clothe(stage,folder):
    report = {}
    # 反射率の低い岩と白い布。圧入直後の傷は地形に定着した破片の面法線で光る。
    for obj,length,weight in ((stage.sc.objects['Sharp microfacets'],.0035,.56),
                              (stage.flag,.044,.38),(stage.body,.132,.62)):
        s,p = shader(obj)
        ao = s.node('AmbientOcclusion',samples=5,only_local=False)
        s.set(ao,Distance=length*S)
        mask = fade(s)
        base = source(p,'Base Color')
        energy = s.add(1.-weight,s.mul(weight,ao.outputs['AO']))
        if obj==stage.body:
            # 手首と通信パネルが接する面にだけ接触影を強く残す。
            geometry = s.node('NewGeometry').outputs['Normal']
            turning = s.vec('DOT_PRODUCT',geometry,(0.,0.,-1.))
            from_below = s.range(turning,-.45,.71)
            reflected = s.mix(from_below,(1.038,1.036,1.043),(.802,.864,.983))
            color = s.vec('MULTIPLY',base,reflected)
        elif obj==stage.flag:
            z = s.node('SeparateXYZ',s.node('TexCoord',object=obj).outputs['Object']).outputs[2]
            grain = s.noise(s.node('TexCoord').outputs['UV'],184.,2,.55)
            pressed = s.range(z,.212,.014)
            metal = s.mix(s.range(grain,.31,.64),(.79,.85,.939),(1.12,1.08,.96))
            color = s.mix(pressed,base,metal,'MULTIPLY')
            rim = s.node('LayerWeight',.43).outputs['Facing']
            thread = s.mul(s.mul(mask,s.range(z,1.60,1.68)),s.range(rim,.14,.69))
            s.set(p,Sheen_Weight=s.add(source(p,'Sheen Weight'),s.mul(.17,thread)))
        else:
            facet = s.node('NewGeometry').outputs['Random Per Island']
            silicate = s.mix(s.range(facet,.17,.85),(.716,.77,.854),(1.19,1.14,.96))
            color = s.vec('MULTIPLY',base,silicate)
            smooth = s.mul(mask,s.range(facet,.73,.94))
            s.set(p,Roughness=s.mix(smooth,source(p,'Roughness'),.283))
        s.set(p,Base_Color=s.mix(mask,base,s.scale(color,energy)))
        assert all(link.is_valid for link in s.tree.links)
        report[obj.name] = dict(radius_m=length,weight=weight,probes=ao.samples)
    seal(folder/'reflectance.json',report)
