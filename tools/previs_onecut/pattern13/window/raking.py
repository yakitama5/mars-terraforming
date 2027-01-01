"""窓からの斜めの返し、迫石の縁と光を拾う指・頬・髭。"""
from math import sin,cos,pi,radians
from random import Random
import bpy
import numpy as np
import stage as s
import craft as c
from bench.masonry import RADIUS, SILL, SPRING, through
from people.elder import locks, smooth_vec
from people.features import sculpture
from window import atelier


def reveal(room):
    """迫石ごとに小さく面を変え、輪石と壁を分ける細い縁を彫る。"""
    root=room.arch
    rng=Random(4048)
    outer=RADIUS+.232
    stones=sorted([o for o in root.children if o.name.startswith(('Voussoir','Crown • keystone'))],
                  key=lambda o:o.name)
    for ob in root.children:
        if ob.name.startswith(('Voussoir','Crown • keystone','Jamb • limestone','Corner wall • block')):
            ob.location.y-=rng.uniform(.003,.0136)
            for vertex in ob.data.vertices:
                if vertex.co.y<.08:
                    vertex.co.y+=rng.uniform(-.00315,.00315)
            ob.data.update()

    def pt(a,r):
        return r*cos(a),SPRING+r*sin(a)
    for k in range(17):
        a,b=pi*k/17.+.0028,pi*(k+1)/17.-.0028
        l=outer-.024+rng.uniform(-.0016,.0016)
        h=outer+.021+rng.uniform(-.0014,.0014)
        face=[pt(a+(b-a)*j/4.,h) for j in range(5)]
        face+=[pt(b-(b-a)*j/4.,l) for j in range(5)]
        through("Arch • dressed fillet",root,face,-.057+rng.uniform(-.006,.002),.016,
                stones[k].data.materials[0],.0046)
    for side in (-1.,1.):
        for k in range(6):
            mat=stones[(k*2)%len(stones)].data.materials[0]
            h=(SPRING-SILL)/6.
            c.box("Jamb • arris",(side*(outer+.0005),-.021,SILL+(k+.5)*h),
                  (.045,.071+rng.uniform(-.004,.008),h-.0061),mat,root,.0048)
        c.box("Springer",(side*(RADIUS+.131),-.016,SPRING),(.242,.083,.041),
              stones[5].data.materials[0],root,.0054)


def hand_light(action):
    """袖が回転しても内側に同じ太さの手首を残す。"""
    mat,bs,p=s.pigment("Wrist • beneath linen",(.223,.102,.052),rough=.602)
    s.bump(mat,bs,s.noise(mat,p,699.,3.1,.626,.273),.000098,.35)
    for side,cuff in action.cuffs.cuffs.items():
        cap=c.lathe("Carpus • "+side,[(-.043,.000034),(-.041,.0156),(-.036,.0188),
            (-.031,.01987),(-.015,.0201),(.001,.0211),(.011,.0144),(.013,.000033)],
            mat,cuff,72,False)
        cap.scale.y=.916
        if side=='L':
            cap.location.z=.0176
            cap.scale.x=.91
            cap.scale.y=.869
    hand=bpy.data.collections.new("Slow motion • linen and fingers")
    for ob in [*action.left.root.children_recursive,*action.cuffs.cuffs['L'].children_recursive]:
        if ob.type=='MESH':
            hand.objects.link(ob)
    light=s.light("Sill • linen","AREA",(.847,.901,1.),.838,
                  (2.037,-.476,1.619),(2.42,.129,1.329),(.37,.522))
    light.light_linking.receiver_collection=hand
    light.visible_glossy=False


def rake(sc,action,room):
    reveal(room)
    atelier.broken_edge(room)
    atelier.records(room)
    if not action:
        return
    hand_light(action)
    # 奧の書架を引き、輪郭に月の色と窓際の燭光を返す。金具には斜光を入れない。
    for lamp in sc.objects:
        for tag,k in [('Window side • lamplight',.39),('Folio • amber return',.653),
                      ('Lamp • warm fill',.674),('Moon • lintel',.59),('Casement • hair',.84),
                      ('Moon • temple',.91)]:
            if lamp.name.startswith(tag):
                lamp.data.energy*=k
    people=bpy.data.collections.new("Ledge • observer")
    roots=[action.actor.root,action.left.root,action.right.root]
    selected={o for root in roots for o in root.children_recursive if o.type=='MESH'}
    for x in sorted(selected,key=lambda ob:ob.name):
        people.objects.link(x)
    for label,rgb,power,point,aim,size,angle in [
        ('Lintel • down',(.59,.738,1.),3.29,(2.416,.766,2.102),(2.075,.015,1.396),(.473,.318),64.),
        ('Wax • shoulder',(1.,.676,.402),.74,(1.495,-.242,1.224),(2.097,-.137,1.349),(.211,.106),83.),
        ('Moon • beard',(.902,.886,.889),.431,(2.505,.156,1.671),(2.119,-.094,1.405),(.105,.29),71.)]:
        lamp=s.light(label,'AREA',rgb,power,point,aim,size)
        lamp.data.spread=radians(angle)
        lamp.light_linking.receiver_collection=people
        lamp.visible_glossy=False
    lamp=s.light('Casement • lateral','AREA',(.582,.731,1.),2.39,
                 (2.935,.769,1.863),(2.114,.949,1.384),(.163,.715))
    lamp.data.spread=radians(79.)
    lamp.visible_glossy=False


def jaw(mesh):
    """息を吸いながら、下顎と下唇の下にある髭がわずかに下がる。"""
    count=len(mesh.data.vertices)
    xyz=np.empty((count,3),'f')
    mesh.data.vertices.foreach_get('co',xyz.ravel())
    x,y,z=xyz.T
    beard=smooth_vec(1.388,1.431,z)*smooth_vec(1.506,1.502,z)
    mask=beard*smooth_vec(-.047,-.136,y)*smooth_vec(.083,.039,np.abs(x))
    lip=np.exp(-np.square((z-1.5)/.0035))*mask
    xyz[:,2]-=mask*.00338
    xyz[:,1]+=mask*.00103-lip*.00064
    xyz[:,0]+=mask*x*.015
    if not mesh.data.shape_keys:
        mesh.shape_key_add(name="Rest")
    key=mesh.shape_key_add(name="Intake of breath",from_mix=False)
    key.data.foreach_set('co',xyz.ravel())
    return key


def silver(a,elder,draft):
    """鬢と顎の曲面に細毛を足す。視線の変わるところで微細な輪郭を拾う。"""
    original=elder.hair
    mats=list(original.data.materials)
    for i,m in enumerate(mats):
        shader=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        grey=(.043,.124,.246,.393,.579)[i]
        s.feed(m,shader,'Base Color',(grey*1.107,grey,grey*.892,1.))
        s.feed(m,shader,'Sheen Weight',.416)
        s.feed(m,shader,'Specular IOR Level',.314)
    hair=[original]
    tree=sculpture(a.body)
    atelier.silvering(a,tree,mats,draft)
    atelier.cloth(a)
    if not draft:
        for seed in (1273,9512):
            hair.append(locks(a,tree,Random(seed),mats))
    return [jaw(mesh) for mesh in [a.body,*hair]]
