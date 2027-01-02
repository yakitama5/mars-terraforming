"""工房の接写。透明なレンズに面光源の輪郭を直に写さず、窓と木枠を映す。"""
from mathutils import Vector

import stage as s
from clock9 import ease, smooth, blend
from bench.tracking import desk_shot
from bench.lantern import hermite


def framing(g):
    from bench.pursuit import camera
    # 手が皿に到着する前に、カメラは手元へ降りる。最後の一周で布を追い越さない。
    stamp=g
    offset=14.5*ease(1862.,1898.,g)-7.09*smooth(1898.,1926.,g)
    g+=offset*ease(1955.,1927.,g)
    # 両指へ重さが移る瞬間に回り込みを緩める。移動量はガラスが起きる間に戻す。
    g-=1.33*(ease(1953.,1961.,stamp)-ease(1961.,1976.,stamp))
    eye,target,mm,stop,focus=camera(g,baseline)
    mm*=1.+.152*(ease(1904.,1924.,stamp)-ease(1944.,1964.,stamp))
    # 頬と二つの手を蝋燭と同じ高さでいったん受けてから、皿の上へ回る。
    rest=ease(1867.,1898.,g)-ease(1909.,1938.,g)
    if rest:
        from mathutils import Quaternion
        turn=Quaternion((0.,0.,1.),-.264*rest)@Quaternion((1.,0.,0.),.228*rest)
        pivot=eye+(target-eye).normalized()*focus
        eye=pivot+turn@(eye-pivot)
        target=pivot+turn@(target-pivot)
        mm*=1.-.074*rest
    if 1883.<g<1928.:
        from mathutils import Quaternion
        # 皿へレンズを沈める瞬間を、縁の裏から浅くすくう。
        sink=ease(1883.,1911.,g)-ease(1911.,1928.,g)
        pivot=eye+(target-eye).normalized()*focus
        dolly=Quaternion((1.,0.,0.),-.149*sink)
        eye=pivot+dolly@(eye-pivot)
        target=pivot+dolly@(target-pivot)
        target=target.lerp(eye+(Vector((.009,.063,.867))-eye).normalized()*(target-eye).length,.548*sink)
        mm*=1.+.518*sink
    if 1941.<g<1975.:
        from mathutils import Quaternion
        # 握り替える瞬間は親指側から俯瞰を残し、指の奥の輪郭を見せる。
        turn=ease(1941.,1957.,g)-ease(1957.,1975.,g)
        arc=Quaternion((.0,.0,1.),-.253*turn)@Quaternion((1.,.0,.0),-.129*turn)
        pivot=eye+(target-eye).normalized()*focus
        eye=pivot+arc@(eye-pivot)
        target=pivot+arc@(target-pivot)
    if 1941.<stamp<1978.:
        # 玉の手前に人差し指、向こうに親指を残す。蝋燭は画角の外を通す。
        from mathutils import Quaternion
        fold=ease(1941.,1958.,stamp)-ease(1962.,1978.,stamp)
        sweep=Quaternion((.0,.0,1.),-.027*fold)@Quaternion((1.,.0,.0),.429*fold)
        pivot=eye+(target-eye).normalized()*focus
        eye=pivot+sweep@(eye-pivot)
        target=pivot+sweep@(target-pivot)
    return eye,target,mm,stop,focus


def baseline(g):
    from bench.pursuit import crossing
    g=crossing(g)
    eye,target,mm,stop,focus=desk_shot(g)
    # 引き際は額、研磨では握り手と布の下に出るガラスの輪郭を残す。
    wide=ease(1769.,1809.,g)-ease(1913.,1958.,g)
    sweep = ease(1864.,1920.,g)-ease(1920.,1965.,g)
    rise = smooth(1778.,1804.,g)-smooth(1804.,1833.,g)
    eye.z += .052*wide+.223*sweep
    target.z += .027*wide+.011*sweep+.084*rise
    mm *= 1.-.143*wide
    mm *= 1.-.176*(ease(1719.,1731.,g)-ease(1732.,1749.,g))
    # 早めに引き、縁を横切る加速に沿って首を振る。背景は置いたまま屈折の跳びを狭くする。
    # カメラの注視点をワールド座標で小さく送る。接写中のトリミングは行わない。
    mm*=1.-.224*(ease(1718.,1729.,g)-ease(1729.,1758.,g))
    # 接写の間に親指と示指の接点を同時に入れる。風防の反射と実像の大きさを比べられる画角。
    mm*=1.-.376*(ease(1719.,1735.,g)-ease(1746.,1772.,g))
    target.z+=.00096*(ease(1722.,1738.,g)-ease(1745.,1762.,g))
    target.x+=hermite(g,[(1715,.0,.0),(1726,-.005,.00009),(1728,-.00367,.00145),(1729,-.00179,.00274),
                         (1730,.00187,.00243),(1732,.00404,.00073),(1734,.00454,-.00039),(1746,.0,.0)])
    # 炎の直視像から屈折像へ。長い焦点距離で背景を振らず、手元だけを追う小さな横移動。
    track=hermite(g,[(1722,.0,.0),(1728,-.0012,-.000038),(1729,-.00129,.00123),
                     (1730,.00164,.00126),(1731,.00094,-.00083),(1733,.00004,-.00013),(1736,.0,.0)])
    eye.x+=track
    target.x+=track
    focus += .039*sweep+.022*(ease(1727.,1733.,g)-ease(1735.,1744.,g))
    # 大きい方が本人の見ている炎。対物の屈折で生じる虚像の奥行きへピントを送る。
    target.x-=.035*(ease(1736.,1762.,g)-ease(1775.,1792.,g))
    target.x-=.0039*(ease(1748.,1760.,g)-ease(1765.,1781.,g))
    focus+=.066*(ease(1744.,1765.,g)-ease(1775.,1791.,g))
    macro=ease(1730.,1761.,g)-ease(1779.,1806.,g)
    stop *= 1.-.363*macro
    aperture=ease(1778.,1812.,g)-ease(1902.,1926.,g)
    stop *= 1.-.316*aperture
    if 1928<g<2000:
        reach=(target-eye).length
        eye,target,focus=bench_arc(g,eye,target,focus)
        target=eye+(target-eye).normalized()*reach
        target.z+=.041*(ease(1966.,1979.,g)-ease(1993.,2000.,g))
        stop+=7.6*(ease(1952.,1973.,g)-ease(1975.,1993.,g))
        mm*=1.-.119*(ease(1932.,1962.,g)-ease(1972.,1994.,g))
    # 検品で細めた目と磨く指が同じ画面に残る高さから、手元へ寄る。
    work=ease(1911.,1940.,g)-ease(1947.,1968.,g)
    if work:
        eye.z+=.271*work
        # G1928の前後で注視点の置き方が変わる。方向を同じ距離にそろえてから
        # 皿へ振る。距離ごと内挿すると、皿の位置が一コマだけ約38画素跳ねる。
        axis=(Vector((.007,.058,.852))-eye).normalized()
        target=target.lerp(eye+axis*(target-eye).length,.826*work)
        mm*=1.+.302*work
        follow=ease(1908.,1938.,g)-ease(1948.,1973.,g)
        mm*=1.+.538*follow
        stop+=3.7*follow
        focus=blend(focus,(Vector((.016,.066,.842))-eye).length,work)
    # 斜め上を通って、皿の模様を透かす玉と対向する指の腹を見せる。
    # 焦点面の中央を軸に回るので、玉の持ち上げを画面から逃さない。
    arc=ease(1917.,1945.,g)-ease(1960.,1978.,g)
    if arc:
        from mathutils import Quaternion
        orbit=Quaternion((0.,0.,1.),-.225*arc) @ Quaternion((1.,0.,0.),-.418*arc)
        pivot=eye+(target-eye).normalized()*focus
        eye=pivot+orbit@(eye-pivot)
        target=pivot+orbit@(target-pivot)
        stop+=2.9*arc
        track=ease(1916.,1929.,g)-ease(1979.,1988.,g)
        if track:
            from bench.action import holding
            axis=(target-eye).normalized()
            disc=holding(g)[0]
            # 皿から起こす間は玉を追い、外周から管口へ視線を渡す。
            weight=.473*(ease(1952.,1967.,g)-ease(1970.,1982.,g))
            target=target.lerp(eye+(disc-eye).normalized()*(target-eye).length,weight)
            axis=(target-eye).normalized()
            focus=blend(focus,axis.dot(disc-eye)-.006,track)
            stop+=6.46*track
    # 長い鏡筒を画面の右へたどるうちに、合焦を対物から反対側の受けへ送る。
    if 1993<g<2008:
        from bench.action import TUBE_BASE
        dist=(target-eye).normalized().dot(TUBE_BASE-eye)
        handoff=ease(1993.,1999.,g)-ease(2002.,2008.,g)
        focus=blend(focus,dist,.91*handoff)
    return eye,target,mm,stop,focus


def reflected(sc,room):
    room.warm.data.color=(1.,.721,.492)
    # 予備のブランクはここでは使わない。皿から銅の下受けまで、磨いた一枚を追う。
    for item in sc.objects:
        if item.name.startswith(('Trial glass','Optical blank • rim')):
            item.hide_render=True
    for part in room.transom.children:
        if part.name.startswith('Window • honeyed wood'):
            part.hide_render=True
        if part.name.startswith("High arched"):
            mat=part.data.materials[0]
            lamp=next(n for n in mat.node_tree.nodes if n.type=='EMISSION')
            lamp.inputs['Strength'].default_value=.263
    for o in sc.objects:
        if o.type == "LIGHT" and o.data.type=="AREA":
            o.visible_transmission = False
            if o.name.startswith(("Lamplight • reader","Floor return")):
                o.visible_glossy = False
            if o.name.startswith('Floor return'):
                o.data.color=(.814,.846,1.)
                o.data.energy=3.27
            if o.name.startswith(('Shelf • wick','Top light')):
                o.data.energy*=.286
            if o.name.startswith(('Lamplight','Top light','Shelf','Floor return','Hearth')):
                o.visible_glossy=False
    rim=s.light("Arch • reflected top",'AREA',(.799,.812,1.),7.14,
                (.463,.756,1.783),(.06,.31,1.197),(.382,.53))
    rim.visible_glossy=False
    rim.visible_transmission=False
    room.kicker=rim
    # レンズ越しに見える棚へ窓からの弱い反射を返し、背表紙の明度差を残す。
    shelf=s.light("Shelves • skylight return",'AREA',(.789,.856,1.),2.371,
                  (-.578,.971,1.37),(-.395,1.834,1.024),(.639,.421))
    shelf.visible_glossy=False
    shelf.visible_transmission=False


def facial_light(room,g):
    intake = ease(1750.,1796.,g)
    room.warm.data.energy *= .719+.039*intake+.162*(ease(1781.,1808.,g)-ease(1848.,1874.,g))



def bench_arc(g,eye,target,focus):
    # 画面中心から作業台手前の鉛直面までの交点でパンを指定。
    # 向きを切り返さず、眼が開口を受け取ってから撮影機を右へ送る。
    def aim(t):
        e,p,*_ = desk_shot(t)
        return e+(p-e)*((-.24-e.y)/(p.y-e.y))
    def shift(sample,middle):
        a,b=sample(1928),sample(2000)
        return hermite(g,[(1928,a,a-sample(1927)),*middle,(2000,b,sample(2001)-b)])
    p=eye+(target-eye)*((-.24-eye.y)/(target.y-eye.y))
    influence=ease(1928.,1951.,g)
    eye.x=shift(lambda t:desk_shot(t)[0].x,
                [(1957,-.138,-.0022),(1970,-.184,-.0024),(1981,-.174,.0047),
                 (1986,-.142,.0091),(1991,-.068,.026),(1995,.101,.062)])
    x=shift(lambda t:aim(t).x,[(1951,.014,.0032),(1970,.053,.002),(1984,.099,.0041),
                               (1989,.122,.004),(1992,.136,.006),(1995,.183,.028)])
    z=shift(lambda t:aim(t).z,[(1956,.882,-.0041),(1971,.841,-.00089),
                              (1988,.807,-.0019),(1995,.791,.00038)])
    follow=p.lerp(Vector((x,-.24,z)),influence)
    from bench.action import holding, TUBE_MOUTH
    # 下受けに玉を置く間は開口に正対気味に回り、背後の紙より真鍮の内径を見せる。
    # 玉を中心にカメラと注視点を一緒に運ぶので、視差を残したまま手の中の大きさを保てる。
    from mathutils import Quaternion
    from bench.action import TUBE_AXIS
    from bench.saddle import EXTENSION
    yaw=ease(1952.,1977.,g)-ease(1984.,2000.,g)
    pivot=TUBE_MOUTH+EXTENSION*TUBE_AXIS
    align=ease(1966.,1984.,g)-ease(1987.,1999.,g)
    turn=Quaternion((0.,0.,1.),-.496*yaw-.161*align)
    eye=pivot+turn@(eye-pivot)
    follow=pivot+turn@(follow-pivot)
    # 左手の二本の指が並ぶまで円玉をやや上から見る。縁が立ってから筒先へ視点を送る。
    tip=(ease(1937.,1955.,g)-ease(1959.,1976.,g))
    cue=holding(g)[0]
    tilt=Quaternion((1.,.21,.0),-.183*tip)
    eye=cue+tilt@(eye-cue)
    follow=cue+tilt@(follow-cue)
    depth=(TUBE_MOUTH-eye).length
    change=ease(1950.,1969.,g)-ease(1986.,1999.,g)
    axis=(follow-eye).normalized()
    surface=axis.dot(holding(g)[0]-eye)
    # 手前の口金へ焦点が来る直前、ガラス面に映る窓を残す。
    follow_glass=ease(1938.,1951.,g)-ease(1986.,1998.,g)
    return eye, follow, blend(blend(focus,depth,change),surface,.912*follow_glass)
