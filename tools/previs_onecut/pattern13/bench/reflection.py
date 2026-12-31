"""検品レンズの副露光。ガラスを透過した光線にだけ同じ蝋燭を見せる。"""
import math

import bpy
from mathutils import Vector, Euler

from clock9 import smooth, ease
from bench.candle import build_candle, CANDLE, LIGHT
from bench.action import holding
from bench.look import framing
from bench.glass import CURVE, IOR, half_sag
import stage as s


def bend(direction, normal, eta):
    # 入射・出射のどちらでも法線は入射方向に向けて渡す。
    first = -direction.dot(normal)
    second = math.sqrt(max(0., 1.-eta*eta*(1.-first*first)))
    return (eta*direction + (eta*first-second)*normal).normalized()


def transmitted(eye,centre,rotation,u,v,depth):
    """指先で決めた球面上の一点へカメラから追跡し、裏面を出る光を求める。"""
    basis=rotation.to_matrix()
    pupil=basis.transposed()@(eye-centre)
    axis=Vector((0.,CURVE-half_sag(.0),.0))
    front=Vector((u,-half_sag(math.hypot(u,v)),v))
    beam=bend((front-pupil).normalized(),(front-axis).normalized(),1./IOR)
    rel=front+axis
    b=rel.dot(beam)
    travel=math.sqrt(b*b+CURVE*CURVE-rel.length_squared)-b
    back=front+beam*travel
    outgoing=bend(beam,-(back+axis).normalized(),IOR)
    return centre+basis@(back+depth*outgoing)


def entry_weight(g):
    return smooth(1719.,1728.,g) - smooth(1735.,1742.,g)


def exposure_pose(g):
    entry=entry_weight(g)
    hold=ease(1745.,1758.,g)
    leave=ease(1770.,1787.,g)
    # 入口で縁の視差を一瞬だけ縮め、中央では実物と同じ位置に戻す。
    fire=LIGHT+Vector((-.00985*entry,.0,-.0006*entry))
    if hold>0.:
        lens,tilt=holding(g)
        eye=framing(g)[0]
        # 炎の上に研削面を残し、皿へ戻す手首の返しに合わせて縁から出す。
        x=-.0091-.0619*leave+.0016*math.sin(.218*g)
        z=-.0073+.00128*math.cos(.239*g)
        # 正立像は大きさを縮めずに左縁を通り切る。口径外では最終光線を延長。
        port=max(-.035,x)
        image=transmitted(eye,lens,tilt,port,z,.0526+.0031*math.sin(.24*g))
        image+=tilt.to_matrix()@Vector((.921*(x-port),.0,.0))
        fire=fire.lerp(image,hold)
    scale=1.+.044*hold
    r = Euler((.0,.08*hold+.0063*math.sin(g*.263)*entry,.0))
    return fire-r.to_matrix()@((LIGHT-CANDLE)*scale),r,(scale,)*3


class Exposure:
    """工房自体を二重に照らさない。反射と影は実物、拡大像は曲面の屈折を通す。"""
    def __init__(self, candle):
        self.main = [o for o in candle.root.children_recursive if o.type not in {'LIGHT','EMPTY'}]
        self.active = None
        self.copy = build_candle()
        self.copy.root.name = "Candle • transmitted rays only"
        private = bpy.data.collections.new("Optical plate • candle only")
        self.veil = list(self.copy.root.children_recursive)
        for o in self.veil:
            if o.type in {'LIGHT','EMPTY'}:
                continue
            o.visible_camera = False
            o.visible_diffuse = False
            o.visible_glossy = False
            o.visible_shadow = False
            private.objects.link(o)
        self.copy.light.light_linking.receiver_collection = private
        for g in range(1709,1793):
            root = self.copy.root
            root.location, root.rotation_euler, root.scale = exposure_pose(g)
            s.key(root,g,'location','rotation_euler','scale')

    def pose(self,g):
        use = 1720 <= g < 1742 or 1746 <= g <= 1786
        if self.active != use:
            for o in self.main:
                o.visible_transmission = not use
            for o in self.veil:
                o.hide_render = not use
            self.active = use
        if not use:
            return
        gas = self.copy
        gas.pose(g)
        weight=entry_weight(g)+ease(1745.,1758.,g)
        gas.heat.default_value *= 1.-.116*weight
        gas.light.data.energy *= 1.-.193*weight
