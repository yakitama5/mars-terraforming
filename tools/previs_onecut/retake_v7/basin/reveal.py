"""地平線の下から来る山の地層、植生と霧の高さを、動く台ではなく山に固定する。"""
import bpy
from strata import STONE,node,upstream
from v4.s02_skies import mix_colors,vector_node
from v4.s02_terrain import direction,map_texture,math_node,noise_texture


def anchor(scene):
    members=[o for o in scene.objects if o.type=='MESH' and o.active_material and o.active_material.name in STONE]
    root=scene.objects['Savanna • reveal below the horizon']
    assert len(members)==32 and all(o.parent==root for o in members)
    # 台の動きは全32面で同じ。草上の次のカメラでは元のワールド座標に一致する。
    current=scene.frame_current
    heights={}
    for f in (218,241,290,321,351,370):
        scene.frame_set(f)
        assert all(max(abs(n-(i==j)) for i,row in enumerate(o.matrix_local)
                       for j,n in enumerate(row))<1.e-5 for o in members)
        heights[f]=float(root.matrix_world.translation.z)
    assert -226.<heights[241]<-225.9 and heights[351]==heights[370]==0.
    scene.frame_set(current)
    count=0
    for name in STONE:
        tree=bpy.data.materials[name].node_tree
        geo=node(tree,'NEW_GEOMETRY')
        local=node(tree,'TEX_COORD').outputs['Object']
        targets=[link.to_socket for link in geo.outputs['Position'].links]
        assert len(targets)==4
        for pin in targets:
            tree.links.new(local,pin)
            count+=1
        if name==STONE[0]:
            summit(tree,geo,local)
    return dict(entries=len(members),pins=count,root=heights)


def summit(tree,geo,local):
    # 遠方の斜面の空の照り返し。盆地に下ると太陽の直射と谷霧が再び支配的になる。
    relative=vector_node(tree,'SUBTRACT',local,geo.outputs['Position'])
    fall=vector_node(tree,'DOT_PRODUCT',relative,(0.,0.,1.))
    overhead=map_texture(tree,fall,26.,158.)
    normal=geo.outputs['Normal']
    slope=vector_node(tree,'DOT_PRODUCT',normal,direction(.74,-.57,.37))
    diffuse=map_texture(tree,slope,-.23,.72)
    # 物体に固定した長短の雨筋を、空の光が届きにくい割れ目へつなげる。
    stretch=vector_node(tree,'MULTIPLY',local,(1.,1.,.45))
    groove=noise_texture(tree,stretch,.039,4.,.59)
    recess=map_texture(tree,groove.outputs[0],.29,.71)
    soft=math_node(tree,'ADD',.64,math_node(tree,'MULTIPLY',.36,recess))
    direct=math_node(tree,'MULTIPLY',diffuse,soft)
    fill=mix_colors(tree,'MIX',direct,(.133,.229,.427,1.),(.503,.536,.583,1.))
    scatter=node(tree,'EMISSION').inputs['Color']
    tree.links.new(mix_colors(tree,'MIX',overhead,upstream(scatter),fill),scatter)
