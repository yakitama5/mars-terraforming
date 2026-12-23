"""収納時の計器を傾け、実船の天井と柱に既存の発光レールを据える。"""
from math import radians
import bpy
from mathutils import Matrix as M,Vector as V,Quaternion as Q
from mathutils.bvhtree import BVHTree
from materials import material
from orbital_path import X,Y,Z


def hinge(cargo,group,root):
    pane=cargo['AUR_console_screen']
    plate=cargo['Instrument pad']
    foot=V((.251,15.281,.11068))
    q=Q(X,radians(58.))
    # 天板の上の下端ヒンジを軸に立てる。表側のガラスと筐体に0.42mmの逃げ。
    bracket=plate.copy()
    bracket.name='Flight director | gimbal'
    group.objects.link(bracket)
    cargo[bracket.name]=bracket
    bracket.rotation_mode='QUATERNION'
    bracket.rotation_quaternion=q
    bracket.location=(foot+q@V((0.,.1205,.0075)))/root.scale.x
    bounds=[V(k) for k in pane.bound_box]
    center=sum(bounds,V())/8.
    pane.data.transform(M.Translation(-center))
    pane.data.update()
    pane.rotation_mode='QUATERNION'
    pane.rotation_quaternion=q
    pane.location=bracket.location+q@Z*(.00792/root.scale.x)


def strips(cargo,group,root):
    # 既存の押出し材を天井の実断面に沿って配置する。発光だけが浮かないように端を嵌める。
    original=cargo['Display rail 2']
    hull=next(x for x in cargo['cockpit_hull'].children_recursive if x.type=='MESH')
    tri=BVHTree.FromPolygons([hull.matrix_world@v.co for v in hull.data.vertices],
                             [p.vertices[:] for p in hull.data.polygons])
    levels=[]
    def emitter(label,col,watts):
        m,s,out=material(label)
        p=s.node('BsdfPrincipled')
        s.set(p,Base_Color=(.28,.316,.362),Roughness=.235,Metallic=.37,
              Emission_Color=col,Emission_Strength=watts)
        s.out(out,'Surface',p.outputs[0])
        levels.append((p.inputs['Emission Strength'],watts))
        return m
    warm=emitter('Guide | honey',(1.,.34,.092),5.8)
    blue=emitter('Guide | cyan',(.071,.333,1.427),3.91)

    def line(side,k,y,span,power):
        x=(-.388,.352)[side]
        def point(v):
            loc=V((x,v,.765))
            p=tri.ray_cast(loc,Z)[0]
            if p is None or p.z>1.514:
                raise ValueError(('天井',tuple(loc)))
            return p
        a,b=point(y-span*.5),point(y+span*.5)
        c=point(y)
        obj=original.copy()
        obj.data=original.data.copy()
        obj.name=f'Deck lighting | {side} {k}'
        obj.data.materials[0]=power
        group.objects.link(obj)
        cargo[obj.name]=obj
        obj.rotation_mode='QUATERNION'
        obj.rotation_quaternion=Y.rotation_difference((b-a).normalized())
        obj.scale=V((1.747,(b-a).length/.198,.841))/root.scale.x
        obj.location=V((x,y,min((a.z+b.z)*.5,c.z)-.0042))/root.scale.x

    for j,(a,l) in enumerate(((13.884,.247),(14.22,.246),(14.51,.16),
                                (14.86,.266),(15.092,.072),(15.189,.065))):
        for side in (0,1):
            line(side,j,a,l,warm if j in (2,4) else blue)
    return levels


def sleeve(sc,group):
    """内側の遮光フード。表面は原版の殻、内面には同じ織りの暗い布を張る。"""
    import eva
    hood=sc.objects[eva.SHELL]
    liner=hood.copy()
    liner.name='LEVA | inner light seal'
    liner.data=hood.data.copy()
    liner.scale=(.942,.939,.944)
    liner.location=(-.007,0.,.002)
    m,s,out=material('Head liner | slate weave')
    xyz=s.node('TexCoord').outputs['Generated']
    grain=s.noise(xyz,407.,3,.57)
    rough=s.range(s.noise(xyz,9.63,4,.74),.261,.657)
    fibers=s.mix(rough,(.017,.023,.035),(.117,.14,.159))
    bump=s.node('Bump')
    s.set(bump,Height=grain,Distance=.0014,Strength=.35)
    bs=s.node('BsdfPrincipled')
    s.set(bs,Base_Color=fibers,Roughness=.77,Normal=bump.outputs[0],Sheen_Weight=.24)
    s.out(out,'Surface',bs.outputs[0])
    liner.data.materials.clear()
    liner.data.materials.append(m)
    # 透過光にだけ内張りを追加し、外殻と縁を2重に描かない。
    liner.visible_camera=liner.visible_glossy=liner.visible_shadow=False
    group.objects.link(liner)
    rec=bpy.data.collections.new('Inboard | seal')
    rec.objects.link(liner)
    from moon_path import SCALE
    li=bpy.data.lights.new('Inboard | instrument spill','POINT')
    li.shadow_soft_size=.057*SCALE
    li.energy=5.16*SCALE**2
    li.color=(.456,.692,1.)
    o=bpy.data.objects.new(li.name,li)
    o.parent=hood.parent
    o.location=(.067,-.062,-.079)
    o.light_linking.receiver_collection=rec
    o.visible_glossy=o.visible_transmission=False
    group.objects.link(o)
    return liner


def coat(sc,debug):
    import eva
    tree=sc.objects[eva.GLASS].active_material.node_tree
    gold=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    mix=next(n for n in tree.nodes if n.type=='MIX_SHADER')
    if debug=='opaque':
        tree.links.new(gold.outputs[0],mix.inputs[2])
    if debug=='bare':
        x=gold.inputs['Thin Film Thickness']
        tree.links.remove(x.links[0])
        x.default_value=0.
    if debug=='smooth':
        for name in ('Normal','Roughness','Coat Roughness'):
            x=gold.inputs[name]
            if x.is_linked:
                tree.links.remove(x.links[0])
        gold.inputs['Roughness'].default_value=.073
        gold.inputs['Coat Roughness'].default_value=.061
