"""月窓のリム、二層ガラスの透過と照り返し、肌とリネンの粗さ。"""
from math import radians
from mathutils import Vector
from materials import Shader
from frame04 import BODY
from workshop import drive,space

def cuff_material(sc,s):
    # 服の島だけを着色し、同じ前腕ウェイトを持つ素肌に布の色が漏れないようにする。
    ob=sc.objects[BODY]
    mesh=ob.data
    neighbors=[[] for v in mesh.vertices]
    for edge in mesh.edges:
        i,j=edge.vertices
        neighbors[i].append(j)
        neighbors[j].append(i)
    groups=[g.name for g in ob.vertex_groups]
    skin={v.index for v in mesh.vertices if any(groups[g.group].startswith(('L_Index','R_Index'))for g in v.groups)}
    todo=list(skin)
    while todo:
        i=todo.pop()
        for j in neighbors[i]:
            if j not in skin:
                skin.add(j)
                todo.append(j)
    attr=mesh.attributes.new('Cuff weave','FLOAT','POINT')
    for v in mesh.vertices:
        if v.index in skin:continue
        weight=sum(g.weight for g in v.groups if groups[g.group] in ('L_Upperarm','L_Forearm','R_Upperarm','R_Forearm'))
        attr.data[v.index].value=min(1.,weight)
    return s.range(s.node('Attribute',attribute_name=attr.name).outputs['Fac'],.36,.93)

def portrait(sc):
    s=Shader(sc.objects[BODY].active_material.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    skin=s.range(drive(p,'Subsurface Weight'),.018,.134)
    uv=s.node('TexCoord').outputs['UV']
    var=s.noise(uv,128,4,.56)
    pore=s.noise(uv,1240,2,.58)
    # 縦横方向がずれる二本撚りの布地。元のUVに固定して姿勢が変わっても滑らない。
    warp=s.noise(s.vec('MULTIPLY',uv,(.15,1.,1.)),906,2,.48)
    weft=s.noise(s.vec('MULTIPLY',uv,(1.,.23,1.)),1252,2,.45)
    linen=s.add(s.mul(.63,warp),s.mul(.37,weft))
    bump=s.node('Bump')
    s.set(bump,Normal=drive(p,'Normal'),Distance=.00068,Strength=.46,Height=s.mix(skin,linen,pore))
    rough=s.add(drive(p,'Roughness'),s.range(var,.26,.78,-.143,.054))
    tint=s.mix(skin,s.mix(linen,(.715,.68,.637),(1.16,1.12,1.08)),s.mix(var,(.865,.722,.734),(1.07,1.035,1.031)))
    shirt=cuff_material(sc,s)
    tone=s.vec('MULTIPLY',drive(p,'Base Color'),tint)
    cream=s.mix(linen,(.255,.215,.176),(.635,.553,.445))
    color=s.mix(shirt,tone,s.mix(.77,tone,cream))
    s.set(p,Normal=bump.outputs[0],Roughness=s.add(rough,s.mul(.075,skin)),
          Base_Color=color,Subsurface_Scale=.0052,
          Subsurface_Weight=s.mul(drive(p,'Subsurface Weight'),s.add(1.28,s.mul(shirt,-1.28))),
          Specular_IOR_Level=s.mul(drive(p,'Specular IOR Level'),s.add(1.,s.mul(-.23,skin))))

def night(shot,folder):
    sc=shot.sc
    # 全照明は原板と同じ時間関数に従い、朝焼けに移るまでに減衰する。
    lamps=shot.study.lamps
    # 紙からの返りを表す円盤を筆記面の上へ。光軸・色・出力・時間関数を保ち、
    # 手や定規の可動域から発光面を離す。F307の照明分解はdigit_probe.py。
    lamps['Ivory bounce'][0].location=(-.270,.470,1.047)
    for name,factor in {'Eye':.65,'Ivory bounce':.64,'Leather return':1.06,'Crown':1.55,
                        'Draft bounce':.65,'Reading nook':1.44,'Glancing pages':1.095,
                        'Green shade return':1.31,'Lit vellum':1.24,'Temple':1.42,
                        'Reflected moon':.032,'Brass lip':1.47}.items():
        ob,watts=lamps[name]
        lamps[name]=(ob,watts*factor)
    def aim(name,pos,target,color):
        o=lamps[name][0]
        o.location=pos
        o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
        o.data.color=color
        return o
    practical=aim('Lit vellum',(-.657,.611,1.035),(-.364,.456,.78),(1.,.521,.209))
    practical.data.spot_size=radians(115)
    practical.data.spot_blend=.89
    practical.data.shadow_soft_size=.046
    bounce=aim('Green shade return',(-.517,.626,1.075),(.342,.49,1.088),(1.,.654,.365))
    bounce.data.size=.221
    # 笠を横切る面光源を離し、返りの放射面そのものを窓や球に映さない。
    bounce.visible_glossy=False
    bounce.visible_transmission=False
    bounce.visible_camera=False
    lamps['Green shade return']=(bounce,lamps['Green shade return'][1]*.895)
    for key in ('Glancing pages','Lit vellum'):
        lamps[key][0].visible_transmission=False
    # 紙からの照り返しは鉛筆側と定規側の両方を含める。
    fill=aim('Leather return',(-.048,-.061,1.26),(.371,.44,.894),(1.,.836,.68))
    fill.data.size=.814
    moon=aim('Reflected moon',(-.22,1.745,1.694),(-.232,.544,.819),(.439,.642,1.))
    moon.visible_glossy=True
    moon.data.size=.632
    moon.data.spread=radians(62)
    rim=aim('Temple',(.316,1.624,1.698),(.407,.444,1.258),(.441,.642,1.))
    rim.data.spot_size=radians(33)
    rim.data.shadow_soft_size=.061
    crown=aim('Crown',(.976,.962,1.681),(.478,.501,1.254),(.427,.583,1.))
    crown.data.spot_size=radians(38)
    # 彩色ガラスの厚みの目安を室内と同じワールド空間で算出。
    from opalineJ import install
    install(shot,folder)
    import pullK
    pullK.install(shot)
    # 同じカメラ・同じ照明で窓の補助反射と白い被せ層の自発光を個別に検査。
    import bpy
    if folder.name in ('stripoff','stripoffJ','stripoffK'):
        lamps['Window strip']=(lamps['Window strip'][0],0.)
    if folder.name in ('milkoff','milkoffJ','milkoffK'):
        mat=next(m for m in bpy.data.materials if m.name.startswith('Rolled emerald'))
        amount=next(n for n in mat.node_tree.nodes if n.label=='Milk emission')
        for link in list(amount.outputs[0].links):
            dst=link.to_socket
            mat.node_tree.links.remove(link)
            dst.default_value=0.
    portrait(sc)
    # 反射の中心を机から動かさず、笠の下から本の背と台座の方へ漏らす。
    pool=aim('Brass lip',(-.661,.502,1.016),(-1.069,.713,.904),(1.,.587,.263))
    pool.data.shadow_soft_size=.073
    pool.data.spot_size=radians(113)
    pool.visible_glossy=False
    lamps['Brass lip']=(pool,2.05)
    import bpy
    receivers=bpy.data.collections.new('Spines and pilasters')
    for obj in sc.objects:
        if obj.type=='MESH' and obj.name.startswith(('WS_LeftBooks_Lo','WS_Shelf_Board_0','WS_Shelf_SideS')):
            receivers.objects.link(obj)
    pool.light_linking.receiver_collection=receivers
    print('VERIFIED night',len(lamps),flush=True)
