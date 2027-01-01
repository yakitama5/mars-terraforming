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


def lunar(take,g,rgba,info):
    h,w=rgba.shape[:2]
    s=w/1280.
    a=rgba[:,:,3:]/255.
    if g>=2352:
        return observe(take,g,rgba,info)
    # 地平線より上に月面色を延ばさない。終端だけ既存の月面現像と一致させる。
    rgb=rgba[:,:,:3]
    v=smooth(2340.,2352.,g)
    if v:
        rgb=mix(rgb,observe(take,g,rgba,info),v)
    rgb=rgb*mat([1.+.018*(1.-v),1.-.004*(1.-v),1.-.037*(1.-v)])
    if g<2317:
        # 逆光のガラスで明部を薄く拡散させつつ、月の海と高地を分離する。
        contrast=smooth(2270.,2294.,g)*smooth(2317.,2310.,g)
        shaded=fade(43.,123.,rgb[:,:,1])*fade(202.,117.,rgb[:,:,1])
        rgb-=mat([24.9,25.6,26.2])*(contrast*shaded)[...,None]
        # 海の底は黒く、日を受ける高地には白い輝き。乗算だけで白飛びさせない。
        reveal=smooth(2279.,2298.,g)*smooth(2317.,2309.,g)
        gain=fade(34.,161.,rgb[:,:,1])*fade(248.,197.,rgb[:,:,1])
        rgb+=mat([16.9,17.4,18.1])*(gain*reveal)[...,None]
    # 主焦点がガラスから月の地層へ移る間、遠景だけが白く眠らないよう中間調を焼き込む。
    relief=smooth(2308.,2315.,g)*smooth(2325.,2318.,g)
    if relief:
        level=blur(rgb[:,:,1],17.6*s)
        gain=(.145*fade(80.,172.,level)*fade(242.,202.,level)*relief)
        rgb-=gain[...,None]*mat([97.,95.,92.])
        rgb+=(rgb-blur(rgb,5.4*s))*(.213*relief)
        rgb+=(rgb-blur(rgb,18.2*s))*(.147*relief)
    contrast=smooth(2310.,2325.,g)*smooth(2350.,2337.,g)
    if contrast:
        # 晴れた内壁の凹凸を残し、影の中の標本ノイズを輪郭強調から外す。
        shadow=fade(85.,32.,blur(rgb[:,:,1],1.34*s))
        rgb=mix(rgb,blur(rgb,.695*s),(.709*contrast*shadow)[...,None])
        rgb+=(rgb-blur(rgb,1.24*s))*(.231*contrast*(1.-shadow))[...,None]
        rgb+=(rgb-blur(rgb,7.23*s))*(.134*contrast)
        rgb*=mat([1.-.016*contrast,1.-.008*contrast,1.+.011*contrast])
    # 接眼ガラスの中の地球照と青い金属の反射をほんの僅かに残す。
    sky=mat([14.6,10.3,8.7])*smooth(2313.,2297.,g)+mat([2.5,1.4,1.1])
    return rgb*a+(1.-a)*sky


def glass(g,rgba,field,info):
    """レンズ縁での分散は対物面の投影位置と半径に追従させる。"""
    h,w=rgba.shape[:2]
    s=w/1280.
    u,v,d=info["objective"]
    x,y=pixels(w)
    edge=info['objective_edge'][0]
    radius=max(1.,abs(edge[1]-v)*.91)
    t=smooth(2266.,2283.,g)*smooth(2310.,2307.,g)
    alpha=rgba[:,:,3:]/255.
    # 中に見える対物ガラスだけに、同時刻の月のもう一つの露光を通す。
    focus=smooth(DISSOLVE,2285.,g)
    f=blur(field,s*((1.-focus)*7.15+.575*smooth(2306.,2298.,g)))
    vig=np.hypot(x-u,y-v)/radius
    amount=fade(1.21,.915,vig)*smooth(2266.,2281.,g)
    back=f*amount[...,None]+objective_glow(g,info,w)*(1.-amount[...,None])
    image=rgba[:,:,:3]*alpha+back*(1.-alpha)
    if t>0. and d>0.:
        # 反射が明るい月の縁に重なる直前に、入射角と被写体の明るさで弱める。
        t=t*(.036+.964*fade(100.,12.,blur(f[:,:,1],8.*s)))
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
    return image+fill*amount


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
    if g>=1621:
        hot=np.maximum(.85*image[:,:,1]+.15*image[:,:,2]-142.,0.)
        image+=(.069*smooth(2440.,2350.,g)*blur(hot,6.*s))[...,None]
        if g<2310:
            image+=(.084*smooth(1621.,1650.,g)*smooth(2310.,2296.,g)*blur(hot,21.*s))[...,None]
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
            image=glass(g,scope,image,lens)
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
