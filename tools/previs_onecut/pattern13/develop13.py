"""パターン13の露光、光学合成、撮影票に記した原画の照合。"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
from film import OUT, ROOT
from clock9 import sha, load, save, check, frames, ease, smooth
from develop import open_air, observe, blur, mix, fade, pixels, mat, read
import cv2 as cv
import numpy as np

from schedule import DISSOLVE, OBJECTIVE, START, NEXT, scene_number
# open_air が旧作の同名モジュールを検索対象に加える前に光学系を特定する。
from window.firmament import frame, objective_glow


def get_frame(take,g):
    path=take/f"raw/{g:04}.png"
    card=load(take/f"camera/{g:04}.json")
    check(card['G']==g and card['raw']==sha(path),f"{take.name}: 撮影票 G{g}")
    img=read(path)
    h,w,c=img.shape
    check(img.dtype==np.uint8 and c==4 and h*16==w*9 and card['stamp']['width']==w,path.name)
    return img.astype("f"),card


def phases(rgb,info,width):
    """光源の反対側が少し沈む月。カメラから月球への光線ごとに月縁の入射角を解く。"""
    from optics.path import R
    x,y=pixels(width)
    cam=info['exposure']
    position=mat(info['location'])
    matrix=mat(cam['matrix'])
    a,b,c=-position@matrix[:3,:3]
    f=1280.*cam['focal']/cam['sensor']
    u=(x-640.+1280.*cam['shift'][0])/f
    v=(360.-y+1280.*cam['shift'][1])/f
    # 遠く小さい像でも桁落ちを避けるため、光線との外積から半径方向の距離を出す。
    d2=((b+c*v)**2+(a+c*u)**2+(a*v-b*u)**2)/((1.+u*u+v*v)*R*R)
    normal=np.sqrt(np.maximum(0.,1.-d2))
    shoulder=fade(.967,.153,normal)
    grazing=fade(.34,.038,normal)
    # 薄く見える地層に沿った接線方向の明滅は、解像力の範囲で光学的に落とす。
    soft=mix(rgb,blur(rgb,1.32*width/1280.),(.775*grazing)[...,None])
    return soft*(1.-.237*shoulder-.098*grazing)[...,None]


def lunar(take,g,rgba,info):
    h,w=rgba.shape[:2]
    s=w/1280.
    a=rgba[:,:,3:]/255.
    if g>=2352:
        return observe(take,g,rgba,info)
    # 地平線より上に月面色を延ばさない。終端だけ既存の月面現像と一致させる。
    rgb=rgba[:,:,:3]
    # 低空の遅い横移動では内壁への照り返しを保つ。夜空を戻す時計は旧版と同じ。
    t=info.get("terrain_time",g)
    v=smooth(2340.,2352.,g) if t==g else smooth(2345.,2352.,g)
    if v:
        rgb=mix(rgb,observe(take,g,rgba,info),v)
    rgb=rgb*mat([1.+.018*(1.-v),1.-.004*(1.-v),1.-.037*(1.-v)])
    # 接眼部からは淡く青い月を眺め、地形がほどける時点で月面の灰色へ戻す。
    dawn=smooth(2298.,2310.,g)*smooth(2321.,2310.,g)
    rgb*=mat([1.-.0147*dawn,1.,1.+.0156*dawn])
    if g<2317:
        # 逆光のガラスで明部を薄く拡散させつつ、月の海と高地を分離する。
        contrast=smooth(2270.,2294.,g)*smooth(2317.,2310.,g)
        shaded=fade(43.,123.,rgb[:,:,1])*fade(202.,117.,rgb[:,:,1])
        # 海と高地の境の細粒は小さな対物の再現範囲に収める。円周の外の黒は混ぜない。
        screen=smooth(2288.,2304.,g)*smooth(2316.,2309.,g)
        if screen:
            median=blur(rgb,.913*s)
            part=fade(.971,.999,blur(a[:,:,0],1.13*s))
            scatter=fade(46.,111.,median[:,:,1])*fade(231.,148.,median[:,:,1])
            rgb=mix(rgb,median,(part*(.194+.291*scatter)*screen)[...,None])
        # 望遠鏡越しの光学的なかぶりで、海の中の小さな暗部と高地の差を和らげる。
        if screen:
            bloom=blur(rgb,3.73*s)
            shadow=fade(151.,62.,rgb[:,:,1])*part
            rgb=mix(rgb,bloom,(.168*shadow*screen)[...,None])
        rgb-=mat([10.9,11.5,12.1])*(contrast*shaded)[...,None]
        # 海の底は黒く、日を受ける高地には白い輝き。乗算だけで白飛びさせない。
        reveal=smooth(2279.,2298.,g)*smooth(2317.,2309.,g)
        gain=fade(34.,161.,rgb[:,:,1])*fade(248.,197.,rgb[:,:,1])
        rgb+=mat([12.8,14.4,15.5])*(gain*reveal)[...,None]
        # 中間調をわずかに開き、月の海に囲まれた明るい高地を見せる。
        high=fade(138.,213.,rgb[:,:,1])*fade(249.,222.,rgb[:,:,1])
        # レンズからの離脱。地形の輪郭を二つの倍率で同時に強調せず、斜光が立つ前に余韻を抜く。
        rgb+=((rgb-blur(rgb,5.6*s))*.144+high[...,None]*mat([18.1,19.,19.5]))*reveal
        ground=smooth(2308.,2314.,g)*smooth(2317.,2314.,g)
        rgb+=((rgb-blur(rgb,14.*s))*.167-high[...,None]*mat([7.,8.,10.]))*ground
        if reveal:
            rgb=mix(rgb,phases(rgb,info,w),reveal)
    # 主焦点がガラスから月の地層へ移る間、遠景だけが白く眠らないよう中間調を焼き込む。
    relief=smooth(2307.,2314.,g)*smooth(2323.,2314.,g)
    if relief:
        level=blur(rgb[:,:,1],17.6*s)
        gain=(.176*fade(80.,172.,level)*fade(242.,202.,level)*relief)
        rgb-=gain[...,None]*mat([97.,95.,92.])
        # 大きな段丘の遠景だけに現れる一画素の影を、現像レンズの解像幅で平均する。
        fine=fade(153.,93.,rgb[:,:,1])*relief
        rgb=mix(rgb,blur(rgb,1.047*s),(.514*fine)[...,None])
        rgb+=(rgb-blur(rgb,5.4*s))*(.171*relief)
        rgb+=(rgb-blur(rgb,18.2*s))*(.187*relief)
    leaving=smooth(2353.,2341.,g) if t==g else smooth(2352.,2346.,g)
    contrast=smooth(2309.,2323.,g)*leaving
    if contrast:
        # 晴れた内壁の凹凸を残し、影の中の標本ノイズを輪郭強調から外す。
        shadow=fade(85.,32.,blur(rgb[:,:,1],1.34*s))
        rgb=mix(rgb,blur(rgb,.695*s),(.709*contrast*shadow)[...,None])
        rgb+=(rgb-blur(rgb,1.24*s))*(.231*contrast*(1.-shadow))[...,None]
        rgb+=(rgb-blur(rgb,7.23*s))*(.134*contrast)
        # 岩肌を見せる局所の濃度と、月光の色温度を別々に戻す。
        # 影の立つ時間に色を一気に切り替えると、無彩色に近い面で色差の段階が目につく。
        tint=smooth(2352.,2336.,g) if t!=g else leaving
        tint*=smooth(2313.,2327.,g)
        rgb*=mat([1.-.016*tint,1.-.008*tint,1.+.011*tint])
    # 日の低い地形をかすめる間だけ中間調を落とす。底の黒と照り返しを切り捨てない。
    low=smooth(2314.,2327.,g)*(smooth(2353.,2342.,g) if t==g else smooth(2352.,2347.,g))
    if low:
        green=rgb[:,:,1]
        depth=fade(0.,67.,green)*fade(171.,108.,green)
        shine=fade(130.,202.,green)*fade(259.,226.,green)
        level=10.*shine-16.*depth-4.*fade(0.,21.,green)*fade(100.,46.,green)
        # 中央丘の壁には地球照で既に段差が残る。空との境界に作用させず、
        # 明るい縁に反射したわずかな光だけを暗部の階調に戻す。
        soft=fade(15.,58.,green)*fade(100.,57.,green)
        level+=soft*(14.2+np.clip(green-blur(green,4.1*s),-7.,7.)*.841)
        # 内壁の暗い階段に残る間接光を広い階調で出す。空と直射部には入れない。
        # 隆起をまたぐときは明るい縁からのにじみを除き、微小な石の粒を強調しない。
        steps=smooth(2319.,2329.,g)*smooth(2346.,2338.,t)
        if steps:
            shelf=fade(11.,53.,green)*fade(130.,64.,green)
            support=fade(105.,58.,green)
            base=blur(np.minimum(green,72.)*support,13.6*s)/np.maximum(.05,blur(support,13.6*s))
            rise=blur(np.minimum(green,70.),1.36*s)-base
            level+=steps*shelf*(9.9+np.clip(rise,-10.8,11.4)*.826)
        balance=smooth(2314.,2327.,g)*smooth(2352.,2336.,g) if t!=g else low
        rgb+=low*level[...,None]+balance*fade(20.,94.,green)[...,None]*mat([-2.,0.,2.])
    # 太陽が傾き、クレーターの内壁に落ちる影が急に深くなる。
    # 高地のハイライトを残しつつ、地球照のある暗部を数コマかけて落ち着かせる。
    direct=smooth(2311.,2319.,g)*smooth(2326.,2319.,g)
    if direct:
        grade=rgb[:,:,1]
        bounce=fade(122.,46.,grade)*fade(0.,23.,grade)
        light=fade(107.,171.,grade)*fade(244.,199.,grade)
        rgb+=((23.6*bounce+5.07*light)*direct)[...,None]*mat([1.017,1.,.962])
    # 接眼ガラスの中の地球照と青い金属の反射をほんの僅かに残す。
    sky=mat([14.6,10.3,8.7])*smooth(2313.,2297.,g)+mat([2.5,1.4,1.1])
    return rgb*a+(1.-a)*sky


def glass(g,rgba,field,info,disk,coverage):
    """レンズ縁での分散は対物面の投影位置と半径に追従させる。"""
    h,w=rgba.shape[:2]
    s=w/1280.
    u,v,d=info["objective"]
    x,y=pixels(w)
    edge=info['objective_edge'][0]
    radius=max(1.,abs(edge[1]-v)*.91)
    t=smooth(2266.,2283.,g)*smooth(2310.61,2308.92,g)
    alpha=rgba[:,:,3:]/255.
    # 中に見える対物ガラスだけに、同時刻の月のもう一つの露光を通す。
    focus=smooth(DISSOLVE,2285.,g)
    if 2275<g<2310:
        # 窓越しに見ていた星野。筒の実軸を中心に月の視半径から角倍率を求める。
        from sea.sky import points
        rot=mat(info['exposure']['matrix'])[:3,:3]
        view=dict(rotation=rot,focal=disk[2]/np.tan(.055),center=(disk[0]/1280.,disk[1]/720.))
        signal=points(dict(view=view),w)
        gain=3.74*smooth(2275.,2290.,g)*smooth(2310.,2306.,g)
        field=field+(signal*gain*fade(54.,26.,field[:,:,1]))[...,None]*mat([1.,.966,.931])
    spread=blur(field,s*((1.-focus)*6.27+.415*smooth(2306.,2298.,g)))
    # 対物ガラス越しの像。通り抜ける直前には倍率が戻り、縁だけが先に伸びる。
    # G2307で月が原画の上下に接する。画角外の月面を引き伸ばさず、
    # 円盤全体が原画内にある間に倍率を戻す。画角の外は暗い空として扱う。
    stage=smooth(2281.,2300.,g)*smooth(2307.,2300.,g)
    f=spread
    if stage and d>0.:
        # 上下の画角端に月が届いた原画にはこの屈折率を適用できない。
        margin=max(2,int(round(2.*s)))
        check(max(coverage[:margin].max(),coverage[-margin:].max())==0.,
              f'対物の屈折に必要な月の外側がない G{g}')
        radial=((x-u)**2+(y-v)**2)/(radius*radius)
        curve=.164-.074*np.minimum(radial,1.)
        j=u+(x-u)*(1.+stage*curve)
        k=v+(y-v)*(1.+stage*curve)
        f=cv.remap(spread,mat(j*s-.5),mat(k*s-.5),cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT)
    vig=np.hypot(x-u,y-v)/radius
    amount=fade(1.21,.915,vig)*smooth(2266.,2278.,g)
    back=f*amount[...,None]+objective_glow(g,info,w)*(1.-amount[...,None])
    image=rgba[:,:,:3]*alpha+back*(1.-alpha)
    if t>0. and d>0.:
        # 反射が明るい月の縁に重なる直前に、入射角と被写体の明るさで弱める。
        # ガラス面の虚像は月面にも重なる。映り込みの下にある地表の明暗は透過させる。
        brightness=blur(f[:,:,1],9.8*s)
        film_light=t*(.57+.43*fade(226.,26.,brightness))
        t=t*(.071+.929*fade(137.,12.,brightness))
        optical=fade(.486,.89,vig)*fade(1.35,1.12,vig)
        xn,yn=(x-u)/radius,(y-v)/radius
        # ガラスの両側の冷色と燭光の反射。対物の円弧の内側でだけ溶かす。
        bend=(xn-yn)*.70710678
        strip=fade(.59,.93,abs(bend))*np.exp(-np.square((vig-.906)/.0125))
        line=fade(.905,.985,abs(bend))*np.exp(-np.square((vig-.965)/.0071))
        image+=((strip*31.2+line*77.3)*t)[...,None]*mat([1.31,1.06,.863])
        # 研磨したガラスに映る窓枠の像。縁に近い側の小さな青い弧と、その内側の鈍い反射。
        dot=(.812*xn-.584*yn)
        gleam=np.exp(-np.square((vig-.895)/.014))*fade(.45,.779,dot)*fade(.954,.904,vig)
        tint=np.exp(-np.square((vig-.932)/.0079))*fade(.683,.884,dot)
        edge_light=(gleam*.461+.63*tint)*t*smooth(2290.,2299.,g)
        image+=edge_light[...,None]*mat([43.2,31.6,21.7])
        # 接近する対物レンズの小口。月を横切らず、筒の内壁をなぞって外へ抜ける。
        slide=smooth(2301.,2309.,g)
        ghost=np.exp(-np.square((vig-.942)/.018))*fade(.47,.85,-dot-.081*xn)
        image+=(t*ghost)[...,None]*mat([9.,15.,19.])
        # 空を向く表面と、工房を映す裏面の弧。接近に従い二つの間隔が開く。
        clear=fade(.463,.844,-.741*xn-.671*yn)*smooth(2297.,2303.,g)
        trace=np.exp(-np.square((vig-.897+.022*slide)/.0065))
        color=np.exp(-np.square((vig-.924-.008*slide)/.018))
        image+=((trace+.32*color)*t*clear)[...,None]*mat([34.,27.,19.])
        # 窓格子を通った二筋。凸面の周囲に沿って像が滑り、明るい側の二面目が内側に離れる。
        cross=(.584*xn+.812*yn)-.118+.103*slide
        raked=vig-.894-.038*cross+.013*slide
        window=np.exp(-np.square(raked/.050))
        bar=np.exp(-np.square((raked-.022)/.012))
        opening=fade(.786,.922,dot)*fade(.34,.092,abs(cross))
        frame=1.-.577*np.exp(-np.square((cross-.061)/.039))
        flare=opening*frame*(window+.564*bar)
        corona=fade(.63,.92,dot)*np.exp(-np.square((raked+.021)/.124))
        strength=smooth(2278.,2297.,g)*smooth(2310.,2308.25,g)
        image+=((flare+.218*corona)*strength*t)[...,None]*mat([68.,62.,55.])
        # レンズの表裏で明暗が逆転する窓の映り込み。ガラスの傾きで台形に縮み、
        # 手前側の面が奥の面よりわずかに速く画面を横切る。
        tangent=.584*xn+.812*yn
        film=fade(.725,.904,vig)*fade(.998,.946,vig)
        for face,pan,edge_gain in ((1.,.084,.941),(-1.,.071,.758)):
            a=face*tangent+pan-.084*slide
            # 入射角が浅くなるにつれ、裏面の二重像は小口寄りに残る。
            slip=(.133 if face<0 else .089)*slide
            b=vig-.808-.107*a+.077*slide+.481*a*a-slip
            room=fade(.291,.211,abs(a))*fade(.592,.71,dot*face)
            pane=fade(-.117,-.042,b)*fade(.097,.053,b)
            rail=1.-.271*fade(.031,.006,abs(b+.018))
            mullion=1.-.429*fade(.043,.007,abs(a-.023-.36*b))
            # 窓の光が曲面をかすめると、金属よりわずかに内側で
            # 対物の裏面に鈍い弧が残る。月の縁も通るので照度に応じて弱める。
            arc=vig-.824+.154*slide-.063*a+.273*a*a-1.58*slip
            diffuse=np.exp(-np.square(arc/.113))+.49*np.exp(-np.square((arc+.016)/.022))
            shoulder=fade(.326,.628,dot*face)*fade(.286,.105,abs(a))
            # 反射の中を窓の桟だけが横切る。明部にも薄く筋を残す。
            mull=1.-.533*np.exp(-np.square((a-.074-.263*arc)/.029))
            seam=np.exp(-np.square((arc-.057-.031*a)/.0083))*fade(.199,.087,abs(a))
            reflection=(diffuse+.379*seam)*shoulder*strength*(1.-.246*slide)*film_light*edge_gain*rail*mull
            image+=reflection[...,None]*mat([43.7,37.,30.2] if face>0 else [30.8,26.9,21.9])
            # 小口の反射だけに残る青紫と琥珀。表裏と視差に応じて幅と位置を分ける。
            edge=vig-.921+.039*slide+.085*a+.231*a*a
            beam=fade(.837,.893,face*dot)*fade(.254,.078,abs(a+.064))
            violet=np.exp(-np.square((edge+.0065)/.013))*beam
            amber=np.exp(-np.square((edge-.014)/.0083))*beam
            image+=((violet*strength*t)[...,None]*mat([34.,12.,25.])+
                    (amber*strength*t)[...,None]*mat([7.,25.,45.]))
            reflected=room*pane*rail*mullion
            bevel=room*fade(.027,.008,abs(b-.079))*fade(.0,.15,a)
            level=(.631+.369*film)*(1.107*reflected+1.36*bevel)
            level*=fade(.995,.942,vig)
            image+=(level*edge_gain*film_light*strength)[...,None]*mat([48.,42.,35.])
        glancing=fade(.576,.873,np.abs(xn))*(.75-.25*yn)
        caustic=np.exp(-np.square((vig-.973+.053*slide)/.012))*glancing
        glimmer=np.exp(-np.square((vig-.951+.053*slide)/.049))*glancing
        image+=((caustic+.28*glimmer)*t*slide)[...,None]*mat([46.,38.,34.])
        # すりガラスの小口。裏面に映る細い弧は、近づくほど主面から離れていく。
        spread=np.clip(.0067/max(d,.025),.009,.111)
        surface=np.exp(-np.square((vig-.926+.14*spread)/.0049))*fade(.441,.87,abs(dot))
        edge=np.exp(-np.square((vig-.906+.18*spread)/.010))*fade(.438,.81,-dot)
        image+=(t*surface)[...,None]*mat([41.1,30.1,24.7])
        image+=(t*edge)[...,None]*mat([14.1,22.5,32.6])
        fall=fade(54.,271.,radius)*t*optical
        # 月の縁を過ぎる一瞬だけ、ガラス内の屈折光が波長ごとに分かれる。
        skim=smooth(2295.,2307.,g)*smooth(2310.8,2309.,g)
        if skim:
            limb=np.hypot(x-disk[0],y-disk[1])/max(1.,disk[2])
            arc=np.exp(-np.square((limb-.882-.068*slide)/.104))
            hue=fade(.024,.814,dot)*fade(1.072,.931,vig)
            fall+=.452*skim*arc
            foot=np.exp(-np.square((limb-1.006+.052*slide)/.048))
            image+=((foot+.31*arc)*skim*hue)[...,None]*mat([18.3,15.7,13.5])
        for i,k in ((0,.837),(2,-.79)):
            j=x+fall*k*xn
            l=y+fall*k*yn
            image[:,:,i]=cv.remap(image[:,:,i],mat(j*s-.5),mat(l*s-.5),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    # 薄いガラス面をカメラが抜ける前に、最後の映り込みを消す。
    return mix(image,field,ease(2308.,2312.,g))


def lantern(g,image):
    """ガラスの中の煤けた部分に、隣の炎の散乱光を少量返す。"""
    amount=smooth(1610.,1640.,g)*smooth(1716.,1700.,g)
    if not amount:
        return image
    scale=image.shape[1]/1280.
    b,v,r=cv.split(image)
    # 透過の薄い箇所だけ。芯の青い根元、桟、真鍮は飽和させない。
    haze=blur(fade(175.,238.,v)*fade(211.,252.,r),(22.+29.*smooth(1648.,1694.,g))*scale)
    warm=haze*fade(246.,118.,v)*fade(6.,71.,v)*fade(-4.,42.,v-b)
    flame=fade(.33,.649,haze)*fade(203.,119.,v)
    fill=warm[...,None]*mat([11.,19.,33.])+flame[...,None]*mat([6.,9.,24.])
    # 熱い縁を抜けた光が同じ硝子の内面で返る。隙間にも橙の長波長が残る。
    far=blur(fade(157.,219.,v)*fade(201.,248.,r),scale*(58.+69.*smooth(1644.,1690.,g)))
    holes=fade(.047,.39,far)*fade(209.,96.,v)*fade(25.,74.,v)*fade(15.,64.,v-b)
    fill+=holes[...,None]*mat([13.4,26.4,51.7])
    amber=fade(.033,.207,far)*fade(187.,83.,v)*fade(13.,73.,v-b)*fade(102.,26.,r-v)
    fill+=amber[...,None]*mat([9.,1.2,38.7])
    # 光源の広さに対して明るく潰れた部分の、白い芯と橙の外縁を分ける。
    band=fade(78.,183.,v)*fade(252.,193.,v)*fade(163.,251.,r)
    fill-=band[...,None]*mat([17.2,8.3,1.1])
    # 油の炎だけは白い柱の左右で熱い舌が行き来する。吹きガラスを透かした
    # 中間調を締め、乳白色の面に埋もれていた明暗を戻す。微細な火の粉や粒は増やさない。
    printed=image+fill*amount
    # ガラスの端で重なる発光層にだけ油の琥珀色を戻す。芯の青や桟の黒は守る。
    olive=fade(59.,134.,v)*fade(247.,177.,v)*fade(99.,14.,r-v)*fade(17.,73.,v-b)
    printed+=olive[...,None]*mat([6.7,-18.5,38.6])*amount
    # 赤熱した芯から立ち上がる気化層。黄白の内側から、透ける琥珀色へ続ける。
    # 炎の形は体積の露光に任せ、色温度と局所コントラストだけを現像で分ける。
    front=fade(43.,131.,v-b)*fade(122.,225.,r)
    root=fade(181.,251.,r)*fade(129.,195.,v)*fade(254.,232.,v-b*.036)
    gas=fade(57.,146.,v)*fade(12.,41.,v-b)*fade(131.,201.,r)
    core=fade(132.,213.,v)*fade(248.,220.,v)*fade(19.,64.,v-b)
    printed+=amount*(root[...,None]*mat([-23.1,12.8,2.7])
                    +front[...,None]*mat([7.1,2.6,28.1])
                    +gas[...,None]*mat([-4.7,7.4,11.5])
                    +core[...,None]*mat([-9.1,6.1,.0]))
    crossing=smooth(1663.,1693.,g)*smooth(1709.,1698.,g)
    scatter=blur(fade(148.,221.,v),scale*109.)*fade(194.,43.,v)
    shadow=fade(11.,71.,r)*fade(187.,43.,v)
    printed+=crossing*(scatter[...,None]*mat([14.,31.,59.])
                      +shadow[...,None]*mat([6.,11.,33.]))
    # 最後の寄りでも二層の間にある薄い煤の暗さを残す。
    shoulder=fade(152.,218.,v)*fade(252.,211.,v)
    printed-=crossing*shoulder[...,None]*mat([.0,7.1,1.2])
    column=blur(v,3.11*scale)
    pocket=column-blur(column,44.*scale)
    printed+=crossing*(pocket*gas*fade(242.,176.,v))[...,None]*mat([.351,.268,.123])
    strength=smooth(1610.,1640.,g)*smooth(1703.,1680.,g)
    if not strength:return printed
    column=blur(v,3.1*scale)
    detail=column-blur(column,23.*scale)
    fire=fade(77.,183.,column)*fade(154.,244.,r)
    contrast=detail*fire*fade(245.,163.,v)
    dark=fade(1.,81.,v)*fade(195.,95.,v)
    tempered=printed*(1.-dark[...,None]*mat([.302,.352,.304]))
    tempered+=contrast[...,None]*mat([.651,.604,.317])
    # 炎に近い真鍮では濡れた縁だけが先に白くなる。熱源の広がりから
    # 外れた二次反射は約半段落とし、外の桟より芯へ目を向ける。
    belt=smooth(1633.,1655.,g)*smooth(1704.,1684.,g)
    if belt:
        steel=fade(.23,.034,far)*fade(63.,139.,r)*fade(33.,88.,v)
        tempered*=1.-(belt*steel)[...,None]*mat([.138,.222,.253])
        # 上昇する黄色い炎と青い根元が重なる半透明の層に暖かい散乱光を返す。
        # 編み芯の暗い綿や、気化層の青い端を持ち上げない。
        foot=fade(.053,.276,far)*fade(158.,233.,r)*fade(103.,164.,v)
        foot*=fade(216.,168.,v)*fade(91.,38.,v-b)*fade(106.,41.,r-v)
        tempered+=(belt*foot)[...,None]*mat([-14.7,22.8,39.6])
    return mix(printed,tempered,strength)


def finish(g,image):
    h,w=image.shape[:2]
    s=w/1280.
    x,y=pixels(w)
    if 1620<=g<2280:
        stop=np.square((x-640.)/846.)+np.square((y-360.)/602.)
        vig=smooth(1620.,1680.,g)*smooth(2280.,2256.,g)
        image=image*(1.-.188*vig*stop)[...,None]
    heat=smooth(1651.,1707.,g)*smooth(1734.,1712.,g)
    if heat:
        a=blur(fade(153.,254.,image[:,:,1]),min(40.*s,31.))
        image=mix(image,mat([227.,243.,255.]),(a*.145*heat)[...,None])
        # 芯を通り抜ける瞬間だけレンズ内の散乱が増す。炎の陰影と橙の縁を最後まで残す。
        summit=smooth(1685.,1709.,g)*smooth(1731.,1712.,g)
        if summit:
            spill=blur(fade(81.,208.,image[:,:,1]),56.*s)
            image=mix(image,mat([235.,247.,255.]),(summit*(.085+.276*spill))[...,None])
    if g>=1621:
        hot=np.maximum(.85*image[:,:,1]+.15*image[:,:,2]-142.,0.)
        image+=(.069*smooth(2440.,2350.,g)*blur(hot,6.*s))[...,None]
        if g<2310:
            image+=(.084*smooth(1621.,1650.,g)*smooth(2310.,2296.,g)*blur(hot,21.*s))[...,None]
    weave=smooth(1702.,1709.5,g)*smooth(1720.,1712.,g)
    if weave:
        # 寄りでは油の気流、引きでは蝋の芯。最も明るい部分は共通の色温度へ寄せ、
        # 火屋と部屋の色は周縁に残す。芯の手前で開いた光の散乱をわずかに長くする。
        light=image[:,:,1]
        bright=fade(132.,227.,light)
        middle=fade(11.,104.,light)*fade(197.,106.,light)
        flare=blur(image,37.*s)
        image=mix(image,flare,(.21+.264*bright)[...,None]*weave)
        orange=mat([2.3,1.5,-1.7]) if g<=1710 else mat([-4.4,1.7,2.7])
        image+=weave*bright[...,None]*orange
        # 暗い側では縁の琥珀色が先に見える。
        rim=mat([6.6,2.9,1.5]) if g<=1710 else mat([2.,4.7,7.3])
        image+=weave*middle[...,None]*rim
        # 火屋の奥側に向かう時だけ、複数の返りが一つに重なりすぎないようにする。
        far=fade(801.,1198.,x)*fade(55.,124.,light)
        fall=smooth(1708.3,1710.45,g)*smooth(1711.5,1710.,g)
        image-=(far*fall)[...,None]*mat([12.6,9.8,6.3])
    rng=np.random.default_rng(900000+g)
    seed=rng.standard_normal((h,w),dtype="f")
    grain=(.39+.74*fade(2.,55.,image[:,:,1]))*(seed-blur(seed,.91))
    image+=grain[...,None]*(.65 if w<1280 else 1.)
    if g>=2352:
        # 改訂1の引きに向けて、月の高地の最小解像幅を同じ輪郭の勾配に戻す。
        image=mix(image,blur(image,.465*s),smooth(2352.,2367.,g))
    return np.clip(np.rint(image),0.,255.).astype('uint8')


def develop(dest,g,takes):
    refs={}
    cards={}
    def source(key):
        folder=takes[key]
        rgba,card=get_frame(folder,g)
        refs[key]=dict(take=str(folder.relative_to(OUT)),raw=card['raw'],
                       camera=sha(folder/f"camera/{g:04}.json"))
        cards[key]=card["camera"]
        return rgba,card['camera']
    if g<=1710:
        from sea.sky import develop as sea
        img,info=source("sea")
        image=lantern(g,sea(g,img,info))
    elif g<DISSOLVE:
        key="bench" if g<2011 else "window"
        img,info=source(key)
        if 'moon' in info and key=='window':
            image=frame(g,img,info)
        else:
            image=img[:,:,:3]*img[:,:,3:]/255.
    else:
        moon,info=source('moon')
        image=lunar(takes['moon'],g,moon,info)
        if g<=OBJECTIVE:
            scope,lens=source('window')
            check(scope.shape==moon.shape,'対物と月面カメラの画寸')
            image=glass(g,scope,image,lens,info['disk'],moon[:,:,3])
    final=finish(g,image)
    path=dest/f'plates/{g:04}.png'
    ticket=dest/f'camera/{g:04}.json'
    if path.exists() or ticket.exists():
        check(load(ticket)["sources"]==refs and np.array_equal(final,read(path)),
              f'内容が異なる G{g} は新テイクで現像してください')
        return
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".writing.png")
    check(cv.imwrite(str(tmp),final,[cv.IMWRITE_PNG_COMPRESSION,3]),path)
    tmp.replace(path)
    cut,local=scene_number(g)
    save(ticket,dict(G=g,cut=cut,F=local,sources=refs,sha256=sha(path),
                     mean=round(float(final[:,:,1].mean()),4),camera=cards))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output')
    parser.add_argument('frames')
    for key in ('sea','bench','window','moon'):
        parser.add_argument('--'+key)
    parser.add_argument('--jobs',type=int,default=3)
    args=parser.parse_args()
    picks=frames(args.frames,START[0],NEXT-1)
    check(re.fullmatch(r'[A-Za-z][\w-]*',args.output),'現像先')
    dest=OUT/'Print'/args.output
    takes={key:OUT/val for key,val in vars(args).items()
           if key in ("sea","bench","window","moon") and val}
    for folder in takes.values():
        check(folder.resolve().is_relative_to(OUT),folder)
    if any(g>=2352 for g in picks):
        # 雲の再積分中は既存の撮影器の寸法が一時的に変わる。開始前に1度だけ生成。
        open_air(max(1280,load(takes['moon']/'take.json')['width']))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(lambda g:develop(dest,g,takes),picks))
    print(dest,len(picks))


if __name__=='__main__':
    main()
