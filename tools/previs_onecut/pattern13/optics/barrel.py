"""新10−11。ガリレオ式の光軸はローカル+Z、接眼口が原点。寸法はm。"""
from math import sin, cos, tau, pi, radians
from mathutils import Vector, Matrix, Quaternion
import bpy
import craft as c
import stage as s
import tube
from clock9 import smooth, ease, blend, check
from optics.path import transit, EXIT, APERTURE, along

START, END = 2246, 2314
# 眼から対物に向かって広がる内径。径の異なる絞りが順に画面外へ出る。
STOPS = ((.042,.0130,.0107),(.084,.0170,.0117),(.157,.0178,.0125),
         (.188,.0185,.01297),(.268,.0195,.0138),(.414,.0212,.0159),(.574,.0227,.0181),
         (.692,.0243,.0201),(.755,.0253,.0215),(.803,.0261,.0224),
         (.836,.0268,.0236),(.861,.0287,.0249))


def gunmetal():
    m,bs,p=s.pigment("Lampblack • hand turned",metal=.76)
    pitted=s.noise(m,p,412.,5.,.59,.184)
    smut=s.noise(m,p,219.,3.,.61,.174)
    ring=s.channel(m,"VectorMath",s.vec(m,"MULTIPLY",p,(1.,1.,0.)),operation="LENGTH",port=1)
    cut=s.mathnode(m,"SINE",s.mathnode(m,"MULTIPLY_ADD",ring,17310.,pitted))
    worn=s.mathnode(m,"MULTIPLY_ADD",smut,.343,s.mathnode(m,"MULTIPLY_ADD",pitted,.355,.153))
    iron=s.ramp(m,worn,[(.16,(.027,.021,.016)),(.38,(.059,.053,.041)),
                        (.49,(.112,.104,.083)),(.63,(.179,.161,.142)),(.81,(.265,.244,.211))])
    s.feed(m,bs,"Base Color",s.vec(m,"MULTIPLY",iron,s.mathnode(m,"MULTIPLY_ADD",cut,.071,.961)))
    s.feed(m,bs,"Roughness",s.mathnode(m,"MULTIPLY_ADD",worn,-.306,.559))
    # 細い穴のため、開いた瞳の環境反射を手前側だけ積分済みの色として補う。
    unit=s.vec(m,'NORMALIZE',s.vec(m,'MULTIPLY',p,(1.,1.,0.)))
    axis=s.channel(m,'VectorMath',unit,(-.671,.741,0.),operation='DOT_PRODUCT',port=1)
    t=s.mathnode(m,'MULTIPLY_ADD',axis,.5,.5)
    t=s.mathnode(m,'MULTIPLY_ADD',worn,.092,s.mathnode(m,'MULTIPLY',t,.93))
    bounced=s.ramp(m,t,[(.0,(.233,.201,.171)),(.14,(.124,.117,.111)),(.42,(.049,.051,.063)),
                        (.72,(.113,.121,.147)),(.94,(.326,.418,.566)),(1.,(.33,.35,.37))])
    fleck=s.mathnode(m,'MULTIPLY_ADD',cut,.103,.977)
    # 留め板や鋲の下へ落ちる影。反射光の補分だけ、半径1.5mmの遮蔽率で抑える。
    ao=s.node(m,"AmbientOcclusion",samples=3)
    s.feed(m,ao,'Distance',.00154)
    shade=s.mathnode(m,'MULTIPLY',fleck,s.mathnode(m,'POWER',ao.outputs['AO'],1.67))
    s.feed(m,bs,'Emission Color',s.vec(m,'MULTIPLY',s.vec(m,'MULTIPLY',iron,bounced),shade))
    s.feed(m,bs,'Emission Strength',1.737)
    s.bump(m,bs,s.mathnode(m,"MULTIPLY_ADD",cut,.084,pitted),.000034,.41)
    return m


def crown(root, name, z, r, sag):
    # 物理的な曲面の反射と透過窓を別露光する。月の像は同時刻の別カメラから取得。
    glass,bs,p=s.pigment(name+" • flint",(.003,.005,.009),.075,.117)
    s.feed(glass,bs,"IOR",1.52)
    s.feed(glass,bs,"Coat Weight",.37)
    s.feed(glass,bs,"Coat Roughness",.086)
    v=s.vec(glass,"MULTIPLY",p,(1./r,1./r,0.))
    radius=s.channel(glass,"VectorMath",v,operation="LENGTH",port=1)
    fresnel=s.ramp(glass,radius,[(.0,(.024,)*3),(.58,(.052,)*3),(.85,(.133,)*3),
                                  (.966,(.34,)*3),(1.,(.945,)*3)])
    if name=="Eye glass":
        # 眼が退くと浮き上がる冷たい窓の照りと、手元の小さな蝋燭の照り。
        # 接眼レンズを通り過ぎると自然に画から出る。ガラス曲面への入射角で像を動かす。
        incoming=s.node(glass,"NewGeometry").outputs["Incoming"]
        local=s.channel(glass,"VectorTransform",incoming,convert_from='WORLD',convert_to='OBJECT',vector_type='VECTOR')
        q=s.vec(glass,'ADD',v,s.vec(glass,'MULTIPLY',local,(1.13,1.13,0.)))
        def shine(center,scale,color):
            u=s.vec(glass,'MULTIPLY',s.vec(glass,'SUBTRACT',q,center),scale)
            radial=s.channel(glass,"VectorMath",u,operation="LENGTH",port=1)
            l=s.ramp(glass,radial,[(.0,(1.,)*3),(.458,(.812,)*3),(.658,(.28,)*3),(.993,(.0,)*3)])
            return s.vec(glass,'MULTIPLY',l,color)
        arch=shine((.316,.441,0.),(1.86,3.11,.0),(.285,.488,.813))
        lamp=shine((-.593,-.372,0.),(7.46,4.14,.0),(.571,.241,.087))
        edge=shine((.17,.589,.0),(5.41,6.36,.0),(.934,.928,1.03))
        s.feed(glass,bs,'Emission Color',s.vec(glass,'ADD',arch,s.vec(glass,'ADD',lamp,edge)))
        s.feed(glass,bs,'Emission Strength',.872)
        fresnel=s.mathnode(glass,"MULTIPLY_ADD",fresnel,.936,.058)
    reflection=s.channel(glass,"MixShader",fresnel,s.channel(glass,"BsdfTransparent"),bs.outputs[0])
    s.feed(glass,glass.node_tree.nodes.get("Material Output"),0,reflection)
    profile=[(z+sag*(i/54.)**2,.00000001+(i/54.)*r) for i in range(55)]
    if name=="Field glass":
        # 対物は研ぎ面と裏面、その間の面取りと小口を同じ断面でつなぐ。
        # 中心厚4.74 mm、縁厚1.56 mm。視線に正対する裏面の反射を弱める。
        profile=[(z-.00215*(1.-(i/54.)**2),.00000001+(i/54.)*r) for i in range(55)]
        profile.extend([(z+.000139,r+.000126),(z+.00139,r+.000126)])
        profile.extend((z+.00259-.00103*(i/54.)**2,r*i/54.+.00000001) for i in range(54,-1,-1))
        backing=s.node(glass,'NewGeometry').outputs['Backfacing']
        layer=s.channel(glass,'MixShader',s.mathnode(glass,'MULTIPLY',backing,.631),
                        reflection,s.channel(glass,'BsdfTransparent'))
        s.feed(glass,glass.node_tree.nodes.get("Material Output"),0,layer)
    return c.lathe(name,profile,glass,root,384,False)


def pin(root, z, radius, angle, size, gold, dark, slotted=False):
    x,y=radius*cos(angle),radius*sin(angle)
    cap=c.lathe("Hand set rivet",[(z-size*.386,size*.001),(z-size*.333,size*.66),
               (z-size*.182,size*.963),(z,size),(z+size*.187,size)],gold,root,40,False)
    cap.location.x,cap.location.y=x,y
    if slotted:
        c.box("Slot",(x,y,z-size*.378),(1.76*size,.194*size,.128*size),
              dark,root,.03*size,roll=angle*3.83)


def interior(root):
    iron=gunmetal()
    gold=c.aging("Brass • edge",.54,.305)
    dark=s.pigment("Soot • velvet",(.0081,.0068,.0053),.235,.508)[0]
    # 浅い頭に一筋の筋を切った押さえ鋲。激しい視差の出る区間ほど穴に見えないよう返りを残す。
    caps,cap_shader,cap_p=s.pigment("Rivets • old brass",(.416,.266,.128),.812,.32)
    s.feed(caps,cap_shader,'Emission Color',(.048,.029,.014,1.))
    s.feed(caps,cap_shader,'Emission Strength',.37)
    # 半径方向の継手は輪と別の削り方。円周状の溝を留め金の上まで延ばさない。
    joint,jbs,jp=s.pigment("Clip • rubbed iron",(.216,.204,.192),.892,.272)
    scratch=s.noise(joint,s.vec(joint,'MULTIPLY',jp,(.94,1.39,1.04)),7208.,3.1,.58,.088)
    s.bump(joint,jbs,scratch,.000013,.411)
    s.feed(joint,jbs,"Roughness",s.mathnode(joint,'MULTIPLY_ADD',scratch,.418,.073))
    s.feed(joint,jbs,'Emission Color',(.026,.029,.034,1.))
    s.feed(joint,jbs,'Emission Strength',.833)
    # 座の両端が黒線だけに潰れないよう、側面の打痕に弱い返りを残す。
    plate,pbs,pp=s.pigment("Clip • blued seat",(.141,.118,.102),.823,.331)
    knock=s.noise(plate,pp,5062.,3.,.628,.126)
    s.bump(plate,pbs,knock,.000026,.452)
    s.feed(plate,pbs,'Emission Color',(.017,.014,.012,1.))
    s.feed(plate,pbs,'Emission Strength',.283)
    scrape=s.noise(caps,cap_p,4229.,3.1,.58,.093)
    s.feed(caps,cap_shader,'Roughness',s.mathnode(caps,'MULTIPLY_ADD',scrape,.437,.086))
    s.bump(caps,cap_shader,scrape,.0000145,.471)
    wall,lining,p=s.pigment('Worn lining',(.026,.025,.029),.413,.497)
    face=s.vec(wall,'NORMALIZE',s.vec(wall,'MULTIPLY',p,(1.,1.,0.)))
    angle=s.channel(wall,'VectorMath',face,(-.711,.704,0.),operation='DOT_PRODUCT',port=1)
    patina=s.noise(wall,p,433.,4.,.647,.441)
    # 内面は外装の革と分け、黒染めの凹みの反射を細かく崩す。
    pore=s.noise(wall,p,2377.,3.3,.644,.41)
    flecks=s.mathnode(wall,'MULTIPLY_ADD',pore,.638,.673)
    patina=s.mathnode(wall,'MULTIPLY_ADD',s.mathnode(wall,'MULTIPLY',patina,flecks),.517,.241)
    s.bump(wall,lining,pore,.000038,.466)
    ring=s.channel(wall,'SeparateXYZ',p,port=2)
    # 送りの速さが変わる部分、古い酸化膜で削り目が消えかけた部分。
    wear=s.noise(wall,p,77.,3.6,.537,.138)
    strum=s.noise(wall,s.vec(wall,'MULTIPLY',p,(.039,.039,1.)),97.,2.,.427,.068)
    groove=s.mathnode(wall,'MULTIPLY_ADD',strum,4.71,patina)
    tool=s.mathnode(wall,'SINE',s.mathnode(wall,'MULTIPLY_ADD',ring,1692.,groove))
    tool=s.mathnode(wall,'MULTIPLY',tool,s.mathnode(wall,'MULTIPLY_ADD',wear,-1.55,1.601))
    # 径の違う内筒ごとの旋削溝。望遠鏡の軸へ進む露光幅でも肩が読める二つの周期。
    hair=s.mathnode(wall,'SINE',s.mathnode(wall,'MULTIPLY_ADD',ring,5247.,pore))
    mark=s.mathnode(wall,'MULTIPLY_ADD',hair,.047,s.mathnode(wall,'MULTIPLY',tool,.119))
    patina=s.mathnode(wall,'ADD',mark,patina)
    halves=s.ramp(wall,s.mathnode(wall,'MULTIPLY_ADD',angle,.5,.5),[
       (.0,(.016,.0138,.0121)),(.31,(.00584,.0056,.00631)),(.66,(.0061,.007,.0089)),
       (.946,(.0248,.03,.03842)),(1.,(.0146,.0171,.0229))])
    # 絞りの付け根で遮られる反射を円筒の両端で落とす。
    zrel=s.channel(wall,'SeparateXYZ',s.node(wall,'TexCoord').outputs['Generated'],port=2)
    ends=s.ramp(wall,zrel,[(.0,(.174,)*3),(.083,(.71,)*3),(.236,(1.,)*3),
                          (.716,(1.,)*3),(.937,(.574,)*3),(1.,(.097,)*3)])
    patina=s.mathnode(wall,'MULTIPLY',patina,ends)
    s.feed(wall,lining,'Emission Color',s.vec(wall,'MULTIPLY',halves,patina))
    s.feed(wall,lining,'Emission Strength',4.79)
    # 接眼レンズを通る瞬間だけ見える内壁。円周の工具目に両側の光がかかる。
    well=next(ob for ob in root.children if ob.name=="Eye well")
    well.data.materials[0]=wall
    for h in (.0157,.02465,.0291):
        c.lathe("Thread • return",[(h-.00041,.01294),(h-.00027,.01279),
                (h-.00014,.01264),(h+.000127,.01263),(h+.00042,.01294)],
                iron,root,224)
    tube.rim("Rubbed return",root,iron,.0239,.000214,.01291,.01276)
    # 手前の真鍮の留めと奥の遮光板の内側で、縁の明暗を交互に拾う。
    for j,(z,r,bore) in enumerate(STOPS):
        a=STOPS[j-1][0] if j else .031
        b=STOPS[j-1][1] if j else .0129
        c.lathe("Sleeve • ebonised",[(a,b+.0008),(z+.00012,r+.0008),(z+.00012,r-.00045),
                                      (a,b-.00045)],wall,root,192)
        # 黒染めした内筒に螺旋工具の段。高速区間は低い段を増す。
        for frac in ((.302,.574,.798) if z-a>.086 else (.472,)):
            h=blend(a,z,frac)
            q=blend(b,r,frac)-.00041
            c.lathe('Thread • return',[(h-.00141,q+.00018),(h-.00083,q-.000039),(h-.000423,q-.00038),
                    (h-.000267,q-.00062),(h+.000261,q-.000621),
                    (h+.000471,q-.000554),(h+.00096,q-.00017),(h+.00152,q+.000139)],
                    iron,root,208)
        lip=.00039+min(.00031,(r-bore)*.048)
        c.lathe("Flare stop",[(z,bore+.00036),(z,r-.00057),(z+.00028,r-.00013),
                        (z+.00043,r),(z+.0032,r),(z+.0032,bore+.00011),
                        (z+.00058,bore),(z+.00018,bore+.000086)],iron,root,224)
        tube.rim("Rubbed return",root,gold if j in (0,5,9,11) else iron,
                 z-.00023,lip,bore+.000618,bore+.000208)
        tube.rim("Groove",root,dark,z-.000037,.000165,bore+.001,bore+.000778)
        if j in (1,2,5,7,9,10):
            for k in range(12):
                a=(k+(j if j<3 else j-1)*.163)*tau/12.
                pin(root,z,(bore+r)*.5+.000178,a,.000854 if j>=9 else .000622,caps,dark,True)
        if j in (3,4,6,8,9,11):
            for k in range(4):
                # 手前の遮光環は左右で押さえ、奥に抜けるごとに留め板の方位が変わる。
                turn=.027 if j==3 else .062*(j-1)
                a=pi*.5*k+(turn if j<9 else .009+(j-1)*.163*tau/12.+pi/12.)
                t=(bore+r)*.5+.000304
                # 留め板は内径を拡げた環の上に載せ、ロウ付けした座の輪郭を少し残す。
                foot=r-bore-.000644
                c.box("Clip • sole",(t*cos(a),t*sin(a),z-.000064),
                      (foot-.000056,.002921,.000419),plate,root,.00019,roll=a)
                c.box("Joint",(t*cos(a),t*sin(a),z-.000682),
                      (foot-.000267,.00249,.001066),joint,root,.000357,roll=a)
                # 細い溝は大きな十字に見えないよう角度をずらす。
                pin(root,z-.001216,t+.000098,a,.000827,caps,dark,True)
    tube.rim("Objective • seat",root,iron,.862,.0122,.029,.0254)
    tube.rim("Objective • retaining ring",root,gold,.869,.0025,.028,.02506)
    crown(root,"Eye glass",.012,.01297,-.0027)
    crown(root,"Field glass",EXIT,.0257,-.0036)

    # 接眼口のスリ割りねじ、掴みのローレットと縁の摩耗。
    tube.rim("Eye • mount",root,iron,-.00058,.012,.0236,.02091)
    tube.rim("Eye • tangent",root,gold,-.00082,.0012,.02383,.02278)
    tube.rim("Eye • seat",root,iron,.0025,.0045,.0179,.0127)
    for i in range(3):
        pin(root,-.00027,.01775,tau*i/3.+pi*.5,.000855,gold,dark,True)
    for i in range(139):
        a=tau*i/139.
        x,y=.02354*cos(a),.02354*sin(a)
        c.rod("Knurl",(x,y,.0004),(x,y,.0109),.000368,gold,root,sides=7)
    tube.rim("Eye • rim",root,gold,.0106,.0015,.02394,.0184)


def support(root):
    """接眼部と窓からの照り返し。光の筋は固定し、カメラだけがその間を移る。"""
    allowed=bpy.data.collections.new("Inside return")
    for obj in root.children:
        if obj.name.startswith(("Sleeve • ebonised","Flare stop","Rubbed return",
                "Groove","Thread • return","Hand set rivet","Joint","Clip • sole","Eye glass","Field glass","Objective")):
            allowed.objects.link(obj)
    for i,(a,bore,_) in enumerate(STOPS):
        if i == 0:continue
        prev=STOPS[i-1][0]
        for j,col in enumerate(((.58,.753,1.),(1.,.663,.362))):
            q=2.1+pi*j+.113*sin(i*.826)
            x,y=bore*cos(q)*.706,bore*sin(q)*.706
            d=(a-prev)*.602
            light=s.light("Wall bounce","AREA",col,d*d*(.598 if j==0 else .135),
                (x,y,a-d),(.0,.0,a),(bore*.39,bore*1.28))
            light.parent=root
            light.light_linking.receiver_collection=allowed
            light.data.shape='ELLIPSE'
        # 左に見える筒壁の斜面へ反対側の窓からの広い反射を回す。
        # 絞りの端と対物直前には照度を足さず、暗い輪郭を残す。
        if 1<=i<=8:
            level=(.226,.377,.493,.536,.561,.481,.362,.171)[i-1]
            cool=s.light("Left • reflected arch",'AREA',(.776,.839,1.),d*d*level,
                         (-bore*.57,bore*.13,a-d*.926),
                         (bore*.81,-bore*.141,a),(bore*.62,bore*1.47))
            cool.parent=root
            cool.light_linking.receiver_collection=allowed
            cool.data.shape='ELLIPSE'
            cool.data.spread=radians(132.)
        # 暗い内側にも、斜めから幅のある回り込みを入れる。
        angle=2.14+.24*sin(.38*i)
        far=bore*.21
        white=s.light('Silver • bounce','AREA',(.96,.84,.717),d*d*.365,
                      (far*cos(angle),far*sin(angle),a-d*.611),(.0,.0,a),(bore*.53,bore*.74))
        white.parent=root
        white.light_linking.receiver_collection=allowed
    for name,col,energy,pos,aim,size in [
          ("Key • lute",(1.,.682,.429),.026,(.043,.062,-.065),(0.,0.,.006),(.019,.102)),
          ("Window • cold",(.49,.69,1.),.033,(-.101,.071,-.102),(0.,0.,.014),(.081,.025)),
          ("Window • bar",(.735,.831,1.),.013,(-.02,-.072,-.039),(0.,0.,.014),(.054,.011)),
          ("Moon • objective",(.782,.883,1.),.00126,(-.023,.016,.935),(0.,0.,.821),(.011,.047))]:
        light=s.light(name,"AREA",col,energy,pos,aim,size)
        light.parent=root
        light.data.shape='ELLIPSE'
        light.data.spread=radians(116.)
        light.visible_diffuse=False


def instrument(sc):
    names = set(ob.name for ob in sc.objects if ob.type=="LIGHT")
    record=tube.drawtube()
    root=sc.objects["Occhiale • 1610"]
    for ob in list(sc.objects):
        if ob.name in ("Field stop","Ocular • crown") or (ob.type=="LIGHT" and ob.name not in names):
            bpy.data.objects.remove(ob,do_unlink=True)
    sc.render.fps,sc.render.fps_base=30,1.
    root.location=(0.,0.,0.)
    root.rotation_mode='QUATERNION'
    root.rotation_quaternion=Quaternion()
    interior(root)
    support(root)
    return root,record


def movement(g):
    z,f=transit(g)
    g=along(g)
    phase=ease(2246.,2260.,g)
    x=blend(-.027,.000041,phase)*smooth(2304.,2276.,g)
    y=blend(.0067,.000027,phase)*smooth(2306.,2276.,g)
    eye=Vector((x,y,z))
    target=Vector((0.,0.,blend(.004,EXIT+.1,ease(2260.,2281.,g))))
    forward=(target-eye).normalized()
    side=forward.cross(Vector((0.,1.,0.))).normalized()
    q=Matrix((side,side.cross(forward),-forward)).transposed().to_quaternion()
    focus=max(.025,blend(.004-z,min(.187,max(.023,(EXIT-z)*.692)),ease(2261.,2285.,g)))
    depth=smooth(2285.,2297.,g)
    focus=blend(focus,max(.023,min(.181,(EXIT-.045-z)*.714)),depth)
    # 接眼枠から対物へ。絞りを早めに一段以上閉じて最初の遮光輪を拾う。
    stop=blend(8.5,521.,ease(2258.,2290.,g))+depth*705.
    stop+=32.*ease(2248.,2257.,g)*(1.-ease(2259.,2276.,g))
    return eye,q,f,focus,stop


def shutter(g):
    # 瞳から接眼を回る瞬間を短く切り、鏡筒の中ほどの絞りと留めねじを追う。
    cheek=smooth(2213.,2223.,g)*smooth(2254.,2236.,g)
    flight=smooth(2276.,2289.,along(g))*smooth(2309.,2303.,g)
    return .5-.294*smooth(2242.,2263.,g)-.216*cheek-.157*flight


def expose(sc,frame,transform=None):
    eye,q,f,focus,stop=movement(frame)
    cam=sc.camera
    if transform is not None:
        eye=transform@eye
        q=transform.to_quaternion()@q
    cam.location=eye
    cam.rotation_mode="QUATERNION"
    cam.rotation_quaternion=q
    cam.data.lens=f
    cam.data.dof.focus_distance=focus
    cam.data.dof.aperture_fstop=stop
    s.camera_key(cam,frame)


def aperture(sc,root):
    a=root.matrix_world
    center=s.follow(sc,a@Vector((0.,0.,EXIT)))
    up=s.follow(sc,a@Vector((0.,APERTURE,EXIT)))
    left=s.follow(sc,a@Vector((APERTURE,0.,EXIT)))
    eye=s.follow(sc,a@Vector((0.,0.,0.)))
    glass=s.follow(sc,a@Vector((.0239,0.,0.)))
    return dict(objective=center,objective_edge=[up,left],pupil=eye,collar=glass)


def build(sc,draft,picks):
    root,record=instrument(sc)
    s.world((.114,.151,.219),.21)
    cam=sc.camera
    cam.data.dof.use_dof=True
    cam.data.clip_start=.000091
    cam.data.clip_end=120.
    sc.render.motion_blur_shutter=.44
    sc.cycles.use_light_tree=True
    sc.cycles.max_bounces=4
    sc.frame_start,sc.frame_end=START,END
    for g in range(START-2,END+3):
        sc.render.motion_blur_shutter=shutter(g)
        s.key(sc,g,"render.motion_blur_shutter")
        expose(sc,g)
    def card(sc,g):
        return dict(**aperture(sc,root),sleeve=record)
    return lambda g:None,card
