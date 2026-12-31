"""上弦の明暗境に架空の稜線と衝突地形を造形。Blender へ投影面の km 座標を渡す。"""
import math
import cv2 as cv
import numpy as np
from clock9 import INPUT, ASSETS, sha, save, check

from register import project

RADIUS = 1737.
HEIGHT = INPUT/"ldem_64_uint.tif"
ALBEDO = INPUT/"lroc_color_16bit_srgb_16k.tif"
FIT = (61.5, 5.75, 63.75, .31875, .982)
PHOTO = ASSETS / "planets/moon.jpg"
cv.setNumThreads(1)


HALF = 1024
LEVELS = 5


def axis(level):
    # 同じ正方格子を2倍ずつ外へ。継ぎ目は1点おきに全く同じ座標を共有。
    u = np.linspace(-1.,1.,HALF*2+1,dtype="f") / 2**(LEVELS-1-level)
    if level == LEVELS-1:
        t = np.maximum(0., 2.*np.abs(u)-1.)
        u += np.sign(u)*.5*t*t*(1.-t)
    # 近接撮影に入る大クレーターを全周とも最内周（約133 m 間隔）に置く。
    # 半径方向の変換を全段で共有し、段の境目をまたぐ稜線を途切れさせない。
    return u*RADIUS*(1.+.25*ease(490.,122.,np.abs(u)*RADIUS))


def ease(a, b, x):
    t = np.clip((x-a)/(b-a), 0., 1.)
    return t*t*(3.-2.*t)


def elevation(heights,level):
    # 単位 km、+X は太陽側。円盤の中心が 07 の白点。
    rng = np.random.default_rng(9407)
    u = v = axis(level)
    w, h = len(u), len(v)
    x = u[None, :] * np.sqrt(1. - .5*(v[:, None]/RADIUS)**2)
    y = v[:, None] * np.sqrt(1. - .5*(u[None, :]/RADIUS)**2)
    r = np.hypot(x, y)

    # 古い高地と低い平原。細かいクレーターの外周をゆがめる。
    # 非等間隔の格子で溝が伸びないよう、粗い外周は km 単位で起伏を再標本化。
    def relief(scale):
        tile = rng.standard_normal((512, 512), dtype="f")
        angle = 2.39996323*math.log2(scale+.7)
        a, b = math.cos(angle)/scale,math.sin(angle)/scale
        return cv.remap(tile,a*x+b*y,a*y-b*x,cv.INTER_CUBIC,borderMode=cv.BORDER_WRAP)
    high = ease(-33., 92., x) * (.73 + .17*relief(22.))
    local = ease(225., 110., np.abs(x))*ease(139., 76., np.abs(y))
    base = (.12*relief(21.) + .052*relief(7.2) + .021*relief(2.4)
            + .009*relief(.80) + .0046*relief(.30) + .002*relief(.145))
    z = base * (.32 + .65*high) * (.96 - .77*np.exp(-r*r/260.))
    def read(src):
        return project(src,(x/RADIUS,y/RADIUS),FIT).astype("f")*.0005-10.
    fine, far = map(read,heights)
    survey = (fine-fine[h//2,w//2]+ease(320.,1150.,r)*(far-fine))*.70
    del fine, far
    field_mix = ease(62., 211., r+np.clip(.5*base*120.,-16.,16.)+.094*x-.057*y)
    z *= local
    jitter = .024*relief(3.6) + .008*relief(.59)
    wear = relief(1.9)+.44*relief(.54)
    settled = cv.GaussianBlur(wear,(0,0),.76/(u[w//2+1]-u[w//2]))
    broad = cv.GaussianBlur(jitter,(0,0),1.18/(u[w//2+1]-u[w//2]))
    # すべての凹地・縁・中央丘を同じメッシュへ焼く。照明は焼かない。
    def crater(cx, cy, radius, fresh):
        size = radius*1.85
        x0, x1 = np.searchsorted(u, [cx-size, cx+size])
        y0, y1 = np.searchsorted(v, [cy-size, cy+size])
        if x1-x0 < 3 or y1-y0 < 3:
            return
        area = np.s_[y0:y1, x0:x1]
        dx, dy = (x[area]-cx)/radius, (y[area]-cy)/radius
        # 小さな二次衝突孔は風化の段階で内壁が崩れる。古い穴の浅い縁には
        # その後の地形を通し、均一な黒い底が並ばないようにする。
        phase = cx*7.213+cy*1.365
        az = np.arctan2(dy,dx)
        angle = az+phase
        age = 1.-min(fresh*1.1,1.)
        small = float(ease(13.,3.,radius))
        maturity = fresh*((1.-small)+small*(fresh**1.52*.87+.026))
        angular = (.029*np.sin(3.*angle)+.015*np.cos(7.*az+phase)+.024*np.cos(2.*angle)
                   +.012*np.sin(11.*az-1.69*phase))
        wide = float(ease(4.3,8.,radius))
        offset = jitter[area] + wide*(broad[area]*.63-jitter[area])
        slope_wear = wear[area]+wide*(settled[area]-wear[area])
        d = np.hypot(dx,dy)*(1.+offset+angular*(.77+1.63*age+.29*small)*(1.-.61*wide))
        rim_radius = .96+.022*math.sin(phase)
        slope = .142+.23*age+.041*small
        rim = np.exp(-((d-rim_radius)/slope)**2)
        # 大径は階段状の内壁、単純な小径の断面は浅い鉢状。
        collapse = np.exp(-((np.cos(angle)-.96)**2+np.sin(angle)**2)/.246)
        terrace = np.exp(-((d-.705+.014*slope_wear+.072*wide*collapse)/(.067+.068*age))**2)
        bowl = ease(1.084,.43+.07*math.cos(phase),d)
        bowl += small*(np.maximum(0.,1.-d*d)**1.29-bowl)
        low = age+small*.116
        # 径の大きな二つの孔は外壁が沈下した側と土砂が流れた側を分ける。
        # 細かな高さをそのままリム頂部に載せると、接線方向の光で鋸歯が並ぶ。
        scar = np.exp(-((np.cos(az+.3*phase)+.99)**2+np.sin(az+.3*phase)**2)/.049)
        fracture = np.clip(.93+(.21-.16*wide)*slope_wear+(.33-.22*wide)*np.sin(5.*az+phase)
                           - wide*(.34*collapse+.19*scar),.28,1.52)
        ejecta = .011*np.maximum(0.,1.58-d)**1.26*ease(.86,1.15,d)*fracture
        ejecta += rim*(.038-.011*low)*fracture
        # 中央丘を一つの円錐にせず、短い稜線と副峰に分ける。
        ax=dx+.051*np.sin(phase)+.022*wear[area]
        ay=dy+.05*np.cos(phase)+.58*ax
        cap=.064*np.exp(-((ax/.187)**2+(ay/.102)**2))
        cap+=.038*np.exp(-(((dx+.13)/.103)**2+((dy-.17)/.145)**2))
        cap*=float(ease(6.,16.,radius))
        rough=(.0056-.0046*wide)*slope_wear
        delta=(-.173*bowl+ejecta+cap+terrace*.016*(1.-small)+
               rough*(.34*bowl+rim+.75*terrace)) * ease(1.78,1.5,d)
        floor=z[area]
        floor+=(float(np.median(floor))-floor)*(.31*bowl*maturity)
        floor+=radius**.77*maturity*delta
    # 山頂の周りだけ小さな衝突孔を重ねる。
    for q in [(138., 31., 18., .86),
              (141., -72., 7.5, .52), (43., -58., 6.2, .55),
              (135., 34., 3., .55), (153., 69., 7., .73)]:
        crater(*q)
    for n, lo, hi in [(24, 3., 7.), (139, 1., 3.6), (1950, .34, 1.28)]:
        for _ in range(n):
            px, py = rng.uniform(-175., 175.), rng.uniform(-106., 106.)
            radius = rng.uniform(lo, hi)
            if math.hypot(px, py) < 21.+radius*2:
                continue
            crater(px, py, radius, rng.uniform(.14, .83))
    # 実測断面を近景用に回転・縮尺調整。遠景の実在位置とは区別する。
    # 衝突孔の底・段々になった内壁・外壁の光の差は、陰影画像でなく起伏で作る。
    def basin(cx,cy,radius,lat,lon,reference,azimuth,scree,vertical=1.):
        size = 1.93*radius
        x0, x1 = np.searchsorted(u, [cx-size, cx+size])
        y0, y1 = np.searchsorted(v, [cy-size, cy+size])
        area = np.s_[y0:y1, x0:x1]
        dx,dy = (x[area]-cx)/radius,(y[area]-cy)/radius
        d = np.hypot(dx,dy)
        a,b = math.radians(lat),math.radians(azimuth)
        east = (dx*math.cos(b)-dy*math.sin(b))*reference/RADIUS
        north = (dy*math.cos(b)+dx*math.sin(b))*reference/RADIUS
        # 球面の接平面から、経度 -180..180、北緯90度始まりの標高に戻す。
        phi = np.arcsin((math.sin(a)+north*math.cos(a))/np.sqrt(1.+east**2+north**2))
        west = np.arctan2(east,math.cos(a)-north*math.sin(a))
        sx = (180.+lon+np.rad2deg(west))*64.-.5
        sy = (90.-np.rad2deg(phi))*64.-.5
        dem = cv.remap(heights[0],sx,sy,cv.INTER_CUBIC).astype("f")*.0005-10.
        # 外の緩い傾きだけを外し、同じ倍率で高さを縮める。堆積物の筋を残す。
        bank = (d>1.27)&(d<1.62)
        basis = np.column_stack((dx[bank],dy[bank],np.ones_like(dx[bank])))
        p,q,h0 = np.linalg.lstsq(basis,dem[bank],rcond=None)[0]
        shaped = (dem-(p*dx+q*dy+h0))*(radius/reference)
        depth = .027*ease(1.1,.6,d)*radius
        ground = z[area]
        formed = shaped-depth+.0062*wear[area]+.0026*scree[area]
        if radius==8.:
            # この縁は光と接する時間が長い。西麓の短い突起だけを落とし、
            # 稜線の一部を内側に崩して長い影に細かな繰り返しが出るのを避ける。
            crest = ease(.38,.064,np.abs(d-.988))*ease(.08,-.52,dx)
            width = .65/(u[w//2+1]-u[w//2])
            graded = cv.GaussianBlur(formed,(0,0),width)
            formed += .72*crest*(graded-formed)
            ledge = ease(.974,.808,d)*ease(.55,.719,d)
            formed += ledge*(.014*wear[area]+.008*scree[area])
            formed += crest*(.034*np.sin(4.85*dy-.89)-.053*np.exp(-((dy+.384)/.27)**2))
            # 中央丘の片側を埋める。先端の影が正三角形にならないようにする。
            formed += .09*np.exp(-((dx+.26)**2+(dy-.085)**2)/.032)
            formed += .051*np.exp(-((dx+.12)**2+(dy-.075)**2)/.022)
        if cx == -71.:
            # 北側の峰が長く投げる影を、二段の低い峰に割る。
            crest = ease(.32,.061,np.abs(d-.98))*ease(-.05,-.43,dx)
            formed += crest*(.039*np.exp(-((dy-.52)/.26)**2)-.064*np.exp(-((dy-.81)/.132)**2)
                              +.023*np.exp(-((dy-.92)/.086)**2))
            # 低い太陽に対して遠くまで影を落とすのは北西の露頭。
            # 西の裾の丘を残しつつ露頭だけを低くして、影の上辺に勾配を作る。
            spur = np.exp(-(((dx+.136)/.276)**2+((dy-1.064)/.174)**2))
            formed -= .252*spur
        worn = np.median(ground[bank])+vertical*formed
        ground += (worn-ground)*ease(1.64,1.03,d+.013*wear[area])
    # いずれも画面用の地形。Copernicus、Tycho、Eratosthenes の標高を造形の型にする。
    basin(96.,-42.,13.5,9.62,-20.08,48.035,-33.,relief(.58))
    basin(79.,49.,8.,-43.3,-11.2,42.5,141.,relief(.58))
    basin(-71.,23.,12.,14.47,-11.32,29.385,79.,wear,.365)
    # 主稜線の手前にある小さな孔。深さを抑えて西の外壁の高低を残す。
    basin(111.,15.,4.1,14.47,-11.32,29.385,33.,wear,.91)
    # 砕けた山塊。長手の異なる小丘をつなぎ、谷も頂上の手前で曲げる。
    arc = ease(0., 4., r)
    ax = x+(.58*relief(4.9)+.15*relief(1.55)+.041*relief(.57))*arc
    ay = y+(.49*relief(3.3)+.138*relief(1.08)+.036*relief(.51))*arc
    def ridge(x0, y0, along, across, turn, peak, exponent=1.64):
        u, v = ax-x0, ay-y0
        side, forward = math.sin(turn), math.cos(turn)
        d = ((u*forward+v*side)/along)**2+((v*forward-u*side)/across)**2
        return peak*np.exp(-d**(.5*exponent))
    rock = ridge(.7, -.7, 14.5, 8., -.51, .76)
    rock += ridge(.1, 0., 6.9, 4.1, -.42, 1.63, 1.33)
    rock += ridge(7.3, -7.3, 9.7, 4., -.19, .61)
    rock += ridge(4.1, 3.5, 6.1, 2.8, .91, .52)
    rock += ridge(-2.3, -8.5, 7.2, 3.57, -.79, .37)
    rock += ridge(2.6, -.4, 4.2, 1.2, -.24, .24)
    rock += ridge(1.6, -3.8, 3.4, 1.3, -1.1, .24)
    rock += ridge(10., 3.61, 6.9, 3.2, .18, .43)
    rock += ridge(16., -2.9, 9., 4.8, -.46, .22)
    rock += ridge(20., 11., 6., 4., .33, .27)
    rock += ridge(-9., 6., 10., 4.4, .27, .81)
    rock += ridge(-18., 9., 8., 4.9, .53, .61)
    rock += ridge(-10., -7., 8., 3.4, .93, .55)
    rock += ridge(-7., -11., 6., 3.4, .45, .68)
    rock += ridge(-19., -17., 11., 5.7, -.42, .49)
    rock += ridge(-36., 6., 15., 4.7, 1.17, .57)
    rock += ridge(-31., 3., 7., 2.7, .36, .46)
    rock += ridge(-14., 15., 12., 4.5, 1.19, .35)
    rock += ridge(36., -29., 17., 5.6, .51, .31)
    rock += ridge(-21., -11., 12., 6.3, -.48, .38)
    rock += ridge(-24., -6., 7., 4.7, .66, .29)
    rock += ridge(-9., -26., 11., 5.5, -.96, .37)
    rock += ridge(38., 22., 12., 4.5, .36, .27)
    rock += ridge(56., -19., 13., 6.6, 1.1, .24)
    # 西へ折れた一筋の尾根。頂点の座標と最初の孤立光は動かさない。
    rock += arc*(ridge(-4.3,1.6,6.8,1.14,-.43,.51,1.39)
                 +ridge(-8.1,3.5,5.1,.77,-.17,.32)
                 +ridge(3.8,1.6,3.8,.83,.47,.17)
                 -ridge(-4.4,-.32,4.7,1.03,-.61,.15))
    rough = (.049*relief(1.85)+.016*relief(.72)+.006*relief(.32)+.003*relief(.21))
    z += rock + np.minimum(1., rock*1.47)*rough*(.41+.59*arc)
    # 細粒の山肌を粗い標高の上に重ね、望遠から引いても境目を作らない。
    # 外周には実測域の細かい起伏を早めに混ぜる。円い境界を出さない。
    # 遠景の低解像度データに山の細い溝を重ね過ぎない。
    survey = cv.GaussianBlur(survey,(0,0),.63)
    low = cv.GaussianBlur(survey,(0,0),17.)
    detail = survey-low
    z = z*(1.-field_mix)+survey*field_mix
    z += detail*ease(43.,155.,r)*.49*(1.-field_mix)
    # 北西の斜面の二つの小丘に夜明けの影が順番に落ちる。
    z += ridge(-87.2,35.9,3.88,1.7,.51,.082)
    z += ridge(-80.9,35.5,2.17,1.95,-.73,.067)
    # LOLA の一標本より細かい斜面。望遠の右端で実測と造形の質感に段差を作らない。
    soil = .012*relief(1.79)+.0051*relief(.68)+.0023*relief(.32)
    soil_weight = field_mix*ease(87.,151.,r)*ease(435.,212.,r)
    z += soil*soil_weight
    # 経度方向の間隔が広がる一帯を、周囲の実測と同じ傾きの緩い高地にする。
    # 撮影距離を変えても残る崩落と小衝突孔は、標高の補間後に地表へ掘る。
    foothills = ease(101.,147.,x)*ease(315.,195.,x)*ease(186.,111.,np.abs(y))
    spacing = float(u[w//2+1]-u[w//2])
    hills = cv.GaussianBlur(z,(0,0),1.51/spacing)
    z += foothills*((hills-z)*.49+soil*1.46+.0094*relief(1.04)+.0057*relief(.46))
    rng = np.random.default_rng(9462)
    for n, lo, hi in [(22,2.8,5.1),(186,.94,2.65),(1623,.31,1.01)]:
        for _ in range(n):
            px,py = rng.uniform(117.,247.),rng.uniform(-142.,142.)
            radius = rng.uniform(lo,hi)
            age = rng.uniform(.4,.93)
            weight = float(ease(117.,139.,px)*ease(247.,212.,px)*ease(142.,110.,abs(py)))
            if weight>.17:
                crater(px,py,radius,age*weight)
    z *= ease(RADIUS, RADIUS*.92, r)
    # 表側だけを地球から撮影。南北を混同しないよう行を +Y 方向に並べる。
    surface = RADIUS*np.sqrt(np.maximum(0., (1.-(u[None,:]/RADIUS)**2)*(1.-(v[:,None]/RADIUS)**2)))
    return np.stack((x, y, surface+z), axis=-1)


def massif(surface,tile):
    """実測した稜線を別々に縮尺・回転し、孤峰の西に低い鞍部を設ける。"""
    patch = surface[HALF-289:HALF+290,HALF-289:HALF+290]
    x,y,z = patch.transpose(2,0,1)
    heights=z-RADIUS
    # 最初に日が当たる部分の重心を光軸に合わせる。
    x,y=x-(-0.61),y-(-0.645)
    dist=np.hypot(x,y)
    grain=(heights-cv.GaussianBlur(heights,(0,0),2.13))*ease(1.,8.,dist)
    # x0, y0 は北緯50度、西経20度始まりの 1/64 度格子での山頂。
    def mountain(x0,y0,k,twist,lift,dz,dx,dy):
        theta=math.radians(twist)
        ct,st=math.cos(theta),math.sin(theta)
        u=x-dx
        v=y-dy
        sx=x0+(ct*u-st*v)*(k*64.*180./(math.pi*RADIUS*math.cos(math.radians(50.-y0/64))))
        sy=y0-(st*u+ct*v)*(k*64.*180./(math.pi*RADIUS))
        values=cv.remap(tile,sx,sy,cv.INTER_CUBIC).astype('f')*.0005-10.
        size=(float(tile[y0,x0])*.0005-10.)+dz
        return (values+dz)*lift/size

    def bank(cx,cy,sx,sy,tilt):
        return np.exp(-((x-cx)/sx)**2 - ((y-cy+tilt*(x-cx))/sy)**2)
    def cap(u,v,r): return (u+v+np.hypot(u-v,r))*.5
    def rocky(x0,y0,zoom,rot,lift,low,dx,dy,span):
        shape=mountain(x0,y0,zoom,rot,lift,low,dx,dy)
        length=np.hypot(x-dx,y-dy)/span
        return shape*(1.-.53*ease(.46,1.,length))*ease(1.28,.37,length)
    south=rocky(1230,590,2.14,58,1.668,2.61,-6.2,-5.12,14.9)
    bench=mountain(1392,1696,2.64,123,1.23,1.86,-15.7,-1.74)
    platform=.12+.23*heights+.153*bank(12.,2.,21.,4.1,.23)
    platform+=.57*bench*ease(21.,6.,np.hypot(x+12.,y+2.2))
    platform+=.254*bank(-7.,8.8,14.,3.8,.1)
    platform-=.157*bank(-22.,-8.9,11.,2.91,-.94)
    platform+=.254*bank(-9.,-7.1,9.,2.87,.17)
    platform-=.185*bank(-19.,-2.3,12.,1.7,.74)
    platform+=.141*bank(-21.,-2.84,8.91,2.38,-1.14)
    platform+=.203*bank(-18.8,4.,7.91,2.96,.52)
    platform+=.218*bank(-13.,-7.5,11.,4.3,-.28)
    platform+=.25*bank(-10.3,2.1,9.,1.91,-.47)
    platform+=.208*bank(-15.,-1.2,7.,2.4,-.7)
    platform+=.174*bank(-24.,2.4,4.31,1.96,-.17)
    # 光が稜線を伝う東斜面。主峰と地平の間にある古い丘とつなぐ。
    platform+=.378*bank(9.,.36,15.72,4.83,-.29)
    platform+=.153*bank(17.63,-.6,12.93,5.19,.29)
    platform+=.271*bank(1.24,10.31,8.6,3.49,-.57)
    platform+=.239*bank(7.14,-7.21,10.5,5.7,.41)
    platform+=.194*bank(15.4,1.8,25.,13.7,.21)
    platform-=.099*bank(7.38,2.3,6.22,1.83,.29)
    platform+=.124*bank(6.,-.8,11.17,1.84,-.32)
    platform+=.324*bank(-15.,18.,11.,3.72,.61)
    platform+=.049*bench*ease(24.,14.,dist)
    upper,slope,ratio,contrast=3.68,0.172,1.37,0.259
    # 主峰。東側の扇状地に四本の露岩。奥の谷へ火口壁のうち一枚だけ長く伸ばす。
    # 朝日を受ける側の四面で勾配を変え、頂点の影は鞍部へ落とす。
    dx,dy=x+2.04,y-1.51
    along=.970296*dx+.241922*dy
    down=.241922*dx-.970296*dy
    edge=.31*np.sin(down*1.58+.2)+.14*np.cos(2.46*down+.36)
    ar=along+.078*down+1.57*edge*ease(.23,3.1,down)
    ar+=.28*np.sin(.92*down+.74)*ease(.4,3.1,down)
    across=down-.429*along+.148*np.sin(.92*along-.34)
    run=np.maximum(.061,ar+ratio*across)
    aspect=ar/run+.019*np.sin(.91*run+.16*down)
    ribs=np.interp(aspect,[0.,.105,.228,.345,.473,.553,.648,.772,.853,.96,1.],
                          [.04,.069,-.131,.04,-.111,.158,.043,-.073,.142,.016,-.084])
    lead=upper-slope*run*(1.-contrast*ribs)
    lead-=np.maximum(-ar,0.)*.612+np.maximum(-across,0.)*.826
    lead-=.026*run**1.43*ease(4.8,14.,run)
    lead+=.038*np.sin(run*1.64+.27*down)*ease(1.,8.,run)
    lead+=.084*bank(-2.,-5.,3.8,1.47,.69)
    lead-=.122*bank(-3.7,-1.49,2.04,1.19,-.46)
    lead+=.043*bank(.18,-1.69,4.42,.54,.98)
    # 鞍部の向こうの二つの小峰。
    north=rocky(1306,289,1.65,132,1.837,2.51,-13.42,17.26,15.74)
    sharp=lead
    softer=rocky(1306,289,1.63,36.,3.21,2.71,-1.93,-.73,18.)
    weight=.644*ease(1.57,8.77,np.hypot(dx,dy))
    lead=sharp+weight*(softer-sharp)
    lead+=.16*bank(-5.,.91,3.,1.18,.21)
    lead+=.33*bank(-3.7,3.1,4.46,1.39,-.41)
    lead+=.048*bank(-1.8,-3.4,4.46,1.21,.67)
    lead+=.018*bank(-2.,-1.2,2.1,.74,.81)
    lead-=.26*bank(-3.9,1.73,1.27,2.84,-.31)
    lead+=.34*bank(-5.4,2.1,1.47,3.1,.17)
    lead+=.24*bank(-5.1,-2.67,6.3,1.62,-.86)
    lead=cap(lead,north,.187)
    # 谷筋の上部では背の低い岩だけが照らされる。
    lead+=.055*bank(-2.41,.78,1.31,.85,-.43)
    lead+=.043*bank(.47,-.93,2.11,.31,.79)
    lead-=.062*bank(-1.07,1.28,1.41,.59,.13)
    lead+=.029*bank(1.26,.28,1.85,.42,.22)
    lead+=.092*bank(-2.9,-1.14,1.35,.87,.22)
    lead-=.079*bank(-2.2,-2.74,3.11,.53,-.41)
    lead+=.017*bank(-1.09,-2.04,3.69,.77,-.23)
    lead-=.126*bank(-.42,-3.16,3.22,.82,.24)
    lead+=.03*bank(-1.74,-1.02,1.49,.79,-.22)
    lead+=.145*bank(-2.6,.38,1.75,.46,.65)
    lead+=.146*bank(-4.61,-1.28,3.41,1.42,-.24)
    lead+=.094*(bench-cv.GaussianBlur(bench,(0,0),11.7))*ease(18.,9.,dist)
    lead+=.099*bank(-1.7,-2.37,2.1,.59,.18)
    lead+=.34*bank(-5.6,.29,4.42,1.1,-.61)
    lead+=.18*bank(-2.4,2.88,5.51,1.34,-.49)
    lead-=.113*bank(-2.46,-3.7,3.12,.51,-.73)
    lead-=.135*bank(-1.89,-1.89,1.76,.88,-.45)
    # 南端を下げて最初の光が欠けた環にならないようにする。
    lead-=.427*bank(-.49,-4.26,3.52,1.45,.19)
    lead-=.177*bank(-.9,-5.04,2.19,1.73,-.49)
    lead-=.094*bank(-1.79,-.56,.9,.79,-.43)
    lead+=.036*bank(-1.43,-.48,2.83,.64,.76)
    lead+=.17*bank(-3.47,-.73,.88,1.39,.54)
    lead+=.23*bank(-3.61,-5.21,1.72,2.58,.31)
    lead+=.164*bank(-2.17,1.5,.77,1.48,-.63)
    mound=cap(lead,south,.23)
    ridge=cap(mound,platform,.32)
    spread=ease(37.,15.,dist+ease(17.,32.,dist)*(1.14*np.sin(y*.41+.2*x)+1.18*np.sin(x*.36)))
    spread*=ease(37.1,35.8,dist)
    scatter=heights-cv.GaussianBlur(heights,(0,0),10.1)
    field=ridge+.71*grain+.36*scatter*ease(7.,19.,dist)
    z[:] = RADIUS+heights+spread*(field-heights)
    z[:] = RADIUS+outcrops(patch[...,0],patch[...,1],z-RADIUS)


def valley(x,y,z):
    # 西の谷の表面。岩脈の長さと風化の度合いに合わせて日陰の裾を崩す。
    rng=np.random.default_rng(15539)
    def bed(size,ratio,theta):
        table=rng.standard_normal((244,244),dtype='f')
        c=math.cos(theta)/size
        s=math.sin(theta)/size
        return cv.remap(table,x*c+y*s,(y*c-x*s)*ratio,cv.INTER_CUBIC,borderMode=cv.BORDER_WRAP)
    def belt(cx,cy,w,h,k):
        return np.exp(-((x-cx)/w)**2-((y-cy-k*(x-cx))/h)**2)
    amt,rough,bias,offset,tilt,weight=0.183,0.472,0.061,0.364,0.73,0.282
    west=ease(-10.,-20.,x)*ease(-76.,-58.,x)*ease(8.,-4.,y)*ease(-29.,-19.,y)
    stratum=bed(3.65,1.92,tilt)
    tooth=bed(1.49,1.42,.62)
    relief=.178*stratum+.067*tooth+.038*bed(.683,1.25,-.87)+.011*bed(.276,1.7,-.78)
    gentle=.71+.29*bed(6.4,1.1,.24)
    band=belt(-30.,-5.,16.,9.,.17)
    soft=cv.GaussianBlur(z,(0,0),8.6)
    unit=x[0,1]-x[0,0]
    i,j=np.indices(z.shape,dtype='f')
    twist=offset*band
    stretched=cv.remap(z,j+twist*(stratum+.4*tooth)/unit,i-twist*tooth*.51/unit,
                       cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
    mix=stretched+rough*band*(soft-z)
    mix-=bias*belt(-28.4,-5.1,3.87,3.9,-.57)
    mix+=amt*(.61+.51*gentle)*relief
    grit=1.+.054*stratum+.104*tooth+.042*bed(.549,1.19,.3)
    platform=belt(-41.6,-8.3,4.9,3.51,-.58)
    platform+=.81*belt(-49.4,-6.9,4.36,4.02,-.23)
    platform+=.83*belt(-36.4,-7.74,3.21,2.64,.41)
    platform+=.76*belt(-44.2,-12.56,5.17,1.61,-.37)
    platform+=.48*belt(-32.7,-4.8,5.14,1.96,-.19)
    platform+=.44*belt(-48.7,-17.,3.43,2.7,.14)
    platform+=.67*belt(-40.3,-3.1,4.13,3.45,-.11)
    platform+=.23*belt(-31.73,1.09,6.44,1.68,.52)
    mix+=weight*platform*grit
    return z+west*(mix-z)



def outcrops(a, b, z):
    """西から崩れたガレ場。数段の層にまたがる露岩と、裾を削る浅い二次衝突孔。"""
    stretch,lag,fall,weather,side,dz,dx,dy,rotation=-0.75, 0.57, 0.09, 0.82, 0.71, -0.51, -0.024, -0.286, 1
    x,y=a-dx,b-dy
    def bed(u,v,l,w,t):
        return np.exp(-((x-u)/l)**2-((y-v+t*(x-u))/w)**2)
    rng=np.random.default_rng(3678)
    def seam(x,y,size):
        table=rng.standard_normal((167,167),dtype="f")
        return cv.remap(table,x/size,y/size,cv.INTER_CUBIC,borderMode=cv.BORDER_WRAP)
    r=np.hypot(x,y)
    exposed=ease(11.6,3.,r)
    # 崩落した西側と頑丈な東側で稜線の向きが食い違う。
    west=1.29*bed(-3.,-1.17,4.63,1.12,-.24)
    west-=1.41*bed(-2.,.83,3.64,.78,.11)
    west+=.73*bed(-3.1,2.11,5.3,.83,.19)
    west-=.67*bed(-1.8,-3.21,3.8,.71,.42)
    shear=.259*seam(.58*x-.37*y,y+.13*x,1.26)+.084*seam(x,y,.598)
    grain=seam(x-.386*y,.77*y,.87)
    warp=stretch*west+lag*shear
    sw=exposed*(.52*seam(x,y,2.8)+.13*grain)
    grain2=seam(x+.213*y,y,.49)
    # 峠の向こうの尾根にも同じ向きに節理を入れる。
    adjacent=ease(13.7,4.7,np.hypot(x+14.,y-17.))
    flank=.68*seam(x,y,3.2)+.24*seam(x-.51*y,y,1.34)
    unit=a[0,1]-a[0,0]
    turn=math.radians(rotation)*ease(13.,3.,r)
    c,s=np.cos(turn),np.sin(turn)
    i,j=np.indices(x.shape,dtype='f')
    px=c*x+s*y+warp*exposed+side*adjacent*flank
    py=-s*x+c*y+sw*fall+side*adjacent*(.41*lag*shear+.25*seam(x,y,1.83))
    rolled=cv.remap(z,j+(px-a)/unit,i+(py-b)/unit,cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
    broken=.049*grain+.023*grain2+.013*seam(x,y,.32)+.0074*seam(x,y,.178)
    rolled+=weather*(.68+.24*seam(x,y,2.3))*broken*(exposed+adjacent)
    # 北東へ段階的に低くなる尾根。鞍部の立ち上がりを部分的に崩す。
    rolled+=.38*bed(.81,3.41,4.13,1.35,-.62)
    rolled+=.286*bed(-3.74,4.02,6.14,1.93,-.87)
    rolled+=.238*bed(-2.18,5.62,2.93,1.39,.05)
    rolled+=.249*bed(-1.81,4.17,3.73,.74,-.48)
    rolled+=.171*bed(-6.67,4.67,3.73,1.14,.28)
    rolled+=.17*bed(-2.46,3.17,2.11,1.88,.33)
    rolled+=.65*bed(-8.23,-3.88,2.14,1.16,-.76)
    rolled+=.71*bed(-6.32,-4.12,2.14,1.16,-.06)
    rolled+=.35*bed(-10.31,-3.78,3.04,1.72,.58)
    rolled+=.45*bed(-17.41,14.71,3.2,1.4,-.53)
    rolled+=.58*bed(-16.71,13.49,2.3,2.71,.06)
    rolled+=.49*bed(-18.7,16.89,3.6,1.4,.63)
    rolled+=.21*bed(-12.1,17.88,2.01,1.13,-.57)
    rolled-=.128*bed(-9.61,2.4,3.13,2.11,.45)
    rolled-=.297*bed(-3.01,-3.,2.4,1.71,.52)
    rolled+=.161*bed(-4.01,-1.17,2.4,1.83,.52)
    rolled-=.106*bed(-2.31,-.42,3.2,.63,-.63)
    rolled+=.085*bed(-1.08,.93,2.54,.41,-.28)
    rolled+=.104*bed(-1.08,-.68,1.35,.47,-.66)
    rolled+=.113*bed(1.08,-.39,3.6,.52,.166)
    rolled+=.224*bed(1.88,1.71,4.02,.93,-.51)
    # 月の海に続く丘の上を影が渡る。稜線・谷を途中で切らず連続させる。
    valley=ease(11.,2.,np.abs(x+18.6))*ease(22.,12.,np.abs(y-8.))
    rear=ease(-9.,-19.,x)*ease(-36.,-31.,x)*ease(-4.,8.,y)*ease(31.,18.,y)
    talus=seam(x+.47*y,.79*y,4.17)+.37*seam(x-.37*y,y,2.47)
    talus+=.23*grain+.12*grain2
    rolled+=.071*talus*valley+.072*talus*rear
    k=1.+.088*talus
    # 両方の峰の西の斜面
    rolled+=(.31*bed(-15.47,7.2,6.5,2.07,.74)+.366*bed(-23.,7.9,6.3,1.91,-.2))*k
    rolled+=.193*bed(-21.3,11.4,4.2,1.54,-.91)*k
    rolled+=.338*bed(-12.93,12.46,3.21,1.69,-.34)*k
    rolled+=.193*bed(-18.41,18.,3.7,.82,-.49)*k
    rolled+=.269*bed(-16.03,23.28,5.14,1.34,.09)*k
    rolled-=.42*bed(-14.33,13.36,3.69,1.16,.09)*k
    rolled-=.248*bed(-20.44,15.22,3.69,1.06,-.37)*k
    rolled-=.189*bed(-15.21,17.38,3.69,1.06,.68)*k
    rolled-=.193*bed(-22.2,12.9,4.25,.86,-.52)*k
    rolled-=.393*bed(-17.04,14.41,2.45,2.09,.91)*k
    rolled-=.187*bed(-17.71,17.47,2.18,2.16,.57)*k
    rolled-=.37*bed(-19.44,14.77,5.16,3.93,.26)*k
    rolled+=.13*bed(-8.61,19.83,6.24,1.56,-.41)*k
    rolled+=.365*bed(-9.54,12.11,3.46,2.42,-.6)*k
    rolled+=.182*bed(-11.74,14.32,3.7,.68,-.4)*k
    rolled+=.217*bed(-14.41,19.26,5.34,1.73,-.31)*k
    rolled+=.172*bed(-12.14,21.84,2.24,1.71,-.77)*k
    rolled+=.16*bed(-14.52,16.36,3.29,.71,-.68)*k
    rolled+=.132*bed(-13.,21.,5.41,1.37,.441)*k
    rolled+=.149*bed(-9.71,-8.5,4.83,1.85,-1.23)*k
    rolled+=.189*bed(-11.73,-6.24,4.1,1.28,-.14)*k
    rolled-=.151*bed(-3.97,-7.31,4.61,1.62,.52)*k
    rolled+=.252*bed(-15.67,-.88,4.1,1.67,.19)*k
    faults=bed(-5.61,6.01,7.3,5.3,.18)+.4*bed(-6.,-2.,5.7,5.3,-.19)
    rolled+=faults*(.123*talus+.067*grain+.029*grain2)
    rolled-=.23*bed(-6.23,-6.13,3.51,2.28,-.41)
    rolled-=.21*bed(-6.61,6.73,2.51,1.64,.46)
    rolled-=.129*bed(-6.19,3.63,4.42,1.04,-.73)
    rolled+=dz*adjacent
    weight=ease(3.7,11.,np.hypot(a+2.6,b-.618))
    rolled=z+(rolled-z)*(.063+.668*weight)
    # 主峰から東へ岩肋を扇状に広げ、間に刻んだ谷が斜光で読めるようにする。
    radial=np.hypot(a+2.8,b-.73)
    body=ease(8.,3.,radial)
    skew=(-.382*np.tanh((b-.36)*.919)+.132*np.exp(-((b-.84)/.67)**2)
          +.206*np.sin(3.18*(b-.28))+.05*grain+.039*grain2)
    displacement=skew*.76*body*ease(3.7,-1.6,a)
    rolled=cv.remap(rolled,j+displacement/unit,i,cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
    rolled+=.178*bed(-4.04,-1.72,1.84,2.71,-.59)
    t=a+2.96
    north=b-1.41
    def rib(slope,distance,width):
        # 岩肋は谷底より急峻。稜線に沿う浅い割れ目は下流側へ幅を広げる。
        tooth=(north+slope*t+.036*grain+.007*grain2)/(.41+np.maximum(.0,t)*width)
        return np.exp(-np.abs(tooth)**1.35-((t-distance)/(distance+1.31))**2)
    fan=(.177*rib(.076,3.4,.096)-.138*rib(.364,3.4,.029)
        +.072*rib(.561,3.1,.13)-.116*rib(.79,3.5,.031)
        +.096*rib(.971,1.78,.083)-.111*rib(1.41,1.62,.033))
    rolled+=ease(-.38,1.42,t)*ease(9.,4.,radial)*fan
    rolled-=.159*bed(-2.74,-.86,.45,1.87,-.212)
    rolled+=.095*bed(-3.56,-.53,.55,1.84,.427)
    rolled-=.089*bed(-4.,-1.71,.81,.48,1.23)
    rolled+=.122*bed(-2.39,-1.8,2.41,1.47,.27)-.084*bed(-.17,.317,1.66,.429,.36)
    rolled+=.096*bed(-3.36,-1.47,1.64,1.13,-.38)
    rolled-=.091*bed(-3.71,-2.74,1.11,.98,-.68)
    rolled-=.237*bed(-1.87,1.83,1.19,.561,.13)
    rolled+=.061*bed(-1.64,.83,1.63,.741,.75)
    rolled+=.047*bed(.84,-1.27,1.88,.387,.391)
    # 南へ走る支尾根の間には崩れた岩屑がたまる。
    rolled+=.28*bed(-2.18,-2.31,2.93,1.3,.3)
    rolled-=.11*bed(-2.63,-1.93,2.3,.51,.23)
    rolled+=.185*bed(1.84,-.91,1.41,1.31,-.89)
    rolled+=body*(.022*grain+.005*grain2+.003*seam(a,b,.264))
    # 北に張り出した峰を低くし、奥の連峰を主峰となだらかな鞍部でつなぐ。
    mask=ease(17.5,7.2,np.hypot(a+14.,b-16.))
    average=cv.GaussianBlur(rolled,(0,0),3.63)
    rolled+=mask*(.72*(average-rolled)-.281)
    # 緩やかな鞍部。上段の山は下の孤峰と同じ輪郭を繰り返さない。
    north=.28+.031*(12.-y)+.013*(x+13.)+.227*bed(-17.1,15.17,7.2,1.84,-.51)
    north+=.208*bed(-14.8,18.7,5.63,2.64,.73)-.136*bed(-14.61,12.31,3.8,1.35,-.61)
    north+=.016*talus+.008*grain+.003*grain2
    rolled+=.896*ease(23.6,5.2,np.hypot(a+14.,b-16.))*(north-rolled)
    # 岩峰から東にのびる扇状の尾根。枝分かれした裾の間に狭い谷を挟み、
    # 低い朝日が一度に整った面ではなく複数の向きの斜面を通るようにする。
    shoulder=ease(-3.8,1.41,a)*ease(36.7,21.5,a)*ease(20.,11.6,np.abs(b))
    terrain=.77*talus+.21*grain+.11*grain2
    banks=.76*bed(4.08,.64,7.4,2.16,-.16)
    banks+=.39*bed(9.7,2.61,8.6,1.64,-.27)
    banks+=.37*bed(16.8,4.11,7.2,1.86,.28)
    banks-=.242*bed(8.36,.27,6.7,1.17,-.37)
    banks+=.52*bed(8.7,-3.81,9.24,2.1,.28)
    banks+=.39*bed(4.31,-4.27,8.27,1.02,.67)
    banks+=.241*bed(15.97,-5.51,4.29,1.63,-.21)
    banks-=.354*bed(10.93,-1.07,4.61,1.62,-.68)
    banks+=.55*bed(5.2,6.81,7.34,2.46,-.71)
    banks+=.281*bed(11.63,9.46,5.74,1.76,-.53)
    banks-=.202*bed(5.19,4.71,6.28,1.23,-.38)
    banks+=.301*bed(16.07,-8.77,5.96,1.83,-.77)
    banks+=.291*bed(19.13,3.46,3.97,1.84,.36)
    banks+=.302*bed(24.6,1.71,4.46,1.76,-.39)
    banks-=.174*bed(22.13,7.12,7.8,1.11,-.46)
    banks+=.286*bed(29.81,-.72,6.8,4.3,.41)
    banks+=.21*bed(21.34,-1.91,5.27,1.26,.28)
    banks+=.32*bed(5.51,-11.47,5.84,2.08,.72)
    banks-=.21*bed(1.61,-7.61,4.73,1.51,.52)
    rolling=.267*seam(.87*a-.33*b,.93*b,3.79)+.12*terrain
    i,j=np.indices(banks.shape,dtype="f")
    shifted=cv.remap(banks,j+(rolling+.31*terrain)/unit,i+(.74*rolling+.287*terrain)/unit,cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
    foot=ease(2.3,7.4,radial)
    rolled+=shoulder*foot*(.356*shifted+.036*terrain+.01*grain)
    # 月の中心軸に対して斜行する小さな岩脈。頑丈な岩と崩れやすい斜面が交互に続く。
    ridges=(.93*bed(-9.1,-2.81,4.23,2.01,-.4)+.43*bed(-7.94,-2.82,2.43,1.37,.13)
           +.42*bed(-9.36,-3.33,3.86,.92,.63)+.51*bed(-14.6,-2.46,3.5,2.7,.29)
           +.47*bed(-9.34,.44,3.27,2.91,-.64)+.24*bed(-8.7,2.93,4.7,1.23,.26)
           +.57*bed(-14.77,1.64,5.44,3.74,-.81)+.29*bed(-12.4,3.61,3.67,2.1,.47))
    ridges+=.58*bed(-4.47,2.8,5.4,1.91,-.19)+.23*bed(-4.88,3.41,4.04,1.21,.48)
    ridges-=.21*bed(-5.79,4.73,4.86,1.12,.31)+.178*bed(-11.01,-.679,3.56,.94,-.46)
    ridges+=.42*bed(-19.84,-4.81,4.68,3.76,.53)+.18*bed(-19.17,-4.14,4.38,1.79,.17)
    ridges=1.259*cv.remap(ridges,j+.213*terrain/unit,i+.168*terrain/unit,cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
    ridges+=.022*terrain+.013*grain+.005*grain2
    ridges*=ease(-30.,-24.,a)*ease(9.7,5.53,np.abs(b))*ease(-2.61,-6.,a)
    total=ridges+rolled
    compressed=2.71+.047*terrain+.046*grain
    rolled+=ridges-.5*(total-compressed+np.hypot(total-compressed,.147))*ease(1.47,2.56,total)*ease(-3.7,-6.1,a)
    # 東の下り。途切れた細い岩脈と、淵にたまった低い段丘。
    branch=(.231*bed(2.78,1.36,4.51,.847,-.37)-.18*bed(6.74,1.02,6.56,.917,-.359)
           +.23*bed(10.37,1.34,5.93,1.146,.058)+.171*bed(6.23,-.39,5.68,.751,-.139)
           -.238*bed(5.18,-2.18,5.69,.792,.231)-.16*bed(9.7,6.23,6.19,.866,-.317)
           +.21*bed(3.37,-4.11,4.27,1.76,.432))
    rolled+=ease(.16,4.1,radial)*branch*(.604+.211*terrain)
    slope=ease(19.6,3.4,np.hypot(a+.26,b))
    i,j=np.indices(rolled.shape,dtype="f")
    rolled=cv.remap(rolled,j-.059*a*slope/unit,i-.132*b*slope/unit,cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
    # 古い斜面を一旦なだらかにし、頂から崩れ落ちた岩塊と長い段丘を刻む。
    side=ease(38.,23.,np.hypot(a,b))*ease(-.6,11.,a)
    low=cv.GaussianBlur(rolled,(0,0),8.63)
    soft=.81*seam(x-.481*y,y+.29*x,2.95)+.37*seam(x+.418*y,y-.49*x,1.235)
    north=y-.43*soft-.147*terrain+.22*x
    striae=.019*seam(.36*x-.39*y,north,1.02)+.0091*seam(x,north+.28*x,.714)
    striae+=.18*bed(10.6,4.31,9.3,1.89,-.294)*(.81+.29*soft)
    striae-=.23*bed(9.2,2.1,7.71,1.683,-.41)*(.68+.19*soft)
    striae+=.187*bed(12.6,.94,8.2,.908,.093)*(.77+.21*soft)
    striae-=.174*bed(4.41,-4.1,5.7,1.151,.36)*(.74+.24*soft)
    striae+=.226*bed(6.3,-6.1,9.87,1.77,.28)*(.81+.096*soft)
    rolled+=side*(.959*(low-rolled)+striae)
    jag=ease(13.3,5.08,radial)
    i,j=np.indices(rolled.shape,dtype='f')
    rolled=cv.remap(rolled,j+.106*jag*soft/unit,i+.085*jag*(terrain+.34*soft)/unit,cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
    rolled+=jag*(.038*seam(.74*x-.35*y,y+.28*x,.64)+.016*seam(x,y,.273))
    return z+ease(36.4,27.,np.hypot(a,b))*(rolled-z)


def regolith(surface):
    """山腹から遠景へ粒径を保つ。影の境に来る西側も同じ地形を最後まで使う。"""
    x,y,z = surface.transpose(2,0,1)
    r = np.hypot(x,y)
    edge = np.maximum(np.abs(x),np.abs(y))
    rng = np.random.default_rng(2711)

    def scatter(scale):
        tile = rng.standard_normal((381,381),dtype="f")
        angle = scale*6.18
        a, b = math.cos(angle)/scale, math.sin(angle)/scale
        return cv.remap(tile,a*x+b*y,a*y-b*x,cv.INTER_CUBIC,borderMode=cv.BORDER_WRAP)

    # 砂礫の高さと粒径を同時に変え、遠景の低い丘だけ滑らかに見えるのを避ける。
    blanket = .97+.18*scatter(6.34)+.11*scatter(2.55)
    texture = (.0117*scatter(1.84)+.0056*scatter(.79)
               +.0035*scatter(.37)+.00168*scatter(.175))
    cap = ease(7.,18.,r)*ease(135.1,119.,edge)
    z += blanket*texture*cap*(.49+.51*ease(26.,41.,r))
    # 浅い谷の上の起伏に沿って朝日が上弦側から届く。
    # 西縁まで続くなだらかな高地と、北の孔の下を通る二段の尾根。
    use=ease(16.,48.,x)*ease(119.,82.,x)*ease(111.,57.,np.abs(y))
    dx=x-.17*y+1.9*scatter(7.1)+.64*scatter(2.4)
    belt=.403*np.exp(-((dx-64.)/17.1)**2)
    belt+=.115*np.exp(-((dx-52.)/7.7)**2)+.047*scatter(3.47)+.018*scatter(1.74)
    belt+=.117*scatter(8.4)+.0086*scatter(.84)
    # 右奥に広い高地。東向きの斜面は先に明るくなり、手前の裾はまだ影に残る。
    axis=.991894*x+.127065*y
    near=axis*.03298
    rise=.5*(near+2.15-np.hypot(near-2.15,.188))
    hill=rise*ease(-18.,4.,axis)*ease(134.,75.,x)*ease(132.,83.,np.abs(y))
    z+=use*belt+hill
    z+=.18*np.exp(-((x-54.)/11.)**2-((y-45.+.3*(x-54.))/4.7)**2)
    z+=.23*np.exp(-((x-64.)/5.)**2-((y-40.-.71*(x-64.))/2.5)**2)
    # 日の差す高地には粗い岩屑、低地のところどころには月の海の滑らかな平地。
    east=ease(64.,122.,x)*ease(135.,124.,x)*ease(131.,96.,np.abs(y))
    z+=east*(.022*scatter(2.64)+.0093*scatter(.83)+.0082*scatter(.49)+.0037*scatter(.23))
    blocks=(.45+.204*scatter(9.31)+.088*scatter(4.29))
    cap=ease(135.,122.,edge)*ease(24.,53.,r)*ease(91.,71.,x)
    z+=(cv.GaussianBlur(z,(0,0),2.77)-z)*cap*ease(.14,.71,blocks)*.24
    # 西麓の谷を横断する二列の低い段丘。太陽の角度に応じて長い影が斜面を渡る。
    block=np.s_[HALF-281:HALF+76, HALF-762:HALF-97]
    bx,by=x[block],y[block]
    main_rng=rng
    rng=np.random.default_rng(5298)
    grit=(.78+.25*scatter(4.21)[block]+.147*scatter(1.37)[block]+.051*scatter(.61)[block])
    def terrace(cx,cy,width,depth,angle,top):
        distance=((bx-cx+angle*(by-cy))/width)**2+((by-cy)/depth)**2
        return top*np.maximum(0.,1.-distance*.124)**7*grit
    west=terrace(-68.2,-14.4,3.4,12.,-.61,.86)
    west+=terrace(-65.4,-9.3,2.3,6.7,-.87,.31)
    west+=terrace(-75.3,-19.8,1.68,5.6,-.85,.44)
    west+=terrace(-54.7,-17.,3.72,8.71,.57,.72)
    west+=terrace(-46.4,-12.2,2.31,4.21,.79,.52)
    west+=terrace(-42.1,-15.3,2.14,5.46,.86,.46)
    west+=terrace(-36.3,-6.4,1.76,5.24,-.55,.73)
    west+=terrace(-33.1,-4.7,1.19,3.12,-.21,.364)
    west+=terrace(-31.8,-10.3,1.67,4.77,-.31,.43)
    weight=ease(-99.,-89.,bx)*ease(-13.,-23.,bx)*ease(-36.,-27.,by)*ease(9.,2.,by)
    z[block]+=west*weight*.221
    # 主峰の影の中にある二つの岩峰。斜面が東を向く順番で光が届く。
    summit_x,summit_y = -3.31,.4
    u = -(bx-summit_x)*.970296-(by-summit_y)*.241922
    v = -(bx-summit_x)*.241922+(by-summit_y)*.970296
    grit = cv.GaussianBlur(grit,(0,0),1.41)
    def spur(horizontal,vertical,height,tilt,slender):
        h=u-horizontal
        q=(v-vertical+tilt*h)*slender
        d=np.sqrt(.367+(.762*h)**2+(q+.22*(grit-.67))**2)
        # 鞍部には薄く砂が積もり、片側だけに崩れた扇が伸びる。
        return (height+.299-.488*d-.016*h+(.046+.162*ease(.25,3.5,d))*(grit-.81)
                +.062*np.sin(1.8*q+.84*h+.12)*ease(.21,2.4,d))
    def ridge(m,n):
        return (m+n+np.hypot(m-n,.21))*.5
    # 二つの支峰。下段の小さな岩柱と上段の二つの斜面に順に朝日が届く。
    satellite=spur(25.7,.91,1.437,-.39,.847)
    satellite=ridge(satellite,spur(27.42,1.61,1.265,.601,.697))
    satellite=ridge(satellite,spur(26.33,-.66,1.391,.29,.76))
    satellite=ridge(satellite,spur(20.18,-2.316,1.99,.31,.751))
    satellite=ridge(satellite,spur(22.33,-2.47,1.58,-.89,.634))
    satellite=ridge(satellite,spur(19.77,-1.658,1.51,-.44,.682))
    land=z[block]-RADIUS
    land-=.82*ease(12.,4.,np.hypot(u-21.,v+1.))*ease(-6.,-2.,v)
    land+=.449*ease(6.,2.,np.hypot(u-16.53,v+2.83))
    land+=.39*ease(6.2,1.7,np.hypot(u-22.2,v+.13))
    land+=.46*ease(7.,1.,np.hypot(u-17.,v-.41))
    z[block]+=weight*(ridge(satellite-.129+.126*(grit-.71),land)-z[block]+RADIUS)
    q=np.s_[HALF-280:HALF+205,HALF-675:HALF+100]
    z[q]=RADIUS+valley(x[q],y[q],z[q]-RADIUS)
    rng=main_rng
    # 中央三つの衝突孔の周囲。後から降った二次衝突孔を帯にする。
    for cx,cy,radius in [(96.,-42.,13.5),(79.,49.,8.),(-71.,23.,12.)]:
        for count,small,large in [(14,.78,2.),(65,.28,.94),(168,.21,.49)]:
            for _ in range(count):
                angle = rng.uniform(-math.pi,math.pi)
                run = rng.uniform(.97,2.49)*radius
                px,py = cx+run*math.cos(angle),cy+run*math.sin(angle)
                rad = rng.uniform(small,large)
                age = rng.uniform(.14,.91)
                if abs(px)+rad*2. > 130 or abs(py)+rad*2. > 130:
                    continue
                unit = float(x[HALF,HALF+1])
                i,j = HALF+round(py/unit),HALF+round(px/unit)
                b = 3+math.ceil(rad*1.8/unit)
                q = np.s_[i-b:i+b+1,j-b:j+b+1]
                d = np.hypot((x[q]-px)*rng.uniform(.87,1.08),y[q]-py)/rad
                d *= .91+.091*blanket[q]+.02*texture[q]*56.
                wall = np.exp(-((d-.978)/(.142+.094*age))**2)
                pit = np.maximum(0.,1.-d*d)**1.11
                age*=.22+.78*ease(.46,.04,blocks[i,j])
                if cx<0. and (py-22.)*.4+px<-76.:
                    age*=.46
                z[q] += age*rad*(.049*wall-.169*pit)*ease(1.7,1.42,d)


def highland(surface):
    """朝日を受ける外側の高地。共有頂点には標高から独立した同じ起伏を与える。"""
    points = surface[:,HALF:]
    x,y,z = points.transpose(2,0,1)
    rng = np.random.default_rng(9437)
    def noise(size):
        table=rng.standard_normal((341,341),dtype="f")
        a,b=math.cos(7.4*size)/size,math.sin(7.4*size)/size
        return cv.remap(table,x*a+y*b,y*a-x*b,cv.INTER_CUBIC,borderMode=cv.BORDER_WRAP)
    blocks=.487+.22*noise(14.7)+.118*noise(4.7)
    shape=.0184*noise(1.84)+.0109*noise(.861)+.00786*noise(.44)+.0032*noise(.26)
    undulate=1.+.23*noise(7.13)+.23*noise(2.32)
    weight=ease(95.,139.,x)*ease(253.,230.,x)*ease(235.,116.,np.abs(y))
    # 日照の強い斜面に小さな衝突孔を追加する。内壁を明るくする側は実際の光源で決まる。
    delta=shape*undulate+(.089*noise(6.22)+.052*noise(2.96))*ease(.26,.82,blocks)
    unit_x = points[HALF,:,0]
    unit_y = points[:,0,1]
    for n,lo,hi in [(15,2.68,5.7),(116,1.07,2.52),(426,.46,1.36)]:
        for _ in range(n):
            cx,cy=rng.uniform(96.,237.),rng.uniform(-127.,116.)
            radius=rng.uniform(lo,hi)
            size=radius*1.93
            age=rng.uniform(.19,.78)
            offset=rng.uniform(0.,math.tau)
            i,j=np.searchsorted(unit_y,(cy-size,cy+size))
            k,l=np.searchsorted(unit_x,(cx-size,cx+size))
            if j==i or k==l:
                continue
            area=np.s_[i:j,k:l]
            dx=(x[area]-cx)/radius
            dy=(y[area]-cy)/radius
            theta=np.arctan2(dy,dx)+offset
            d=np.hypot(dx,dy)*(1.+.042*np.sin(theta*3.)+.023*np.cos(7.*theta)
                    +.037*(undulate[area]-1.))
            rim=np.exp(-((d-.976)/(.182+.072*(1.-age)))**2)
            scarp=1.+.267*np.sin(theta)+.209*np.sin(3.*theta+offset)
            pit=np.maximum(.0,1.-d*d)**1.34
            age *= .52+.48*ease(.91,.21,blocks[area])
            delta[area]+=radius**.86*age*(.054*rim*scarp-.209*pit)*ease(1.63,1.4,d)
    # 引き始めの東端は粗い標高格子に入る。岩屑と段の細部を同じ実寸で足す。
    scree=.022*noise(1.38)+.0147*noise(.69)+.0115*noise(.445)+.0041*noise(.264)
    delta+=ease(128.,182.,x)*(.83+.1*noise(13.1)+.24*noise(5.26))*scree
    z+=delta*weight


def rays(reflectance):
    # 低地のLROCの明暗を小さな山・孔に合わせて圧縮する。影は焼き込まない。
    n = len(reflectance)
    step = 2.*RADIUS/n
    w = round(257./step)
    a = reflectance[n//2-w:n//2+w,n//2-w:n//2+w]
    s = (np.arange(-w,w,dtype="f")+.5)*step
    x,y = np.meshgrid(s,-s)
    r = np.hypot(x,y)
    rng = np.random.default_rng(2109)
    def mottled(size):
        src = rng.standard_normal((521,521),dtype="f")
        return cv.remap(src,x/size,y/size,cv.INTER_CUBIC,borderMode=cv.BORDER_WRAP)
    soft = .74*ease(220.,74.,r)
    worn = .418+.028*mottled(7.2)+.023*mottled(2.5)+.018*mottled(.99)
    a += (worn-a)*soft
    for cx,cy,radius in [(96.,-42.,13.5),(79.,49.,8.),(-71.,23.,12.)]:
        dx,dy = (x-cx)/radius,(y-cy)/radius
        distance = np.hypot(dx,dy)
        phase = np.arctan2(dy,dx)+.023*mottled(3.43)
        streak = .53+.051*mottled(1.64)
        for freq,amp in [(15,.19),(39,.113),(67,.078),(116,.048)]:
            lut = rng.standard_normal((1,freq),dtype="f")
            streak += amp*cv.remap(lut,phase*(freq/(2.*math.pi)),np.zeros_like(x),
                                   cv.INTER_CUBIC,borderMode=cv.BORDER_WRAP)
        plume = ease(.74,1.01,distance)*ease(3.21,1.06,distance)
        # 西の浅い古い孔は放射状の明るい堆積物が少ない。
        age = .36 if cx<0. else 1.
        a += plume*np.maximum(0.,streak)*(.134*age)
        a += (.054*age)*ease(.85,.63,distance)


def silver():
    check(sha(PHOTO) == "1318334a5089fb186d39996f60677b5f5b42cde74158ceff97b3e2283bfd41d4", "月の素材")
    # v3/moonlight.py の球の表側。同じ NASA 写真から円盤の濃淡を採る。
    src = cv.imread(str(PHOTO), cv.IMREAD_GRAYSCALE)
    h, w = src.shape
    v, u = np.mgrid[-1:1:2048j, -1:1:2048j].astype("f")
    scale = (1.-.0481*np.sqrt(np.maximum(0., 1.-u*u-v*v)))
    px = (.146+.769*(.5+.5*u*scale))*w-.5
    py = (1.-.111-.769*(.5-.5*v*scale))*h-.5
    raw = cv.remap(src, px, py, cv.INTER_CUBIC)
    gray = np.clip((((raw.astype("f")/255+.055)/1.055)**2.4-.141)/.688, 0., 1.)
    return gray


def reflectance():
    # V8 の低周波の模様を残し、寄りには標高と同じ緯度経度の LROC を使う。
    check(sha(ALBEDO)=="b98fdc430a210018dbeb0da708af186b8e55bfe70d0275f1e901d92837999746","LRO LROC")
    src = cv.imread(str(ALBEDO),cv.IMREAD_ANYDEPTH|cv.IMREAD_GRAYSCALE)
    check(src.shape==(8192,16384) and src.dtype==np.uint16,"LROC の形式")
    width = 6144
    v8 = cv.resize(silver(),(width,width),interpolation=cv.INTER_CUBIC)
    coords = (np.arange(width,dtype="f")+.5)*(2./width)-1.
    for row in range(0,width,256):
        band = np.s_[row:row+256]
        x,y = np.meshgrid(coords,-coords[band])
        tone = project(src,(x,y),FIT).astype("f")/65535.
        tone = np.clip((tone-.46)*1.96,.025,1.)
        weight = .95-.62*ease(.12,.88,np.hypot(x,y))
        v8[band] += weight*(tone-v8[band])
    rays(v8)
    return np.clip(v8,0.,1.)


def stitch(surfaces):
    # まず粗い段を確定してから内側へ。細い段の外周に近づくにつれ高周波だけを
    # 落とし、隣の段が共有する頂点の標高を厳密に一致させる。
    m = HALF//2
    d = np.abs(np.arange(-HALF,HALF+1,dtype='f'))
    edge = np.maximum(d[None,:],d[:,None])
    outer_weight = ease(HALF-113.,HALF-2.,edge)
    for i in reversed(range(len(surfaces)-1)):
        inner = surfaces[i]
        outer = surfaces[i+1][m:3*m+1,m:3*m+1]
        z = outer[:,:,2]
        # 間の点は補間する。偶数点は元の標高を使用する。
        h = np.empty_like(inner[:,:,2])
        h[::2,::2] = z
        h[1::2,::2] = .5*(z[1:]+z[:-1])
        h[:,1::2] = .5*(h[:,::2][:,1:]+h[:,::2][:,:-1])
        xy = inner[::2,::2,:2]
        check(np.allclose(xy,outer[:,:,:2],atol=.0003),"格子の配置")
        delta = h-inner[:,:,2]
        error = float(np.max(np.abs(delta[edge==HALF])))
        print("段",i,"補間前の外周の高低差 km",error,flush=True)
        check(error<1.1,"段の元データ")
        inner[:,:,2] += outer_weight*delta


def main():
    INPUT.mkdir(exist_ok=True, parents=True)
    check(sha(HEIGHT) == "0f40bce8b42864deddb6943a38474879e691d5b20647aa5e54c2612b23106499", "LRO LOLA")
    dem = cv.imread(str(HEIGHT),cv.IMREAD_UNCHANGED)
    check(dem.shape == (11520,23040) and dem.dtype == np.uint16,"月面の標高形式")
    def down(step):
        if step==1:
            return cv.GaussianBlur(dem,(0,0),.84)
        return cv.GaussianBlur(cv.resize(dem,None,fx=1/step,fy=1/step,interpolation=cv.INTER_AREA),(0,0),.8)
    heights = (down(1),down(4))
    del dem
    for level in range(LEVELS):
        check(np.min(np.diff(axis(level)))>0., "標高軸の逆転")
    surf = [elevation(heights,level) for level in range(LEVELS)]
    outer = surf[-1]
    check(abs(np.hypot(outer[:,:,0],outer[:,:,1]).max()-RADIUS)<.001,"月の外周")
    stitch(surf)
    massif(surf[0],heights[0][40*64:86*64,160*64:200*64])
    regolith(surf[0])
    for region in surf[:2]:
        highland(region)
    for inner,outer in zip(surf,surf[1:]):
        m = HALF//2
        rim = outer[m:3*m+1,m:3*m+1]
        check(np.allclose(rim[::HALF],inner[::2*HALF,::2],atol=.0005,rtol=0.) and
              np.allclose(rim[:,::HALF],inner[::2,::2*HALF],atol=.0005,rtol=0.),"月の継ぎ目")
    np.save(INPUT/"selenography.npy", surf)
    cv.imwrite(str(INPUT/"silver.png"),np.rint(silver()*65535).astype("uint16"))
    cv.imwrite(str(INPUT/"lunar.png"),np.rint(reflectance()*65535).astype("uint16"))
    save(INPUT/"moon.json", dict(moon=sha(PHOTO), heights=sha(HEIGHT), projection=FIT, geometry=sha(INPUT/"selenography.npy"),
         dimensions=[len(surf),*surf[0].shape], peak_km=float(surf[0][HALF,HALF,2]-RADIUS),
         lroc=sha(ALBEDO),albedo=sha(INPUT/"lunar.png")))
    print((INPUT/"moon.json").read_text())


if __name__ == "__main__":
    main()
