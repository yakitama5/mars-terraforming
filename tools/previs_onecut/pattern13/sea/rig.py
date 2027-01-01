"""海面を原点とするカラック。船首が +X、左舷が +Y。"""
import math

import bpy
import numpy as np
from mathutils import Vector

import craft as c
import nau
import rigging
import stage as s


class ShortSail(nau.Loft):
    """強風時の横帆を絞る。巻き上げ索と帆の皺は各桁の同じ座標を使う。"""

    def shrouds(self,axis,foot,cap,span):
        self.main_lines = [] if span>3.5 else None
        super().shrouds(axis,foot,cap,span)
        self.main_lines = None

    def rope(self,a,b,r=.024,sag=.02):
        if getattr(self,"main_lines",None) is not None and a.y<0.:
            if r==.033:
                self.main_lines.append((a,b))
            elif r==.014 and len(self.main_lines)==5:
                # G1497〜1498の右目から二孔を通った星を横索が横切る。
                # 主檣の縄ばしごを縦索上で結び直し、両側の段の間隔を徐々に詰める。
                def knot(start,pair):
                    foot,cap = pair
                    t = (start.z-foot.z)/(cap.z-foot.z)
                    delta = .128*math.exp(-((start.z-5.55)/1.53)**2)
                    k = t+delta/(cap.z-foot.z)
                    return foot.lerp(cap,k)-nau.UP*(4*k*(1.-k)*.018)
                a = knot(a,self.main_lines[0])
                b = knot(b,self.main_lines[-1])
        start,stop = Vector(a),Vector(b)
        low,high = (stop,start) if start.z>stop.z else (start,stop)
        if high.z>9. and low.z<5.28 and -8.22<low.x<-4.18 and 1.65<abs(low.y)<3.22:
            from sea.deck import floor
            from sea.fittings import wind
            # 張った端の三つ撚り、木製の滑車と船側のビレイピン。
            foot = low.copy()
            foot.z = max(floor(low.x)+.19,low.z)
            above = foot+(high-foot).normalized()*2.491
            rigging.cable("Brace • purchase",foot,above,r,self.line,self.root)
            d = (above-foot).normalized()
            self.shaft((foot.x,foot.y,floor(foot.x)-.05),foot+d*.146,.063,mat=self.timber)
            self.shaft(foot+d*.397,foot+d*.561,.093,.063,mat=self.timber)
            self.shaft(foot+d*.45,foot+d*.502,.091,mat=self.iron)
            wind(self.root,foot+d*.257,foot+d*.36,r+.007,self.line,4)
            wind(self.root,foot+d*.594,foot+d*.692,r+.007,self.line,4)
            return super().rope(above,high,r,sag)
        # 遠景のシャッター中も静索の太さが消えないよう、編んだ外径で張る。
        return super().rope(a,b,r*(1.32 if r<.02 else 1.17 if r<.038 else 1.),sag)

    def square(self, axis, z, foot, width, height, angle, phase, tail, yard=None):
        top = yard is not None
        angle = math.radians(angle - (31. if top else 39.))
        side = Vector((math.sin(angle), -math.cos(angle), -.035)).normalized()
        wind = Vector((math.cos(angle), math.sin(angle), 0.))
        center = axis(z) + wind * (.31 if top else .445)
        radius = .105 if top else .156

        def bar(u):
            return center + side * (u * width * .5)

        for sign in (-1., 1.):
            self.shaft(center, bar(sign*1.1), radius, radius*.56).name = 'Yard'
            self.rope(bar(sign), axis(z+1.4), .032, .083)
            self.rope(bar(sign*1.07), self.belay(tail, -sign*2.46), .025, .51)
            if top:
                self.rope(bar(sign*.93), yard(sign*.89), .029, .19)
            else:
                self.rope(bar(sign*.87), self.belay(tail-.29, -sign*2.9), .041, .24)
        knots = 6 if not top else 4
        u, v = np.meshgrid(np.linspace(-1., 1., 241), np.linspace(0., math.tau, 37))
        k = .5*(u+1.)*knots
        loop = np.abs(np.sin(k*math.pi))**.84
        rip = 23.*u + .83*np.cos(12.*u+phase)
        drag = loop*(.56 + .21*np.sin(4.9*u+phase))*(.81 if top else 1.)
        spread = (.142 + .215*loop + .025*np.sin(4.*v+3.7*u+phase)
                  + .025*np.cos(8.*v+.43*rip)+.017*np.cos(13.*v-.23*rip))
        spread *= .97 + .04*np.sin(rip + .47*v)
        sag = -.14 - drag + spread*np.sin(v)*1.26
        belly = .12 + spread*np.cos(v) + .24*loop
        pts = (np.array(center) + (.5*width*u)[...,None]*np.array(side)
               + belly[...,None]*np.array(wind))
        pts[:,:,2] += sag
        cloth = s.grid("Reefed topsail" if top else "Reefed course", pts,
                       self.fabric['upper' if top else 'main' if tail<0. else 'fore'],
                       parent=self.root)
        rigging.bind_uv(cloth, .5*width*u+phase, v*.62)
        self.dynamic(cloth, loop, wind, .067, phase)
        for knot in range(knots+1):
            pt = bar(2.*knot/knots-1.)
            for offset in (-.045, .045):
                rope = [pt+side*offset+wind*(.064+.264*math.cos(a))
                        +nau.UP*(-.1+.324*math.sin(a))
                        for a in np.linspace(0., math.tau, 22, endpoint=False)]
                c.thread("Gasket", rope, .023, self.line, self.root, 1, True)
        return bar

    def lamp(self):
        # 最終の灯具は工房へつなぐ接写用の鉄枠、ガラス、火を使う。
        self.lantern = Vector((-9.14, .31, 4.715))


def shroud(a,b,radius,mat,parent,phase):
    """タールを塗った三つ撚り。海側の一本ずつが逆光で半月状に浮かぶ。"""
    direction=b-a
    u=direction.orthogonal().normalized()
    v=direction.normalized().cross(u)
    turns=direction.length/(radius*10.1)
    c.thread("Chainwales • core",[a,b],radius*.79,mat,parent)
    for lay in range(3):
        points=[]
        for t in np.linspace(0.,1.,int(13.*turns)+1):
            z=math.tau*(turns*t+lay/3.)+phase+.139*math.sin(7.*math.pi*t)
            size=radius*(.518+.018*math.sin(2.76*z))
            points.append(a+direction*t+size*(math.cos(z)*u+math.sin(z)*v))
        c.thread("Chainwales • tarred strands",points,radius*.512,mat,parent,1)


def foregear(parent):
    """手前の斜桁を支える檣と舷側の索。画角を離れてもカメラの親にはしない。"""
    timber = c.spar()
    line = rigging.hemp(.64, True)
    mast = Vector((.38, .87, 3.5))
    c.rod("Driver • mast",(.38,.87,-12.84),mast,.172,timber,parent,.074)
    for pt in [(-3.5,.04,1.122),(4.69,.04,-4.339)]:
        c.thread("Lift",[pt,mast],.028,line,parent)
    c.rod("Driver • boom",(0.,.224,-11.95),(3.67,.51,-12.1),.138,timber,parent,.099)
    c.rod('Driver • hounds',(.38,-.97,2.15),(.38,.90,2.15),.081,timber,parent)
    for i in range(5):
        base = Vector((2.055+.168*i,-3.164+.417*i,-10.76))
        tip = Vector((.38,-.94+.074*i,2.15))
        shroud(base,tip,.024-.0011*(i%3),line,parent,.29+i*.351)
        if i==0:
            edge = (base,tip)
        if i==4:
            for k in range(1,24):
                a = edge[0].lerp(edge[1], k/28.)
                b = base.lerp(tip, k/28.)
                c.thread("Ratlines",[a,(a+b)/2.-.06*nau.UP,b],.014,line,parent)
    sail = bpy.data.objects["Course • raised canvas"]
    corner = max((v.co for v in sail.data.vertices),key=lambda p:p.x*.8-p.z)

    return corner
