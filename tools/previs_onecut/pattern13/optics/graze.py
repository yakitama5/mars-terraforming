"""月面の低空飛行。遠景にある対物の円と既存の引きは元の軌道に固定する。"""
from math import sin, cos, radians
from clock9 import blend, ease, smooth
from optics.path import route as orbit, curve


def route(g, old):
    c=orbit(g,old)
    if not 2296<g<2353:
        return c
    # 遠景は満月の明るさを保つ。接近に合わせて先に照明を倒し、地形を
    # 判読できる距離では環壁の落とす影が一気に長くならないよう減速する。
    if g<2326:
        c["sun"]=curve(g,((2296.,83.5,0.),(2303.,80.83,-.857),
                          (2307.,73.3,-3.41),(2309.,63.21,-6.19),
                          (2313.,37.72,-6.17),(2316.,24.65,-2.65),
                          (2319.,18.31,-1.53),(2322.,14.79,-.821),(2326.,12.67,-.202)))
        c["power"]=4.83/(.382+.618*sin(radians(c["sun"])))
    # 崖の裏の谷間へ抜ける斜光を少し低くし、孔底の輪郭を残す。
    c["sun"]-=.81*smooth(2318.,2327.,g)*smooth(2349.,2338.,g)
    if g<=2313:
        return c
    # 主孔に向けて姿勢を倒す間に高度を下げ、手前の稜線が奥の孔より大きく動くようにする。
    bank=ease(2317.,2329.,g)*ease(2353.,2337.69,g)
    approach=smooth(2318.,2331.,g)*smooth(2348.,2335.,g)
    tilt=blend(c["pitch"],radians(70.04),bank*.969)
    # 倒し始めを月の海が下端に向かう時間に重ねる。地平線の入画前に減速する。
    if g<2329:
        tilt=radians(curve(g,((2313,6.1289,2.81),(2315.13,17.00574,7.403),
                           (2319.57995,49.94871,7.403),(2322,61.98,2.54),
                           (2325,68.202,1.645),(2327,70.232,0.),(2329,69.9796,.0176))))
    yaw=c["yaw"]
    # 最接近直後から距離を開き、手前の峰が下辺で足踏みしないようにする。
    lift=ease(2332.,2339.,g)*ease(2352.,2339.,g)
    u=1.-.196*approach+.083*lift
    # 背景の引きへ急に切り替わらないよう、近景は横へ先に流し、その後で後退する。
    u*=1.-.111*ease(2317.,2323.,g)*ease(2331.,2323.,g)
    u*=1.-.164*ease(2332.,2341.5,g)*ease(2353.,2347.,g)
    d=c["distance"]*u
    x,y,z=c["center"]
    # 視線は同じ谷へ残しながら、右の稜線へ回り込む。
    carry=ease(2327.,2341.,g)*ease(2352.,2341.,g)
    yaw+=radians(2.1)*carry
    x+=3.14*approach+3.16*carry
    y-=5.19*approach
    z+=.174*approach-.621*carry
    cx,cy,r=c['disk']
    # 地平線の弧を残しながら手前をかすめ、最接近の直後に環壁が画面下を抜ける。
    cy-=13.*ease(2324.,2335.,g)*ease(2346.,2338.,g)
    # 遠い谷の縁を上辺に逃がさず、地表へ倒す時と離れる時に奥の孔を先に送る。
    cy+=21.*ease(2317.,2323.,g)*ease(2329.,2323.,g)
    cy+=35.*smooth(2316.,2320.,g)*smooth(2325.,2321.,g)
    cy+=46.*ease(2338.,2344.,g)*ease(2353.,2344.,g)
    # 両肩の孔を残したまま手前の環壁を下へ通す。
    wide=ease(2318.,2329.,g)*ease(2352.,2340.,g)
    lens=1.-.093*wide
    c["focal"]*=lens
    r*=lens
    cx+=46.*ease(2328.,2338.,g)*ease(2351.,2339.,g)
    cy-=18.*wide
    c["shift"]=((640.-cx)/1280.,(cy-360.)/1280.)
    c.update(pitch=tilt,yaw=yaw,distance=d,center=(x,y,z),disk=(cx,cy,r/u),
             location=(x+d*sin(tilt)*sin(yaw),y-d*sin(tilt)*cos(yaw),z+d*cos(tilt)))
    return c
