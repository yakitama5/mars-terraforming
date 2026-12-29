"""主題は土埃を浴びている追跡者と獲物。日向の細い反射と空からの青い回り込みを分ける。"""
import grip
import coat
from materials import Shader
from footing import FUR
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))
import nanokit
KIT=nanokit.enable()
import craft


def feed(bs,k):
    s=bs.inputs[k]
    return s.links[0].from_socket if s.is_linked else s.default_value


def response(mat,part,idx):
    s=Shader(mat.node_tree)
    results=[]
    for j,bs in enumerate([n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED']):
        xyz=s.node('TexCoord').outputs['Generated']
        color=feed(bs,'Base Color')
        normal=feed(bs,'Normal') if bs.inputs['Normal'].is_linked else None
        # 旧版の逆光はフレネル値による自己発光。受光の有無で変化する物理的な反射に置き換える。
        for link in list(bs.inputs['Emission Strength'].links):s.tree.links.remove(link)
        bs.inputs['Emission Strength'].default_value=0
        for channel in ('Coat Weight','Coat Roughness','Specular IOR Level','Sheen Weight'):
            for link in list(bs.inputs[channel].links):s.tree.links.remove(link)
        if part=='hunter':
            exposed=s.range(s.node('Attribute',attribute_name='Forearm exposure').outputs['Fac'],.32,.84)
            palm=j>0
            if palm:
                xyz=s.node('Attribute',attribute_name='knuckle_coordinates').outputs['Vector']
                skin=1.
                grain=s.noise(xyz,48,3,.64,.32)
                fine=s.noise(xyz,277,3,.61)
            else:
                # 元の色から算出した肌域に上着の赤茶が混ざるのを避ける。
                pelt=s.node('Attribute',attribute_name='rust_mantle_pursuit').outputs['Fac'] if idx==2 else 0.
                skin=s.mul(s.range(feed(bs,'Subsurface Weight'),.018,.119),s.add(1.,s.mul(pelt,-1.)))
                grain=s.noise(s.vec('MULTIPLY',xyz,(.74,.61,1.)),21,4,.63,.23)
                fine=s.noise(s.vec('MULTIPLY',xyz,(.90,.64,1.6)),127,4,.67,.43)
            skin=s.add(skin,s.mul(exposed,s.add(1.,s.mul(skin,-1.))))
            dry=s.range(grain,.31,.68)
            tone=s.mix(skin,(.63,.70,.87),(.90,.855,.85))
            worn=s.mix(dry,(.78,.77,.79),(1.15,1.14,1.09))
            shade=s.vec('MULTIPLY',color,s.vec('MULTIPLY',tone,worn))
            # 同一の肌域を手首の切り替わりまで混ぜる。元の橙色の袖の着色を肘まで伸ばさない。
            pigment=s.mix(dry,(.228,.098,.052),(.363,.177,.094))
            shade=s.mix(s.mul(exposed,.43 if palm else .52),shade,pigment)
            rough=s.add(s.add(.69,s.mul(skin,-.052)),s.range(fine,.27,.75,-.071,.079))
            if palm:
                rough=s.add(rough,s.mul(s.node('Attribute',attribute_name='nails').outputs['Fac'],-.087))
            strength=s.add(.44,s.mul(skin,-.21))
            distance=.00045 if palm else .00145
            s.set(bs,Subsurface_Weight=s.mul(skin,.086),Subsurface_Scale=.0026,
                  Specular_IOR_Level=s.add(.25,s.mul(skin,-.072)),
                  Sheen_Weight=s.mul(.34,s.add(1.,s.mul(skin,-.94))),
                  Sheen_Tint=(.65,.54,.48),Coat_Weight=0.,
                  Coat_Roughness=.245)
        else:
            hair=part in ('guard','textile')
            strand=s.vec('MULTIPLY',xyz,(1.34,.96,.23))
            grain=s.noise(strand,39,4,.6,.31)
            fine=s.noise(strand,151,3,.58,.19)
            shade=s.vec('MULTIPLY',color,s.mix(s.range(grain,.295,.71),
                        (.53,.60,.73), (1.27,1.31,1.33)))
            if part=='guard':
                tip=s.node('Attribute',attribute_name='strand_shade').outputs['Fac']
                stripe=s.mix(s.range(tip,.13,.84),(.072,.036,.017),(.50,.245,.098))
                shade=s.mix(.5,shade,s.vec('MULTIPLY',stripe,s.mix(s.range(grain,.36,.67),(.44,.48,.56),(1.43,1.37,1.32))))
            if part=='hide':
                height=s.node('SeparateXYZ',xyz).outputs['Z']
                locks=s.mix(s.range(grain,.27,.69),(.049,.025,.012),(.199,.095,.048))
                shade=s.mix(s.mul(.53,s.range(height,.29,.60)),shade,locks)
                dust=s.mul(s.range(height,.02,.147,.48,0),s.range(grain,.3,.65))
                shade=s.mix(dust,shade,(.26,.166,.072))
            if part=='textile':
                shade=s.scale(shade,.58)
            rough=s.add(s.mul(feed(bs,'Roughness'),.68),s.range(fine,.27,.74,.16,.34))
            strength=.23 if hair else .45
            distance=.0011 if hair else .006
            s.set(bs,Sheen_Weight=.25 if hair else .08,Sheen_Tint=(.64,.52,.41),
                  Sheen_Roughness=.43,Specular_IOR_Level=.245 if hair else .16)
        bump=s.node('Bump')
        s.set(bump,Distance=distance,Strength=strength,Height=fine)
        if normal is not None:s.out(bump,'Normal',normal)
        s.set(bs,Base_Color=shade,Roughness=rough,Normal=bump.outputs[0])
        results.append(bs.name)
    return results


def install(sc):
    mats={}
    def dress(obj,kind,idx=0):
        for m in obj.data.materials:
            if m is not None and m.name not in mats and m.node_tree:
                mats[m.name]=dict(kind=kind,object=obj.name,surfaces=response(m,kind,idx))
    cuts={}
    for i,(_,_,body,spear) in enumerate(grip.actors(sc),1):
        for mat in spear.data.materials:
            if mat and mat.name not in mats and mat.node_tree and craft.principled(mat):
                craft.vary(mat,hue=.004,value=.09,rough=.115,scale=18,seed=681+i)
                mats[mat.name]=dict(kind='shaft',object=spear.name,seed=681+i)
        cuts[body.name]=coat.arms(body)
        dress(body,'hunter',i)
    for obj in sc.objects:
        if obj.name.endswith('loose hairs and fur'):
            cuts[obj.name]=coat.fibers(obj)
            dress(obj,'textile')
    fur=sc.objects[FUR]
    cuts[fur.name]=coat.clump(fur,421)
    cuts['Wool undercoat']=coat.clump(sc.objects['Wool undercoat'],422)
    dress(fur.parent,'hide')
    for o in (fur,sc.objects['Wool undercoat'],sc.objects['Ankle wool']):dress(o,'guard')
    # 障害物の影を残す。上半球の薄青い回り込みと、地面の弱い反射を使う。
    lamps={}
    for name,power,tint in (
        ('Actors • sunlight along the coat and shoulder',1.22,(1.,.866,.718)),
        ('Hunters • thin amber fringe across shoulder and hair',.82,(1.,.84,.68)),
        ('Hunters • warm reflected light on exposed arms',.92,(.87,.87,.92)),
        ('Actors • warmer ground and shoulder bounce',.82,(1.,.837,.69)),
        ('Pursuit • amber bounced off the meadow',.71,(1.,.845,.725)),
        ('Pursuit • meadow bounce under the belly',1.29,(1.,.822,.66)),
        ('Mammoth • reflected light across the cheek and tusks',1.3,(.74,.845,1.))):
        lamp=sc.objects[name].data
        for fc in craft.curves(lamp):
            if fc.data_path=='energy':
                for k in fc.keyframe_points:k.co.y*=power
                fc.update()
            if fc.data_path=='color':fc.mute=True
        lamp.color=tint
        lamps[name]=dict(power=power,tint=tint)
    # 雲の影の中でも地表から戻る光。旧版の地面反射に幅のある補助光を重ねる。
    hoof='Hoof • pale light rebounding off the patch'
    light=sc.objects[hoof]
    receiver=light.light_linking.receiver_collection
    for member in (fur,sc.objects['Wool undercoat'],sc.objects['Ankle wool']):
        if member.name not in receiver.objects:receiver.objects.link(member)
    ch=next(fc for fc in craft.curves(light.data) if fc.data_path=='energy')
    def smooth(t):
        x=min(1,max(0,t))
        return x*x*(3-2*x)
    samples=[(f,ch.evaluate(f)+12.*smooth((f-490)/42)*smooth((585-f)/34)) for f in range(490,586)]
    for f,v in samples:
        k=ch.keyframe_points.insert(f,v,options={'FAST'})
        k.interpolation='LINEAR'
    ch.update()
    lamps[hoof]=dict(samples=samples)
    return dict(materials=mats,lights=lamps,groom=cuts,craft_sha256=KIT['craft.py'],commit=nanokit.PIN)
