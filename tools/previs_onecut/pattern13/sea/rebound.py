"""帆の裏から受ける月明かり。至近を流れる間は海の面光源を布から離す。"""
import bpy
import numpy as np
from mathutils import Vector, Quaternion
from clock9 import ease
import stage as s
from sea import orbit, breakers, swell
import tide


def diffuse(sc):
    # 旧カメラ手前の波の細長い反射が、膨らませた帆の中へ入り込むのを避ける。
    # 旧作と同じG1291〜1293は保つ。初期の光量はゼロ。
    glint=sc.objects["Moving water"]
    positions=[]
    for g in range(1291,1339):
        sc.frame_set(g)
        delta=ease(1293.,1303.,g)*(1.-ease(1322.,1338.,g))
        # 一度布の陰へ外し、その後ろに広い光源を置き、回り込みのみ残す。
        shift=Vector((.0,-1.236,-.299))*delta
        positions.append((g,glint.location+shift,glint.data.energy*(1.-.386*delta),.169+.716*delta))
    for g,p,energy,size in positions:
        glint.location=p
        glint.data.energy=energy
        glint.data.size_y=size
        s.key(glint,g,"location")
        s.key(glint.data,g,"energy","size_y")


def darning(sc):
    """帆の裏の縫い代。縁を動かさず、縫った四辺の内側に弛みを残す。"""
    for ob in sc.objects:
        if ob.name.startswith('Ratlines') and ob.type=='CURVE':
            ob.data.bevel_depth=.01762
        if not ob.name.startswith("Second cloth • darning"):
            continue
        data=ob.data
        count=len(data.vertices)
        columns=data.polygons[0].vertices[3]
        rows=count//columns
        if min(rows,columns)<10 or max(rows,columns)>min(rows,columns)*4:continue
        v,u=np.mgrid[0.:1.:complex(0,rows),0.:1.:complex(0,columns)]
        sel=np.minimum(np.minimum(u,1.-u),np.minimum(v,1.-v))
        bound=np.minimum(1.,sel*24.)
        warp=np.cos(43.5*u-1.832*np.sin(v*8.422)+3.78*v)
        weft=np.cos(36.*v-5.858*u+1.742*np.sin(u*11.9))
        # 補修した布の裏に入る光は、糸の引いた方向と織り目で分ける。
        fold=.0119*(1.+.591*warp+.623*weft)*np.exp(-sel*6.)+.0052*np.sin(16.974*u+5.821*v)
        fold+=.0111*np.sin(np.pi*u)*np.sin(np.pi*v)*(.784+np.sin(u*14.+np.sin(v*8.)))
        inset=(bound*fold).ravel().astype('f')
        for key in data.shape_keys.key_blocks:
            p=np.empty((count,3),'f')
            key.data.foreach_get('co',p.ravel())
            p[:,1]-=inset
            key.data.foreach_set('co',p.ravel())
        data.vertices.foreach_get('co',p.ravel())
        p[:,1]-=inset
        data.vertices.foreach_set('co',p.ravel())
        data.update()
        mat=data.materials[0]
        out=next(n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
        shade=out.inputs[0].links[0].from_node
        shade.inputs[0].default_value=.503


def breaking(sc):
    """法線を風で乱し、泡の濃い部分には空を広く映す。"""
    water=sc.objects['Swell • ship frame']
    m=water.data.materials[0]
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    wind=next(n.outputs[0] for n in m.node_tree.nodes if n.type=='VECT_MATH' and n.operation=='ADD')
    def mad(x,a,b):return s.mathnode(m,'MULTIPLY_ADD',x,a,b)
    def mul(x,y):return s.mathnode(m,'MULTIPLY',x,y)
    def cut(x):return s.mathnode(m,'MINIMUM',1.,s.mathnode(m,'MAXIMUM',0.,x))
    shot=s.node(m,'Value').outputs[0]
    # この補助の反射は初めに船影が現れてから、甲板を越えるまでの遠景に限る。
    for g,k in ((1291,.0),(1310,.0),(1329,1.),(1398,1.),(1437,.0)):
        shot.default_value=k
        s.key(shot,g,'default_value')
    foam=s.node(m,'Attribute',attribute_name='Foam').outputs['Fac']
    p=s.node(m,'TexCoord').outputs["Object"]
    x=s.channel(m,'SeparateXYZ',p)
    bow=s.ramp(m,mad(x,.03125,.518),[(.12,(.429,)*3),(.629,(.553,)*3),(.881,(1.,)*3)])
    rush=s.noise(m,s.vec(m,"MULTIPLY",wind,(1.31,2.29,1.1)),3.33,4.12,.637,.571)
    texture=s.noise(m,s.vec(m,"MULTIPLY",wind,(1.91,.61,.7)),11.19,3.44,.547,.273)
    sheet=cut(mad(rush,3.4,mad(texture,2.96,-2.93)))
    spray=mul(shot,mul(sheet,mul(bow,cut(mad(foam,1.27,-.225)))))
    ambient=bs.inputs['Emission Color'].links[0].from_socket
    foamlight=s.vec(m,"MULTIPLY",(.095,.149,.191),spray)
    s.feed(m,bs,'Emission Color',s.vec(m,'ADD',ambient,foamlight))
    for key in ("Roughness","Coat Roughness"):
        prev=bs.inputs[key].links[0].from_socket
        s.feed(m,bs,key,mad(shot,mad(sheet,.021,.009),prev))
    bump=s.node(m,'Bump')
    s.feed(m,bump,'Normal',bs.inputs['Normal'].links[0].from_socket)
    s.feed(m,bump,'Distance',.0196)
    s.feed(m,bump,'Strength',mul(shot,.668))
    s.feed(m,bump,'Height',mad(texture,.528,mul(rush,.462)))
    for key in ('Normal','Coat Normal'):
        s.feed(m,bs,key,bump.outputs[0])
    for label,energy in [('Bow • splash curtain',.358),('Spray • drops',.154)]:
        bs=next(n for n in sc.objects[label].data.materials[0].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        strength=bs.inputs['Emission Strength']
        old=strength.default_value
        for g,k in ((1291,old),(1322,old),(1343,energy),(1376,energy),(1417,old)):
            strength.default_value=k
            s.key(strength,g,'default_value')


def rim(sc):
    root=sc.objects['Moonlight • rim'].parent
    for name,receiver,source,at,power,size in [
            ("Quarterlight • cloth","Watch • moon",(-7.59,-.146,5.484),(-5.94,-1.036,4.74),269.,(.478,1.003)),
            ("Quarterlight • hat","Watch • moon",(-5.52,.408,5.66),(-5.92,-1.166,4.991),194.,(.619,.941)),
            ("Quarterlight • index","Sky • astrolabe",(-5.104,.063,5.572),(-5.772,-1.24,5.013),126.,(.442,.76)),
            ("Quarterlight • steps","Wake • timber",(-7.89,-.485,5.061),(-6.922,-.781,3.944),192.,(.629,1.273))]:
        lamp=s.light(name,"AREA",(1.,.531,.241),power,source,at,size)
        lamp.parent=root
        lamp.light_linking.receiver_collection=bpy.data.collections[receiver]
        lamp.visible_glossy=name.endswith('index')
        lamp.visible_transmission=False
        for g,k in ((1291,0.),(1356,.184),(1389,1.),(1405,1.),(1416,.763),(1434,0.)):
            lamp.data.energy=power*k
            s.key(lamp.data,g,'energy')


def sighting(cam,g):
    # 吊り環を上辺で切らず、視線から二孔までの線を寄りで見せてから盤を回り込む。
    if not 1441<=g<=1525:return
    magnify=ease(1441.,1487.,g)-ease(1487.,1525.,g)
    rise=ease(1462.,1495.,g)-ease(1495.,1513.,g)
    cam.data.lens*=1.+.368*magnify
    cam.rotation_quaternion=cam.rotation_quaternion@Quaternion((1.,0.,0.),.0375*rise)
    cam.data.dof.aperture_fstop*=1.+.273*magnify


def build(sc,draft,picks):
    setup,card=orbit.build(sc,draft,picks)
    if min(picks)<=1620:
        diffuse(sc)
        darning(sc)
        breaking(sc)
        rim(sc)
        for g in range(1441,1526):
            sc.frame_set(g)
            sighting(sc.camera,g)
            s.camera_key(sc.camera,g)
    film=breakers.water(swell.level)
    def expose(g):
        setup(g)
        film(tide.time(g-1290))
    return expose,card
