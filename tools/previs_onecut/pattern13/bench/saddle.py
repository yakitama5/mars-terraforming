"""組立中の鏡筒。下半分の二つの受けへ、磨き直した対物を一旦差し込む。"""
from math import cos, sin, radians
from mathutils import Vector
import numpy as np
import bpy

import stage as s
import craft as c
from bench.glass import RADIUS

# 鏡筒の軸先の仮組み用治具。二つの受けを前でつなぎ、親指の通り道だけを残す。
EXTENSION=.032
ARCS=((-135.7,-74.22),(-74.22,-.44))
# 後ろで口金に嵌る割り筒。左手の中指と薬指の通り道を上部に切り欠く。
BACK=(-153.,151.)
BARREL=((-.001,.0343),(-.001,.03943),(.002,.03991),(.004,.04068),
        (.0051,.04091),(.0061,.04104),(.007,.04073),(.014,.04064),
        (.0154,.04054),(.01599,.04098),(.01666,.04122),(.0181,.04113),
        (.0185,.04081),(.0197,.04094),(.0203,.04131),(.02097,.04138),
        (.02153,.04053),(.02163,.03633),(.02098,.0344),(.0201,.03387),
        (.01789,.03371),(.01712,.03311),(.005,.03304),(.003,.0343))
LAND=(-137.,24.)
SHOULDER=((.019,.03455),(.019,.04057),(.0221,.04074),(.0233,.04017),
          (.0267,.04007),(.02708,.03896),(.02708,.03667),(.02629,.03488),(.02598,.03455))
# 管口を基準にした出寸法と半径。単位m。後ろの溝、革の内張り、手前のかえし。
BODY=((-.004,.03986),(-.004,.04133),(-.0028,.04166),(.0007,.04166),
      (.0012,.04132),(.018,.04121),(.02381,.04128),(.0241,.04163),
      (.02494,.04176),(.02521,.04166),(.03574,.04166),(.0364,.04157),(.03704,.04126),
      (.03771,.04118),(.03804,.04151),(.03843,.04152),(.03891,.04108),
      (.0391,.03904),(.03882,.03566),(.03821,.03448),(.03769,.03446),
      (.03706,.03494),(.03647,.03694),(.03608,.03702),
      (.03585,.03977),(.02817,.03977),(.02792,.03721),(.02716,.03693),
      (.02664,.03704),(.0264,.03969),(.004,.03951),(.003,.03975))
LINER=((.02829,.03991),(.0283,.03951),(.02864,.03924),
       (.0291,RADIUS),(.0349,RADIUS),(.03542,.03931),(.03565,.03963),(.03565,.03989))


def install(room,mouth,axis):
    root=s.obj("Objective • trial cell",parent=room.root)
    root.location=mouth
    root.rotation_mode='QUATERNION'
    root.rotation_quaternion=axis.to_track_quat('Z','Y')
    brass=c.aging("Dovetail • worn bronze",1.188,.298)
    plates=bpy.data.collections.new("Cell • lower seats")
    # 前縁の二つの加工面を起こす。薄暗い机に溶け込ませず、曲がった断面と境を見せる。
    centre=mouth+.027*axis
    for name,source,color,power,size in [
            ('Window • seat',(-.454,-.318,.057),(.691,.827,1.),1.787,(.134,.486)),
            ('Wax • contact',(.032,-.312,.096),(1.,.705,.343),.755,(.296,.059))]:
        lamp=s.light(name,'AREA',color,power,centre+Vector(source),centre,size)
        lamp.light_linking.receiver_collection=plates
    liner,bs,p=s.pigment("Slot • thin felt",(.081,.031,.018),rough=.795)
    s.bump(liner,bs,s.noise(liner,p,2403.,2.7,.54,.547),.00011,.573)
    def sector(title,surface,start,end,mat):
        n=len(surface)
        if sum(r*zz-z*rr for (z,r),(zz,rr) in zip(surface,surface[1:]+surface[:1]))>0.:
            surface=tuple(reversed(surface))
        steps=max(32,int((end-start)*.776))
        vertices=[]
        faces=[tuple(reversed(range(n)))]
        for k in range(steps+1):
            azimuth=start+(end-start)*k/steps
            for i,(z,r) in enumerate(surface):
                # 上向きの切り口は親指側と背に丸い面を削り込む。受けの座面と内径は維持。
                arc=.0
                if title in ("Objective • shoe","Objective • bright line"):
                    t=max(.0,min(1.,(z-.0357)/.00372))
                    arc=5.01*(1.-(1.-t*t)**.5)
                elif title=="Objective • rear shoulder":
                    t=max(.0,min(1.,(z-.0241)/.00308))
                    arc=3.58*(1.-(1.-t*t)**.5)
                shoulder=max(0.,1.-min(azimuth-start,end-azimuth)/13.)**2
                angle=radians(azimuth+(1. if k*2<steps else -1.)*shoulder*arc)
                vertices.append((r*cos(angle),r*sin(angle),z))
                if k:
                    a,b=k*n+i,k*n+(i+1)%n
                    faces.append((a-n,b-n,b,a))
        faces.append(tuple(range(steps*n,steps*n+n)))
        # 各面の全頂点を含む最も狭い扇形を検査。キャップの三角形も開口部を横切らない。
        for face in faces:
            u,v,_=vertices[face[0]]
            for i in face[1:]:
                x,y,_=vertices[i]
                if x*u+y*v<.996*(x*x+y*y)**.5*(u*u+v*v)**.5:
                    raise ValueError(f"鏡筒の開口を横切る面 {title} {i}")
        ob=c.mesh(title,vertices,faces,mat,root,smooth=False)
        plates.objects.link(ob)
        bevel=ob.modifiers.new("Soft edge",'BEVEL')
        bevel.width=.000163
        bevel.segments=3
        bevel.limit_method='ANGLE'
        bevel.angle_limit=.389
        ob.modifiers.new("Forged bevel",'WEIGHTED_NORMAL')
    copper=c.aging("Seat • turned brass",1.136,.267)
    sector("Objective • split collar",BARREL,*BACK,copper)
    sector("Objective • rear shoulder",SHOULDER,*LAND,brass)
    # 奥の返しはガラスが上を通るので、肩より低く作る。
    flange=((.0189,.03479),(.0195,.04076),(.0219,.04103),(.02371,.04033),
            (.02419,.03989),(.02416,.03572),(.02384,.03522),(.02298,.03479))
    sector("Objective • seat return",flange,24.,145.,brass)
    # 筒の端に磨き筋。緩く丸めた隅から受けの左後ろを見せる。
    sector("Objective • seat polish",((.02397,.03817),(.02428,.03814),(.02432,.03833),
           (.02427,.03865),(.02409,.03877)),24.41,144.47,copper)
    # 鏡筒の内側にある二筋の切削痕。手前の硝子を通して奥の丸い開口が見える。
    ground,cut,_=s.pigment("Rebate • lathe cut",(.487,.237,.064),metal=.843,rough=.293)
    s.feed(ground,cut,'Emission Color',(.262,.124,.034,1.))
    s.feed(ground,cut,'Emission Strength',.181)
    for z in (.0093,.0156):
        sector("Objective • inside bevel",((z,.03321),(z+.000295,.03261),
               (z+.00109,.03259),(z+.00163,.03315)),*BACK,ground)
    low,high=ARCS[0][0],ARCS[-1][1]
    sector("Objective • shoe",BODY,low,high,brass)
    # 開口の左右に磨いた真鍮の丸み、正面には木口と一体の円弧と工具穴。
    sector("Objective • bright line",((.03877,.0367),(.03904,.03669),(.03934,.03694),
           (.03941,.03733),(.0392,.03764),(.03884,.03773)),low+.43,high-.43,copper)
    dark,_,_=s.pigment("Slot • burnish",(.027,.014,.005),metal=.73,rough=.42)
    for a,b in ARCS:
        for angle in (a+6.,b-6.):
            t=radians(angle)
            v=Vector((cos(t),sin(t),0.))*.03828
            pin=c.rod("Slot • burnish",v+Vector((0.,0.,.03894)),v+Vector((0.,0.,.03919)),
                      .000726,dark,root,end=.000656,sides=24)
            plates.objects.link(pin)
        sector("Objective • lining",LINER,a+.28,b-.28,liner)
        for angle in [a+3.,b-3.]:
            v=Vector((cos(radians(angle)),sin(radians(angle)),.0))
            p=Vector((0.,0.,.012))
            c.rod("Set screw",p+.0408*v,p+.04192*v,.00117,brass,root,.00112,24)


def gaps(vertices,mouth,axis):
    """両面の返しと溝底の内面までの符号付き距離。各弧の開口、先端、側面も調べる。"""
    orientation=axis.to_track_quat('Z','Y').to_matrix()
    p=(vertices-np.asarray(mouth,dtype='f'))@np.asarray(orientation,dtype='f')
    x,y,z=p.T
    radius=np.hypot(x,y)
    distances=[]
    sectors=[(arc,[(0.,.0264,.03951),(.0264,.02817,.03694),
                   (.02817,.03585,RADIUS),(.03585,.03647,.03694),(.03647,.03706,.03494),(.03706,.03941,.03446)]) for arc in [(ARCS[0][0],ARCS[-1][1])]]
    sectors.extend([(BACK,[(-.001,.02163,.03304)]),(LAND,[(.019,.02708,.03455)])])
    sectors.append(((24.,145.),[(.0189,.02432,.03479)]))
    for (start,end),profile in sectors:
        a,b=radians(start),radians(end)
        # 半周より広い後ろの筒は、二半平面の和で内側を取る。
        combine=np.maximum if end-start<=180. else np.minimum
        sides=combine(x*sin(a)-y*cos(a),y*cos(b)-x*sin(b))
        # 面取りより外の直方断面で判定。最大0.2 mmほど保守的になる。
        for lo,hi,inside in profile:
            delta=np.maximum.reduce([sides,lo-z,z-hi,inside-radius,radius-.04176])
            distances.append(float(delta.min()))
    return round(1000.*min(distances),4)
