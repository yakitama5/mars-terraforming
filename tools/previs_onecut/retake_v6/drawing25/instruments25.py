"""形状・接地・刻み位置は保持し、道具表面の陰影だけを差し替える。"""
from pathlib import Path
from math import radians,cos,sin
import bpy
from materials import Shader

def material(m):
    assert m.users==1,m.name
    s=Shader(m.node_tree)
    output=next(n for n in s.tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    p=output.inputs['Surface'].links[0].from_node
    # workshop.graphite は鉛筆の全材質の上に古い芯を混合する。
    # 芯のスロットだけ新しい反射に統一し、木と芯の切り替え位置は維持する。
    if p.type=='MIX_SHADER':
        p=p.inputs[1].links[0].from_node
        if m.name.startswith('Graphite'):s.out(output,'Surface',p.outputs[0])
    assert p.type=='BSDF_PRINCIPLED',(m.name,p.type)
    return s,p

def normal(s,q,src,dst):
    return s.node('VectorTransform',q,vector_type='NORMAL',convert_from=src,convert_to=dst).outputs[0]

def bump(s,height,distance,base):
    n=s.node('Bump')
    s.set(n,Height=height,Distance=distance,Strength=.8,Normal=base)
    return n.outputs[0]

def ruler(m):
    s,p=material(m)
    f=s.node('TexCoord').outputs['Generated']
    x,y,z=s.node('SeparateXYZ',f).outputs
    xyz=s.vec('MULTIPLY',f,(50.92,455.6,5.628))
    tex=s.node('CombineXYZ',y,s.add(1.,s.mul(-1.,x)),0.).outputs[0]
    img=bpy.data.images.load(str(Path(__file__).with_name('graduations.png')),check_existing=True)
    img.colorspace_settings.name='Non-Color'
    stamp=s.node('TexImage',tex,image=img,extension='CLIP',interpolation='Linear').outputs[0]
    n=s.node('NewGeometry')
    up=normal(s,n.outputs['True Normal'],'WORLD','OBJECT')
    # 芯側の傾斜に沿わせる。側壁・底へ目盛りを折り返さない。
    face=s.range(s.vec('DOT_PRODUCT',up,(0.,0.,1.)),.24,.62)
    patina=s.noise(xyz,.093,4,.58)
    grain=s.noise(s.vec('MULTIPLY',xyz,(3.2,.091,1.)),1.,2,.45)
    pits=s.noise(xyz,2.2,3,.54)
    marks=s.mul(face,s.mul(stamp,s.range(pits,.19,.83,1.,.896)))
    marks.node.label='Scale / black fill'
    distance=s.calc('MINIMUM',s.mul(50.92,s.calc('MINIMUM',x,s.add(1.,s.mul(-1.,x)))),s.mul(455.6,s.calc('MINIMUM',y,s.add(1.,s.mul(-1.,y)))))
    edge=s.range(distance,.1,1.46,1.,0.)
    stain=s.mul(s.range(s.add(patina,s.mul(.155,pits)),.568,.84),s.add(1.,s.mul(-.80,edge)))
    brass=s.mix(s.range(grain,.19,.79),(.403,.206,.064),(.632,.389,.127))
    brass=s.mix(stain,brass,(.135,.096,.047))
    brass=s.mix(s.mul(.59,edge),brass,(.701,.476,.206))
    colour=s.mix(marks,brass,(.004,.002,.001))
    rough=s.add(s.range(grain,.24,.79,.346,.492),s.add(s.mul(.214,stain),s.mul(-.077,edge)))
    relief=s.add(s.mul(-1.,marks),s.add(s.mul(.072,grain),s.mul(.058,pits)))
    s.set(p,Base_Color=colour,Metallic=s.add(.766,s.add(s.mul(-.382,stain),s.mul(-.349,marks))),
          Roughness=s.add(rough,s.mul(.124,marks)),Normal=bump(s,relief,.000082,n.outputs['Normal']))

def pencil(m,kind):
    s,p=material(m)
    xyz=s.scale(s.node('TexCoord').outputs['Object'],1000.)
    n=s.node('NewGeometry').outputs['Normal']
    wood=s.noise(s.vec('MULTIPLY',xyz,(3.1,3.1,.125)),1.,3,.45)
    if kind=='Yellow ochre':
        # 六角軸。頂点から両隣の面までの距離で法線を補間し、漆を回り込ませる。
        rounded=None
        for i in range(6):
            angle=radians(30+60*i)
            axis=(cos(angle),sin(angle),0.)
            f=s.range(s.vec('DOT_PRODUCT',xyz,axis),3.655,3.897)
            vec=s.scale(axis,f)
            rounded=vec if rounded is None else s.plus(rounded,vec)
        rim=normal(s,rounded,'OBJECT','WORLD')
        side=s.range(s.calc('ABSOLUTE',s.vec('DOT_PRODUCT',normal(s,n,'WORLD','OBJECT'),(0.,0.,1.))),.12,.72,1.,0.)
        form=s.plus(s.scale(n,s.add(1.,s.mul(-1.,side))),s.scale(rim,side))
        shape=bump(s,wood,.000009,form)
        colour=s.mix(s.range(wood,.18,.82),(.415,.144,.020),(.608,.268,.053))
        s.set(p,Base_Color=colour,Normal=shape,Coat_Normal=shape,Coat_Weight=.325,Coat_IOR=1.49,
              Coat_Roughness=s.range(wood,.19,.81,.197,.294),Roughness=.381,Metallic=0.)
    elif kind=='Cedar':
        s.set(p,Base_Color=s.mix(s.range(wood,.196,.824),(.242,.086,.034),(.69,.398,.199)),
              Roughness=s.range(wood,.19,.846,.466,.658),Normal=bump(s,wood,.000026,n))
    elif kind=='Graphite':
        grain=s.noise(xyz,6.,2,.42)
        z=s.node('SeparateXYZ',xyz).outputs[2]
        s.set(p,Base_Color=s.mix(grain,(.009,.008,.011),(.069,.062,.056)),Metallic=.41,
              Roughness=s.add(s.range(z,.1,2.2,.203,.386),s.mul(.086,grain)),Normal=bump(s,grain,.000008,n))

def tools(sc):
    return [next(ob for ob in sc.objects[key].children_recursive if ob.type=='MESH')
            for key in ('WS_Forma_BrassRuler','WS_Tripo_Pencil4K')]

def install(shot):
    rule,pen=tools(shot.sc)
    ruler(rule.active_material)
    parts=['Yellow ochre','Cedar','Graphite']
    for i,key in enumerate(parts):
        m=pen.data.materials[i]
        assert m.name.startswith(key)
        pencil(m,key)
    for m in [rule.active_material,*list(pen.data.materials)[:3]]:
        assert all(link.is_valid for link in m.node_tree.links)
        print('VERIFIED instruments',m.name,len(m.node_tree.nodes),flush=True)
