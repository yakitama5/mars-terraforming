"""カメラ背面の明かり取り。窓と木製の桟の反射をガラスに拾わせる。"""
from math import cos, sin, pi

import bpy
import craft as c
import stage as s


def _luminous(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.cycles.emission_sampling = 'NONE'
    m.node_tree.nodes.clear()
    node = s.channel(m,'Emission', (*color,1.),strength)
    s.feed(m,s.node(m,'OutputMaterial'),'Surface',node)
    return m


def _reflection(o):
    o.visible_camera = False
    o.visible_diffuse = False
    o.visible_transmission = False
    o.visible_shadow = False
    return o


def transom():
    # 反射用の欄間。光源を二重にしないよう、裏から照らす窓の形だけを描く。
    glass = _luminous('Reflected high window', (.783,.857,1.),1.865)
    frame = _luminous('Transom • weathered oak', (.277,.121,.031),.42)
    bounce = _luminous('Wood return', (1.,.632,.286),.859)
    base = s.obj("Workshop • second light")
    base.location = (.247,-1.65,1.493)
    base.rotation_euler.y = -.083
    points = [(-.246,0.,-.259),(.246,0.,-.259)]
    for i in range(41):
        theta = pi*i/40.
        points.append((.246*cos(theta),.0,.124+.246*sin(theta)))
    _reflection(c.mesh("High arched light",points,[list(range(len(points)))],glass,base))
    for x,z,w,h in ((0.,.036,.032,.635),(-.159,-.016,.013,.474),
                     (.155,-.016,.014,.493),(0.,.119,.502,.032),(0.,-.137,.502,.016)):
        _reflection(c.box("Window • bar",(x,.004,z),(w,.003,h),frame,base,0.))
    for x,z,w,h in ((-.427,.014,.191,.616),(-.334,-.385,.425,.111),(.376,.041,.083,.613),
                    (1.11,-.452,.813,.17),(1.08,-.635,.775,.047)):
        _reflection(c.box("Window • honeyed wood",(x,.0,z),(w,.003,h),bounce,base,0.))
    return base
