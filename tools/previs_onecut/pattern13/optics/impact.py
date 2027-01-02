"""月の高地。既存の標高格子に、大小の衝突孔とその風化を局所的に施す。"""
import numpy as np
from math import cos, sin, pi
from optics.path import R
from optics.plateau import pitted
from optics.basins import BASINS


def fade(a,b,v):
    t=np.clip((v-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)


def central(u,v,broken,shingle,sheet,wings):
    """主孔の反跳峰。異なる方向に崩れた五つの峰を共通の裾でつなぐ。"""
    # 衝突孔の半径で正規化。岩床より約1.2 km高い頂と、陰に隠れない手前の峰。
    result=np.zeros_like(u)
    window=np.flatnonzero(u*u+v*v<.352)
    x,y=u[window],v[window]
    joint=broken[window]
    strata=sheet[window]
    loose=shingle[window]
    diagonal=wings[window]
    x=x+.016*joint+.004*loose
    y=y-.021*strata+.007*diagonal
    foot=np.maximum(.0,1.-(x/.417)**2-(y/.341)**2)
    summit=np.zeros_like(foot)
    for i,(a,b,h,major,minor,theta) in enumerate((
            (-.109,.088,.124,.209,.176,1.03),
            (.092,.124,.103,.186,.155,-.51),
            (.141,-.104,.093,.203,.149,.688),
            (-.109,-.159,.073,.146,.102,-1.93),
            (-.262,-.019,.051,.136,.088,2.71))):
        p=(cos(theta)*(x-a)+sin(theta)*(y-b))/major
        q=(cos(theta)*(y-b)-sin(theta)*(x-a))/minor
        az=np.arctan2(q,p)
        side=np.hypot(p,q)*(1.+.095*np.sin(3.*az+i)+.047*np.sin(7.*az-.38*i))
        # 頂部で方位の違う断層線をまとめ、谷だけは隣の峰との重なりを残す。
        side=np.sqrt(.0036+side*side)
        hill=fade(1.34,-.27,side)*h
        ridge=fade(.0,.46,side)*(.0076*joint-.0081*np.abs(strata+.58*diagonal))
        hill*=1.+ridge*10.+.061*loose+.058*diagonal
        summit=np.maximum(summit,hill)+.186*np.minimum(summit,hill)
    # 反跳した岩盤が一続きの稜線を作り、手前の谷を中央丘の裾へつなぐ。
    ridge=y-.041+.161*x-.021*np.sin(13.*x)+.016*joint
    backbone=fade(.304,.043,np.abs(x+.037))*fade(.228,.0,np.abs(ridge))*(.117-.0091*strata)
    summit=np.maximum(summit,backbone)+.076*np.minimum(summit,backbone)
    rock=foot**1.31*(.028+.003*joint+.00121*loose)
    result[window]=(rock+summit*fade(.578,.456,np.hypot(x,y)))*fade(.59,.53,np.hypot(u[window],v[window]))
    return result


def south_wall(x,y,rock,fresh,ridges):
    """手前をかすめる南壁。幅と方向の違う滑落面を作り、縁を稜線で結ぶ。単位km。"""
    cx,cy,r,_,_=BASINS[4]
    dx,dy=x-cx,y-cy
    k=np.flatnonzero((dy<-.33*r)&(dy>-1.73*r)&(np.abs(dx)<1.33*r))
    if not len(k):
        return
    u,v=dx[k],dy[k]
    # 距離は環壁の外が正。南から東までを弧に沿って測る。
    t=np.hypot(u,v)-r
    a=r*np.arctan2(u,-v)
    mask=fade(-2.3,-.86,t)*fade(4.68,1.12,t)*fade(15.9,4.52,np.abs(a))*fade(-.34,-.69,v/r)
    macro=ridges(u,v,2.76)
    cut=ridges(u+.8*v,v-.8*u,.77)
    gravel=ridges(u,v,.145)
    seam=ridges(u,v,.355)
    # 見下ろす手前の肩と反対側は違う傾斜。風化した段差で高さの違う岩盤が露出する。
    trace=a+.096*cut+.057*seam+.016*gravel
    lip=t+.148*np.sin(.806*a+.33)+.147*macro+.053*cut+.031*seam
    bank=lip+.49*fade(1.83,2.52,trace)-.35*fade(-4.6,-4.,trace)-.157*trace
    basin=fade(2.16,.22,np.abs(trace-.515+.269*macro))
    crown=.82+.116*macro+.083*np.sin(.928*trace+.47*cut)-.224*basin
    foot=np.maximum(.0,lip-.06)
    body=crown*np.exp(-foot*(.412+.076*macro))
    body+=.136*fade(.46,-.27,bank+.181*cut)
    body+=.216*fade(1.61,.72,bank-.194*cut)
    body-=.142*fade(2.48,.146,lip)
    body-=.679*np.maximum(0.,-lip-.28)
    body-=.159*fade(-.27,-.62,lip+.19*macro)
    # 何本かの斜めの谷が岩棚を断つ。主溝側の崩落は長く、反対側の割れ目から順に礫を埋める。
    facets=np.zeros_like(t)
    chalk=np.zeros_like(t)
    for centre,angle,width,length,height in (
            (-9.1,-.24,.93,4.8,.163),(-6.88,.213,1.17,3.27,.217),(-4.9,-.411,.683,5.6,.212),
            (-2.12,.261,1.55,4.68,.265),(.538,-.127,.619,3.17,.103),(2.36,-.216,.871,1.71,.187),
            (4.28,.23,1.651,5.17,.234),(7.13,-.346,.846,2.21,.166),(8.75,.216,1.334,4.93,.271)):
        q=(trace-centre-angle*lip+.22*macro+.11*cut+.06*seam)/width
        run=(lip+.04*cut)/length
        taper=fade(-.273,.061,run)*fade(1.,.54,run)
        ledge=fade(-1.29,-.18,q)*fade(.437,.127,q)
        slope=fade(-.12,.56,q)*fade(1.41,.711,q)
        scree=fade(.097,.33,run)*fade(1.35,.75,run)
        facets+=.86*height*((ledge-.53*slope)*taper+.42*scree*fade(1.61,.683,np.abs(q)))
        chalk+=.138*ledge*taper
    # 表土の隙間から出る割れた層。縦の線は下方でほどけ、横の岩目は途中で切れる。
    s=ridges(.746*trace-.216*lip,.513*lip,.424)
    blade=np.abs(ridges(trace-.26*lip,.33*lip,.827)+.21*s)
    vein=np.abs(ridges(.35*trace,lip-.137*trace,.472)+.43*cut)
    scarp=body+facets+.061*fade(1.021,.11,blade)-.037*fade(.47,.092,vein)*fade(1.,-.26,macro+s)
    scarp+=.036*cut+.022*s+.018*seam+.009*gravel+.007*ridges(x[k],y[k],.071)
    # 岩盤塊の境界に断続的に砕けた細石を残す。
    chip=fade(.41,.057,vein)*fade(.71,.131,blade)*fade(.219,.694,gravel+.414*cut)
    slip=fade(-.21,.416,cut-.52*macro+.312*seam)
    scarp+=chip*(.026+.012*seam)-.007*fade(.014,.237,np.abs(seam+.557*s))
    # 崩落面の粗い堆積と、小尾根の下に残る岩峰。下り斜面ほど角が落ちる。
    flank=fade(-.41,.47,t)*fade(4.5,.86,t)
    joint=ridges(u-.42*v,.88*v+.11*u,.296)
    dust=ridges(u+.14*v,v-.41*u,.095)
    debris=fade(.346,.796,dust+.57*gravel+.29*cut)
    scarp+=flank*(.019*joint*slip+.013*debris-.016*fade(.179,.525,seam-.735*cut))
    scarp+=flank*fade(.02,.54,joint+.37*cut)*(.010*dust+.014*gravel)
    # 岩棚は斜面の傾きに沿って割れ、下流では砂礫に埋まる。長さ・割れ方を揃えない。
    for x0,y0,run,span,cap,cant,slope in (
            (-6.13,1.4,1.72,1.41,.171,-.32,-.067),
            (-4.58,3.77,2.47,1.2,.226,-.27,.084),
            (-3.84,.67,.72,.894,.144,.247,-.082),
            (-2.58,1.9,2.29,1.18,.163,.54,-.164),
            (-1.38,2.23,1.36,.47,.122,.28,-.126),
            (1.74,.36,1.22,1.28,.221,-.52,.097),
            (3.44,1.65,1.93,.88,.193,-.29,.054),
            (4.23,2.92,1.63,1.14,.311,-.39,-.077),
            (6.62,1.52,2.35,1.96,.227,.476,.054)):
        d=(lip-y0-.028*gravel)/run
        q=(trace-x0-cant*run*d+.077*joint)/span
        ledge=np.minimum(1.-np.abs(q-.185*d),np.minimum(1.02-d,.91+d-.24*q))
        ledge=np.minimum(ledge,1.13-.83*d-.5*q)
        face=fade(-.062,.151,ledge+.046*seam)
        scarp+=face*(.713*cap*(1.-.421*d)+slope*q-.043*cut-.016*seam-.012*joint*slip)
    # 南縁だけが高くならないようにする。滑落した層を残し、外側は既存の
    # 段丘の標高と張り出しに連続させる。上昇しても同じ稜線を使う。
    scarp-=.126*fade(-1.46,.23,t)+.063*fade(.243,1.31,t)
    mask*=.928-.244*fade(.52,2.36,t)
    rock[k]+=mask*(scarp-rock[k])
    fresh[k]+=mask*(chalk+.059*fade(1.66,.21,blade)-fresh[k])


def ejecta(x,y,rock,fresh,ridges):
    """南へ飛散した角礫と二次衝突。飛行のいちばん近い範囲だけに刻む。"""
    take=np.flatnonzero((x>108.)&(x<137.)&(y> -113.)&(y< -88.))
    if not len(take):
        return
    a,b=x[take],y[take]
    extent=fade(108.,115.4,a)*fade(137.,128.,a)*fade(-113.,-105.,b)*fade(-88.,-94.,b)
    fine=ridges(a,b,.0443)
    cut=ridges(.804*a-.595*b,.804*b+.595*a,.161)
    bank=ridges(.33*a+.944*b,.33*b-.944*a,.584)
    crags=fade(-.623,.798,bank+.585*cut)
    delta=(.0037*cut+.00237*fine+.00294*ridges(a,b,.0801))*(.44+.71*crags)
    # 傾斜した板の上面と二つの破断面を切る。離れた岩を丸い粒の列にしない。
    rng=np.random.default_rng(7178)
    for size,angle in [(.413,.329),(.212,1.289),(.118,2.617)]:
        u=(a*cos(angle)+b*sin(angle))/size+.3
        v=(b*cos(angle)-a*sin(angle))/size+.78
        i,j=np.floor(u).astype('i'),np.floor(v).astype('i')
        p,q,r,s,h,k,t=rng.random((7,256,256),dtype='f')[:,i%256,j%256]
        dx=u-i-.295-.41*p
        dy=v-j-.295-.41*q
        d=(dx+.243*dy)/(.109+.124*s)
        e=(dy-.295*dx)/(.097+.133*h)
        lip=np.maximum(np.abs(d),np.maximum(np.abs(e),np.abs(.53*d+.819*e)))
        island=fade(1.034,.62,lip+.123*fine)
        face=np.clip(.753+.19*d-.196*e+.084*cut,.26,1.27)
        block=face*island*fade(.022,.427,.29+.713*crags-r)
        radius=.12+.113*t
        z=np.hypot(dx,dy)/radius*(1.+.044*cut)
        pit=(.125*np.exp(-((z-1.)/.217)**2)-.579*np.maximum(.0,1.-z*z)**1.59)
        delta+=size*((.038+.103*k)*block+.075*pit*fade(.722,.982,r))
    rock[take]+=extent*delta
    fresh[take]+=extent*(.059*fine+.085*crags-.039)


def erode(obj):
    """縁の内側の段丘、斜面を下る細い筋、中心の跳ね返った峰と二次衝突。単位km。"""
    verts=obj.data.vertices
    points=np.empty((len(verts),3),'f')
    verts.foreach_get('co',points.ravel())
    before=points[:,2].copy()
    pitted(points)
    # 改訂1で日の出を受けた中央峰は斜面の根を保ち、極端に高い頂部だけを丸める。
    crown=np.flatnonzero((np.abs(points[:,0])<29.)&(np.abs(points[:,1])<29.))
    tx,ty,tz=points[crown].T
    excess=tz-R-1.16
    soft=.5*(excess+np.hypot(.616,excess))
    points[crown,2]-=.673*soft*fade(27.,8.,np.hypot(tx,ty*1.14))
    idx=np.flatnonzero((points[:,0]>10.) & (points[:,0]<197.) &
                       (points[:,1]>-132.) & (points[:,1]<44.))
    x,y,z=points[idx].T
    rock=z-np.sqrt(R*R-x*x-y*y)
    background=rock.copy()
    rng=np.random.default_rng(35531)
    field=rng.normal(size=(512,512)).astype('f')

    def ridges(x,y,f):
        a,b=(.851*x+.525*y)/f,(.851*y-.525*x)/f
        ax,by=np.floor(a).astype('i'),np.floor(b).astype('i')
        p,q=fade(0,1,a-ax),fade(0,1,b-by)
        s=field[ax%512,by%512]*(1.-p)+field[(ax+1)%512,by%512]*p
        t=field[ax%512,(by+1)%512]*(1.-p)+field[(ax+1)%512,(by+1)%512]*p
        return s*(1.-q)+t*q

    broken=.54*ridges(x,y,1.82)+.29*ridges(x,y,.75)+.17*ridges(x,y,.31)
    shingle=ridges(x,y,.24)
    gravel=ridges(x,y,.112)
    wings=ridges(.863*x-.5*y,(.5*x+.863*y)*.467,.36)
    fault=np.abs(wings+.31*broken)
    rock+=.00331*shingle+.00172*gravel+.0187*ridges(x,y,1.04)
    # 沿面へ走るスパッタの帯。薄い尾の向きだけを主衝突点にそろえる。
    dx,dy=x-90.,y+54.
    r=np.hypot(dx,dy)/14.1
    theta=np.arctan2(dy,dx)
    ray=np.sin(31.*theta+.24*broken+.36*r)+np.cos(21.*theta+.15*shingle)
    rays=fade(.8,1.23,r)*fade(3.71,1.47,r)*fade(.21,1.81,ray+.171*wings)
    # 長い筋が切れる場所に基盤の凹凸を出し、堆積の厚みと一緒に粒度を変える。
    spur=ridges(.63*x-.77*y,.77*x+.63*y,3.81)
    breccia=fade(-.81,1.08,.822*spur+.532*broken+.236*wings)
    rays*=.37+.69*breccia
    rock+=rays*(.062+.034*broken+.014*wings+.0067*shingle)
    finger=np.cos(14.*theta-.437*r+.279*broken)+.63*np.cos(27.*theta+.163*r)
    stream=fade(1.07,1.38,r)*fade(3.32,1.47,r)*fade(.16,1.46,finger)
    stream*=.167+.91*fade(-.69,.897,-.44*spur+.776*broken+.283*shingle)
    rock+=stream*(.081+.043*broken+.016*wings)-.021*rays*stream
    rock-=.0088*np.exp(-np.square(fault/.201))*fade(-.13,.75,broken)
    # 落ち着いた床の反射と、外に延びる二次衝突の列。
    scars=np.zeros_like(x)
    fresh=np.zeros_like(x)
    slopes=np.zeros_like(x)
    sheet=ridges(x,y,2.9)
    shear=ridges(x*.63+.77*y,y*.63-.77*x,3.33)
    for n,(cx,cy,r,age,phase) in enumerate(BASINS):
        u,v=(x-cx)/r,(y-cy)/r
        bearing=np.arctan2(v,u)+phase
        radial=np.hypot(u,v)
        split=np.sin(5.*bearing+.9)+.46*np.cos(9.*bearing+phase)
        shore=1.+.015*split+.0157*np.sin(3.*bearing)+.0061*broken+.0053*shear
        # 折れた内壁と溶岩の流入で輪郭と段差の年代を分ける。
        warp=(.015,.038,.024,.031,.026,.046)[n]
        shore+=warp*(np.cos(2.*bearing+.542)+.536*np.sin(7.*bearing+.375*split))
        d=radial*shore
        fan=np.cos(bearing*21.+phase-radial*1.4+1.3*broken)+.47*np.sin(43.*bearing-radial*3.+broken)
        flutes=fan+.26*np.cos(108.*bearing+3.4*broken)
        # 斜面の崩落を3つの高さに分け、頂から平原へ非対称に拡げる。
        dip=.0131*np.sin(6.*bearing+phase)+.00644*sheet
        slump=fade(.26,1.4,shear+.59*split)*.042
        t=d+.0071*np.sin(13.*bearing)+.00173*fan+.0042*broken
        # 斜交する断層ごとに斜面が別の高さに滑落する。火口の中心から伸びる筋と分ける。
        ledge=x*.693-y*.721+.174*sheet+.065*broken
        scarp=fade(-.29,.24,np.sin(ledge*1.876+.71*shear+.416*sheet))
        scarp*=fade(-.31,.31,shear+.29*broken+.118*shingle)
        slump+=.0096*scarp
        below=t+dip+slump
        mid=t-.66*dip+slump*.83
        upper=t-.007*broken+.0084*sheet+.28*slump
        # 岩棚の崩落面は周方向に連続させ、土砂が載った側だけ裾を広げる。
        wide=.0037+.0076*fade(-.72,.91,split+.216*sheet)
        pit=-.051*(1.-fade(.462,.997,t))-.035*(1.-fade(.573-wide,.632+wide,below))
        pit-=.046*(1.-fade(.71-wide,.769+wide,mid))+.034*(1.-fade(.862,.927,upper))
        # 主孔は片側が崩落。古い孔の内側は砕屑物に埋まり、隅にだけ露岩を残す。
        fault=np.sin(3.*bearing+.658*sheet)+.56*np.sin(8.*bearing+.349*shear)
        slide=fade(-.218,1.19,fault+.43*split)
        talus=fade(-.22,1.57,.63*split+.885*sheet+.34*broken)
        groove=.047*slide+.021*talus
        small=t+groove+.026*split-.0093*sheet
        if n==0:
            rel=.114+.583*slide+.064*talus
            loose=-.114*fade(1.,.521,small)-.05*fade(.91,.805,mid+groove)
        elif n==1:
            rel=.407+.482*slide
            loose=-.081*fade(1.018,.642,t+.016*shear)-.035*fade(.91,.82,small)
            loose+=.014*talus*fade(.896,.477,d)
        else:
            rel=.482+.192*slide if n==3 else .97 if n in (2,5) else .64+.337*slide
            loose=-.169*np.maximum(0.,1.-np.square(t+.011*split))**1.43
            if n==4:
                rel=.302+.442*slide
                loose=.719*loose-.043*fade(.914,.478,d+.118*groove+.006*sheet)
        pit+=rel*(loose-pit)
        # 極座標の崩落量を中心まで持ち込むと、同じ頂点に方位ごとの高さが集まる。
        # いずれの孔も床では直交座標で標高を決め、方位成分を内壁の裾で消す。
        low=(-.164,-.122,-.169,-.161,-.168,-.169)[n]
        spread=(.39,.463,.17,.379,.381,.18)[n]
        floor=low+.00142*sheet+.00089*shear+.00117*broken
        floor+=.00287*u-.00093*v+.0134*radial**2
        pit=floor+fade(spread-.129,spread+.132,radial)*(pit-floor)
        wall=fade(.4,.73,d)*fade(1.073,.938,d)
        slopes=np.maximum(slopes,wall)
        # 崩落で白い岩盤が出た部分の分布は輪郭の変位と一緒に保存。
        # 新しい主孔と手前の盆地は明るさも崩れ方も違う。
        if n in (0,1,4):
            shoulder=d+.014*shear+.008*sheet+.009*split
            lip=fade(.81,.937,shoulder)*fade(1.118,.991,shoulder)
            strip=fade(.677,.748,shoulder)*fade(.863,.769,shoulder)
            strata_edge=.65+.27*fade(-.85,.67,-sheet+.71*broken)+.08*shingle
            bank=fade(-.423,.519,-u+.136*split)
            source=(.162,.15,0.,0.,.343)[n]
            fresh=np.maximum(fresh,source*(.253+.747*bank)*(lip+.55*strip)*strata_edge)
        # 上縁の一部から内壁へ落ちた土砂。流れ始めの窪みと末端の舌状堆積。
        gully=1.51*np.sin(9.*bearing+phase+.84*t)+.46*np.sin(17.*bearing+t)+.36*sheet
        debris=fade(.21,1.84,gully+.16*flutes)
        burden=.39 if n==4 else .67 if n==1 else .842
        pit+=burden*debris*(.0198*np.exp(-np.square((d-.632)/.153))
                    -.0122*np.exp(-np.square((d-.973)/.147)))
        trough=np.sin(bearing*53.+.683*broken+1.2*sheet+.16*shingle)
        striae=.46*flutes+.276*trough+.21*np.sin(113.*bearing+1.6*broken+.74*shear)
        pit+=.00172*striae*wall+.0136*wall*(talus-.5)
        # 古い岩棚の裾に崩れた岩がたまり、張り出しは数箇所に残る。
        thrown=fade(.16,.784,broken-.33*sheet+.136*wings)
        bench=.798+.024*shear+.009*sheet+.012*scarp-.009*thrown
        face=fade(bench-.048,bench+.013,t)*fade(bench+.132,bench+.018,t)
        pit+=.0172*face*fade(-.216,.762,scarp+.53*thrown)*wall*burden
        # 局地的な崩落の裾。岩棚を削った谷とその真下の堆積を一つの流れにする。
        fork=fade(.42,1.236,np.cos(5.*bearing+phase)+.522*np.sin(9.*bearing-1.26*phase))
        streambed=fade(.431,.694,d)*fade(1.173,.913,d)
        loose=.014*shear+.0182*sheet+.0131*broken+.0036*shingle
        fanbase=.0186*fade(.814,.652,d)-.0171*fade(.829,.954,d)
        pit+=streambed*fork*(.00131*striae+fanbase+loose*.477)
        pit-=.0089*wall*fade(.33,1.124,sheet+.416*shingle)*fade(.967,.798,d)
        pit-=.0028*fade(.131,.832,shingle+.21*gravel)*wall*thrown
        pit+=.00576*fade(.723,.836,small)*wall*(.336+.84*slide)
        pit-=.0174*slide*np.exp(-np.square((t-1.02)/.18))
        if n==4:
            # 手前の環壁を二段にする。途中で切れた側では流れ落ちた岩塊が段を埋める。
            # 手前の崖では二つの岩盤がずれて沈んだ。上段と下段を一部だけ
            # 直線的な割れ目に沿わせ、崩落した側だけ堆積で高低差を埋める。
            def facet(angle,n):
                return radial*(np.cos((angle+pi/n)%(2.*pi/n)-pi/n)-1.)
            slip=fade(-.137,.224,np.sin(5.*bearing+.57*sheet+.31*shear)-.23)
            # 隣の棚に対して斜めに割れて押し下がった領域と、角を残して立つ崖。
            slip2=fade(-.217,.37,.593*shear-.381*split+.538*scarp-.34*sheet)
            foot=d+.024*split+.019*sheet+.013*broken+.082*slip+.837*facet(bearing+.123,12)
            crest=d+.024*shear-.011*sheet+.0072*wings-.061*slip+.873*facet(bearing+.355,10)
            bank=d+.016*split-.021*shear+.0061*broken+.083*slip2+.991*facet(bearing+.121,14)
            drop=fade(-.41,.73,.76*shear+.552*sheet+.41*split+.318*scarp)
            # 崩落した側は同じ高さまで平らにせず周囲の斜面へ埋め戻す。
            plane=-.162+.156*fade(.495,1.021,d)
            plane+=(.008+.041*slip2)*(fade(.604,.647,foot)-fade(.531,.823,d))
            plane+=(.056-.043*drop)*(fade(.745,.783,crest)-fade(.627,.938,d))
            plane+=(.019+.031*slip)*(fade(.861,.916,bank)-fade(.71,1.073,d))
            strata=fade(.389,.623,d)*fade(1.083,.944,d)
            plane+=.004*broken+.00099*gravel+.0023*flutes+.0024*sheet-.0097*scarp
            plane+=.0241*fade(.785,.861,crest)*fade(1.,.901,bank)*fade(-.22,.42,split-.41*shear)
            pit+=(plane-pit)*strata*(.859-.412*drop)
            pit+=.014*strata*fade(-.21,.46,broken-.61*sheet+.33*shingle)*fade(.826,.969,d)
        crown=np.exp(-np.square((t-.995)/.074))
        apron=np.exp(-np.square((t-1.015)/.319))*fade(.89,1.,t)
        rim=.0287*crown+.0246*apron
        rim*=1.266 if n==4 else 1.57 if n==1 else 1.0
        rim*=1.+.247*np.cos(4.*bearing)+.189*broken+.0418*flutes+.0423*wings+.187*sheet
        peak=np.exp(-((u+.133)**2/.023+(v-.01)**2/.057))
        peak+=.68*np.exp(-((u-.054)**2/.036+(v+.089)**2/.016))
        peak*=.069+.0098*broken+.0019*shingle
        peak-=.014*fade(-.24,.74,shear)*np.exp(-np.square((v+.07+.42*u)/.037)-np.square(u/.24))
        # 盆地ごとに反跳峰を変える。手前だけ鋭い複峰と、そこから伸びる岩稜。
        if n==0:
            # 大きな東の稜線から峰を離し、山頂の間を斜光が抜けるようにする。
            peak=1.047*central(u+.06,v-.025,.861*broken,.681*shingle,sheet,wings)
            # 低い日差しの当たる床を、中央丘と東壁の間へ通す。
            floor_arc=fade(.001,.264,u)*fade(.711,.369,d)*fade(.464,.147,np.abs(v-.07))
            pit+=.0188*floor_arc
        else:
            peak*=.716 if n==1 else .276 if n==3 else .253 if n==4 else .013
            if n==1:
                # 東奥の古い孔は中央が埋もれ、峰が起こした弧と崩れた西の一角が残る。
                crest=np.hypot(u+.057,v-.023)
                halo=np.exp(-np.square((crest-.176+.017*broken)/.056))
                peak+=.0627*halo*fade(.003,.041,radial)*fade(-.34,.78,np.sin(3.*bearing+.76*sheet)+.41*broken)
                peak+=.114*np.exp(-np.square((u-.134+.31*v)/.116)-np.square((v-.048)/.151))
                peak+=.0071*sheet*fade(.36,.18,radial)
            elif n==4:
                # 手前の衝突孔。片側の峰と、床を横切る半ば埋もれた露頭。
                # 床の平坦な部分を挟んで中央丘の稜線が二つに割れる。
                peak=.207*peak+1.127*central(.92*u+.724*v+.033,-.64*u+1.024*v-.031,
                                             .691*broken,.547*shingle,sheet,wings)
                step=fade(.472,.292,radial)
                offset=v+.121+.288*u+.127*u*u+.012*broken
                peak+=step*(.037*np.exp(-np.square(offset/.057))*
                            fade(.311,-.139,u)+.00113*shingle+.00202*broken)
        w=fade(.3,.92,d)
        grit=(.00512*shingle+.0192*broken+.00193*gravel)*(.273+.84*w)
        grit+=.0118*(np.abs(sheet+.341*shear)-.51)*w
        flake=fade(.09,1.4,np.abs(flutes))*(.0068*broken-.00181*gravel)
        grit+=flake*fade(.71,.9,d)*fade(1.59,1.03,d)
        grit*=1.-(.386 if n==4 else .128)*wall
        scars=np.maximum(scars,fade(.94,1.,d)*fade(2.,1.19,d))
        fracture=.002*flutes*np.exp(-np.square((d-1.17)/.68))*fade(1.1,1.4,d)
        skirt=fade(.94,1.08,d)*fade(1.72,1.16,d)
        shards=fade(1.016,2.13,fan+.811*shear+.219*shingle)*fade(-.178,.97,sheet)
        stone=np.maximum(.0,broken+.17*shingle-.63)
        rim+=skirt*(.0023*shards+.0053*stone)
        rim*=1.+.28*slide-.431*talus
        rim*=fade(.21,.79,radial)
        if n==4:
            rim+=.713*fade(.761,.923,d)*fade(1.42,1.136,d)*(
                (.032*crown+.034*apron)*(.927+.17*split+.048*shear+.075*sheet)-rim)
        # 斜光の側で剥がれた岩盤。断層の上は鋭く、手前には崩れた礫がたまる。
        if n in (1,4):
            seam=d+.0057*flutes+.01*sheet+.043*split+.008*broken
            shelf=fade(.927,1.029,seam)*fade(1.119,1.044,seam)
            horn=fade(-.43,.64,.66*broken+.87*shear+.49*split+.23*wings)
            rubble=fade(1.041,1.123,seam)*fade(1.38,1.146,seam)
            slip_edge=np.cos(8.*bearing+1.3*sheet+.46*broken)
            rim+=(.74 if n==1 else 1.)*(.021*shelf*(.436+horn)*(.903+.319*slip_edge)+
                 rubble*(.0073*broken+.0063*sheet+.0113*horn+.0021*shingle))
            if n==4:
                # 途中で岩肌に消える最下段の崖。低い斜光が段の肩へ届く。
                under=d+.024*shear-.016*shingle+facet(bearing-.35,10)*.51
                ledge=fade(.493,.523,under)*fade(.612,.553,foot)
                pit+=.0157*ledge*fade(.388,.597,d)*fade(-.621,.271,.67*shear-.23*sheet-.52*slip)
                pit+=strata*(.018*fade(.59,.662,foot)*fade(.777,.684,crest)*
                    (.38+.83*slip2)-.008*fade(.756,.825,crest)*fade(.913,.838,bank)*slip)
                # 日向側の崩落。縁が欠けた所だけ露頭と稜線の間へ斜光を通す。
                solar=fade(.428,.92,np.cos(bearing-phase-.384))
                fissure=np.cos(5.*bearing+.417)
                cleft=fade(-.641,.431,fissure+.209*split+.21*sheet)
                jamb=fade(.818,.972,bank)*fade(1.193,1.016,seam)
                rim-=solar*jamb*(.023+.033*cleft)
                day=fade(.236,.87,-u+.136*split)
                brink=d+.018*shear+.005*shingle+.029*split
                terrace=fade(.919,.973,brink)*fade(1.104,.989,brink)
                terrace-=.47*fade(1.034,1.151,brink)*fade(1.358,1.204,brink)
                rim+=day*terrace*(.031+.022*drop+.007*sheet+.006*shear)
                faultside=fade(-.632,.217,-shear+.324*split+.209*broken)
                pit-=day*strata*fade(.801,.859,foot)*fade(.931,.884,bank)*(.008+.023*faultside)
                nose=d+.017*sheet-.013*shear+.037*split+.014*shingle+.077*slip
                ledge=fade(.655,.766,nose)*fade(.904,.817,nose)
                cap=fade(.675,.79,d)*fade(.951,.864,d)
                pit+=solar*ledge*cap*(.039+.019*slip2-.018*cleft+.008*sheet)
                # 地割れを越えるたびに崩落面の幅が変わり、古い稜線が一部だけ残る。
                fold=np.cos(4.*bearing-.681)+.471*np.sin(9.*bearing-.71)+.484*shear
                scar=fade(-.68,.246,fold-.36*sheet)
                lobe=d+.113*np.cos(3.*bearing+1.7)+.067*shear+.029*split
                bench=fade(.546,.692,lobe)*fade(.962,.784,lobe)
                pit+=solar*cap*bench*(.041*scar-.031*(1.-scar))
                # 裾の斜面が埋まる片側には岩屑を残す。
                canopy=fade(.33,.62,d)*fade(.949,.827,d)
                flat=-.163+.151*fade(.462,1.036,lobe)+.014*sheet+.009*shear
                pit+=.317*(1.-scar)*canopy*solar*(flat-pit)
                apron=fade(.436,.629,foot)*fade(.737,.649,foot)
                pit+=solar*apron*(.021-.016*slip+.011*sheet)*(.648+.281*fold)
                # 奥と右の環壁は斜めにずれた岩盤で分断され、崩れた岩が床まで達する。
                block=.69*u+.71*v
                cut=.71*u-.69*v+.039*sheet-.021*broken
                mass=fade(.08,.53,block)*fade(1.142,.973,radial)
                crush=fade(-.713,-.291,cut)*fade(.813,.537,cut)
                high=block+.167*np.abs(cut)+.029*shear-.012*shingle+.039*sheet
                branch=fade(-.19,-.056,cut-.174*high)
                fan=-.154+.158*fade(.297,1.048,high+.086*branch)
                fan+=.013*sheet+.009*broken+.003*shingle
                fan+=.055*fade(.488,.59,high)*fade(.89,.662,high)*branch
                notch=cut+.34*block-.36+.021*np.sin(18.*block)
                slit=np.exp(-np.square(notch/(.041+.035*fade(.33,.78,high))))
                spur=np.exp(-np.square((notch+.388*block-.063)/.046))*fade(.29,.631,block)
                fan-=.054*slit+.037*spur
                apron=fade(.225,.42,high)*fade(.694,.388,high)
                fan+=apron*(.026+.016*broken+.006*gravel)
                # 新しい崩落は環壁を削り尽くさない。割れ目では棚が切れ、
                # 両脇は崩れ残った二本の肩から下へ礫がこぼれる。
                collapse=mass*crush*(.462+.344*slit+.139*spur)
                pit+=collapse*(fan-pit)
                rim*=1.-mass*(.147+.473*slit)
                # 東壁を落ちた二つの岩棚。下段は斜めの滑落跡で途切れ、上段は縁を横切る。
                bench=fade(.063,.53,u)*fade(.436,.62,d)*fade(1.023,.935,d)
                splitface=v+.465*u-.184+.027*shear+.008*shingle
                throw=fade(-.044,.029,splitface)-fade(.292,.338,splitface)
                step=d+.074*throw+.031*sheet+.011*broken+.023*np.cos(4.6*v)
                ledge=-.149+.016*broken+.012*shear+.0024*shingle+.0018*gravel
                ledge+=.071*fade(.54,.602,step)+.073*fade(.818,.847,step)+.016*(step-.57)
                ledge+=.056*fade(.961,.997,step)-.018*slip
                brokenedge=np.exp(-np.square((splitface-.13-.433*(u-.658))/.086))
                ledge+=.017*fade(.637,.788,step)*fade(.941,.821,step)
                pit+=bench*(.742-.338*brokenedge-.265*slit)*(ledge-pit)
                rim*=1.-.543*bench*fade(.983,.871,d)
                # 日の当たる環壁でも崩れた縁でいくつかの段が切れる。
                # 線で削らず段の両端をずらし、斜面の下にこぼれ落ちた岩を残す。
                shelf=fade(.581,.942,-u)*fade(1.225,.961,d)
                toe=fade(.49,.783,d)*fade(1.017,.88,d)
                for off,angle,width,h in ((-.354,.224,.061,.031),
                            (.102,-.296,.069,.031),(.351,.224,.05,.029)):
                    edge=v-off+angle*(u+.893)+.015*broken+.011*shear+.003*gravel
                    cut=fade(width,.28*width,np.abs(edge))
                    scar=fade(-.72*width,.691*width,edge)*fade(2.57*width,1.86*width,edge)
                    slab=fade(.962,.843,d)*fade(.502,.723,d)
                    shoulder=fade(.855,.928,d)*fade(1.081,.98,d)
                    pit+=shelf*h*(.648*scar*toe-.946*cut*shoulder+
                                     slab*(.391*cut+.26*scar)*(.73+.313*shingle+.167*broken))
                    lip=fade(.891,.942,d+.018*shear)*fade(1.056,.978,d)
                    rim+=shelf*h*lip*(.219*scar-cut*(.598+.152*broken))
                    outcrop=fade(-.012,.022,edge+.54*width)*fade(.032,.011,edge)
                    pit+=shelf*toe*h*.697*fade(.924,.886,brink)*outcrop
                    fresh*=1.-shelf*shoulder*cut*.264
        if n==2:
            # 西の古い盆地は、隣の新しい孔の縁の下に埋まる。溶岩平原を浅く広く残す。
            west=d+.013*sheet-.0074*shear+.0031*shingle
            cove=fade(-.74,.826,split+.66*shear)
            wall=fade(.51,.99,west+.037*cove)
            bench=fade(.725,.781,west+.048*cove)-fade(.639,.913,west)
            floor=-.084+.0029*u-.0032*v+.0031*radial**2
            floor+=.00126*sheet+.00074*broken+.00052*shear+.00026*shingle
            pit=(1.-wall)*floor+.0223*bench
            rockfall=fade(.495,.867,d)*fade(1.181,.968,d)
            pit+=rockfall*(.0075*broken+.0043*sheet+.0033*flutes+.0013*gravel-.008*slide)
            rim*=.489+.247*cove
            # 浅い西側の裾は明るく、右の段丘は床に細長い影を落とす。
            inner=west+.034*np.sin(7.*bearing)+.022*broken+.069*cove
            trench=.017*fade(.624,.713,inner)-.017*fade(.719,.951,inner)
            trench-=.012*fade(.752,.836,inner)*fade(.946,.899,inner)
            pit+=rockfall*(trench+.014*fade(.772,.847,west)*fade(1.022,.923,west))
            rim-=rockfall*.008*fade(.046,.681,u)*(.64+.36*sheet)
            # 小さな後発の衝突。西壁に届く細い日差しと、東側の影。
            q=np.hypot(u-.071,v+.038)/.148*(1.+.025*broken+.013*shear)
            peak=.0098*np.exp(-np.square((q-1.)/.142))
            peak-=.0523*np.maximum(0.,1.-q*q)**1.28
            peak+=.0024*np.exp(-np.square((q-1.092)/.641))*shingle
            fracture*=rockfall*.689
            grit*=.32+.48*wall
        if n==4:
            # 南側の外壁。中央の鞍部を挟んで二つの肩を作り、外側に崩落土を広げる。
            # 奥の斜面から続く岩棚をなだらかな背に通し、斜光の側にだけ小さな露頭を残す。
            south=fade(-.41,-.83,v)*fade(.911,.473,np.abs(u-.118))
            front=radial-1.027-.014*sheet-.016*shear-.007*broken-.003*shingle
            spine=fade(.243,.018,np.abs(front))
            apron=fade(.542,.073,front)*fade(-.183,.02,front)
            gap=fade(.006,.256,np.abs(u-.075+.006*shingle+.019*shear))
            strata=fade(-.51,.62,.54*sheet+.384*shear+.72*broken+.218*shingle)
            crest=.039+.061*gap+.018*strata+.0063*broken+.004*sheet
            low=fade(.73,.881,radial)*fade(1.421,1.123,radial)
            rim+=south*low*(.038*spine-.593*rim)
            rim+=south*((.66*spine+.31*apron)*crest+low*(.0043*broken+.002*wings+.001*gravel))
            fresh+=spine*south*strata*.261
        depth=(r**.892)*age*(pit+rim+peak+fracture)+grit
        bed=fade(.14,.72,radial)
        worn=rock*(.067+.22*bed+.36*w)+depth+.071*(.33+w)*background
        if n==4:
            # 新しい露頭を残し、岩屑で埋まった緩斜面は峰と石棚の間だけ平らにする。
            melt=fade(1.182,.693,d)*(.934-.237*fade(-.1,.52,sheet))
            worn=melt*(depth-.51*grit+.036*background)+(1.-melt)*worn
        if n==2:
            interior=fade(1.12,.684,d)
            worn+=interior*(depth-worn)
            overlap=fade(13.47,17.46,np.hypot(x-90.,y+54.))
            rock+=fade(1.5,1.,d)*overlap*(worn-rock)
        else:
            rock+=fade(1.92,1.,d)*(worn-rock)

    # 大きな三孔の間。尖った割れ目から枝が別れ、左右で異なる高さの肩を残す。
    def channel(x0,y0,dx,dy,breadth,depth):
        scale=dx*dx+dy*dy
        t=((x-x0)*dx+(y-y0)*dy)/scale
        normal=((x-x0)*dy-(y-y0)*dx)/(scale**.5)
        line=normal+.29*sheet+.23*broken+.048*shingle+.367*np.sin(11.*t+.2)
        bank=fade(.0,.126,t)*fade(1.,.732,t)
        q=line/breadth
        low=np.exp(-np.square(q))
        ridge=np.exp(-np.square((q-1.66)/1.61))
        rock[:]+=bank*depth*((.418+.153*shear)*ridge-low*(.937+.218*sheet))
    channel(106.28,-38.89,14.66,-23.2,.468,.211)
    channel(111.68,-46.27,-.46,-10.79,.317,.159)
    channel(114.31,-51.29,10.74,-5.21,.277,.103)
    channel(123.16,-67.8,13.4,20.9,1.56,.146)
    # 南西の裾に落ちる放出物。大きい環壁から順に流れの軸を振り、床の小孔は埋めない。
    def apron(x0,y0,dx,dy,w,h,phase):
        length=np.hypot(dx,dy)
        t=((x-x0)*dx+(y-y0)*dy)/(length*length)
        lateral=((x-x0)*dy-(y-y0)*dx)/length
        bed=fade(.0,.247,t)*fade(1.,.673,t)
        belt=bed*fade(w*4.6,w*2.7,np.abs(lateral))
        taper=fade(-.69,.782,.376*sheet-.327*shear+.193*broken+
                   .613*np.sin(11.72*t+phase)+.44*np.cos(19.65*t-2.8*phase))
        tongue=.817+.143*np.cos(12.7*t+phase)+.147*sheet
        q=(lateral+.29*sheet+.13*broken+.045*shingle+
           w*(.161*np.sin(4.79*t+phase)+.18*np.cos(9.11*t)))/w
        q=q*(1.24-.42*taper)+.443*shear+.18*np.sin(31.2*t+phase)
        slab=np.exp(-q**2*(1.343+.381*np.sin(phase)))
        fan=np.exp(-((q+.7)/1.619)**2)
        slot=np.exp(-((q-1.191-.173*broken)/.618)**2)
        cover=(.38*slab+.263*fan)*tongue-.109*slot
        block=fade(.17,1.337,sheet+.446*broken+.173*shingle+.17*gravel)
        rock[:]+=belt*h*(cover*(.143+.824*taper)+(.26*block+.134*shear)*fan)
    fold=ridges(x-.41*y,.812*y+.227*x,2.319)
    apron_left=fade(-64.,-76.,y)*fade(-106.,-86.,y)*fade(69.,82.,x)*fade(111.,101.,x)
    rock+=apron_left*(.0281*fold+.035*shear+.057*np.abs(.64*sheet+.366*broken+.055*wings)
                     +.0039*shingle+.0014*gravel)
    apron(90.1,-65.9,-6.4,-33.1,1.758,.294,2.18)
    apron(89.6,-68.4,-12.2,-18.7,.968,.171,5.77)
    apron(93.3,-66.8,-1.77,-37.8,1.246,.341,4.31)
    apron(94.4,-74.2,4.21,-17.1,.672,.153,2.66)
    apron(96.7,-69.4,6.41,-24.4,1.52,.193,1.338)
    apron(109.5,-77.6,-13.83,-7.74,.979,.242,3.33)
    apron(117.3,-86.48,-12.85,-13.9,.945,.284,1.157)
    # 谷の狭い側にだけ切れた二次の崖が残る。
    channel(87.6,-68.25,-7.85,-21.01,.489,.167)
    channel(93.2,-72.86,-3.42,-19.85,.693,.084)
    channel(91.88,-79.11,4.91,-14.61,.363,.118)
    # 遠い斜面をよぎる古い砕屑層の縁。
    apron(145.8,-27.6,22.84,-10.7,1.99,.229,.18)
    apron(149.7,-19.7,24.71,-4.43,1.17,.146,2.911)
    # 沿面の礫を間欠的に飛ばす。大きな窪みの底にも小さく新しい孔を置く。
    for _ in range(297):
        cx,cy=rng.uniform(51.,162.),rng.uniform(-89.,24.)
        r=.41+2.3*rng.random()**4
        block=np.flatnonzero((abs(x-cx)<r*1.65)&(abs(y-cy)<r*1.65))
        if not len(block):continue
        d=np.hypot(x[block]-cx,y[block]-cy)/r
        d*=1.+.035*broken[block]
        rock[block]+=r*rng.uniform(.183,.674)*(1.-.71*slopes[block])*(.065*np.exp(-np.square((d-1.)/.19))
                                                -.29*np.maximum(0.,1.-d*d)**1.42)
    # 小さな衝突痕は格子を走査し直さず、各地点に重なるセルの孔を求める。
    def pocks(size,active,band):
        sx=x/size+35.698
        sy=y/size+183.758
        ix,iy=np.floor(sx).astype('i'),np.floor(sy).astype('i')
        tx,ty=sx-ix,sy-iy
        sky=rng.random((5,512,512),dtype='f')
        r0,a,b,c,amplitude=sky[:,ix%512,iy%512]
        r=.09+.246*r0*r0
        u=tx-(1.39*r+(1.-2.78*r)*a)
        v=ty-(1.39*r+(1.-2.78*r)*b)
        rho=np.hypot(u,v)/r*(1.+.057*broken)
        weight=fade(-.092,.074,active-c)
        active=weight>.0
        basin=np.maximum(0.,1.-rho**2)**1.58
        lip=np.exp(-np.square((rho-1.)/.211))
        relief=r*size*(.043*lip-.263*basin)*(.37+.65*amplitude)
        rock[active]+=relief[active]*weight[active]*band*(1.-.71*slopes[active])*fade(
            1.387,1.264,np.hypot(u[active],v[active])/r[active])
    pocks(2.94,.214+.151*scars,.728)
    pocks(1.32,.127+.143*scars,.533)
    pocks(.684,.153+.173*scars+.082*rays,.461)
    pocks(.513,.129+.077*scars,.398)
    # 地平線へ向いたときの足元と東側の丘。平原に重なる小孔も立体で刻む。
    apron=fade(-76.,-94.,y)+fade(127.,159.,x)
    # 手前の西壁でも平滑な母岩だけが残らないよう、古い噴出物の小孔を足す。
    west=fade(73.,28.,x)*fade(-39.,-71.,y)
    pocks(5.11,.329*west,.643)
    pocks(1.93,.471*west,.857)
    pocks(6.97,np.minimum(.61,.052+.418*apron),.684)
    pocks(2.04,np.minimum(.48,.07+.342*apron),.718)
    # 低い太陽を受ける手前の床には、斜めに落ちた小天体の古い痕が残る。
    bank=fade(9.12,4.62,np.hypot(x-120.1,y+77.1))
    pocks(2.46,.142*bank,.729)
    pocks(.938,.153*bank,.583)
    # 成層した斜面・外縁の砕けた岩塊。各セルで回転と縦横比を変えた角礫を置き、
    # 照明の向きに応じた短い接地影を本当の起伏で作る。格子より小さい粒は法線で表す。
    def blocks(size,seed,scale):
        apron=fade(.122,.53,broken+.14*shingle)
        cluster=slopes+.672*scars+.251*rays+.32*apron+.237*fade(-78.,-93.,y)
        if size>1.:
            cluster=(.63*stream+.532*rays+.236*scars+.37*apron)*fade(.481,.172,slopes)
        use=np.flatnonzero(cluster>.105)
        if not len(use):
            return
        u=(.876*x[use]+.482*y[use]+.043*broken[use])/size+seed
        v=(.876*y[use]-.482*x[use]+.03*shingle[use])/size+.41*seed
        i,j=np.floor(u).astype("i"),np.floor(v).astype("i")
        field=np.random.default_rng(seed).random((8,256,256),dtype='f')
        a,b,c,p,q,r,m,f=field[:,i%256,j%256]
        w=.428+.23*sheet[use]+.153*broken[use]+.218*shingle[use]
        u,v=u-i-.24-.52*a,v-j-.24-.52*b
        az=q*3.14159
        dx=(u*np.cos(az)-v*np.sin(az))/(.096+.123*r)
        dy=(u*np.sin(az)+v*np.cos(az))/(.132+.123*p)
        rho=np.power(np.abs(dx)**3.6+np.abs(dy)**3.6,1./3.6)
        chip=fade(1.12,.62,rho+.176*gravel[use])*fade(1.33,.47,dx*.7+dy*.71)
        slab=.52+np.minimum(.4,.266*dx-.169*dy+.131*gravel[use])
        mass=fade(.143,.51,w-c+.181)*(.29+.711*f)*scale*size
        weight=.037+.087*slopes[use]+.043*scars[use]+.019*apron[use]+.027*fade(-76.,-99.,y[use])
        scatter=fade(.105,.291,cluster[use])*fade(.499,.428,np.maximum(
            np.abs(u-.26+.52*a),np.abs(v-.26+.52*b)))
        weight*=1.-.344*fade(15.,12.,np.hypot(x[use]-120.1,y[use]+77.1))
        rock[use]+=chip*slab*weight*mass*(.65+.593*m)*scatter
    blocks(2.41,6411,1.166)
    blocks(1.56,4891,.983)
    blocks(.944,5087,.723)
    blocks(.488,2767,.484)
    south_wall(x,y,rock,fresh,ridges)
    ejecta(x,y,rock,fresh,ridges)
    extent=fade(11.,36.,x)*fade(196.,173.,x)*fade(-131.,-104.,y)*fade(43.,14.,y)
    points[idx,2]+=extent*(rock-background)
    regolith=obj.data.attributes.new("Highland outcrop",'FLOAT','POINT')
    relief=np.zeros(len(before),'f')
    relief[idx]=fresh*extent
    regolith.data.foreach_set('value',relief)
    retreat(obj,points[:,2]-before)


def retreat(obj,height):
    """距離に応じた起伏。既存の標高を基底にして近景の変位だけを立体で反映。"""
    import bpy
    attr=obj.data.attributes.new("Highland detail (km)",'FLOAT','POINT')
    attr.data.foreach_set('value',np.ascontiguousarray(height))
    graph=bpy.data.node_groups.new("Approach • highland detail","GeometryNodeTree")
    for direction in ('INPUT','OUTPUT'):
        graph.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
    data=graph.nodes.new('GeometryNodeInputNamedAttribute')
    data.data_type='FLOAT'
    data.inputs['Name'].default_value=attr.name
    scale=graph.nodes.new('ShaderNodeMath')
    scale.operation='MULTIPLY'
    axis=graph.nodes.new('ShaderNodeCombineXYZ')
    move=graph.nodes.new('GeometryNodeSetPosition')
    source=graph.nodes.new('NodeGroupInput')
    out=graph.nodes.new('NodeGroupOutput')
    for node,xy in zip((data,scale,axis,source,move,out),
                       ((-630,-205),(-425,-211),(-186,-164),(-186,106),(89,76),(340,75))):
        node.location=xy
    connect=graph.links.new
    connect(source.outputs[0],move.inputs['Geometry'])
    connect(data.outputs['Attribute'],scale.inputs[0])
    connect(scale.outputs[0],axis.inputs['Z'])
    connect(axis.outputs[0],move.inputs['Offset'])
    connect(move.outputs['Geometry'],out.inputs[0])
    obj.modifiers.new("Optical resolution",'NODES').node_group=graph
    # 近景の彫りを引きと共に基底に戻す。昼夜境界線・クレーター位置・視差は同じ。
    strength=scale.inputs[1]
    for g in range(2346,2373):
        strength.default_value=float(fade(2369.,2349.,g))
        strength.keyframe_insert(data_path='default_value',frame=g)
    obj.data.update()
