"""旋削した頭と中央支柱。引き抜いた金属の筋と丸みをキャビンの実座標で作る。"""
import numpy as np
from fasteners import rails,unit


def surface(me,p,m,marks,studs):
    basis,center=rails(marks)
    uvw=(p-center)@basis.T
    x,y,z=uvw.T
    x0=np.where(x>0.,.044-.003*y,-.039)
    edge=np.clip((x-x0)/.041,-1.,1.)
    # 窓と平行な方向に浅い凸面。機体ごと動くようローカル空間で保持。
    dx=-.047+.149*edge+.106*edge**3
    dy=.004+.016*np.sin(y*50.+x*33.)
    normals=unit((np.c_[dx,dy,np.ones(len(dx))]@basis)@m[:3,:3])
    pressure=np.zeros(len(x))
    for s in studs:
        d=p-np.asarray(s['centre'])
        n=np.asarray(s['n'])
        d=d-n*(d@n)[:,None]
        r=np.sqrt((d*d).sum(1))
        pressure=np.maximum(pressure,np.clip((s['r']*1.68-r)/.022,0.,1.))
    for name,value in [('Rib tangent',normals),('Pillar position',uvw)]:
        attr=me.attributes.new(name,'FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',value.astype('f').ravel())
    attr=me.attributes.new('Washer deposit','FLOAT','POINT')
    attr.data.foreach_set('value',pressure.astype('f'))
    # 頂点の密度に依存せず、シェーダー上で各接点までの距離を測る。
    assert len(studs)==6 and len({s['r']for s in studs})==1
    return dict(holes=[((np.asarray(h['centre'])-center)@basis.T).tolist() for h in studs],
                radius=studs[0]['r'],across=unit(basis[0]@m[:3,:3]).tolist(),
                along=unit(basis[1]@m[:3,:3]).tolist())


def drill(s,uvw,chart):
    xy=s.vec('MULTIPLY',uvw,(1.,1.,0.))
    radius=chart['radius']
    gap=1.
    for x,y,_ in chart['holes']:
        gap=s.calc('MINIMUM',gap,s.vec('DISTANCE',xy,(x,y,0.)))
    return s.range(gap,1.41*radius,.99*radius),s.range(gap,2.04*radius,1.30*radius)


def swage(s,uvw,chart,take):
    # 端部の打ち抜き面を座金から外へ連続させる。接した長い三角面の
    # 重心の高さから塗り分けると、#5の根元に斜めの鋭い反射が残る。
    if take in ('drySeat','bareSeat','turnedSeat'):return 0.
    # 旧材の継ぎ目へは出さない。三角面113238から113236への
    # 段差に沿って、#5の左下でのみ打ち出した面の法線を補間。
    x,y,z=chart['holes'][2]
    point=(x-.016,y-.028,z-.001)
    delta=s.vec('SUBTRACT',uvw,point)
    axis=s.vec('MULTIPLY',delta,(1./.027,1./.032,1./.012))
    d=s.vec('DISTANCE',axis,(0.,0.,0.))
    rise=s.range(d,1.,.51)
    return s.mul(s.mul(rise,rise),s.add(3.,s.mul(-2.,rise)))


def mottling(s,mask,plane,chart,take):
    def vector(k):return s.node('Attribute',attribute_name=k).outputs['Vector']
    uvw=vector('Pillar position')
    x,y,z=s.node('SeparateXYZ',uvw).outputs
    trial=take in ('bareSeat','drySeat','turnedSeat')
    p,clean=drill(s,uvw,chart)
    swaged=swage(s,uvw,chart,take)
    # 押し型を引き抜く方向を窓下の圧延面へ接続。三角形や光源の角度では切り替えない。
    seat=die(s,uvw,chart)
    swaged=s.calc('MAXIMUM',swaged,seat)
    if trial:p=0.
    press=vector('Rib tangent')
    if not trial:
        # 軸方向に延びる研磨目に、部材を押し出す時の緩い反りを重ねる。
        straight=s.noise(s.vec('MULTIPLY',uvw,(.26,1.,.12)),12.6,1.6,.54,.14)
        broad=s.noise(s.vec('MULTIPLY',uvw,(.84,1.,.56)),8.1,2.6,.57,.17)
        dx=s.range(straight,.262,.724,-.030,.041)
        # 胴と台座の間を幅39mmの緩い円弧にする。左下の旧法線への復帰を
        # 座金から外へ移し、押し型の縁へ向けて法線の傾きを滑らかにそろえる。
        dx=s.add(dx,s.mul(seat,s.range(x,-.061,-.022,.004,-.080)))
        dy=s.range(broad,.23,.72,-.035,.046)
        press=s.plus(press,s.plus(s.scale(tuple(chart['across']),dx),s.scale(tuple(chart['along']),dy)))
    press=s.node('VectorTransform',press,vector_type='NORMAL',convert_from='OBJECT',convert_to='WORLD').outputs[0]
    # 端面の三角形の中心で色を切らず、窓枠の内側へ穏やかに戻す。
    fade=s.mul(s.range(y,-.037,-.007),s.range(y,.601,.57))
    width=s.range(s.calc('ABSOLUTE',x),.089,.068)
    coat=s.mul(mask,s.mul(fade,width))
    t=s.calc('MAXIMUM',s.mul(.94,coat),swaged)
    face=s.plus(s.scale(plane,s.add(1.,s.mul(-1.,t))),s.scale(press,t))
    brushed=s.noise(s.vec('MULTIPLY',uvw,(5.6,.235,2.)),44.,2,.63,.21)
    mist=s.noise(s.vec('MULTIPLY',uvw,(1.86,.78,1.)),19.,4,.675,.204)
    long=s.noise(s.vec('MULTIPLY',uvw,(1.,.12,.39)),62.,3.,.571,.231)
    sand=s.add(s.mul(.25,brushed),s.mul(.75,mist))
    burnish=s.add(s.mul(long,.74),s.mul(sand,.26))
    grade=s.mul(s.range(sand,.225,.74,.75,1.32),s.range(burnish,.325,.74,.74,1.21))
    shade=s.mix(s.range(burnish,.254,.731),(.112,.107,.105),(.31,.30,.296))
    shade=s.scale(shade,s.mul(grade,s.range(p,.1,.92,1.,.713)))
    rough=s.add(s.range(burnish,.229,.77,.565,.282),s.mul(.075,p))
    if not trial:
        rough=s.add(rough,s.range(straight,.18,.74,.071,-.050))
        shade=s.scale(shade,s.range(broad,.28,.68,1.16,.88))
    bump=s.set(s.node('Bump'),Normal=face,Strength=s.mul(.293,coat),Height=s.add(s.mul(.41,brushed),s.mul(.59,mist)),Distance=.000133)
    deposit=s.mul(coat,.218 if take=='drySeat'else s.range(clean,0.,1.,.218 if trial else .565,1.))
    normal_mask=s.add(s.add(1.,s.mul(-1.,mask)),s.mul(mask,fade))
    return bump.outputs['Normal'],deposit,normal_mask,swaged,{'Base Color':shade,'Roughness':rough,'Metallic':.837,'Coat Weight':.012,'Coat Roughness':.47}


def die(s,uvw,chart):
    x,y,z=chart['holes'][2]
    local=s.vec('SUBTRACT',uvw,(x-.003,y-.031,z-.0005))
    axis=s.vec('MULTIPLY',local,(1./.034,1./.033,1./.009))
    a=s.range(s.vec('DISTANCE',axis,(0.,0.,0.)),1.,.52)
    return s.mul(s.mul(a,a),s.add(3.,s.mul(-2.,a)))


def spot(s,chart):
    # 座金の下の磨いた地金を、旧色の角と押し出し面の境界をまたいで接続する。
    x,y,z=chart['holes'][2]
    uvw=s.node('Attribute',attribute_name='Pillar position').outputs['Vector']
    local=s.vec('SUBTRACT',uvw,(x-.004,y-.034,z-.0005))
    axis=s.vec('MULTIPLY',local,(1./.021,1./.022,1./.011))
    dist=s.vec('DISTANCE',axis,(0.,0.,0.))
    a=s.range(dist,1.,.22)
    return s.mul(s.mul(a,a),s.add(3.,s.mul(-2.,a)))


def lip(s,bs):
    # 座金は平面研削。頭の斜めの粗い打痕と別の微細な粗さで仕上げる。
    pos=s.node('TexCoord').outputs['Object']
    satin=s.noise(pos,225.,2.,.54,.18)
    s.set(bs,Base_Color=s.mix(satin,(.139,.129,.110),(.204,.199,.181)),
          Metallic=.858,Roughness=s.range(satin,.23,.77,.485,.382))


def crown(s,bs,ix):
    xyz=s.node('TexCoord').outputs['Generated']
    turn=s.noise(s.vec('MULTIPLY',xyz,(.39,1.4,.84)),21,4,.58,.35)
    marks=s.range(turn,.214,.734)
    rgb=[[(.053,.049,.044),(.152,.143,.127)],[(.193,.178,.157),(.354,.346,.316)],
         [(.025,.024,.02),(.062,.056,.047)]][ix]
    polish=s.range(marks,0.,1.,.39,.23)
    fade=s.set(s.node('Bump'),Strength=.18,Height=turn,Distance=.000086)
    s.set(bs,Base_Color=s.mix(marks,*rgb),Normal=fade.outputs[0],Metallic=.918,
          Roughness=s.add(polish,[.068,.012,.145][ix]))
