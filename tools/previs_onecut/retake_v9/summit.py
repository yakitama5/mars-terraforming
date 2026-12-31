"""07〜08。地球側から同じ月球を撮る。光源と画角だけで夜明けを進める。"""
import math
import numpy as np

import stage as s
import bpy
from rings import indexed
from clock9 import smooth, ease, blend, INPUT, sha, check, load

R = 1737.


def material():
    m, bs, coords = s.pigment("Basalt • anorthosite")
    p = s.vec(m, "ADD", s.vec(m, "MULTIPLY", coords, (.5/R, .5/R, 0.)), (.5, .5, 0.))
    albedo = s.image(m, INPUT/"lunar.png", p, True)
    v = s.ramp(m, albedo, [(0., (.045, .053, .072)), (.08, (.085, .095, .108)),
        (.2, (.19, .195, .208)), (.42, (.35, .36, .38)), (.75, (.59, .60, .625)),
        (1., (.67, .68, .70))])
    rocks = s.noise(m, coords, 2.8, 6, .65)
    k = s.mathnode(m, 'MULTIPLY_ADD', rocks, .31, .845)
    rock = s.vec(m, "MULTIPLY", v, k)
    # 斜光では塵の凹凸が長い影を切り刻む。露岩の斜面は格子の造形を残す。
    xy = s.vec(m, "MULTIPLY", coords, (.085,.114,0.))
    radius = s.channel(m, "VectorMath",xy, operation="LENGTH",port=1)
    # 麓の古い玄武岩を少し落とし、尾根に出ている斜長岩と見分ける。
    rx = s.mathnode(m,'MULTIPLY',.263,radius)
    gain = s.ramp(m,rx,[(.013,(.826,)*3),(.079,(1.118,)*3),(.177,(.951,)*3),
                        (.381,(.837,)*3),(.68,(.89,)*3),(1.,(1.,)*3)])
    detail = s.noise(m,coords,1.28,5.,.58)
    fresh = s.ramp(m,detail,[(.19,(.537,.524,.501)),(.342,(.691,.676,.657)),
                  (.518,(1.018,.991,.972)),(.7,(1.187,1.093,.971)),(.98,(1.328,1.24,1.16))])
    rock = s.vec(m,"MULTIPLY",rock,gain)
    tint = s.ramp(m,rx,[(.046,(.786,)*3),(.183,(.547,)*3),(.34,(0.,)*3)])
    dusting = s.vec(m,"ADD",s.vec(m,"MULTIPLY",tint,s.vec(m,"SUBTRACT",fresh,(1.,1.,1.))),(1.,1.,1.))
    rock = s.vec(m,"MULTIPLY",rock,dusting)
    # 東斜面の明るい飛散物。尾根をたどれるよう地表の低い側まで続く。
    tail = s.vec(m,"SUBTRACT",coords,(13.2,-5.8,0.))
    strata = s.vec(m,"MULTIPLY",tail,(1./28.5,1./26.,0.))
    fan = s.channel(m,"VectorMath",strata,operation="LENGTH",port=1)
    dust = s.ramp(m,fan,[(.0,(1.126,)*3),(.53,(1.093,)*3),(.88,(1.011,)*3),(1.,(1.,)*3)])
    rock = s.vec(m,"MULTIPLY",rock,dust)
    # 東の高地の反射率を局所的に下げる。南北の低地・月縁には延長しない。
    offset = s.vec(m,"SUBTRACT",coords,(179.,12.,0.))
    axes = s.vec(m,"MULTIPLY",offset,(1./129.,1./214.,0.))
    distance = s.channel(m,"VectorMath",axes,operation="LENGTH",port=1)
    terrain = s.mathnode(m,"MULTIPLY_ADD",s.noise(m,coords,.019,4),.53,-.265)
    locality = s.mathnode(m,"ADD",s.mathnode(m,"MULTIPLY",distance,.817),terrain)
    ash = s.ramp(m,locality,[(0.,(.65,)*3),(.23,(.676,)*3),(.45,(.756,)*3),
                              (.694,(.878,)*3),(.923,(.982,)*3),(1.,(1.,)*3)])
    rock = s.vec(m,"MULTIPLY",rock,ash)
    # 山頂を横切る細長い斜長岩脈。引いた時も同じ頂の照り返しが残る。
    vein = s.vec(m,"SUBTRACT",coords,(-.44,1.86,0.))
    vein = s.vec(m,"MULTIPLY",vein,(1./10.18,1./9.036,0.))
    d = s.channel(m,"VectorMath",vein,operation="LENGTH",port=1)
    d = s.mathnode(m,"ADD",d,s.mathnode(m,"MULTIPLY_ADD",detail,.47,-.235))
    fresh = s.ramp(m,d,[(0.,(3.054,)*3),(.382,(2.68,)*3),(.717,(1.443,)*3),(1.,(1.,)*3)])
    # 斜長岩の露出は日向側へ。陰の斜面では周囲の玄武岩と同じ地球照を受ける。
    front=s.node(m,"SeparateXYZ")
    s.feed(m,front,0,coords)
    side=s.mathnode(m,"MULTIPLY_ADD",front.outputs["X"],.155,.738)
    blend_vein=s.ramp(m,side,[(0.,(.0,)*3),(.329,(.126,)*3),(.785,(.882,)*3),(1.,(1.,)*3)])
    fresh=s.vec(m,"ADD",s.vec(m,"MULTIPLY",blend_vein,s.vec(m,"SUBTRACT",fresh,(1.,1.,1.))),(1.,1.,1.))
    rock = s.vec(m,"MULTIPLY",rock,fresh)
    norm = s.mathnode(m,'MINIMUM',1.,s.mathnode(m,'MULTIPLY_ADD',radius,.322,.61))
    micro = s.mathnode(m,'MULTIPLY',norm,rocks)
    s.bump(m, bs, micro, .0133, .59)
    s.feed(m, bs, 'Specular IOR Level', .04)
    s.feed(m, bs, 'Roughness', .93)
    s.feed(m, bs, 'Base Color', rock)
    s.feed(m, bs, 'Emission Color', rock)
    return m, bs


def daybreak(n):
    # 角速度を連続にして、最初の光、裾、隣の峰の順に日を当てる。
    # 節点は G2011 からのコマ数、太陽高度（度）、一コマ当たりの角速度。
    keys=((-15.,-1.784,.0),(63.,-1.553,.0043),(86.,-1.371,.016),
          (99.,-1.176,.038),(105.,-.711,.134),
          (112.,.648,.138),(122.,2.07,.143),(127.,2.855,.119),(139.,3.485,.024),
          (152.,3.733,.016),(184.,4.139,.012),(246.,4.77,.0073),(278.,4.908,.0))
    if n>=keys[-1][0]:
        return keys[-1][1]
    for (a,h,v),(b,j,w) in zip(keys,keys[1:]):
        if n<=b:
            t=max(0.,(n-a)/(b-a))
            return blend(h,j,t*t*(3.-2.*t))+(b-a)*t*(1.-t)*((1.-t)*v-t*w)
    raise ValueError(n)


def view(n):
    # n=0 は G2011。角径は 07 の終盤から加速、08 の最後に V8 のカメラへつなぐ。
    i = n - 270.
    u = smooth(3., 145., n)
    drift = smooth(165., 469., n)
    pull = smooth(-6., 118., i)
    near = 1280.*R/(303.-87.*u+35.*drift)
    delta = 270.-i
    end = 229.989434 + delta*(1.1485 - .00225*delta)
    # 引き切る直前だけ対数角速度を下げる。最後の30コマも停止しない。
    rad = math.exp(blend(math.log(near), math.log(end), pull))
    # 目を接眼部に寄せる間の見かけの倍率。G2011の一枚を引き伸ばさない。
    rad *= .536+.464*smooth(-11.,0.,n)
    cx = blend(512.+15.*drift, 637.5285+.121*(i-270.), smooth(38., 239., i))
    cy = blend(360.-8.*drift, 336.27+18.3*math.tanh(.0281*delta), smooth(76., 226., i))
    # 地平線の下の光源がまず主峰を照らす。夜明けの後、約一週間を送る。
    # 白点だけで約3秒。裾が見える角度をゆっくり通過してから、影を畳む。
    # 山頂で日が昇る間もわずかに重心を送り、接近から引きへ向きを変える。
    track = smooth(115.,194.,n)*smooth(361.,219.,n)
    cx += 18.3*track
    cy -= 8.74*track
    angle = (daybreak(n)+8.994*smooth(279.,351.,n)
             + .81*ease(-4.,74.,i)+80.86*ease(77.,191.,i))
    fall = smooth(165.,255.,n)*smooth(351.,285.,n)
    energy = (27.6-2.5*fall) / (1.+3.2*max(0., math.sin(math.radians(angle))))
    # 接写から円盤が収まるまでに明るい大地が増す分だけ絞りを送る。
    energy *= 1.-.57*smooth(12., 95., i)+.48*smooth(107., 179., i)
    energy *= 1.-.245*smooth(10.,59.,i)*smooth(115.,72.,i)
    energy *= 1.-.186*smooth(29.,67.,i)*smooth(134.,91.,i)
    return cx, cy, rad, angle, energy


def talus(co):
    """東側の急斜面に露頭と礫をつくる。内側だけで完結させて大域の継ぎ目を動かさない。"""
    patch = co[0, 624:1425, 624:1425, :]
    east, north, z = patch.transpose(2, 0, 1)
    r = np.hypot(east, north)

    def fade(lo, hi, value):
        f = np.clip((value-lo)/(hi-lo), 0., 1.)
        return f*f*(3.-2.*f)

    def hill(x, y, sx, sy, bearing):
        a = (east-x) * math.cos(bearing) + (north-y) * math.sin(bearing)
        b = (north-y) * math.cos(bearing) - (east-x) * math.sin(bearing)
        return np.exp(-.5*((a/sx)**2+(b/sy)**2))

    # 主峰を間近にした時にも、光が肩の最上部から低い節理まで順に渡る。
    # 稜線を一直線にせず、後退する二つの谷に切る。
    ridge = -.257*hill(15.86, 1.27, 6.95, 4.48, -.21)
    ridge -= .171*hill(-9.6, 2.62, 4.92, 3.41, .59)
    ridge += .055*hill(9.78, 3.62, 3.94, 1.47, -.57)
    ridge += .046*hill(10.6, -2.46, 3.4, 1.64, -.17)
    ridge += .068*hill(-5.8, 2.24, 1.69, 1.44, -.34)
    ridge -= .093*hill(23.7, 5.17, 6.27, 2.39, -.34)
    rng = np.random.default_rng(1609)

    def strata(scale, twist):
        x = (east*math.cos(twist)+north*math.sin(twist))/scale
        y = (north*math.cos(twist)-east*math.sin(twist))/scale
        p, q = np.floor(x).astype(int), np.floor(y).astype(int)
        u, v = fade(0., 1., x-p), fade(0., 1., y-q)
        deck = rng.standard_normal((1024, 1024), dtype='f')
        a = deck[q, p]*(1.-u)+deck[q, p+1]*u
        b = deck[q+1, p]*(1.-u)+deck[q+1, p+1]*u
        return a*(1.-v)+b*v

    # 遠目にも同じ灰色に溶けない、小さな崖と砂礫の重なり。
    chips = .0074*strata(.63, .69)+.0047*strata(.37, -.17)+.0019*strata(.185, .08)
    fracture = np.abs(strata(1.4, .27))-.73
    fragments = chips-.013*fracture+.008*strata(2.7, -.35)
    intensity = .96+.31*strata(5.3, .43)
    rugged = fade(-3., 9., east)*fade(37., 24., r)
    # 古い噴出物を切る三本の稜線。裾に続く大きなうねりと砂礫を分ける。
    gullies = (hill(20.6, 7.6, 12.7, 2.15, .34)-.63*hill(18.,11.3,10.6,1.69,.42)
              +.74*hill(21.8,-1.6,14.3,2.61,-.12)-.74*hill(17.4,2.7,11.,1.7,.14)
              +.41*hill(18.,-9.2,15.7,2.14,-.39))
    ridge += .138*gullies*fade(4.2,15.,east)
    intensity *= 1.-.44*hill(13.6,1.48,11.4,5.8,.28)-.29*hill(21.,-9.,16.1,4.,-.31)
    z += fade(3.5, 7.36, r)*fade(49., 39., r)*(ridge+intensity*rugged*fragments)

    # 主峰を横切る光と直交する尾根。支峰ごとの肩から東へ谷筋を下ろす。
    u = -(east+3.31)*.970296-(north-.4)*.241922
    v = -(east+3.31)*.241922+(north-.4)*.970296
    def spur(along, across, sx, sy, skew):
        b = v-across
        a = u-along+skew*b
        d = .5*((a/sx)**2+(b/sy)**2)
        return np.exp(-d)
    col = -.397*spur(15.5, .32, 4.11, 2.75, -.14)
    col -= .26*spur(20.86, -6.38, 3.78, 1.77, .48)
    col -= .295*spur(20.71, -3.71, 2.87, 2.22, -.36)
    col += .278*spur(20.23, -1.29, 1.06, 1.73, .27)
    col += .41*spur(26.58, -.67, 3.1, 2.22, .22)
    col += .205*spur(27.37, .05, 1.52, 1.39, -.49)
    col += .043*spur(26.04, -1.33, 1.46, 1.39, -.49)
    col += .137*spur(26.26, 1.14, 2.93, 1.78, -.51)
    col += .199*spur(19.85, -3.14, 1.88, 1.37, .29)
    col -= .203*spur(20.59, -2.76, 1.12, 1.047, .43)
    # 左の副峰を細い二股にせず、上の尾根からなだらかに続く肩を置く。
    col += .412*spur(24.6, 2.71, 2.53, 2.31, -.44)
    col -= .467*spur(27.14, -.72, 1.88, 1.92, -.19)
    col += .183*spur(23.68, .57, 1.97, 1.29, .51)
    # 西に残る同じ峰の肩を面で受ける。影を切る針のような頂を避ける。
    col += (.233*spur(23.77, 2.07, 2.68, 2.57, -.48)
                +.148*spur(19.57, -3.67, 1.81, 2.26, .27)
                -.052*spur(25.83, 3.01, 1.35, 1.31, -.07))
    # 鞍部を下げ、西側の小峰が主峰の影を内側から切らないようにする。
    col -= .84*spur(24.17, 1.45, 3.68, 2.97, -.23)
    col -= .595*spur(19.98, -2.17, 2.59, 2.37, .13)
    col -= .195*spur(28.55, .24, 1.88, 1.53, -.71)
    col -= .534*spur(23.15, 1.81, 5.82, 4.63, -.12)
    col -= .334*spur(18.58, -3.06, 3., 2.17, -.53)
    # 採光する肩を一段残して谷へ落とす。副峰の独立した針状の光点は作らない。
    col += .367*spur(22.41, 3.57, 4.34, 2.11, -.64)
    col += .112*spur(19.36, 4.12, 3.03, 1.83, .17)
    col += 1.13*fragments+.024*strata(1.87, .31)
    z += fade(6.6, 13., u)*fade(42., 34., u)*fade(12., 6., np.abs(v))*col
    # 左上の稜から南へ降りる面。後方の小さな頭を肩に埋め、朝日の縁が連続するようにする。
    shoulder = (.262*hill(-31.42, .82, 1.72, 2.35, -.228)
                +.105*hill(-30.32, 1.08, 2.35, .87, .453)
                -.126*hill(-28.96, -.83, 1.84, 1.32, -.24))
    z += shoulder*fade(46.,38.,r)
    # 東西の段差に対して斜めに先に陽の当たる尾根を作る。
    sunrise = (.257*hill(-38.,35.,8.61,3.29,-.49)
               -.313*hill(-31.,49.,7.,4.,.87)+.214*hill(-20.,29.,9.76,4.87,.399)
               -.183*hill(-21.,38.,5.49,4.83,.813)+.39*hill(-24.,-36.,12.74,5.17,.478))
    z += sunrise*fade(52.8,43.,np.maximum(np.abs(east),np.abs(north)))
    # 露頭の形を、頂を起点に東へ下る複数の支稜で作る。直下には小さな圏谷。
    # 稜線に沿って割れた面が斜面にも続き、先端だけが光る間も形を失わない。
    marker = np.hypot(u,v)
    spread = .327*fade(.26, 3.2, marker)+.673*fade(3.89,13.6,marker)
    broken = .35*strata(3.83,.52)+.184*strata(1.81,-.62)+.072*strata(.742,.19)
    axis = (v+.083*u+.0027*u**2+broken*spread)
    wall = (.636*np.hypot(.327,axis)+.237*axis+.192*np.sin(axis*1.397)
            +spread*(.453*strata(2.743,.48)+.113*strata(1.15,-.71)))
    d = -u-wall
    crest = np.hypot(d,.43+.126*spread)
    face = .5*(d+crest)
    back = .5*(crest-d)
    w = axis+.249*np.sin(.47*face)+.23*np.sin(1.06*face)*fade(.6,3.7,face)
    widths = .327+face*.375+back*.275
    side = np.hypot(.431,w)
    outer = .5*((side-widths)+np.hypot(side-widths,.553))
    # 背面の崖を東側にそのまま下ろすと断面が一線になる。斜面の下で崖錐を拡げる。
    terrace = face*.278+back*.39+1.12
    apron = np.hypot(w,terrace)-terrace
    merge = fade(.46,4.63,face)*fade(11.,5.,side)
    depth = .141*outer+.128*np.minimum(outer,2.31)
    depth += merge*(.175*apron+.055+.009*face-depth)
    profile = (3.891-.185*face+.00257*face**2-.276*back
               -.076*side-depth)
    def scar(k,width,high,skew):
        limb = w-k*face-skew*face**2+spread*.183*np.sin(k*17.+face*2.02)
        half = width*(.45+face*.117)
        return high*np.exp(-np.square(limb/half))
    beds = scar(.26,.426,.116,-.0018)+scar(-.003,.472,.086,-.0036)
    beds += scar(-.414,.513,.114,.0068)+scar(-.146,.31,.034,-.0011)
    beds -= scar(.129,.381,.125,-.003)+scar(-.285,.451,.053,.0039)
    rise = fade(-.13,2.32,d)*fade(24.,11.,d)
    beds *= .937+.657*fade(2.,12.,face)
    # 横断する小さな岩棚と、緩やかな裾に埋まる大小の礫。
    rock = .019*strata(.767,-.26)+.012*strata(.323,.315)
    rock += .013*strata(1.31,.03)+.024*strata(2.13,.62)
    rock *= 1.-.36*fade(3.,8.,face)*fade(15.,8.,side)
    lifts = profile + rise*beds + rock*(.397+.737*spread)
    lifts += .241*gullies*fade(2.4,9.,face)
    lifts += (.11*scar(.43,.632,.883,-.003)+.072*scar(-.223,.626,.958,.003)
              -.131*scar(.31,.776,.89,.001))*fade(.51,4.,d)*fade(16.,9.,d)
    # 稜線の南側だけを一段下げ、夜明けの輪郭が丸い塊にならないようにする。
    lifts -= .26*fade(.7,4.21,-w+.23*face)*fade(14.,6.,marker)
    # 稜線の裏にも割れた面と沢筋。左に伸びる影へ小さな段差を引き継ぐ。
    gully = (v-.167*back+.239*np.sin(.78*back)+.66*broken)
    sidewall = (.24*np.exp(-np.square((gully+.134*back)/(.43+.05*back)))
                -.244*np.exp(-np.square((gully-1.21-.17*back)/(.49+.037*back)))
                +.168*np.exp(-np.square((gully+1.93+.24*back)/(.346+.112*back)))
                -.086*np.exp(-np.square((gully+1.02-.034*back)/.37)))
    lifts += (1.46*sidewall+3.39*fragments+1.45*rock)*fade(.35,2.6,back)*fade(16.,10.,back)*fade(13.,7.,np.abs(v))
    # 峰の背面は二つの鞍部を挟んで非対称に落ちる。
    lifts += (.286*hill(-7.15,2.67,3.3,1.76,.93)-.237*hill(-6.63,-1.24,2.72,1.13,.47)
            +.26*hill(-11.4,-3.55,4.79,2.24,.18)-.37*hill(-7.08,7.38,3.86,1.46,.67))*fade(.46,3.,back)
    # 南西斜面の小さな返りを向こう側の稜線に納め、主峰のすぐ下に別の白点を作らない。
    lifts += (.079*hill(-1.94,-1.52,.864,.72,.16)
              -.136*hill(-3.82,-2.17,1.02,.743,.13))
    ground = z-R
    # 旧い頂部を低くして内側を置き換え、外側では裾と既存の月面の高い側を取る。
    press = fade(15.4,4.6,np.hypot(u-.38,1.27*v))*.889
    floor = ground*(1.-press)+(.85+.101*broken)*press
    solid = .5*(floor+lifts+np.hypot(floor-lifts,.301))
    # 東の裾は三本の谷ごとに終端をずらし、旧地表へ長く延ばす。
    down = fade(3.6,13.,-u)
    span = np.hypot(u,v*1.423)
    end = span-down*(1.77*gullies+1.21*broken+.45*axis)
    limit = fade(27.+7.2*down,14.-1.54*down,end)
    z += (solid-ground)*limit
    z += fade(6.,13.,face)*fade(28.,16.,side)*fade(46.,24.,r)*(.183*gullies+.024*broken)
    # 谷筋の荒さを稜線へ滑らかにつなぐ。
    z += .577*fragments*fade(5.,12.,r)*fade(28.,19.,r)

    # 既存の地表に東の山裾をつないだ半径27〜36 km付近をほどき、
    # 低い稜線ごとに長さを変える。月面の実寸の格子点は動かさない。
    def blur(field, half):
        for axis in (0,1):
            a=np.moveaxis(field,axis,0)
            cs=np.pad(a,((half+1,half),(0,0)),mode="edge").cumsum(0,dtype="f8")
            span=half*2+1
            field=np.moveaxis((cs[span:]-cs[:-span])/span,0,axis)
        return field

    extent = fade(6.,23.,east)*fade(46.,23.,np.abs(north))
    runoff = 1.72*strata(6.5,-.34)+.673*strata(2.911,.38)
    fan = r-.528*runoff-3.3*gullies
    margin = extent*fade(14.,28.,fan)*fade(51.,35.,fan)
    surface = z-R
    fine = surface-blur(surface,5)
    apron = blur(blur(surface,26),25)
    settled = .875*(apron-surface)+.477*fine
    waves = (.226*hill(33.7,-4.8,13.5,3.46,-.197)
             -.287*hill(31.3,1.6,12.7,2.64,-.082)
             +.186*hill(27.8,7.1,14.4,2.37,.296)
             -.142*hill(35.,-11.9,14.6,2.18,-.38))
    z += margin*(settled+waves+.038*runoff+fragments)

    # 北西の影を受ける平原。山裾から続く岩と小さな礫を残し、低地にかかる古い段丘を埋める。
    loess = fade(8.,22.,-east)*fade(52.,34.,-east)*fade(19.,7.,np.abs(north-.25*east))
    clay = z-R
    z += loess*(.737*(blur(blur(clay,31),27)-blur(clay,3))-.147)
    # 東へ走る狭い岩棚を山の斜面で二つに割り、低い斜面の先を小さな崩落に沈める。
    valley=fade(4.5,13.7,east)*fade(39.,26.,east)*fade(14.,4.6,np.abs(north))
    z += valley*(-.204-.069*hill(13.21,-.75,6.32,3.52,.3)+.374*fragments
                 +.058*strata(1.68,.61)+.051*strata(3.7,-.18))
    z += fade(3.1,8.,east)*fade(28.,18.,r)*(
        -.116*hill(8.18,-.56,1.73,3.87,.56)-.143*hill(13.,3.24,2.94,1.31,-.328)
        +.111*hill(10.37,-4.42,3.1,1.52,.27)-.186*hill(18.6,-1.2,1.82,2.56,-.61))

    # 北東の台地。低い光で谷が垂直一列につながらないよう高まりを三つの肩に分ける。
    bank = co[0,224:1825,1192:1900,:]
    x,y,h = bank.transpose(2,0,1)
    use = fade(25.,46.,x)*fade(112.,87.,x)*fade(102.,71.,np.abs(y))
    bend = x-.17*y
    shallow = -.32*np.exp(-((bend-62.6)/17.9)**2)-.117*np.exp(-((bend-53.)/8.8)**2)
    channel = (.141*np.exp(-((x-38.-.71*y)/18.47)**2-((y+7.)/15.73)**2)
              +.235*np.exp(-((x-71.+.323*y)/13.71)**2-((y-27.3)/11.21)**2)
              -.216*np.exp(-((x-69.+.43*y)/21.2)**2-((y-8.2)/8.76)**2)
              +.199*np.exp(-((x-59.+.45*y)/19.3)**2-((y+34.)/11.7)**2))
    regolith = h-R
    # 沿面の大きなうねりは残し、落石に埋もれた凹地の中間スケールだけを抑える。
    low = blur(blur(regolith,26),25)
    middle = blur(regolith,4)
    spread = -.139*np.tanh((x-52.2)/6.23)
    h += use*(shallow+channel+spread+.709*(low-middle))
    h += .398*fade(20.,62.,x)*fade(101.,68.,x)*fade(104.,68.,np.abs(y))



def ejecta(surface):
    """東の高地を、接写で見える礫から引きの小クレーターまで同じ実寸で刻む。"""
    rng = np.random.default_rng(7963)
    impacts = []
    for count, low, high in ((22, 6.7, 13.), (159, 2.58, 7.1), (821, 1.04, 2.89)):
        for _ in range(count):
            x,y = rng.uniform(90.,667.),rng.uniform(-343.,288.)
            impacts.append((x,y,rng.uniform(low,high),rng.uniform(.27,.94),rng.uniform(-3.,3.)))

    def ease(a,b,v):
        f = np.clip((v-a)/(b-a),0.,1.)
        return f*f*(3.-2.*f)

    def crust(x,y):
        mass = np.zeros_like(x)
        # 同じ月面点ならどの格子でも同じ変位を返すよう、全域で波長を共有する。
        for size,amplitude,twist,table in fields:
            a,b = math.cos(twist)/size,math.sin(twist)/size
            u,v = x*a+y*b,y*a-x*b
            ix,iy = np.floor(u).astype('i'),np.floor(v).astype('i')
            fx,fy = ease(0.,1.,u-ix),ease(0.,1.,v-iy)
            ix &= 1023
            iy &= 1023
            row = table[iy,ix]*(1.-fx)+table[iy,(ix+1)&1023]*fx
            col = table[(iy+1)&1023,ix]*(1.-fx)+table[(iy+1)&1023,(ix+1)&1023]*fx
            mass += amplitude*(row+(col-row)*fy)
        return mass

    fields=[(d,h,t,rng.standard_normal((1024,1024),dtype='f')) for d,h,t in (
         (9.12,.118,-.27),(3.57,.069,.477),(1.57,.044,-.83),(.864,.0237,.283),(.474,.0112,.47))]
    for band in surface[:4]:
        y0,x0 = band[:,1024,1],band[1024,:,0]
        i,j = np.searchsorted(y0,(-538.,538.))
        k,l = np.searchsorted(x0,(39.,772.))
        x,y,z = band[i:j,k:l].transpose(2,0,1)
        mask = ease(43.,114.,x)*ease(705.,527.,x)*ease(475.,239.,np.abs(y))
        mask *= .675+.515*ease(116.,225.,x)
        # 粗い格子に入るときだけ視線方向の段丘を少し深くする。
        z += mask*crust(x,y)
        for cx,cy,r,age,t in impacts:
            box = 2.13*r
            j0,j1 = np.searchsorted(y0,(cy-box-19.,cy+box+19.))
            i0,i1 = np.searchsorted(x0,(cx-box-21.,cx+box+21.))
            area = np.s_[max(0,j0-i):max(0,j1-i),max(0,i0-k):max(0,i1-k)]
            if not x[area].size:
                continue
            dx,dy=(x[area]-cx)/r,(y[area]-cy)/r
            q=np.arctan2(dy,dx)+t
            d=np.hypot(dx,dy)*(1.+.049*np.sin(3.*q)+.027*np.sin(7.*q+t))
            wall=np.exp(-((d-.953)/.209)**2)*(1.+.257*np.sin(2.*q)+.216*np.cos(5.*q))
            floor=np.maximum(0.,1.-d*d)**1.54
            z[area]+=mask[area]*age*r**.923*(.058*wall-.273*floor)*ease(1.61,1.31,d)

    # 引きでも主峰の周りに同じ太陽からの影を持つ大小の衝突孔を残す。
    # 三段の境界では km 単位の同じ起伏を加える。
    eject = np.random.default_rng(33381)
    cluster = [(-122.,-52.,11.8,.198,2.3),(-97.,112.,9.71,.435,-1.4),
               (43.,-91.,7.6,.39,1.35), (83.,81.,8.9,.319,-1.55),
               (165.,-24.,17.1,.426,.4), (78.,-162.,14.7,.291,-2.5),
               (42.6,28.9,4.73,.36,.37), (67.3,-5.8,5.43,.427,-1.66),
               (-41.,-55.4,5.76,.278,.19), (13.31,-69.2,8.91,.25,-.87),
               (74.39,-47.21,9.1,.419,.21), (26.7,74.6,9.73,.252,-.28)]
    for count,low,high in ((32,7.,17.),(173,3.1,7.2),(539,1.56,3.87)):
        for j in range(count):
            x,y = eject.uniform(-336.,414.),eject.uniform(-286.,262.)
            r = eject.uniform(low,high)
            if math.hypot(x*.94,y)<87.+r*1.75 or (x>0. and y>0. and x<140. and y<82.):continue
            depth,twist=eject.uniform(.135,.567),eject.uniform(0.,math.tau)
            if all((x-cx)**2+(y-cy)**2>(.945*(r+rr))**2 for cx,cy,rr,*_ in cluster):
                cluster.append((x,y,r,depth,twist))
    for band in surface[:3]:
        xs,ys=band[1024,:,0],band[:,1024,1]
        for cx,cy,r,depth,angle in cluster:
            a,b=np.searchsorted(ys,[cy-2.*r,cy+2.*r])
            c,d=np.searchsorted(xs,[cx-2.*r,cx+2.*r])
            if a==b or c==d:continue
            x,y,h=band[a:b,c:d].transpose(2,0,1)
            u,v=(x-cx)/r,(y-cy)/r
            az=np.arctan2(v,u)+angle
            radius=np.hypot(u,v)*(1.+.036*np.cos(2.*az+angle)-.023*np.sin(3.*az+angle)+.009*np.sin(6.*az))
            basin=np.maximum(0.,1.-radius**2)**(1.36+.18*math.cos(angle))
            wall=np.exp(-((radius-.982)/.247)**2)*(.804+.193*np.sin(4.*az)+.21*np.cos(2.*az+angle))
            height=depth*(r**.88)*(.056*wall-.283*basin*(1.+.127*u*math.cos(angle)+.153*v*math.sin(angle)))
            h += height*ease(1.74,1.34,radius)*ease(428.,393.,np.maximum(np.abs(x),np.abs(y)))


def build(sc, draft):
    # 太陽の直射を遮る斜面にも、向かいの岩やクレーター壁を介した二次反射を届かせる。
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 2
    manifest = load(INPUT/"moon.json")
    check(sha(INPUT/"selenography.npy") == manifest["geometry"] and
          sha(INPUT/"lunar.png") == manifest["albedo"], "月球の入力")
    m, bs = material()
    xy = np.load(INPUT/"selenography.npy",mmap_mode="c")
    talus(xy)
    ejecta(xy)
    origin = tuple(map(float, xy[0, 1024, 1024]))
    highland = xy[0, 924:1125, 924:1125].reshape((-1, 3))
    summit = tuple(map(float, highland[highland[:, 2].argmax()]))
    del highland
    step = 2 if draft else 1
    co, order, start = indexed(xy[:,::step,::step])
    mesh = bpy.data.meshes.new("Moon • continuous relief")
    mesh.vertices.add(len(co))
    mesh.vertices.foreach_set('co',co.ravel())
    mesh.loops.add(len(order))
    mesh.loops.foreach_set('vertex_index', order)
    mesh.polygons.add(len(start))
    mesh.polygons.foreach_set('loop_start',start)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(start),bool))
    del xy, co, order, start
    mesh.update()
    mesh.materials.append(m)
    s.obj("Terminator • eastern ridge",mesh)
    camera = sc.camera
    camera.data.type = 'ORTHO'
    camera.data.clip_start = 10.
    camera.data.clip_end = 8000.
    camera.rotation_euler = (0., 0., 0.)
    sun = s.light("Dawn", "SUN", (1., .97, .93), 1., (10, 0, 0), (0, 0, 0), .53)
    # 低い地球照は別の平行光として与え、主峰の背後にも斜面の陰影を残す。
    earth = s.light("Earthshine", "SUN", (.91,.94,1.), .0, (-2350.,-483.,3981.), (0.,0.,0.), 5.4)
    s.world((.06, .074, .106), .005)
    sc.frame_start, sc.frame_end = -10, 540
    for f in range(-11, 542):
        x, y, radius, angle, energy = view(f-1)
        camera.location = ((640.-x)*R/radius, (y-360.)*R/radius, 4200.)
        camera.data.ortho_scale = 1280.*R/radius
        s.key(camera, f, 'location')
        s.key(camera.data, f, 'ortho_scale')
        a = math.radians(angle)
        bearing = math.radians(14.+1.29*smooth(157.,245.,f)*smooth(346.,271.,f))
        s.place(sun, (5000.*math.cos(a)*math.cos(bearing),5000.*math.cos(a)*math.sin(bearing),
                      5000.*math.sin(a)), (0., 0., 0.))
        sun.data.energy = energy
        s.key(sun, f, 'rotation_quaternion')
        s.key(sun.data, f, 'energy')
        emission = bs.inputs["Emission Strength"]
        emission.default_value = .0046+.0192*smooth(270.,336.,f)
        earth.data.energy=(.033+.421*smooth(115.,186.,f))*smooth(339.,264.,f)
        s.key(earth.data, f, "energy")
        s.key(emission, f, "default_value")
    def card(sc, f):
        x, y, radius, angle, power = view(f-1)
        return dict(geometry=manifest['geometry'], albedo=manifest['albedo'], peak=s.follow(sc, origin),
                    summit=s.follow(sc, summit), summit_km=summit, disk=[x,y,radius],
                    sun=angle, power=power, bearing=14.+1.29*smooth(157.,245.,f)*smooth(346.,271.,f))
    return lambda f: None, card
