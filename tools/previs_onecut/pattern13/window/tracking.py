"""窓の柱から接眼まで、対象距離・仰角・画角・合焦位置を連続にする。"""
from math import sin,cos,radians
from mathutils import Vector, Quaternion
import stage as s
from clock9 import blend,smooth,ease
from optics.path import curve
from optics import barrel
from window.mount import aim,SHIFT
from bench.tracking import track_window


def ease_camera(g, knots):
    """不等間隔のHermite補間。速度の符号が逆転する点は一旦緩める。"""
    knots=list(knots)
    def through(i,j):
        a=max(0,i-1)
        b=min(len(knots)-1,i+1)
        before=knots[i][j]-knots[a][j]
        after=knots[b][j]-knots[i][j]
        if a<i<b and before*after<0:return .0
        return (knots[b][j]-knots[a][j])/(knots[b][0]-knots[a][0])
    return [curve(g,[(row[0],row[j],through(i,j)) for i,row in enumerate(knots)])
            for j in range(1,len(knots[0]))]


def turn(g,base):
    """月を見上げる横顔に寄り、瞳を合わせてから初めて右の窓枠を越える。"""
    if not 2023<g<2175:
        return base
    a=ease_camera(g,[
        (2024,1.594,-1.097,1.279,2.059,.17,1.512,34.06,7.58,1.165),
        (2027,1.697,-1.213,1.288,2.043,.154,1.492,31.47,7.2,1.25),
        (2036,2.12,-1.592,1.287,2.224,.149,1.413,19.57,6.22,1.596),
        (2046,2.208,-1.542,1.329,2.253,.139,1.405,18.82,6.77,1.582),
        (2059,2.287,-1.454,1.369,2.292,.122,1.409,18.47,7.36,1.482),
        (2076,2.416,-1.215,1.413,2.365,.119,1.431,18.28,8.19,1.241),
        (2096,2.637,-.849,1.421,2.473,.108,1.469,17.98,9.24,.965),
        (2116,2.743,-.624,1.419,2.538,.112,1.463,16.62,9.63,.785),
        (2130,2.745,-.543,1.426,2.574,.129,1.474,16.12,10.3,.724),
        # 天体を送る間は撮影機を右へ移し、加速を月の退出より先に始める。
        (2138,2.767,-.532,1.434,2.599,.144,1.477,16.22,10.41,.751),
        (2144,2.831,-.536,1.439,2.623,.151,1.477,16.72,10.5,.78),
        (2150,3.004,-.538,1.446,2.626,.111,1.474,18.85,10.3,.82),
        (2157,3.253,-.466,1.457,2.557,.083,1.473,26.81,9.38,.942),
        (2167,3.491,-.339,1.49,2.446,-.042,1.452,46.46,8.6,1.138),
        (2176,3.306,-.153,1.533,2.397,-.077,1.452,56.8,8.24,.905)])
    eye,at,lens,stop,focus=base
    mix=ease(2023.,2034.,g)*ease(2175.,2159.,g)
    return (eye.lerp(Vector(a[:3]),mix),at.lerp(Vector(a[3:6]),mix),
            blend(lens,a[6],mix),blend(stop,a[7],mix),blend(focus,a[8],mix))


def arc(g):
    if g<=2019:
        return track_window(g)
    eye,at,mm,stop,focus=track_window(2019)
    rows=[
        (2019,*eye,*at,mm,stop,focus),
        (2026,1.658,-1.155,1.466,2.044,.154,1.657,31.48,7.42,1.219),
        (2042,2.029,-1.747,1.284,1.824,.116,1.401,21.13,5.61,1.694),
        (2065,2.152,-1.72,1.337,1.904,.112,1.401,21.31,5.75,1.797),
        (2089,2.294,-1.410,1.364,1.983,.113,1.481,22.29,6.67,1.47),
        (2107,2.37,-1.205,1.419,2.077,.109,1.546,26.12,7.49,1.239),
        (2119,2.573,-1.202,1.435,2.108,.119,1.502,28.47,7.21,1.304),
        (2134,2.933,-1.089,1.453,2.054,.052,1.465,31.42,6.77,1.352),
        (2148,3.159,-.574,1.501,1.954,-.072,1.449,40.63,7.13,1.387),
        (2163,2.996,-.274,1.543,1.899,-.104,1.452,52.1,8.17,1.117),
        (2185,2.618,-.103,1.557,1.854,-.129,1.46,58.9,9.07,.713),
        (2202,2.323,-.235,1.454,1.833,-.139,1.477,61.8,8.21,.541)]
    a=ease_camera(g,rows)
    e=Vector(a[:3])+SHIFT*ease(2107.,2146.,g)
    t=Vector(a[3:6])+SHIFT*ease(2019.,2052.,g)
    t.x-=.084*ease(2019.,2046.,g)*(1.-ease(2106.,2140.,g))
    if g<2027:
        p,v,l,b,f=track_window(g)
        k=ease(2019,2027,g)
        base=(p.lerp(e,k),v.lerp(t,k),blend(l,a[6],k),blend(b,a[7],k),blend(f,a[8],k))
    else:
        base=(e,t,*a[6:])
    eye,at,lens,stop,plane=turn(g,base)
    # 柱から離れる間に少しせり上がり、頭と月の間へ夜空を残す。
    rise=.118*(ease(2019.,2025.,g)-ease(2026.,2038.,g))
    eye.z+=rise
    at.z+=rise-.021*(ease(2019.,2026.,g)-ease(2026.,2037.,g))
    return eye,at,lens,stop,plane


def establishing(g):
    base=arc(g)
    if not 2018<g<2037:
        return base
    # 入口で立ち上がる移動を前後4コマへ配り、柱を抜けるときだけ元の軌道を保つ。
    weights=(.017,.062,.125,.187,.218,.187,.125,.062,.017)
    takes=[arc(g+j-4)for j in range(9)]
    strength=ease(2018.,2023.,g)-ease(2030.,2037.,g)
    def average(i):
        values=[row[i]*w for row,w in zip(takes,weights)]
        together=sum(values[1:],values[0])
        return base[i]*(1.-strength)+together*strength
    return tuple(average(i) for i in range(5))


def close(g):
    # カメラが頬を通り抜けず、額と接眼部の横をかすめる。
    ring,_=aim(g)
    a=ease_camera(g,[
        (2178,.845,123.,.039,.069,58.5,9.12),
        (2196,.621,126.9,.054,.049,58.8,10.3),
        (2211,.547,123.8,.036,.043,59.3,11.03),
        (2223,.467,98.5,.029,.05,51.4,15.31),
        (2233,.371,72.3,.014,.041,43.8,15.54),
        (2241,.279,30.2,.008,.011,46.9,10.37),
        # 接眼部への前進をここで止めず、光軸上の軌道に重なるまで続ける。
        (2247,.201,8.51,.0065,.0,52.85,8.5),
        (2254,.121,4.4,.002,.0,47.5,8.5)])
    radius,az,up,offset,f,stop=a
    az=radians(az)
    eye=ring@Vector((-radius*sin(az),up,-radius*cos(az)))
    # 目と手が離れるとき、指先の軌道と頬を同じ画角に残して接眼部を回る。
    opening=ease(2180.,2227.,g)-ease(2229.,2248.,g)
    f*=1.-.215*opening
    # 目を一杯まで残し、口金が画面高の半分に達してから軸を中心へ運ぶ。
    follow=ease(2223.,2239.,g)-ease(2237.5,2253.,g)
    stop*=1.+1.53*follow
    target=ring@Vector((offset*.635+.0363*follow-.0368*(ease(2230.,2242.,g)-ease(2242.,2251.,g)),.014*opening+.009*follow,-offset+.037*opening))
    q=(target-eye).to_track_quat('-Z','Y')
    if g<2201:
        prev,to,lens,b,focus=establishing(g)
        hold=ease(2178.,2201.,g)
        return (prev.lerp(eye,hold),(to-prev).to_track_quat('-Z','Y').slerp(q,hold),
                blend(lens,f,hold),blend(focus,radius+.021,hold),blend(b,stop,hold))
    # 驚いた目と接眼に少し間を取り、前を横切る頬が急に大きくならないようにする。
    magnification=1.+.413*(ease(2223.,2240.,g)-ease(2239.,2266.,g))
    magnification-=.150*(ease(2222.,2236.,g)-ease(2236.5,2254.,g))
    f*=magnification
    if g>=2246:
        local,rot,mm,plane,b=barrel.movement(g)
        arrive=ease(2246.,2254.,g)
        return (eye.lerp(ring@local,arrive),q.slerp(ring.to_quaternion()@rot,arrive),
                blend(f,mm*magnification,arrive),blend(radius,plane,arrive),blend(stop,b,arrive))
    # 驚いた右眼の奥行きを実際の演技から引く。接眼側へ送る間もピントを逆走させない。
    from window.observation import performance
    cornea=performance(g,ring)[0]
    plane=(q@Vector((0.,0.,-1.))).dot(cornea-eye)
    focus=blend(radius+.021*(1.-ease(2201.,2211.,g)),plane,ease(2201.,2211.,g))
    return eye,q,f,blend(focus,radius,ease(2231.,2243.,g)),stop


def entry(g,base):
    """手前の灯からその向こうの横顔へ。小さく引きながら、月を先に空ける。"""
    if not 2011<g<2036:
        return base
    eye,at,lens,stop,plane=base
    # 立ち上がりの山を窓の直前から柱の出口へ送る。
    look=ease(2011.,2019.,g)-ease(2019.,2027.,g)
    wider=ease(2011.,2021.,g)-ease(2023.,2036.,g)
    lift=.051*look+.003*(ease(2019.,2026.,g)-ease(2026.,2034.,g))
    # この露光のカメラから見た高さを変える。絵柄を画面上でずらさない。
    ray=at-eye
    pitch=.073*look-.081*(ease(2018.,2025.,g)-ease(2025.,2036.,g))
    quat=Quaternion(Vector((ray.y,-ray.x,0.)).normalized(),pitch)
    eye.z+=lift
    return eye,eye+quat@ray,lens-9.07*wider,stop,plane


def key(cam,g):
    # 送り環へ手を掛けたら寄りを緩める。調節する指と固定された目印を一緒に見せる。
    stamp=g
    g+=10.*smooth(2150.,2177.,g)-17.2*smooth(2178.,2208.,g)+7.2*smooth(2208.,2229.,g)
    if g<2178:
        eye,focus,mm,stop,plane=entry(g,establishing(g))
        q=(focus-eye).to_track_quat('-Z','Y')
    else:
        eye,q,mm,plane,stop=close(g)
    if 2161<g<2232:
        # 調節環を回す人差し指の反対側に親指の付け根が覗くよう、横顔へ少し回り込む。
        ring=aim(g)[0]
        y=ring.to_quaternion()@Vector((0.,1.,0.))
        # 送りに入る前に親指側へ。指に合わせて回り込まず、送り戻しが読める所で待つ。
        pan=ease(2161.,2181.,g)-ease(2205.,2232.,g)
        pan+=.093*(ease(2168.,2179.,g)-ease(2179.,2196.,g))
        turn=Quaternion(y,radians(-16.7*pan))
        eye=ring.translation+turn@(eye-ring.translation)
        q=(turn@q@Vector((0.,0.,-1.))).to_track_quat('-Z','Y')
    # 親指に対して人差し指の節が巻き込むまでを少し斜めから追う。
    if 2168<stamp<2225:
        rise=ease(2168.,2189.,stamp)-ease(2193.,2223.,stamp)
        target=eye+q@Vector((0.,0.,-plane))
        dolly=Quaternion(Vector((0.,0.,1.)),radians(-9.58*rise))@Quaternion(q@Vector((1.,0.,0.)),radians(17.5*rise))
        eye=target+dolly@(eye-target)
        q=(target-eye).to_track_quat('-Z','Y')
    if cam.rotation_quaternion.dot(q)<0.:q.negate()
    cam.location=eye
    cam.rotation_quaternion=q
    # 寄り始めだけ僅かに画角を詰め、左端を一瞬だけ通る白い紙端を逃がす。
    mm*=1.+.036*(ease(2152.,2161.,stamp)-ease(2164.,2174.,stamp))
    cam.data.lens=mm
    # 筒を引き寄せたら、窓の向こうから接眼の縁へ合焦させる。
    # 寄りの途中で画角が変わっても、背後の書架のぼけ方は連続させる。
    gather=ease(2074.,2112.,stamp)-ease(2150.,2170.,stamp)
    if gather>0.:
        focus=(aim(stamp)[0].translation-eye).dot(q@Vector((0.,0.,-1.)))
        plane=blend(plane,focus,.958*gather)
        iris=1280.*mm*mm/(36.*11.8*(1000.*plane-mm))
        stop=1./blend(1./stop,1./max(1.12,iris),gather)
    cam.data.dof.focus_distance=plane
    cam.data.dof.aperture_fstop=stop
    s.camera_key(cam,stamp)
