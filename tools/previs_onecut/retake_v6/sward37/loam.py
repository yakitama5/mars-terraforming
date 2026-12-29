"""谷の奥の草。近くの穂が立つ場所と、遠くの草群に同じ光を当てる。"""
import sys,hashlib
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT.parent/'v3'))
import nanokit
KIT=nanokit.enable()
import craft
from materials import Shader

NAME='Savanna • dry loam, quartz and dead grass'

def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def surface(tree):
    # 第3章では谷の上に空気遠近のノードが掛かっている。全面の表面を差し替えない。
    sources=[]
    for add in tree.nodes:
        if add.type!='ADD_SHADER' or not all(i.is_linked for i in add.inputs):continue
        a,b=[v.links[0].from_node for v in add.inputs]
        if a.type!='BSDF_DIFFUSE' or b.type!='EMISSION':continue
        if not a.inputs[0].is_linked or not b.inputs[0].is_linked:continue
        ramp=a.inputs[0].links[0].from_node
        if ramp!=b.inputs[0].links[0].from_node or ramp.type!='VALTORGB':continue
        if abs(ramp.color_ramp.elements[1].color[0]-.53)>1.e-4:continue
        targets=[e.to_node for e in add.outputs[0].links if e.to_node.type=='MIX_SHADER']
        assert len(targets)==1
        sources.append((targets[0],a,b,ramp))
    assert len(sources)==1,[m.name for m in tree.nodes if m.type=='ADD_SHADER']
    return sources[0]

def install(scene,chapter):
    assert chapter in (2,3)
    mat=bpy.data.materials[NAME]
    tree=mat.node_tree
    assert scene.get('sward_prepared')
    mix,ground,stem,palette=surface(tree)
    distance=mix.inputs[0].links[0].from_node
    assert distance.type=='MAP_RANGE' and distance.inputs[1].default_value==39. and distance.inputs[2].default_value==85.
    assert mix.inputs[2].links[0].from_node.type=='ADD_SHADER'
    s=Shader(tree)
    old=len(tree.nodes)
    pos=s.node('NewGeometry').outputs['Position']
    def sample(coord,scale,rough,detail,seed):
        return craft._noise(tree,scale,detail=detail,seed=seed,coords=coord,rough=rough).outputs['Fac']
    def tint(k,c0,c1,x=.31,y=.68):
        return s.mix(s.range(k,x,y),c0,c1)
    # 奥行き数十mの群落。直線状の等高線を避ける。周期を持たず章をまたいでも同じ位置。
    zone=sample(s.vec('MULTIPLY',pos,(1.,1.4,.69)),.023,.602,4.1,19)
    skew=s.vec('MULTIPLY',pos,(.715,1.476,1.8))
    hummock=sample(s.plus(skew,s.scale((6.4,8.2,.164),zone)),.114,.662,4.5,17)
    flanks=s.plus(pos,s.scale((1.1,.14,.652),hummock))
    sweep=sample(s.vec('MULTIPLY',flanks,(1.41,.643,1.821)),.476,.625,3.6,14)
    stroke=sample(s.vec('MULTIPLY',flanks,(1.6,1.18,.518)),2.22,.716,2.,23)
    # 乾燥した小穂、背の低い群落と茎の根元。斜面では細い藁の束が斜光を受ける。
    shade=tint(zone,(.053,.042,.014),(.114,.087,.026),.232,.685)
    seed=tint(zone,(.187,.108,.025),(.305,.205,.062),.331,.745)
    broad=tint(s.add(s.mul(hummock,.736),s.mul(sweep,.264)),shade,seed,.337,.713)
    middle=tint(sweep,(.808,.784,.724),(1.132,1.106,1.081),.27,.706)
    detail=s.range(stroke,.284,.657,.738,1.206)
    # 距離と共に地平の画素より細い細部だけを落とし、斜めの細線の点滅を防止する。
    lens=s.node('CameraData').outputs['View Distance']
    band=s.range(lens,82.,196.,1.,0.)
    albedo=s.vec('MULTIPLY',broad,middle)
    albedo=s.scale(albedo,s.add(1.,s.mul(band,s.add(detail,-1.))))
    micro=s.add(sweep,s.mul(stroke,.21))
    normal=s.set(s.node('Bump'),Height=micro,Strength=s.mul(.364,band),Distance=.136).outputs[0]
    soil=s.set(s.node('BsdfDiffuse'),Color=albedo,Normal=normal,Roughness=.772)
    # 茎の表面は見る角度で変わる反射を弱く持つ。光源からの照度に従い、発光はしない。
    edge=s.set(s.node('BsdfSheen'),Color=s.scale(albedo,1.54),Roughness=.587,Normal=normal)
    canopy=s.node('AddShader',soil.outputs[0],edge.outputs[0]).outputs[0]
    s.out(mix,2,canopy)
    assert not stem.outputs[0].links[0].to_node.outputs[0].is_linked
    sys.path.append(str(ROOT.parent))
    from grass55 import grazing
    roots=grazing.install(scene,chapter)
    assert (roots['far'],roots['flank'])==(18617,2540)
    return dict(chapter=chapter,material=NAME,before=old,added=len(tree.nodes)-old,
                thicket=roots,
                diffuse=soil.name,sheen=edge.name,aperture=mix.name,range_m=[39.,85.],
                script=digest(Path(__file__)),craft=KIT['craft.py'],commit=nanokit.PIN)
