"""手首とシャツ、机に押し当てる長衣の補正。着座の人物ローカルに限定。"""
import bpy
import stage as s
from bench.candle import DESK_Z


def armhole(actor):
    # 胸を倒したときの長衣の腰布と袖だけ、スキニング後に天板角で押さえる。
    # 木端の面取りで浮かないよう、後縁と上面のうち近い側の厚みを採る。
    group=bpy.data.node_groups.new("Robe • worktop contact",'GeometryNodeTree')
    group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def op(kind,*args):
        node=group.nodes.new(kind)
        for i,value in enumerate(args):
            if isinstance(value,bpy.types.NodeSocket):
                group.links.new(value,node.inputs[i])
            elif value is not None:
                node.inputs[i].default_value=value
        return node
    def f(kind,*values):
        n=op('ShaderNodeMath',*values)
        n.operation=kind
        return n.outputs[0]
    mesh=op('NodeGroupInput').outputs[0]
    point=op('GeometryNodeInputPosition').outputs[0]
    x,y,z=op('ShaderNodeSeparateXYZ',point).outputs
    dy=f('SUBTRACT',.2565-actor.root.location.y,y)
    dz=f('SUBTRACT',DESK_Z+.00046,z)
    dist=f('MAXIMUM',.0,f('MINIMUM',dy,dz))
    hem=f('MINIMUM',1.,f('MAXIMUM',.0,f('MULTIPLY',33.,f('SUBTRACT',z,.677))))
    shift=f('MULTIPLY',dist,hem)
    offset=op('ShaderNodeCombineXYZ',.0,shift,shift).outputs[0]
    cloth=op('GeometryNodeSetPosition',mesh,True,None,offset)
    op('NodeGroupOutput',cloth.outputs[0])
    actor.body.modifiers.new("Robe • pressure",'NODES').node_group=group


def soften(mat,factor,tint):
    bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    rgb=bs.inputs['Base Color'].links[0].from_socket
    hue=s.vec(mat,'MULTIPLY',rgb,factor)
    s.feed(mat,bs,'Base Color',s.vec(mat,'ADD',hue,tint))


def dress_cuffs(player):
    for m in player.actor.body.data.materials:
        if m and m.name.startswith("Sleeves • flax"):
            soften(m,(.213,.185,.147),(.007,.004,.002))
    for piece in player.cuffs.cuffs["L"].children:
        if piece.name.startswith("Sleeve • pleated"):
            soften(piece.data.materials[0],(.842,.799,.741),(.015,.012,.009))


def tint_barrel(root):
    for ob in root.children:
        if ob.instance_collection:
            for part in ob.instance_collection.objects:
                for mat in part.data.materials:
                    soften(mat,(1.44,.94,.737),(.012,.0029,.0007))



def pinch(skin):
    import numpy as np
    from bench.glass import RADIUS
    # 指腹の弾性。つまんだ点だけをわずかに広げ、ガラス面へ圧着する。
    v=np.zeros((len(skin.data.vertices),3),dtype='f')
    skin.data.vertices.foreach_get("co",v.ravel())
    x,y,z=v.T
    gap=np.hypot(x,z)-RADIUS
    mask=(abs(x-.004)<.009)&(abs(y)<.0049)&(gap<.00337)&(abs(z)>.031)
    x,y,z=v[mask].T
    falloff=np.exp(-((x-.004)/.00647)**4-((y+.00027)/.00328)**6)
    pressure=np.minimum(.00121,np.maximum(.0,gap[mask]+.000161))
    v[mask,2]-=np.sign(z)*pressure*falloff
    # 炎の逆光が指節を一周する溝に見えないよう、指の側面ほど折り目を弱める。
    fold=skin.data.attributes['Fold'].data
    weights=np.empty(len(fold),dtype='f')
    fold.foreach_get("value",weights)
    weights*=.346+.382*np.exp(-np.square(v[:,1]/.0032))
    fold.foreach_set("value",weights)
    skin.data.vertices.foreach_set("co",v.ravel())
    skin.data.update()


def wax(root):
    for ob in root.children:
        if ob.name.startswith("Wax tear"):
            ob.scale.x*=.954
            ob.scale.y*=.954
        if ob.name.startswith("Softened candle"):
            m=ob.data.materials[0]
            bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            s.feed(m,bs,"Subsurface Weight",.409)
            s.feed(m,bs,"Subsurface Scale",.00428)
            s.feed(m,bs,"Coat Weight",.248)
            s.feed(m,bs,"Coat Roughness",.232)
