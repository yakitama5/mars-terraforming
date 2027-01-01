"""二孔の定規を横に保ち、表裏の高度指針を同じ心棒に取り付ける。"""
import math
from mathutils import Vector

import craft as c
import stage as s


# ローカル座標の−X側。銀の象嵌の上面で、刃先の面取りの内側。
TIP=Vector((-.1426,.0,.01573))


def plate(root,name,outline,low,high,alloy,bevel):
    n=len(outline)
    vertices=[(x,y,z) for z in (low,high) for x,y in outline]
    faces=[tuple(range(n))[::-1],tuple(range(n,2*n))]
    for j in range(n):
        k=(j+1)%n
        faces.append((j,k,k+n,j+n))
    return c.mesh(name,vertices,faces,alloy,root,bevel)


def figures(face,ink):
    """鉛直を0度とする各四分円。定規の滑る帯に、鏨で刻んだ数字を象嵌する。"""
    strokes={
        '0':(((.3,.5),(.51,.41),(.59,.19),(.56,-.114),(.47,-.37),
              (.28,-.5),(.08,-.4),(.0,-.15),(.02,.134),(.118,.38),(.3,.5)),),
        '1':(((.097,.281),(.365,.5),(.25,-.49)),((.019,-.49),(.52,-.49))),
        '3':(((.0,.327),(.15,.473),(.361,.5),(.545,.398),(.525,.227),(.208,.011),
              (.409,.032),(.54,-.088),(.524,-.297),(.336,-.465),(.112,-.497),(.0,-.367)),),
        '4':(((.378,-.48),(.502,.5),(-.028,-.13),(.613,-.13)),),
        '5':(((.573,.5),(.135,.5),(.022,.043),(.252,.127),(.451,.055),(.532,-.117),
              (.476,-.351),(.304,-.491),(.094,-.49),(-.014,-.375)),),
        '6':(((.564,.5),(.325,.437),(.113,.19),(.015,-.095),(.062,-.344),(.214,-.48),
              (.413,-.46),(.532,-.276),(.524,-.065),(.39,.065),(.213,.06),(.032,-.074)),),
        '7':(((.0,.264),(.069,.49),(.584,.49),(.269,-.064),(.092,-.5)),),
        '9':(((.015,-.479),(.21,-.423),(.389,-.254),(.532,.046),(.567,.313),(.412,.461),
              (.227,.49),(.079,.385),(.016,.171),(.051,-.011),(.18,-.094),(.389,-.052),(.529,.076)),)
    }
    for j in range(24):
        theta=j*math.pi/12.
        value=str(min(j%12,12-j%12)*15)
        for pos,char in enumerate(value):
            for path in strokes[char]:
                pts=[]
                for x,y in path:
                    t=(x-.3+.85*(pos-.5*(len(value)-1)))*.00853
                    r=.12924+y*.00853
                    pts.append((r*math.sin(theta)+t*math.cos(theta),r*math.cos(theta)-t*math.sin(theta),.00668))
                c.thread("Altitude • "+value,pts,.000771,ink,face,1)


def calibrate(wheel,reverse,ink):
    # 両面とも鉛直が零、水平が90度。基準の頂点は真鍮の縁の中へ収める。
    for face in (wheel,reverse):
        figures(face,ink)
        for j in range(12):
            theta=j*math.pi/6.
            def mark(r,t):
                return (r*math.sin(theta)+t*math.cos(theta),r*math.cos(theta)-t*math.sin(theta))
            wide=.00255 if j%3==0 else .00187
            verts=[(*mark(r,t),.00698) for r,t in ((.1346,-wide),(.1346,wide),(.1388,.0))]
            c.mesh('Altitude • quadrant',verts,[(0,1,2)],ink,face)


def install(alidade,reverse,alloy,ink):
    obverse=s.obj('Altitude • front hand',parent=alidade)
    obverse.rotation_euler.z=-math.pi*.5
    silver,bs,p=s.pigment('Altitude • silver inlay',(.527,.581,.616),.805,.336)
    s.bump(silver,bs,s.noise(silver,p,1779.,3.4,.68,.34),.000034,.23)
    # 覗く側と反対の面は古色の真鍮、指が当たる読み手の面だけ銀を磨き出す。
    quiet,bs2,p2=s.pigment('Obverse • browned inlay',(.321,.209,.095),.741,.439)
    s.bump(quiet,bs2,s.noise(quiet,p2,1831.,3.4,.68,.38),.000038,.26)
    # 表側は観測孔を持つ定規の直角方向に細い台金を足す。裏側は元の台金を使う。
    for sign in (-1.,1.):
        def shape(points):
            return [(sign*x,sign*y) for x,y in points]
        arm=shape([(.013,-.00484),(.119,-.00484),(.144,0.),
                   (.119,.00484),(.013,.00484)])
        plate(obverse,"Altitude • rail",arm,.00911,.01504,alloy,.000317)
        for face,label in ((obverse,'Obverse'),(reverse,'Reverse')):
            arrow=shape([(.021,-.0026),(.121,-.0026),(.1434,.0),
                        (.121,.0026),(.021,.0026)])
            finish=quiet if face is obverse else silver
            plate(face,label+" • altitude arrow",arrow,.01502,.01573,finish,.00013)
            c.thread(label+' • sight line',[(sign*.024,.0,.01574),(sign*.1398,.0,.01574)],
                     .000318,ink,face,2)
            # 丸い打ち込みは読む側の針にだけ入れる。
            if sign<0.:
                c.rod(label+' • niello dot',(-.1259,.0,.01523),(-.1259,.0,.01586),
                      .00169,ink,face,sides=20)
    return obverse
