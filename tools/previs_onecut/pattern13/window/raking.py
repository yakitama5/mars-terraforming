"""窓からの斜めの返し、迫石の縁と光を拾う指・頬・髭。"""
from math import sin,cos,pi,radians,atan2
from random import Random
import bpy
import numpy as np
import stage as s
import craft as c
from bench.masonry import RADIUS, SILL, SPRING, through
from people.elder import locks, smooth_vec
from people.features import sculpture
from people.groom import anchor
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


def binding(cuff,side,mat,thread):
    """亜麻のプリーツの後ろで、上着の裏地と袖の切り口を返し縫いで包む。"""
    phase=.49 if side=='L' else 1.64
    def edge(a,z,r,w):
        fold=.00249*cos(5.*a+phase+23.*z)+.0017*sin(9.*a+phase-10.*z)+.0011*cos(13.*a-29.*z)
        v=r+w*fold
        v+=.00198*sin(3.*a+18.*z+1.6)*w-.00241*max(.0,sin(2.*a+phase-12.*z))**6*w
        rise=.00226*sin(3.*a+phase)+.00196*sin(5.*a+.93)+.000914*cos(10.*a+phase)
        return (v*cos(a),v*.956*sin(a),z+rise)
    profile=[(.027,.037,.55),(.005,.041,.49),(-.002,.046,.37),
             (-.0045,.050,.41),(-.0051,.054,.45),(-.0044,.057,.51),
             (-.002,.059,.54),(.0021,.0598,.62),(.0062,.0601,.63),
             (.0076,.0595,.69),(.0096,.0591,.74),(.0135,.0602,.811),
             (.023,.0623,1.),(.035,.0604,.97),(.046,.0528,.811),(.057,.036,.656),
             (.061,.036,.51)]
    n=128
    verts,faces=[],[]
    for j,p in enumerate(profile):
        for i in range(n):
            verts.append(edge(i*2.*pi/n,*p))
            if j:
                a,b=n*j+i,n*j+(i+1)%n
                faces.append((a-n,b-n,b,a))
    c.mesh('Gown • turned woollen edge '+side,verts,faces,mat,cuff,smooth=True)
    # 羊毛の端に沿ったかがり。折り返しの表だけに1針ずつ短い糸が覗く。
    for j in range(69):
        pts=[]
        for u in range(7):
            t=u/6.
            a=(j+.773*t)*2.*pi/69.
            pts.append(edge(a,.0027+t*.0047,.05917+sin(pi*t)*.00168,.643))
        c.thread('Gown • bias stitch',pts,.000412,thread,cuff,2)
    c.thread('Gown • welt',[edge(i*2.*pi/n,.0106,.05972,.739)
                               for i in range(n)],.000895,mat,cuff,closed=True)


def hand_light(action):
    """袖が回転しても内側に同じ太さの手首を残す。"""
    mat,bs,p=s.pigment("Wrist • beneath linen",(.223,.102,.052),rough=.602)
    s.bump(mat,bs,s.noise(mat,p,699.,3.1,.626,.273),.000098,.35)
    wool,cloth,q=s.pigment("Gown • rolled wool",rough=.818)
    tufts=s.noise(wool,q,426.,3.4,.66,.6)
    s.feed(wool,cloth,'Base Color',s.ramp(wool,tufts,[
        (.11,(.023,.012,.0094)),(.56,(.064,.035,.024)),(.9,(.155,.097,.063))]))
    s.feed(wool,cloth,'Sheen Weight',.059)
    s.bump(wool,cloth,tufts,.00107,.715)
    thread,_,_=s.pigment("Gown • ochre silk",(.144,.084,.032),rough=.578)
    for side,cuff in action.cuffs.cuffs.items():
        binding(cuff,side,wool,thread)
        cap=c.lathe("Carpus • "+side,[(-.043,.000034),(-.041,.0156),(-.036,.0188),
            (-.031,.01987),(-.015,.0201),(.001,.0211),(.011,.0144),(.013,.000033)],
            mat,cuff,72,False)
        cap.scale.y=.916
        if side=='L':
            cap.location.z=.021
            cap.scale.x=.915
            cap.scale.y=.823
        else:
            cap.location.z=.016
            cap.scale.x=.916
            cap.scale.y=.87
    hand=bpy.data.collections.new("Slow motion • linen and fingers")
    for ob in [*action.left.root.children_recursive,*action.cuffs.cuffs['L'].children_recursive]:
        if ob.type=='MESH':
            hand.objects.link(ob)
    light=s.light("Sill • linen","AREA",(1.,.853,.729),.998,
                  (2.037,-.476,1.619),(2.42,.129,1.329),(.37,.522))
    light.light_linking.receiver_collection=hand
    light.visible_glossy=False
    rim=s.light("Window • edge of far hand","AREA",(.798,.826,1.),.51,
                (2.167,.236,1.555),(2.051,-.135,1.251),(.118,.451))
    rim.light_linking.receiver_collection=hand
    rim.visible_glossy=False


def rake(sc,action,room):
    reveal(room)
    atelier.broken_edge(room)
    atelier.records(room)
    if not action:
        return
    hand_light(action)
    # 奧の書架を引き、輪郭に月の色と窓際の燭光を返す。金具には斜光を入れない。
    for lamp in sc.objects:
        for tag,k in [('Window side • lamplight',.126),('Folio • amber return',.653),
                      ('Lamp • warm fill',.769),('Moon • lintel',.59),('Casement • hair',.873),('Catchlight • high casement',.382),
                      ('Moon • temple',.729)]:
            if lamp.name.startswith(tag):
                lamp.data.energy*=k
    people=bpy.data.collections.new("Ledge • observer")
    roots=[action.actor.root,action.left.root,action.right.root]
    selected={o for root in roots for o in root.children_recursive if o.type=='MESH'}
    for x in sorted(selected,key=lambda ob:ob.name):
        people.objects.link(x)
    for label,rgb,power,point,aim,size,angle in [
        ('Lintel • down',(.508,.702,1.),4.71,(2.416,.766,2.102),(2.075,.015,1.396),(.473,.318),64.),
        ('Wax • shoulder',(1.,.718,.513),1.02,(1.495,-.242,1.224),(2.097,-.137,1.349),(.211,.106),83.),
        ('Moon • beard',(.536,.747,1.),.592,(2.505,.156,1.671),(2.119,-.094,1.405),(.105,.29),71.)]:
        lamp=s.light(label,'AREA',rgb,power,point,aim,size)
        lamp.data.spread=radians(angle)
        lamp.light_linking.receiver_collection=people
        lamp.visible_glossy=False
    # 頭の向こうの窓の上枠。額から頬骨、髭の先まで斜光を落とす。
    moon=bpy.data.collections.new("Ledge • brows")
    for ob in sorted(action.actor.root.children_recursive,key=lambda x:x.name):
        if ob.type in ('MESH','CURVE','CURVES'):
            moon.objects.link(ob)
    light=s.light("Casement • grazing silver","AREA",(.446,.679,1.),1.03,
                  (2.091,.388,1.643),(2.367,-.076,1.456),(.078,.342))
    light.visible_glossy=False
    light.data.spread=radians(56.)
    light.light_linking.receiver_collection=moon
    # 柱の陰から出ると奥の漆喰に当たった空の反射が鬢へ返る。
    # 右肩より上へ絞り、窓に向く前から白い毛流れと髭を見せる。
    from clock9 import ease
    for label,rgb,power,point,aim,size,angle in [
            ('Plaster • greying crown',(.334,.619,1.),.182,(1.904,-.442,1.917),
             (2.081,-.047,1.602),(.274,.117),41.),
            ('Reveal • grey sideburn',(.472,.685,1.),.041,(2.37,-.335,1.56),
             (2.161,-.051,1.469),(.134,.182),39.)]:
        lamp=s.light(label,'AREA',rgb,power,point,aim,size)
        lamp.data.spread=radians(angle)
        lamp.light_linking.receiver_collection=moon
        lamp.visible_transmission=False
        lamp.visible_glossy=False
        for g in range(2029,2062):
            lamp.data.energy=power*(1.-ease(2031.,2059.,g))
            s.key(lamp.data,g,'energy')
    # 光軸の先が画面を外れてからも、同じ窓の青白い縁を頬と筒に残す。
    silver=bpy.data.collections.new("Cassette • drawtube")
    for ob in [action.scope.glass,*action.scope.glass.children_recursive]:
        if ob.type in ('MESH','EMPTY','CURVE'):
            silver.objects.link(ob)
    # 蝋燭光が机の羊皮紙で跳ね返り、象嵌と前玉の間の目盛りを照らす。
    bounce=s.light("Parchment • dial","AREA",(1.,.851,.661),.566,
                   (2.845,-.374,1.363),(2.395,-.026,1.465),(.283,.218))
    bounce.light_linking.receiver_collection=silver
    bounce.data.spread=radians(38.)
    bounce.visible_glossy=False
    bounce.visible_transmission=False
    lamp=s.light('Moon • objective rim','AREA',(.467,.669,1.),5.8,
                 (2.13,.842,1.989),(2.267,.106,1.526),(.129,1.226))
    lamp.light_linking.receiver_collection=silver
    lamp.data.spread=radians(93.)
    lamp.visible_transmission=False
    lamp=s.light('Casement • lateral','AREA',(.582,.731,1.),2.39,
                 (2.935,.769,1.863),(2.114,.949,1.384),(.163,.715))
    lamp.data.spread=radians(79.)
    lamp.visible_glossy=False

    # 石の窓台と青い空からの返り。目の奥を持ち上げ、接眼筒には細い縁を置く。
    for label,link,rgb,power,point,aim,size,angle in [
        ('Lunette • return',moon,(.48,.727,1.),.0171,(2.604,-.28,1.457),
         (2.362,-.067,1.469),(.064,.039),23.),
        ('Lunette • cheek of brass',silver,(.72,.817,1.),.094,(2.54,-.333,1.372),
         (2.393,-.048,1.479),(.027,.102),36.),
        ('Lunette • lip',silver,(.38,.698,1.),.31,(2.257,.139,1.628),
         (2.39,-.043,1.474),(.047,.271),59.)]:
        lamp=s.light(label,'AREA',rgb,power,point,aim,size)
        lamp.light_linking.receiver_collection=link
        lamp.data.spread=radians(angle)
        lamp.visible_transmission=False
        lamp.visible_glossy=link==silver
        for g in range(2056,2173):
            lamp.data.energy=power*(ease(2058.,2107.,g)-ease(2153.,2171.,g))
            s.key(lamp.data,g,'energy')


def jaw(mesh):
    """息を吸いながら、下顎と下唇の下にある髭がわずかに下がる。"""
    count=len(mesh.data.vertices)
    xyz=np.empty((count,3),'f')
    mesh.data.vertices.foreach_get('co',xyz.ravel())
    x,y,z=xyz.T
    # 中央より口角は少し低い。上唇を残し、ひげの下で下唇が開く。
    line=1.5052-.0057*np.square(np.minimum(1.,np.abs(x)/.029))
    beard=smooth_vec(1.388,1.431,z)*smooth_vec(line+.00072,line-.00168,z)
    mask=beard*smooth_vec(-.047,-.132,y)*smooth_vec(.073,.027,np.abs(x))
    lip=np.exp(-np.square((z-1.5)/.0035))*mask
    # 顎の回転で頬の側を引き下げない。ひげにも同じ二つの変位を与える。
    a=np.abs(x)
    grin=xyz.copy()
    front=smooth_vec(-.061,-.115,y)*smooth_vec(.067,.043,a)
    corner=front*np.exp(-np.square((a-.027)/.017)-np.square((z-1.502)/.019))
    cheek=front*np.exp(-np.square((a-.039)/.022)-np.square((z-1.534)/.017))
    side=np.sign(x)*smooth_vec(.0,.011,a)
    grin[:,0]+=side*(.00356*corner+.00062*cheek)
    grin[:,1]+=.00239*corner-.00184*cheek
    grin[:,2]+=.00876*corner+.00287*cheek
    xyz[:,2]-=mask*(.00633-.00273*corner)
    xyz[:,1]+=mask*.00194-lip*.00113
    xyz[:,0]+=mask*x*.015
    if not mesh.data.shape_keys:
        mesh.shape_key_add(name="Rest")
    key=mesh.shape_key_add(name="Intake of breath",from_mix=False)
    key.data.foreach_set('co',xyz.ravel())
    ease=mesh.shape_key_add(name="Dawning recognition",from_mix=False)
    ease.data.foreach_set('co',grin.ravel())
    return key,ease


def lights_and_linen(a,cuffs):
    """窓からの斜光で皺の陰が出るため色素の寄与を下げる。亜麻は返し縫いの内側でひだを寝かせる。"""
    # 元の色に掛けている小皺の係数だけ。8K色原板とバンプ、目尻の変形はそのまま。
    nodes=a.body.data.materials[0].node_tree.nodes
    wrinkle,=[n for n in nodes if n.type=='MATH' and n.operation=='MULTIPLY_ADD'
              and n.inputs[0].is_linked and not n.inputs[1].is_linked and
              abs(n.inputs[1].default_value+.429)<1.e-5 and not n.inputs[2].is_linked
              and n.inputs[2].default_value==1.]
    wrinkle.inputs[1].default_value=-.113
    for root in cuffs.cuffs.values():
        inset,=[o for o in root.children if o.name.startswith('Sleeve • pleated inset')]
        for v in inset.data.vertices:
            x,y,z=v.co
            zone=max(0.,1.-((z+.0141)/.00683)**2)
            if zone and x*x+y*y>.00091:
                t=atan2(y/.916,x)
                w=.00128*zone*cos(16.*t+(.17 if root==cuffs.cuffs['L'] else .621)+53.*z)
                v.co.x-=w*cos(t)
                v.co.y-=w*.916*sin(t)
        inset.data.update()


def silver(a,elder,draft):
    """鬢と顎の曲面に細毛を足す。視線の変わるところで微細な輪郭を拾う。"""
    original=elder.hair
    mats=list(original.data.materials)
    for i,m in enumerate(mats):
        shader=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        grey=(.043,.124,.246,.393,.579)[i]
        s.feed(m,shader,'Base Color',(grey*1.216,grey,grey*.803,1.))
        s.feed(m,shader,'Sheen Weight',.416)
        s.feed(m,shader,'Specular IOR Level',.314)
    tree=sculpture(a.body)
    atelier.brow_tufts(a,elder,tree)
    hair=[original,atelier.wisps(a,tree,mats,draft),atelier.hairline(a,tree,mats,draft)]
    whorl=atelier.silvering(a,tree,mats,draft)
    atelier.cloth(a)
    if not draft:
        for seed in (1273,9512):
            hair.append(locks(a,tree,Random(seed),mats))
    # 顎に沿ってうねる細い房を作る。根元ごとの乱れの上に数mm間隔の毛流れを重ねる。
    for mesh in hair:
        v=mesh.data.vertices
        p=np.empty((len(v),3),'f')
        v.foreach_get('co',p.ravel())
        x,y,z=p.T
        w=smooth_vec(1.548,1.517,z)*smooth_vec(-.036,-.076,y)
        # 毛根は伏せたままにする。毛先のうねりを毛根に移さない。
        steps=8 if mesh==hair[1] or mesh==hair[2] else 7
        position=(np.arange(len(v))//3)%steps
        w*=smooth_vec(0.,3.,position)
        curl=(.000467*np.sin(z*682.+y*327.+np.sin(x*496.))+
              .000281*np.sin(z*1038.+x*121.-y*501.))
        p[:,1]+=w*curl
        p[:,0]+=w*(.00037*np.cos(631.*z+318.*x+y*193.)+.00057*np.sin(226.*z+302.*y))
        p[:,2]+=w*.000236*np.sin(x*639.-y*370.+z*115.)
        # 下唇をまたぐ口髭は唇が開くときに一緒に引かれてしまう。
        # 口を閉じた形のうちに、口角ごとに毛先を上唇の内側へ返す。
        line=1.5052-.0057*np.square(np.minimum(1.,np.abs(x)/.029))
        inside=smooth_vec(.038,.022,np.abs(x))*smooth_vec(-.101,-.126,y)
        trim=inside*smooth_vec(.0043,.0001,z-line)*smooth_vec(-.0145,-.0081,z-line)
        p[:,1]+=.0148*trim
        v.foreach_set('co',p.ravel())
        mesh.data.update()
    hair.append(atelier.stubble(a,tree,mats,draft))
    anchor(a,[*hair,whorl] if whorl else hair)
    return [jaw(mesh) for mesh in [a.body,*hair]]
