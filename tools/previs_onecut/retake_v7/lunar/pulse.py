"""旗を押し込んだ数コマだけ、1/60秒の露光の中央に感度を寄せる。"""
import math


def step(frame,a,b):
    u=min(1.,max(0.,(frame-a)/(b-a)))
    return u**3*(10+u*(-15+6*u))


def profile(frame):
    # 開閉端と露光中心を固定。ピークを保ったまま裾の光を徐々に減らす。
    # 前後のコマを繰り返したり、粒だけの位置を描き直したりしない。
    blend=step(frame,96.,99.)*(1.-step(frame,102.,111.))
    return [(i/32, .012+.988*math.exp(-.5*(blend*(i-16)/2.72)**2))for i in range(33)]


def apply(render,frame):
    curve=render.motion_blur_shutter_curve
    curve.initialize()
    graph=curve.curves[0]
    points=graph.points
    table=profile(frame)
    if len(points)!=len(table):
        while len(points)>2:
            points.remove(points[1])
        for x,v in table[1:-1]:
            points.new(x,v)
        curve.update()
    assert len(points)==len(table) and abs(render.motion_blur_shutter-.5)<1.e-6
    for (x,v),control in zip(table,points):
        control.handle_type='VECTOR'
        control.location=(x,v)
    curve.update()
    for x,y in table:
        assert abs(curve.evaluate(graph,x)-y)<.0001
    assert abs(curve.evaluate(graph,.5)-1.)<1.e-5
    return table
