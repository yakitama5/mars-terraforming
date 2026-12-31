"""05 の墨と紙。写真や絵コンテを貼らず、二晩の観測図を線・点・濃淡で描く。"""
import math

import cv2 as cv
import numpy as np

from clock9 import INPUT, save, sha

# 紙の実寸と測点は同じまま、接写と4Kを見込んで縦横3倍の密度で描く。
DENSITY = 3
W, H = 4320*DENSITY, 2560*DENSITY
PX = 12500*DENSITY
FIRST = (.10248, -.002)
PEAK = (-.063, .003)


def grain(rng, width, height, dx, dy=None):
    a = rng.standard_normal((max(1, round(height / (dy or dx))), max(1, round(width / dx))), "f")
    return cv.resize(a, (width, height), interpolation=cv.INTER_CUBIC)


def fade(a, b, f):
    t = np.clip((f-a)/(b-a), 0., 1.)
    return t*t*(3.-2.*t)


def pen_arc(dst, rng, shape, start, length, density, width):
    """付けペンの入り、迷い、かすれ。二度なぞると線が揃わず墨が溜まる。"""
    cx, cy, a, b, tilt = shape
    count = max(8, round(abs(length)*max(a,b)*.46))
    t = np.linspace(0., 1., count)
    phi = start+length*t
    wobble = rng.uniform(.0,6.28)
    # 円周の曲がりは緩くつなぎ、筆先の細かい掠れと分ける。
    scale = 1. if max(a,b) < .015*PX else .37
    nodes = rng.normal(0.,.008*scale,7).astype("f")[None,:]
    bend = cv.remap(nodes,(6.*t[None,:]).astype("f"),np.zeros((1,count),"f"),
                    cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT_101)[0]
    r = 1.+bend+scale*(.007*np.cos(5.*phi+wobble)+.004*np.sin(8.*phi+2.3))
    dx = a*r*np.cos(phi)
    dy = b*r*np.sin(phi)
    points = np.array([cx+dx*math.cos(tilt)-dy*math.sin(tilt),
                       cy+dx*math.sin(tilt)+dy*math.cos(tilt)]).T
    pressure = np.sin(t*math.pi)**.46*(.8+.21*np.sin(3.*phi+wobble))
    tips = (points+[.33,-.19]+rng.normal(0.,.39,points.shape)).astype('i')
    for i in range(len(tips)-1):
        k = pressure[i+1]
        cv.line(dst,tips[i],tips[i+1],float(density*(.38+.62*k)),max(1,round(width*k*DENSITY*.78)))


# 同じ孔を二晩で描き分ける。単位は半径。太い筆の面、払い、薄い輪郭、ハッチを分ける。
# (水の量、地墨、払いの太さと開始・終点、暗い内壁の筆路)。一つを回転して並べない。
PLATES = {
    0: (.114,.19,[
        (.62,.091,[(-1.02,.2),(-.91,-.44),(-.51,-.81),(-.22,-.96)]),
        (.69,.065,[(-.28,-.97),(.37,-.89),(.71,-.55),(.85,-.39)]),
        (.52,.039,[(.31,-1.08),(.52,-.91),(.79,-.74),(.94,-.49)]),
        (.37,.047,[(-.71,.46),(-.63,.64),(-.46,.81),(-.16,.9)]),
        (.74,.084,[(.17,.99),(.84,.78),(1.,.23),(.89,-.29)]),
        (.77,.204,[(.08,-.78),(.48,-.7),(.91,-.4),(.711,.18)]),
        (.51,.124,[(.55,.41),(.66,.1),(.46,-.21),(.21,-.31)]),
        (.58,.071,[(-.22,-.04),(-.41,.013),(-.32,.21),(-.19,.16)])],
        [(-.44,-.74),(.04,-.96),(.6,-.81),(.88,-.47),(.89,.2),(.54,.6),(.36,.48),
         (.361,.09),(.14,-.07),(.34,-.33)]),
    1: (.178,.28,[
        (.61,.063,[(-.99,-.41),(-.67,-.91),(-.16,-1.04),(.17,-.9)]),
        (.56,.059,[(-.94,-.15),(-.94,-.48),(-.64,-.69),(-.36,-.91)]),
        (.78,.121,[(.05,-.96),(.87,-.97),(1.07,-.22),(.91,.11)]),
        (.57,.055,[(-.97,.2),(-.74,1.05),(-.39,1.09),(.39,.94)]),
        (.79,.09,[(.78,.35),(.73,.78),(.47,.79),(.41,.91)]),
        (.54,.071,[(.72,.52),(.58,.6),(.31,.41),(.22,.25)]),
        (.43,.054,[(-.78,.42),(-.66,.72),(-.48,.79),(-.34,.74)]),
        (.72,.097,[(.13,-.74),(.38,-.76),(.69,-.58),(.69,-.24)]),
        (.64,.055,[(.43,-.38),(.61,-.3),(.75,-.17),(.69,.04)]),
        (.39,.061,[(-.39,.18),(-.23,.19),(-.06,.037),(.028,-.19)]),
        (.36,.053,[(-.19,.31),(-.05,.24),(-.04,.18),(.13,.08)])],
        [(-.04,-.91),(.43,-.92),(.81,-.47),(.99,.12),(.72,.62),(.41,.34),(.53,.104),(.32,-.02),
         (.38,-.38),(.02,-.48),(-.28,-.56)]),
    5: (.21,.15,[
        (.68,.107,[(-.82,.83),(-1.24,-.18),(-.93,-.73),(-.31,-.93)]),
        (.7,.127,[(-.15,-.96),(.33,-1.),(.92,-.73),(.97,-.4)]),
        (.55,.06,[(.22,-.72),(.47,-.83),(.65,-.71),(.68,-.54)]),
        (.56,.051,[(.36,.85),(.87,.8),(.95,-.19),(.87,-.39)]),
        (.54,.06,[(-.8,.29),(-.68,.87),(-.28,.86),(.13,.97)]),
        (.673,.051,[(.59,-.33),(.72,-.1),(.75,.13),(.54,.37)]),
        (.55,.078,[(.82,.26),(.73,.51),(.59,.63),(.53,.71)]),
        (.51,.082,[(-.28,.14),(.22,.32),(.173,-.398),(.44,-.43)])],
        [(.45,-.78),(.87,-.37),(.91,.47),(.54,.8),(.22,.58),(.38,.27),(.29,-.09)]),
    20: (.157,.097,[
        (.57,.112,[(-.83,-.78),(-.03,-1.29),(.72,-.88),(.86,-.5)]),
        (.68,.079,[(.65,-.72),(1.14,-.6),(.83,.57),(.58,.723)]),
        (.78,.089,[(.92,-.17),(.94,.2),(.75,.71),(.23,.91)]),
        (.49,.041,[(-.59,.73),(-.34,1.),(.12,.88),(.24,.94)])],
        [(.57,-.47),(.93,-.21),(.79,.39),(.42,.82),(.12,.61),(.23,.35),(.55,.05)]),
    21: (.11,.156,[
        (.64,.072,[(-.79,-.34),(-.44,-1.09),(.04,-.98),(.29,-.91)]),
        (.55,.109,[(-.42,-.67),(-.32,-.86),(.43,-.81),(.64,-.54)]),
        (.89,.066,[(.38,-.95),(.81,-.79),(1.03,-.57),(.99,.19)]),
        (.79,.086,[(.63,-.41),(.68,-.12),(.83,.8),(.34,.78)]),
        (.6,.097,[(.64,.82),(.29,1.14),(-.22,.96),(-.61,.78)]),
        (.7,.045,[(-.58,.14),(-.44,.59),(-.21,.59),(-.09,.57)]),
        (.56,.068,[(-.27,.12),(-.09,.061),(-.22,-.015),(.078,-.13)])],
        [(.09,-.89),(.71,-.67),(.94,-.19),(.81,.39),(.61,.61),(.44,.25),(.23,.147),
         (.441,-.23),(.2,-.37),(.38,-.52)]),
}


def individual(bank, fiber, dx,dy, geo, index):
    # 薄い平筆を置き、滴の乾いた縁から墨の濃い側へ線を重ねる。
    rng=np.random.default_rng(430+index)
    wet,tone,marks,face=PLATES[index]
    m,_,a,r,tilt=geo
    h,v = math.cos(tilt),math.sin(tilt)
    pivot = np.array([[h*h*a+v*v*r, h*v*(a-r)],[h*v*(a-r),v*v*a+h*h*r]])
    water=grain(rng,len(dx),len(dy),r*.355)
    nick=grain(rng,len(dx),len(dy),r*.073)
    d=np.hypot(dx,dy)+.059*water+.027*nick+.032*fiber
    base=bank.copy()
    soft = fade(1.09,.81,d)
    gray = tone+.061*water+.069*fiber+.011*nick
    # 小さな筆むらは乾いた筆の向きに沿って作る。
    table=grain(rng,len(dx),len(dy),2.,r*.62)
    table=cv.warpAffine(table,cv.getRotationMatrix2D((m,m),-34,1.),table.shape,
                        borderMode=cv.BORDER_REFLECT_101)
    gray += .056*table+.112*fade(.074,.012,np.abs(d-.89))
    bank += soft*(np.clip(gray,.026,.57)-bank)
    bank -= (.025 if index in (1,5) else .076)*fade(.135,.069,np.abs(d-1.021))*fade(.2,-.56,h*dx-v*dy)
    def nib(anchors):
        return np.asarray(anchors)@pivot+m
    def brush(target,power,width,path):
        p=nib(path)
        t=np.linspace(0.,1.,73)
        s=1.-t
        bezier=np.column_stack((s**3,3*s*s*t,3*s*t*t,t**3))
        pressure = np.sin(np.pi*t)**.57*(.94+.11*np.sin(t*9.7))
        points=bezier@p+rng.normal(.0,.45,(len(t),2))
        for j in range(len(points)-1):
            ink = power*(.64+.36*pressure[j])
            cv.line(target,np.int32(points[j]),np.int32(points[j+1]),float(ink),
                    max(1,round(r*width*pressure[j])))
    pool=np.zeros_like(bank)
    cv.fillPoly(pool,[np.int32(nib(face))],1.)
    row,col=np.indices(pool.shape,dtype="f")
    pool=cv.remap(pool,col+r*(.047*water+.021*table+.013*fiber),row+.021*r*nick,cv.INTER_LINEAR)
    line=np.zeros_like(bank)
    for power,width,path in marks:
        brush(line,power,width,path)
    # 一度拭った内壁に残した数本の掠れ。孔ごとに筆先の向きを変える。
    for j in range(len(face)):
        a0,a1=nib([face[j-1],face[j]])
        if (j+index)%3:
            continue
        for i in range(2+(j%4)):
            p = a0+(a1-a0)*rng.random()
            end=p+r*np.array([rng.uniform(.04,.31),rng.uniform(-.21,.03)])
            cv.line(line,np.int32(p),np.int32(end),rng.uniform(.24,.48),int(rng.integers(1,4)))
    line=cv.GaussianBlur(line,(0,0),.647)
    sink = .46 if index in (1,5) else .67
    bank+=(.63+.051*nick+.077*table-bank)*pool*(sink+.19*water)
    bank+=line*np.clip(1.0-.82*bank,.21,.88)*np.clip(.81+.15*nick+.125*fiber,.24,1.)
    bank+=wet*fade(.179,.043,np.abs(d-1.19))*fade(-.5,.23,h*dx-v*dy)*fade(-.7,.4,water+fiber)
    # 右の内壁の墨と、紙の地色を残した左の縁。遠い孔では筆を上げる。
    u,v0=h*dx-v*dy,v*dx+h*dy
    sweep=u-.23*v0+.083*water+.067*nick
    dark=fade(-.23,.31,sweep)
    broken=fade(.03,.51,.119*water+.19*table+.076*nick+.17*fiber-.43*v0+.07*math.sin(1.83*index))
    wick=fade(.84,.27,d)
    strength={0:.94,1:.514,5:.868,20:.896,21:.942}[index]
    load=(.052+.507*broken+.291*wick)*(1.-dark)+dark
    # 太陽側に限って掠れた輪郭を残し、最も濃い線と並ぶ二重の円を断つ。
    limb=fade(.357,.77,d)*fade(.88,1.08,d)
    load*=1.-.437*limb*(1.-broken)
    bank[:]=base+(bank-base)*load*strength


def hollow(bank, fiber, p, q, geog, rng, prominence):
    """顔になる孔の縁、乾いた底、右内壁の投影、左側の薄い返し。"""
    m, _, a, r, tilt = geog
    c,s = math.cos(tilt),math.sin(tilt)
    h,k = (c*p+s*q)/a, (c*q-s*p)/r
    az = np.arctan2(k,h)
    water = grain(rng,len(p),len(q),r*.34)
    nick = grain(rng,len(p),len(q),r*.109)
    angle = rng.uniform(-math.pi,math.pi)
    rim = (.043*np.sin(3.*az+angle)+.024*np.cos(5.*az-.57*angle)
           +.029*np.sin(8.*az+angle)+.024*water+.018*nick+.021*fiber)
    d = np.hypot(h,k)+rim
    # 墨を一度拭く。一番奥の平面は明暗を丸く付けず、すれる程度の薄い平筆を置く。
    wet = .91*fade(1.26,1.04,d)
    wash = .238+.052*water+.054*fiber+.033*nick
    u,v = (p+.06*q)/r, (q-.06*p)/r
    u += rng.uniform(-.14,.12)*v
    step = rng.uniform(.23,.49)
    depth = rng.uniform(.64,.93)*prominence
    # 三日月の墨の内端と、欠けた外縁を別の曲率で描く。水で流れた墨は底に少し残す。
    ledge = np.hypot(h+c*step,k-s*step*a/r)+.043*nick+.041*fiber+.047*water
    cleft = rng.uniform(-.62,.39)
    ledge += .111*fade(.155,.03,np.abs(v-cleft))*fade(.23,.61,u)
    dark = fade(.83,.965,ledge)*fade(.998,.87,d)*fade(-.53,.26,u)
    ash = np.clip(.82+.089*water+.084*fiber+.12*nick,.45,.98)
    inner = np.clip(wash*fade(1.04,.77,d),.018,.46)
    pale = fade(.53,.88,d)*fade(-.08,-.48,u)
    inner *= 1.-.93*pale
    inner += dark*(depth*ash-inner)
    inner += .11*fade(.107,.04,np.abs(ledge-.886))*fade(-.1,.17,u)*fade(.998,.86,d)
    inner += fade(.13,.02,np.abs(d-1.114))*(.046+.033*water+.039*fiber)
    bank += (inner-bank)*wet
    # 小さな斜面の返しと土砂の筋は、欠けた短い線にして輪郭を閉じない。
    edge = np.zeros_like(bank)
    for start,length,amount,width in [
            (-1.48,.81,.62,4.8),(-.57,.93,.71,4.2),(.75,.83,.49,3.2),
            (-2.98,.82,.43,3.8),(1.84,.46,.37,2.7)]:
        if amount < .61 and rng.random()<.28:
            continue
        pts = (m+rng.normal(0.,.024*r),m+rng.normal(0.,.033*r),a,r,tilt)
        pen_arc(edge,rng,pts,start-tilt+rng.uniform(-.247,.247),length*rng.uniform(.63,1.13),
                amount*rng.uniform(.82,1.17),width)
    for count in range(rng.integers(7,16)):
        t = rng.uniform(-1.69,1.27)-tilt
        radius = rng.uniform(.8,1.26)
        u0,v0 = a*math.cos(t),r*math.sin(t)
        arm = np.array([u0*c-v0*s,u0*s+v0*c])
        pos = np.array([m,m])+radius*arm
        tail = pos+rng.uniform(.048,.227)*arm+rng.uniform(-.09,.09)*np.array([-arm[1],arm[0]])
        cv.line(edge,np.int32(pos),np.int32(tail),rng.uniform(.16,.41),int(rng.integers(1,4)))
    bank += edge*(1.-.76*bank)*(.92+.16*nick)
    return bank


def crescents(ink, rng, n, radius, phase, hero, dry):
    # 同じ月を違う晩に見た記録。輪郭を閉じず、鋭い側の縁を短く重ねる。
    major = [(.092,-.36,.093),(.506,.263,.081),(.62,-.154,.039),(.344,.746,.065),
             (.297,-.479,.044),(.21,.337,.064),(.357,.525,.029),(.142,.584,.046),
             (.196,.709,.043),(.624,.421,.024),(.802,-.227,.044),(.766,.139,.023),
             (.679,-.45,.03),(.505,.59,.031),(.359,-.707,.066),(.45,-.62,.019),
             (.769,-.005,.033),(.398,-.067,.037),(.093,-.709,.044),(.224,-.852,.029),
             (.11,-.206,.053),(.1,.031,.071),(.089,.194,.027)]
    dots = []
    for i in range(177):
        y = rng.uniform(-.973,.968)
        x = math.sqrt(1.-y*y)*(phase+rng.uniform(-.069,.214) if i<112 else rng.uniform(.28,.92))
        if min(math.hypot(x-u,y-v)/r for u,v,r in major)>1.227:
            dots.append((x,y,float(rng.uniform(.005,.026))))
    # 明暗の境から遠い小さな孔は、水を含んだ筆の残りで印す。
    # （墨の濃さ、筆を払う傾き、筆圧を抜く位置）。左側を拭いた白縁は付けない。
    wash = {2:(.51,.32,.56), 4:(.69,-.71,-.31), 6:(.57,-.18,-.24),
            7:(.77,-.57,.21), 9:(.52,.72,-.14), 10:(.61,-.32,-.38),
            12:(.49,.19,-.25),13:(.65,.56,.34),16:(.78,-.45,-.16),17:(.62,.52,.47)}
    for index,(x,y,size) in enumerate(dots+major,-len(dots)):
        if not hero:
            x += rng.normal(0.,.016)
            y += rng.normal(0.,.013)
            size *= rng.uniform(.77,1.1)
        if index<0 and x<phase*math.sqrt(max(0.,1.-y*y))+.03 and index%4:
            continue
        if x+size*.17 < phase*math.sqrt(max(0.,1.-y*y))-.038:
            continue
        if x*x+y*y>(1.-size*.96)**2 or (x+.212)**2+y*y<.011:
            continue
        cx,cy = n+round(x*radius),n+round(y*radius)
        r = size*radius
        m = math.ceil(r*1.65+5.)
        bank = ink[cy-m:cy+m+1,cx-m:cx+m+1]
        fiber = dry[cy-m:cy+m+1,cx-m:cx+m+1]
        if bank.shape!=(2*m+1,)*2:
            continue
        q,p = np.mgrid[-m:m+1,-m:m+1].astype("f")
        tilt=math.atan2(y,x)
        squash = 1.-.425*(x*x+y*y)
        h,v = math.cos(tilt),math.sin(tilt)
        dx,dy = (p*h+q*v)/(r*squash),(q*h-p*v)/r
        if hero and index in PLATES:
            individual(bank,fiber,dx,dy,(m,m,r*squash,r,tilt),index)
            continue
        faint = hero and index in wash
        if faint:
            paper = bank.copy()
        a = np.arctan2(dy,dx)
        water = grain(rng,len(p),len(q),max(3.,r*.29))
        d = np.hypot(dx,dy)+.062*water+.046*fiber+.06*np.cos(3.*a+tilt)
        # 乾く前に明るい唇の部分を拭き、内壁にひと筆だけ濃い墨を置く。
        dark = rng.uniform(.38,.76)
        opacity = rng.uniform(.72,.96) if r>radius*.025 else rng.uniform(.32,.86)
        terminator = phase*math.sqrt(max(0.,1.-y*y))
        paint = fade(1.2,.91,d)*opacity*fade(-.065,-.008,x-terminator+p/radius)
        shadow = fade(.3,.75,(p+.09*q)/r+.067*water)*fade(1.,.8,d)
        body = .146+.085*water+.077*fiber+.107*fade(.1,.71,d)
        body += dark*.79*shadow
        body -= .099*fade(.02,-.45,p/r)*fade(.55,.79,d)
        bank += (np.clip(body,.004,.89)-bank)*paint
        line = np.zeros_like(bank)
        geog = (m,m,r*squash,r,tilt)
        if r>radius*.025:
            hollow(bank,fiber,p,q,geog,rng,1. if size>.045 else .91)
        else:
            pen_arc(line,rng,geog,rng.uniform(-2.,-.8)-tilt,rng.uniform(.5,3.9),dark*.68,2.4)
            bank += line*np.clip(1.02-.55*bank,0.,1.)
        if faint:
            strength,tilt,break_at=wash[index]
            # 乾く前に一か所だけ水を落とし、内壁にだけ短い掠れを残す。
            u,v=p/r,q/r
            stroke=v+tilt*u+.094*fiber-.083*water
            rest=fade(.038,.389,np.abs(stroke-break_at))
            wall=fade(-.63,.35,u+.14*water-.15*v)
            brush=(.16+.84*rest)*(.15+.85*wall)
            bank[:]=paper+strength*brush*np.maximum(0.,bank-paper)
            inkline=fade(.21,.032,np.abs(stroke+.41*break_at)) * fade(.98,.44,d)
            bank+=inkline*wall*(.114+.058*fiber)


def brushwork(rng,n,radius,phase):
    # 斜めに返した幅のある筆。毛束の濃淡と人差し指ほどの行き戻り。
    w = 2*n
    marks = np.zeros((w,w),'f')
    for direction,dye in [(-.84,.057),(-.66,.039),(.92,.017)]:
        field = np.zeros_like(marks)
        for i in range(173):
            x=rng.uniform(-1.16,phase+.03)
            y=rng.uniform(-1.24,1.2)
            a=direction+rng.normal(0.,.113)
            L=radius*rng.uniform(.19,.71)
            tangent=np.array([math.cos(a),math.sin(a)])
            side=np.array([-tangent[1],tangent[0]])
            t=np.linspace(0.,1.,27)
            p=n+radius*np.array([x,y])+L*t[:,None]*tangent
            p+=radius*rng.uniform(-.032,.039)*np.sin(math.pi*t)[:,None]*side
            shade=rng.uniform(-.83,1.)
            thick=rng.uniform(14.,55.)*radius/780.
            cv.polylines(field,[p.astype("i")],False,shade,max(1,round(thick)))
            for _ in range(rng.integers(3,12)):
                offset=rng.normal(0.,thick*.39)
                q=p+(offset+rng.normal(0.,.75,len(p)))[:,None]*side
                start=rng.integers(0,7)
                cv.polylines(field,[q[start:start+rng.integers(8,31)].astype("i")],
                             False,shade+rng.uniform(-.61,.62),int(rng.integers(1,4)))
        marks += cv.GaussianBlur(field,(0,0),1.36)*dye
    # 毛先の濃い部分が丸い印のまま残らないよう、薄く引き延ばす。
    pool=cv.resize(marks,(w//9,w//9),interpolation=cv.INTER_AREA)
    rinse=cv.GaussianBlur(pool,(0,0),1.67)
    return .743*marks+.217*cv.resize(rinse,(w,w),interpolation=cv.INTER_CUBIC)


def lunar(rng, radius, phase, hero):
    n=radius+84*DENSITY
    w=2*n
    v,u=np.mgrid[-n:n,-n:n].astype("f")/radius
    dust=grain(rng,w,w,7*DENSITY)
    d=np.hypot(u,v)+.0011*grain(rng,w,w,96*DENSITY)+.00051*dust+.00034*grain(rng,w,w,4)
    foot = np.sqrt(np.maximum(0.,1.-v*v))
    b = phase*foot+.021*grain(rng,w,w,84*DENSITY)+.014*grain(rng,w,w,26*DENSITY)+.007*dust+.003*grain(rng,w,w,4)
    dry = .55*grain(rng,w,w,128*DENSITY)+.33*grain(rng,w,w,48*DENSITY)+.26*grain(rng,w,w,12*DENSITY)
    dry += .229*grain(rng,w,w,10)+.224*grain(rng,w,w,2.1)+.157*grain(rng,w,w,1.)
    texture=brushwork(rng,n,radius,phase)
    # 淡墨の輪染みと海の面。薄墨が乾いた跡を濃いほうへ残す。
    ink = .058+.048*dry+.124*np.exp(-np.square((u-b)/.173))
    for cx,cy,rx,ry in [(.24,.36,.18,.15),(.394,-.37,.26,.28),(.126,-.65,.14,.12),
                         (.19,.697,.16,.21),(.56,.061,.12,.102),(.17,-.03,.061,.082)]:
        k=np.hypot((u-cx)/rx,(v-cy)/ry)+.097*dry
        ink += .093*fade(1.,.55,k)+.068*np.exp(-((k-.96)/.11)**2)
    dist = u-b
    tint = fade(.017,-.003,dist)
    # 三度の塗り。左の月縁から内側に向かって濃くし、明暗境に水溜まりを残す。
    dark = .50+.056*dry+.82*texture
    dark += .100*fade(1.04,.62,d+.039*dry+texture)
    dark += .15*fade(-.99,-.041,u+.076*dry+1.7*texture)
    dark += .126*fade(-.31,-.002,dist+.038*dry+texture)
    dark += .095*np.exp(-np.square((dist+.002)/.019))+.068*np.exp(-np.square((d-.995)/.006))
    ink += (np.clip(dark,.168,.932)-ink)*tint
    before=ink.copy()
    crescents(ink,rng,n,radius,phase,hero,dry)
    ink=before+(ink-before)*fade(-.066,-.011,dist)
    edge=fade(1.0014,.9988,d)
    ink *= edge
    ink += np.exp(-np.square((d-1.)/.0033))*(.231+.049*dry)
    line = np.zeros_like(ink)
    for i in range(13):
        rr=radius*rng.uniform(.996,1.002)
        shape=(n,n,rr,rr,0.)
        pen_arc(line,rng,shape,rng.uniform(-2.1,2.6),rng.uniform(.48,1.68),rng.uniform(.112,.55),rng.uniform(1.24,3.4))
    ink += .81*line
    if hero:
        # 山頂は筆を持ち上げた所に残った白い紙。三つの毛束を返した細い筋を残す。
        x,y = (u+.212)/.0338,v/.0269
        a = x+.048*dust+.071*dry+.029*np.sin(9.*y+1.04)
        b = y+.073*dust-.063*dry+.018*np.cos(17.*x)
        tip = np.hypot((a+.138)/.927,(b+.062)/.842)
        tip = np.minimum(tip,np.hypot((a+.42)/.365,(b+.677)/.44))
        tip = np.minimum(tip,np.hypot((a-.518)/.568,(b-.107)/.532))
        tip = np.minimum(tip,np.hypot((a+.45)/.597,(b-.46)/.462))
        tip = np.minimum(tip,np.hypot((a-.172)/.395,(b-.512)/.551))
        scrape = fade(.94,.33,np.abs(a-.51*b+.227)*5.)*fade(-.09,.57,b)
        channel = fade(.97,.27,np.abs(a-.86*b-.05)*4.89)*fade(-.28,.47,b)
        tip += .171*scrape+.125*channel
        clear = .816*fade(1.202,.779,tip)+.184*fade(1.47,.85,tip)
        ridges = .062*dry+.049*dust+.064*texture
        bare = -.044+.095*fade(.18,.94,tip)+ridges+.143*fade(-.12,.97,b-.24*a)
        bare += .253*channel+.276*scrape
        # 墨のたまりが筆の戻るところだけにじむ。紙の繊維は中まで残す。
        bare += .19*fade(.14,.89,tip)*fade(-.8,-.13,a-b*.61)*fade(.24,-.62,b)
        bare += .12*np.exp(-np.square((a-.82*b-.42)/.047))*fade(-.31,.67,b)
        ink += .086*fade(.228,.043,np.abs(tip-1.23))+.066*fade(.33,.157,np.abs(tip-1.37))
        ink += (np.clip(bare,-.055,.424)-ink)*clear
    return np.clip(ink,-.055,1.)


def paper(rng, drawing):
    # 古い紙の地、簀の目、繊維、端から入った変色を分ける。
    x = np.abs(np.linspace(-1., 1., W, dtype="f"))[None,:]
    y = np.abs(np.linspace(-1., 1., H, dtype="f"))[:,None]
    cloud = grain(rng,W,H,286*DENSITY)*.037+grain(rng,W,H,86*DENSITY)*.023+grain(rng,W,H,22*DENSITY)*.017
    tuft = grain(rng,W,H,18,6)*.023+grain(rng,W,H,5,17)*.017
    tuft += grain(rng,W,H,4,2)*.021+grain(rng,W,H,2,4)*.022+grain(rng,W,H,1)*.043
    lay = .009*np.cos(y*611.+grain(rng,W,H,86)*.18)
    edge = (x**18+y**17)*(.11+.035*grain(rng,W,H,74))+.109*(x**60+y**60)
    tone = np.clip(1.+cloud+tuft+lay-edge, .55,1.18)
    ink = .91*cv.GaussianBlur(drawing,(5,5),.54)+.09*cv.GaussianBlur(drawing,(0,0),1.57)
    img = np.empty((H,W,3), "uint8")
    for i, (bright, dark) in enumerate(zip([167.,198.,222.],[23.,23.,31.])):
        img[:,:,i] = np.clip((bright+(dark-bright)*ink)*tone + tuft*91.,0.,255.).astype("uint8")
    return img


def generate():
    rng = np.random.default_rng(160911)
    ink = np.zeros((H,W), "f")
    for cx, cy, radius, phase, hero in [
        (.079,-.002,.042,.53,False),(-.063+.212*.063,.003,.063,.026,True)]:
        study = lunar(rng, round(radius*PX), phase, hero)
        n = len(study)//2
        x, y = round(W/2+cx*PX),round(H/2-cy*PX)
        ink[y-n:y+n, x-n:x+n] = study
    return paper(rng,ink)


if __name__ == "__main__":
    INPUT.mkdir(exist_ok=True,parents=True)
    dest = INPUT/"lunar_sketch.png"
    if not cv.imwrite(str(dest),generate()):
        raise OSError(dest)
    save(INPUT/"lunar_sketch.json",dict(sha256=sha(dest),width=W/PX,height=H/PX,first=FIRST,peak=PEAK))
