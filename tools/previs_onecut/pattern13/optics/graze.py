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
    if g<=2317:
        return c
    # 主孔に向けて姿勢を倒す間に高度を下げ、手前の稜線が奥の孔より大きく動くようにする。
    bank=ease(2317.,2329.,g)*ease(2353.,2336.,g)
    approach=smooth(2318.,2331.,g)*smooth(2348.,2335.,g)
    tilt=blend(c["pitch"],radians(70.04),bank*.969)
    yaw=c["yaw"]
    u=1.-.196*approach
    d=c["distance"]*u
    x,y,z=c["center"]
    x+=3.14*approach
    y-=5.19*approach
    z+=.174*approach
    cx,cy,r=c['disk']
    # 地平線の弧を残しながら手前をかすめ、最接近の直後に環壁が画面下を抜ける。
    cy-=13.*ease(2324.,2335.,g)*ease(2346.,2338.,g)
    c["shift"]=((640.-cx)/1280.,(cy-360.)/1280.)
    c.update(pitch=tilt,distance=d,center=(x,y,z),disk=(cx,cy,r/u),
             location=(x+d*sin(tilt)*sin(yaw),y-d*sin(tilt)*cos(yaw),z+d*cos(tilt)))
    return c
