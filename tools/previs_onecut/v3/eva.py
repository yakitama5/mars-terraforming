"""月面と船内で共有する前面開口、複層バイザー、与圧服。"""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from materials import Shader,material

BODY='tripo_node_01a28cb2'
SUIT='p2_06_lunar_astronaut'
HEAD='p2_07_hero_helmet_shell'
SHELL='tripo_node_01a28cbe'
GLASS='Gold visor'
POST='p2_08_lunar_flag'
CREW=[SUIT,HEAD,POST]
A=(1.,0.,0.)


def raw(mesh):
    a=np.empty((len(mesh.vertices),3),dtype='f')
    mesh.vertices.foreach_get('co',a.ravel())
    return a


def located(mesh,m):
    p=np.asarray(m)
    return raw(mesh)@p[:3,:3].T+p[:3,3]


def visor(scale):
    """金蒸着の下に透過する入射成分と、ポリカーボネート表面の別ハイライト。"""
    m,s,out=material('LEVA | hardcoat, gold, polycarbonate')
    coord=s.node('TexCoord').outputs['Generated']
    swirl=s.noise(coord,7.23,5,.59,.117)
    stipple=s.noise(coord,561.,2,.61)
    # 間隔と向きが違う二本の研磨痕。汚れを面全体に均一には塗らない。
    grit=s.range(s.noise(coord,33.,5,.644),.526,.716)
    flash=0.
    for angle in (.673,-.269):
        q=s.node('VectorRotate',rotation_type='AXIS_ANGLE')
        s.set(q,Vector=coord,Axis=(1.,0.,0.),Angle=angle)
        u=s.vec('MULTIPLY',q.outputs[0],(.341,.115,4.94))
        scratch=s.range(s.noise(u,143.,2,.458,.064),.632,.726)
        flash=s.add(flash,scratch)
    fleck=s.range(stipple,.68,.769)
    scars=s.mul(grit,s.add(flash,s.mul(fleck,.671)))
    rough=s.add(s.add(s.range(swirl,.28,.754,.038,.097),s.mul(stipple,.019)),
                s.mul(scars,.51))
    density=s.add(s.mul(swirl,1.36),s.add(s.mul(stipple,.042),s.mul(scars,-.269)))
    bump=s.node('Bump')
    s.set(bump,Strength=.43,Distance=.000052*scale,Height=density)
    grazing=s.node('LayerWeight',.362).outputs['Facing']
    dye=s.mix(s.range(grazing,.143,.841),(.972,.624,.139),(.969,.784,.309))
    gold=s.node('BsdfPrincipled')
    s.set(gold,Base_Color=dye,Metallic=1.,Roughness=rough,Normal=bump.outputs[0],
          Coat_Weight=.817,Coat_Roughness=s.add(.026,s.mul(rough,.6)),Coat_IOR=1.531,
          Thin_Film_Thickness=s.range(swirl,.22,.783,37.,57.),Thin_Film_IOR=1.45)
    # 透過レイは内側の暗いライナー、屈折した機器の二重像まで進む。
    shield=s.node('BsdfGlass')
    s.set(shield,Color=(.111,.393,.473),Roughness=.032,IOR=1.49,Normal=bump.outputs[0])
    spread=s.range(grazing,.16,.885,.079,.004)
    s.out(out,'Surface',s.node('MixShader',spread,gold.outputs[0],shield.outputs[0]).outputs[0])
    return m


def surface(mat,scale,cloth=False):
    """原本の法線、色、粗さを残し、摩耗と布の織りを法線へ重ねる。"""
    s=Shader(mat.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    linked=lambda name:p.inputs[name].links[0].from_socket
    normal,color,rough=map(linked,('Normal','Base Color','Roughness'))
    coord=s.node('TexCoord').outputs['Generated']
    low=s.noise(coord,31.,5,.71,.14)
    mid=s.noise(coord,82.,5,.587,.36)
    grain=s.noise(coord,535. if not cloth else 1038.,2,.63)
    dirt=s.mul(s.range(low,.47,.692),s.range(mid,.42,.71))
    scratch=s.noise(s.vec('MULTIPLY',coord,(.35,2.,.114)),768.,2,.55,.058)
    weave=s.mix(.4,scratch,grain)
    t=s.add(.019,s.mul(.46,dirt))
    mix=s.mix(t,color,(.065,.061,.054),'MULTIPLY')
    bump=s.node('Bump')
    s.set(bump,Normal=normal,Height=s.add(weave,s.mul(dirt,.87)),Strength=.54,
          Distance=(.000197 if cloth else .000057)*scale)
    s.set(p,Base_Color=mix,Roughness=s.mix(s.add(.087,t),rough,s.add(.425,s.mul(grain,.348))),
          Normal=bump.outputs[0])
    if cloth:
        s.set(p,Sheen_Weight=.059,Sheen_Roughness=.478)
    mat.cycles.emission_sampling='NONE'


def check_shell(mesh,glass):
    def tree(me):
        return BVHTree.FromPolygons([v.co for v in me.vertices],[p.vertices[:] for p in me.polygons])
    shell=tree(mesh)
    pane=tree(glass)
    f,b=[],[]
    overlap=[]
    for phase in np.linspace(0.,2*math.pi,96,endpoint=False):
        dy,dz=math.cos(phase),math.sin(phase)
        for r in (0.,.047,.077):
            axis=(0,r*dy,-.014+r*dz)
            through=shell.ray_cast(axis,A)[0]
            front=pane.ray_cast(axis,A)[0]
            back=shell.ray_cast(axis,(-1.,0.,0.))[0]
            if (through is not None or front is None or back is None
                    or pane.ray_cast(axis,(-1.,0.,0.))[0] is not None):
                raise ValueError(('前後の開口',phase,r))
            f.append(front.x)
            b.append(back.x)
        # 各方位で殻の断面にレンズの周縁が確実に入ることを調べる。
        reach=[]
        for x in np.arange(.035,.207,.002):
            origin=(x,0,-.014)
            d=(0,dy,dz)
            lip=shell.ray_cast(origin,d)[3]
            cap=pane.ray_cast(origin,d)[3]
            if lip and cap:
                reach.append(cap-lip)
        overlap.append(max(reach)*1000)
    if min(f)<.13 or max(b)>-.086 or min(overlap)<.36:
        raise ValueError(('縁の不足',min(f),max(b),min(overlap),overlap.index(min(overlap))))
    return dict(clear_rays=len(f),forward_x=[min(f),max(f)],back_x=[min(b),max(b)],
                azimuths=len(overlap),seating_min_mm=min(overlap))


def equipment(sc,scale):
    shell=sc.objects[SHELL]
    glass=sc.objects[GLASS]
    # 旧版で殻だけに入った半回転をメッシュ空間で解消。顎のアニメーションは保持。
    shell.data.transform(Matrix.Rotation(math.pi,4,'Z'))
    shell.data.update()
    surface(shell.data.materials[0],scale)
    surface(sc.objects[BODY].data.materials[0],scale,True)
    glass.data.materials.clear()
    glass.data.materials.append(visor(scale))
    glass.location=(0,0,0)
    glass.scale=(1,1,1)
    me=glass.data
    bm=bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.x<-.024],context='VERTS')
    for v in bm.verts:
        x,y,z=v.co
        v.co=(.051+.170*x,.140*y,-.033+.163*z)
    bm.to_mesh(me)
    bm.free()
    me.update()
    proof=check_shell(shell.data,me)
    sub=glass.modifiers.new('Continuous curvature','SUBSURF')
    sub.levels=sub.render_levels=2
    return proof


def alignment(dg,sc,camera):
    h=sc.objects[HEAD].evaluated_get(dg).matrix_world
    torso=sc.objects[SUIT].evaluated_get(dg).matrix_world
    axis=(h.to_3x3()@Vector(A)).normalized()
    front=(torso.to_3x3()@Vector(A)).normalized()
    view=(camera.translation-h.translation).normalized()
    return dict(torso=axis.dot(front),camera=axis.dot(view))
