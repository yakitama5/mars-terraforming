"""帆の透過光と船体の返り。位置は各撮影票の視線、船体座標、足のポーズから取る。"""
import math

import cv2 as cv
import numpy as np

from clock9 import smooth
from develop import fade, mat, pixels
import weather


def contact(g,info,image):
    """観測に入る両足。傾斜した甲板上の遮光量を左右の靴の長さ、向きから求める。"""
    from sea.glints import xyz
    w=image.shape[1]
    eye=mat(info['deck_local'])
    axes=mat(xyz(info['pose']))
    rays=weather.directions(info['view'],w).reshape(4,3)[1:]@axes
    y,x=np.ogrid[:w*9//16,:w]
    x,y=x.astype('f'),y.astype('f')
    a,b,c=[origin+x*u+y*v for origin,u,v in rays.T]
    # deck.floor(x)=3.37-.149*(x+5.9)
    distance=(eye[2]-3.37+.149*(eye[0]+5.9))/np.maximum(.001,-c-.149*a)
    weight=.0
    for side,sign in (('R',-1.),('L',1.)):
        # watch.pose の足先。天測後の踏み替えは画面外。
        ox,oy,_=info['navigator']['deck']['ankle.'+side]
        dx=eye[0]+distance*a-ox
        dy=eye[1]+distance*b-oy
        theta=.967+.105*sign
        tx,ty=math.sin(theta),-math.cos(theta)
        along=dx*tx+dy*ty-.054
        across=dx*ty-dy*tx
        area=np.square(along/.192)+np.square(across/.093)
        weight=weight+.386*np.exp(-area*.741)+.167*np.exp(-area*.166)
    image*=1.-(weight*smooth(1402.,1416.,g)*smooth(1441.,1436.,g))[...,None]


def expose(g,info,result):
    w=result.shape[1]
    if 1295<g<1322:
        # 布の背面の照り。月の射影方向から、旧画のハイライトへ滑らかに戻す。
        x,y=pixels(w)
        a,b,c=mat(info['view']['rotation']).reshape(3,3).T@mat(info['moon'])
        f=info['view']['focal']/-c
        t=smooth(1298.,1314.,g)
        u=x-(640.+f*a+108.*(1.-t))
        v=y-(360.-f*b+363.-195.*t)
        spread=116.+t*30.
        # 密な糸で落ちる光は折り目にも連続。布越しに角径が変わるのに合わせ裾を広げる。
        r2=(u*u+v*v)/(spread*spread)
        reach=.881*np.exp(-.579*r2)+.119*np.exp(-.229*r2)
        grey=result[:,:,1]
        amount=smooth(1295.,1304.,g)*smooth(1322.,1312.,g)
        amount+=.164*math.exp(-.5*((g-1304.5)/1.89)**2)
        # 檣の後ろの散乱光は帆面の照明で受ける。ここでは一瞬だけ増感しない。
        # 経糸と縫い代に回る散乱光を、同じ帆の局所的な透過量から求める。
        # 索が光路を横切る前に消し、継ぎ目の暗さと凹凸を残す。
        s=w/1280.
        diff=cv.GaussianBlur(grey,(0,0),35.2*s)
        cover=smooth(1294.,1298.,g)*smooth(1317.,1313.,g)
        halo=cover*fade(26.,97.,diff)*np.maximum(0.,diff-grey)
        halo+=cover*np.maximum(.0,cv.GaussianBlur(grey,(0,0),81.*s)-grey)*.236
        # 先に縫い代を満たし、その明るさから残る露光量を決めて濃淡の逆転を防ぐ。
        result+=halo[...,None]*mat([.601,.592,.57])
        lit=result[:,:,1]
        pass_light=.46*diff+.54*lit
        weight=amount*reach*fade(10.,49.,pass_light)*np.clip((182.-lit)/124.,.0,1.)
        result+=weight[...,None]*mat([54.,59.,61.])
        # 縫い目で暗くなる細い陰と織り糸を残し、面ごとの散乱の幅だけを合わせる。
        # 旧画で画外まで上昇した月と重なっていた透過光を、檣の通過に沿って月心へ戻す。
        if g<1320:
            green=result[:,:,1]
            broad=cv.GaussianBlur(green,(0,0),21.*s)
            lag=389.*smooth(1323.,1294.,g)
            lag+=26.*smooth(1299.,1307.,g)*smooth(1318.,1312.,g)
            r2=(u/161.)**2+((y-(360.-f*b+lag))/148.)**2
            spot=np.exp(-.5*r2)
            target=51.+101.*spot
            mix=.736*smooth(1295.,1300.,g)*smooth(1320.,1315.,g)
            weight=fade(20.,62.,broad)*fade(.014,.19,spot)*mix
            result+=((target-broad)*weight)[...,None]*mat([.933,1.,1.02])
    if 1317<g<1336:
        # 月心はカメラと船体の動きから再投影。黒い索はそのまま通し、帆に届く光だけを扱う。
        x,y=pixels(w)
        a,b,c=mat(info['view']['rotation']).reshape(3,3).T@mat(info['moon'])
        f=info['view']['focal']/-c
        dx=x-(640.+f*a)
        dy=y-(360.-f*b)
        radius=.061*f
        catch=smooth(1317.,1324.,g)*smooth(1336.,1325.,g)
        through=fade(49.,104.,result[:,:,1])
        core=np.exp(-.5*(dx**2+dy**2)/(1.08*radius)**2)
        haze=np.exp(-.5*(dx**2+dy**2)/(2.86*radius)**2)
        back=through*catch*(1.+.17*smooth(1321.,1324.,g)*smooth(1328.,1324.,g))
        # 繊維の明暗が逆転しないように高輝度側の勾配を正に保つ。
        room=np.clip(249.-result,0.,122.)
        result+=((core-.112*haze)*back)[...,None]*room*mat([.74,.805,.843])
    if 1446<g<1524 and info.get('navigator'):
        # 吊り環を持つ手首に返る真鍮の色。袖から覗く肌の陰が盤の抜き穴と重なる。
        x,y=pixels(w)
        a,b,d=info['navigator']['frame']['wrist.R']
        radius=.059*info['view']['focal']/d
        field=np.exp(-.5*((x-a)**2+(y-b)**2)/radius**2)
        field*=smooth(1446.,1470.,g)*smooth(1524.,1506.,g)
        blue,green,red=cv.split(result)
        # 手根の陰だけを持ち上げる。麻の縁と青い毛織り、真鍮の刻線を保つ。
        skin=fade(6.,22.,red-green)*fade(34.,12.,green-blue)*fade(18.,65.,red)
        skin*=fade(169.,72.,red)*fade(.449,.32,(green-blue)/np.maximum(1.,red-blue))
        result+=(field*skin)[...,None]*mat([15.,25.,40.])
    if 1502<g<1533 and info.get('navigator'):
        # 裏側へ回り込む一瞬に袖の影へ沈む吊環。露光された金の縁に沿って、
        # 上の空から返る光を持ち上げる。指で隠れた部分には線を引き足さない。
        x,y=pixels(w)
        a,b,d=info['navigator']['frame']['ring']
        radius=.01596*info['view']['focal']/d
        field=fade(2.05,1.07,np.hypot(x-a,y-b)/radius)
        phase=smooth(1502.,1510.,g)*smooth(1533.,1517.,g)
        blue,green,red=cv.split(result)
        brass=fade(13.,35.,red-blue)*fade(.41,.537,(green-blue)/np.maximum(1.,red-blue))
        brass*=fade(7.,25.,green)*fade(190.,68.,red)
        result+=(phase*field*brass)[...,None]*mat([12.,35.,54.])
    if 1321<g<1431:
        # 乳白の窓から漏れる油灯の色。縁の格子・枠・白帆にはかけない。
        x,y=pixels(w)
        u,v,z=info['beacon']
        half=info['view']['focal']*.728/max(1.,z)
        inside=fade(1.17,.68,np.hypot(x-u,y-v)/half)
        blue,green,red=cv.split(result)
        wick=inside*fade(6.,24.,red-blue)*fade(72.,201.,green)
        result*=1.-(wick*smooth(1431.,1424.,g))[...,None]*mat([.203,.078,.0])
    if 1384<g<1436:
        # 船尾楼の濡れた縦板。カメラが見込む強い反射の高輝度だけを圧縮。
        from sea.glints import xyz, project as on_screen
        sight=xyz(info['pose'])@(mat([-11.178,-1.144,6.923])-mat(info['deck_local']))
        u,v=on_screen(sight,info['view'])
        x,y=pixels(w)
        span=info['view']['focal']*1.78/np.linalg.norm(sight)
        patch=fade(1.32,.55,np.hypot(x-u,y-v)/span)
        crossing=smooth(1384.,1398.,g)*smooth(1436.,1425.,g)
        glint=patch*crossing*fade(37.,111.,result[:,:,1])
        result*=1.-glint[...,None]*mat([.358,.325,.266])
    if 1405<g<1443:
        # 格子の両脇の照り。濡れた板の冷色の反射で、人物が沈まないようにする。
        from sea.glints import xyz, project as on_screen
        sight=xyz(info['pose'])@(mat([-6.715,.407,3.522])-mat(info['deck_local']))
        u,v=on_screen(sight,info['view'])
        x,y=pixels(w)
        span=info['view']['focal']*2.22/np.linalg.norm(sight)
        patch=fade(1.24,.63,np.hypot(x-u,y-v)/span)
        zone=smooth(1405.,1419.,g)*smooth(1443.,1430.,g)
        blue,green,red=cv.split(result)
        gloss=patch*zone*fade(10.,-5.,red-blue)*fade(49.,129.,green)
        result*=1.-gloss[...,None]*.238
    if 1333<g<1411:
        # 月への道。波との角度で鋭く立つ手前の照りは霧と同じ方向にわずかに減衰。
        _,y=pixels(w)
        blue,green,red=cv.split(result)
        cool=fade(4.,36.,blue-red)*fade(52.,141.,green)
        foreground=fade(396.,688.,y)*smooth(1333.,1345.,g)*smooth(1411.,1390.,g)
        result*=1.-.196*(foreground*cool)[...,None]
    if 1402<g<1441 and info.get('navigator'):
        contact(g,info,result)
