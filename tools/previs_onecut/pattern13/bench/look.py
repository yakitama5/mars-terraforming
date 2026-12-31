"""工房の接写。透明なレンズに面光源の輪郭を直に写さず、窓と木枠を映す。"""
from mathutils import Vector

import stage as s
from clock9 import ease, smooth, blend
from bench.tracking import desk_shot
from bench.lantern import hermite


def framing(g):
    eye,target,mm,stop,focus=desk_shot(g)
    # 引き際は額、研磨では握り手と布の下に出るガラスの輪郭を残す。
    wide=ease(1769.,1809.,g)-ease(1913.,1958.,g)
    sweep = ease(1864.,1920.,g)-ease(1920.,1965.,g)
    rise = smooth(1778.,1804.,g)-smooth(1804.,1833.,g)
    eye.z += .052*wide+.151*sweep
    target.z += .027*wide+.011*sweep+.084*rise
    mm *= 1.-.143*wide
    focus += .039*sweep
    macro=ease(1730.,1761.,g)-ease(1779.,1806.,g)
    stop *= 1.-.594*macro
    aperture=ease(1778.,1812.,g)-ease(1902.,1926.,g)
    stop *= 1.-.316*aperture
    if 1928<g<2000:
        eye,target,focus=bench_arc(g,eye,target,focus)
        target.z+=.047*(ease(1969.,1982.,g)-ease(1993.,2000.,g))
        stop+=4.8*(ease(1952.,1973.,g)-ease(1975.,1993.,g))
        mm*=1.-.119*(ease(1932.,1962.,g)-ease(1972.,1994.,g))
    return eye,target,mm,stop,focus


def reflected(sc,room):
    room.warm.data.color=(1.,.721,.492)
    for part in room.transom.children:
        if part.name.startswith("High arched"):
            mat=part.data.materials[0]
            lamp=next(n for n in mat.node_tree.nodes if n.type=='EMISSION')
            lamp.inputs['Strength'].default_value=1.097
    for o in sc.objects:
        if o.type == "LIGHT" and o.data.type=="AREA":
            o.visible_transmission = False
            if o.name.startswith(("Lamplight • reader","Floor return")):
                o.visible_glossy = False
            if o.name.startswith('Floor return'):
                o.data.color=(.814,.846,1.)
                o.data.energy=3.92
            if o.name.startswith(('Shelf • wick','Top light')):
                o.data.energy*=.651
    rim=s.light("Arch • reflected top",'AREA',(.547,.718,1.),7.61,
                (.463,.756,1.783),(.06,.31,1.197),(.382,.53))
    rim.visible_glossy=False
    rim.visible_transmission=False
    room.kicker=rim
    # レンズ越しに見える棚へ窓からの弱い反射を返し、背表紙の明度差を残す。
    shelf=s.light("Shelves • skylight return",'AREA',(.741,.839,1.),2.91,
                  (-.578,.971,1.37),(-.395,1.834,1.024),(.639,.421))
    shelf.visible_glossy=False
    shelf.visible_transmission=False


def facial_light(room,g):
    intake = ease(1750.,1796.,g)
    room.warm.data.energy *= .719+.039*intake



def bench_arc(g,eye,target,focus):
    # 画面中心から作業台手前の鉛直面までの交点でパンを指定。
    # 向きを切り返さず、眼が開口を受け取ってから撮影機を右へ送る。
    def aim(t):
        e,p,*_ = desk_shot(t)
        return e+(p-e)*((-.24-e.y)/(p.y-e.y))
    def shift(sample,middle):
        a,b=sample(1928),sample(2000)
        return hermite(g,[(1928,a,a-sample(1927)),*middle,(2000,b,sample(2001)-b)])
    p=eye+(target-eye)*((-.24-eye.y)/(target.y-eye.y))
    influence=ease(1928.,1951.,g)
    eye.x=shift(lambda t:desk_shot(t)[0].x,
                [(1957,-.111,.00056),(1970,-.048,.0107),(1982,.194,.0318)])
    x=shift(lambda t:aim(t).x,[(1951,.014,.0032),(1970,.093,.0045),(1984,.205,.0112)])
    z=shift(lambda t:aim(t).z,[(1956,.882,-.0041),(1971,.841,-.00089),
                              (1988,.807,-.0019),(1995,.791,.00038)])
    follow=p.lerp(Vector((x,-.24,z)),influence)
    mouth=Vector((.131,-.308,.822))
    depth=(mouth-eye).length
    change=ease(1950.,1969.,g)-ease(1979.,1998.,g)
    from bench.action import holding
    axis=(follow-eye).normalized()
    surface=axis.dot(holding(g)[0]-eye)
    # 手前の口金へ焦点が来る直前、ガラス面に映る窓を残す。
    follow_glass=ease(1938.,1951.,g)-ease(1986.,1998.,g)
    return eye, follow, blend(blend(focus,depth,change),surface,.817*follow_glass)
