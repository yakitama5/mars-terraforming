"""服の折り目と着陸船の薄膜。共通の反射を残したまま高低差と粗さを分離。"""
import hashlib
import sys
import numpy as np
import deposit
import tailoring
from materials import Shader
from base06 import S

KIT=deposit.ROOT/'assets/v6_retake_assets/reference/kit'
PIN='f91fc92b2a365e4d200682f606d1c41963cdd860e387686ed4e5e20ec1d021cb'
assert hashlib.sha256((KIT/'craft.py').read_bytes()).hexdigest()==PIN
sys.path.insert(0,str(KIT))
import craft


def mask(body):
    # 骨の影響が交差する屈曲部を最も強くする。リグと指先の形は変えない。
    ids={g.index:g.name.lower()for g in body.vertex_groups}
    values=np.zeros(len(body.data.vertices),'f')
    for v in body.data.vertices:
        arm=leg=0.
        for g in v.groups:
            name=ids[g.group]
            if 'arm' in name:arm+=g.weight
            if 'leg'in name:leg+=g.weight
        fold=sum(g.weight*(1.-g.weight)for g in v.groups)
        values[v.index]=min(1.,(arm+.73*leg)*(.42+1.84*fold))
    assert values.max()>.39
    layer=body.data.attributes.new('Pressure folds','FLOAT','POINT')
    layer.data.foreach_set('value',values)
    return int(np.sum(values>.34))


def suit(body):
    upper=tailoring.sleeves(body)
    if deposit.ground.DIR.name in ('bed05','bed06','bed07','bed08','bed09','bed10'):
        import flexion
        upper['compression']=flexion.apply(body)
    nr=mask(body)
    m=body.data.materials[0]
    s=Shader(m.node_tree)
    b=craft.principled(m)
    base=craft._source(s.tree,b.inputs['Base Color'])
    rough=craft._source(s.tree,b.inputs['Roughness'],'VALUE')
    normal=b.inputs['Normal'].links[0].from_socket
    fade=s.value('Close-up response',1.)
    u=s.node('TexCoord').outputs['Generated']
    z=s.node('SeparateXYZ',u).outputs[2]
    bend=s.node('Attribute',attribute_name='Pressure folds').outputs['Fac']
    sleeve=s.node('Attribute',attribute_name='Upper sleeve ease').outputs['Fac']
    smooth=s.node('NewGeometry').outputs['Normal']
    normal=s.vec('ADD',normal,s.vec('SCALE',s.vec('SUBTRACT',smooth,normal),s.mul(.87,sleeve)))
    fold=s.mul(fade,bend)
    worn=s.noise(u,18.8,4,.67,.17)
    cotton_panel=s.mix(worn,(.612,.604,.553),(.836,.819,.764))
    base=s.mix(s.mul(sleeve,.594),base,cotton_panel)
    bias=s.noise(s.vec('MULTIPLY',u,(.42,.76,3.25)),27.4,3,.53,.45)
    valley=s.range(bias,.396,.628,.0,1.)
    cotton=s.noise(s.vec('MULTIPLY',u,(3.2,.41,.746)),165.,2,.66,.043)
    grit=s.noise(u,448.,2,.676,.25)
    boot=s.range(z,.102,.358,.632,.0)
    transfer=s.mul(fade,s.mul(s.add(.021,s.add(boot,s.mul(.201,bend))),s.range(worn,.358,.677)))
    soil=s.mix(grit,(.097,.095,.09),(.296,.289,.275))
    seam=s.mul(s.mul(.26,fold),valley)
    bump=s.node('Bump')
    s.set(bump,Height=valley,Strength=s.mul(.73,fold),Distance=.0038*S,Normal=normal)
    thread=s.node('Bump')
    s.set(thread,Height=cotton,Strength=s.mul(fade,.41),Distance=.00026*S,Normal=bump.outputs['Normal'])
    s.set(b,Base_Color=s.mix(transfer,s.mix(seam,base,(.71,.693,.661),'MULTIPLY'),soil),
          Normal=thread.outputs['Normal'],Roughness=s.mix(s.mul(.717,transfer),rough,.869),
          Sheen_Weight=s.add(.059,s.mul(.194,fold)))
    return fade,dict(material=m.name,bending_vertices=nr,tailoring=upper)


def fasteners(stage):
    """上段の外被を留める丸座金。実際の上段への投射で面の向きと座面を決める。"""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from materials import material
    ob=next(o for o in stage.lm.children_recursive if o.name=='tripo_node_01a28cb5')
    transform=stage.root.matrix_world.inverted()@ob.matrix_world
    coords=[transform@v.co for v in ob.data.vertices]
    bvh=BVHTree.FromPolygons(coords,[tuple(face.vertices) for face in ob.data.polygons])
    a=np.array(coords)
    middle=(a.min(axis=0)+a.max(axis=0))*.5
    vertices,faces=[],[]
    hits=0
    for i in range(18):
        phi=(i+.35)*np.pi/9.
        ray=Vector((np.cos(phi),np.sin(phi),0.))
        for j in range(9):
            offset=.278*j-1.13
            origin=Vector(middle)+ray*3.6+Vector((0.,0.,offset))
            point,norm,_,_=bvh.ray_cast(origin,-ray,3.03)
            if point is None or norm.dot(ray)<.683:continue
            u=norm.orthogonal().normalized()
            v=norm.cross(u).normalized()
            base=len(vertices)
            for r,h in [(.022,-.009),(.022,.004),(.014,.008),(.013,.014),(.009,.017)]:
                for th in np.arange(8)*np.pi/4:
                    vertices.append(point+norm*h+(u*np.cos(th)+v*np.sin(th))*r)
            for row in range(4):
                lo=base+row*8
                for k in range(8):
                    i0=lo+k
                    i1=lo+(k+1)%8
                    faces.append((i0,i1,i1+8,i0+8))
            faces.append(tuple(range(base+32,base+40)))
            hits+=1
    assert hits>=32,hits
    mesh=bpy.data.meshes.new('MLI | crimped washers')
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    item=bpy.data.objects.new(mesh.name,mesh)
    item.parent=stage.root
    ob.users_collection[0].objects.link(item)
    m,s,out=material('MLI | rolled alloy')
    b=s.node('BsdfPrincipled')
    s.set(b,Base_Color=(.41,.37,.32,1.),Metallic=.89,Roughness=.361)
    s.out(out,'Surface',b.outputs[0])
    mesh.materials.append(m)
    print('VERIFIED LM seats',hits,flush=True)
    tailoring.folds(stage,ob,bvh)


def insulation(s,b,original,u):
    """薄板の折り返しと断熱被覆で粗さ・反射方向を分ける。"""
    old=craft._source(s.tree,b.inputs['Base Color'])
    gloss=craft._source(s.tree,b.inputs['Roughness'],'VALUE')
    wrinkled=s.noise(s.vec('MULTIPLY',u,(.7,1.2,2.13)),31.,3,.623,.49)
    leaves=s.node('TexVoronoi',feature='DISTANCE_TO_EDGE')
    s.set(leaves,Vector=s.vec('MULTIPLY',u,(1.4,1.2,.86)),Scale=3.9,Randomness=.137)
    border=s.range(leaves.outputs['Distance'],.0024,.0256,1.,0.)
    lap=s.mul(border,s.range(wrinkled,.27,.719,.21,.79))
    crease=s.range(wrinkled,.38,.621,.27,.647)
    patch=s.mix(lap,old,(.32,.312,.287))
    soft=s.range(wrinkled,.246,.682,.09,.32)
    relief=s.node('Bump')
    s.set(relief,Normal=original,Height=s.add(s.mul(.67,lap),crease),Distance=.0125*S,Strength=.651)
    s.set(b,Base_Color=s.mix(soft,patch,(.135,.123,.116)),Normal=relief.outputs['Normal'],
          Roughness=s.mix(.66,gloss,s.mix(lap,crease,.28)))


def module(stage):
    mats=set()
    exclude={slot.material for obj in [stage.body,stage.head,stage.glass,stage.flag,stage.shell]for slot in obj.material_slots}
    for obj in sorted(stage.lm.children_recursive,key=lambda x:x.name):
        for slot in obj.material_slots:
            m=slot.material
            if not m or m in mats or m in exclude or not m.node_tree:continue
            if not any(n.type=='BSDF_PRINCIPLED'for n in m.node_tree.nodes):continue
            idx=len(mats)
            mats.add(m)
            craft.vary(m,hue=.005,value=.154,rough=.163,scale=6.97,seed=50+idx)
            craft.grime(m,amount=.37,height=.77*S,streaks=False,seed=7+idx)
            s=Shader(m.node_tree)
            b=craft.principled(m)
            socket=b.inputs['Normal']
            old=socket.links[0].from_socket if socket.is_linked else None
            u=s.node('TexCoord').outputs['Generated']
            patch=s.noise(s.vec('MULTIPLY',u,(1.34,.74,1.14)),19.9,3,.59,.53)
            weld=s.range(patch,.432,.609)
            relief=s.node('Bump')
            s.set(relief,Height=weld,Strength=.233,Distance=.0041*S)
            if old is not None:s.out(relief,'Normal',old)
            s.set(b,Normal=relief.outputs['Normal'])
            if obj.name=='tripo_node_01a28cb5':insulation(s,b,relief.outputs['Normal'],u)
    fasteners(stage)
    return sorted(m.name for m in mats)
