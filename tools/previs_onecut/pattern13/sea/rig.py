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

    def shaft(self,a,b,r,r2=None,mat=None):
        # 甲板で柱の根元を掠める。主檣と後檣が帯状に白く浮かないよう根巻きを解像する。
        if mat is self.line and a[0]<-1. and a[2]<8.1 and b[2]-a[2]>.158:
            from sea.fittings import wind
            line=rigging.hemp(.396,True)
            bs=next(n for n in line.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            s.feed(line,bs,"Sheen Weight",.038)
            s.feed(line,bs,"Sheen Tint",(.817,.682,.548,1.))
            s.feed(line,bs,"Specular IOR Level",.179)
            wind(self.root,a,b,float(r)-.007,line,7)
            return super().shaft(a,b,r-.018,r2,self.timber)
        return super().shaft(a,b,r,r2,mat)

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


def anchors(i):
    """支索の下端、上端、鎖板。舷外へ張り出す桁と綱は同じ取付け点を使う。"""
    along=.384
    across=math.sqrt(.168**2+.417**2-along**2)
    foot=Vector((3.13+along*(i-2),-2.19+across*(i-2),-10.76))
    tip=Vector((.38,-.94+.074*i,2.15))
    return foot.lerp(tip,.682/(tip.z-foot.z)),tip,foot


def lanyards(parent,wood,binder,hemp):
    """支索から木製の三つ目滑車、締め綱、下の滑車を経て鎖板へ荷重を渡す。"""
    def disk(centre,flip):
        # 厚さ76 mmの滑車。三つの扇形を丸穴ごとに張り、穴の中にも側面を作る。
        verts,faces,eyes=[],[],[]
        def point(a):
            return right*math.cos(a)+up*math.sin(a)
        angles=[math.pi/2.+j*math.tau/3.+(math.pi if flip else .0) for j in range(3)]
        radial=[[centre+point(angle-math.pi/3.)*(.104*i/9.) for i in range(10)] for angle in angles]
        for j,angle in enumerate(angles):
            eye=centre+point(angle)*.049
            eyes.append(eye)
            rim=[centre+point(a)*.104 for a in np.linspace(angle-math.pi/3.,angle+math.pi/3.,25)]
            edge=radial[j][-1:]+rim[1:-1]+radial[(j+1)%3][::-1]+radial[j][1:9]
            inner=[eye+(pt-eye).normalized()*.018 for pt in edge]
            n=len(edge)
            start=len(verts)
            for depth,path in ((.038,edge),(.038,inner),(-.038,inner),(-.038,edge)):
                verts.extend(pt+front*depth for pt in path)
            for a in range(4):
                for k in range(24 if a==3 else n):
                    i=start+n*a
                    b=start+n*((a+1)%4)
                    after=(k+1)%n
                    faces.append((i+k,i+after,b+after,b+k))
        # 消える扇形境界の頂点を共有。
        table={}
        idx=[table.setdefault(tuple(p),len(table)) for p in verts]
        c.mesh("Deadeye • elm",list(table),[tuple(idx[i] for i in p) for p in faces],wood,parent,.0031)
        return eyes

    for i in range(5):
        base,tip,foot=anchors(i)
        up=(tip-base).normalized()
        right=up.cross(Vector((.413,-.91,.0))).normalized()
        front=right.cross(up).normalized()
        span=foot.x-2.041
        c.rod("Companion • chainplate",foot-Vector((span,0.,0.)),foot,.077,binder,parent)
        c.rod("Companion • chainplate brace",foot-Vector((span,.0,.639)),foot,.045,binder,parent)
        low=foot+.157*up
        high=base-.146*up
        lower=disk(low,False)
        upper=disk(high,True)
        for centre,sign,mat in ((low,-1.,binder),(high,1.,hemp)):
            loop=[centre+.108*(math.cos(t)*right+math.sin(t)*up)
                  for t in np.linspace(0.,math.tau,49,endpoint=False)]
            c.thread("Deadeye • strop",loop,.0168,mat,parent,2,True)
            for hand in (-1.,1.):
                path=[centre+hand*s*right+sign*z*up for s,z in
                      ((.097,.041),(.073,.084),(.038,.124),(.012,.153),(.012,.181))]
                c.thread("Deadeye • collar",path,.016,mat,parent)
        for j,z in enumerate((.034,.049,.064,.079)):
            loop=[base+up*z+.0346*(math.cos(t)*right+math.sin(t)*front)
                  for t in np.linspace(0.,math.tau,25,endpoint=False)]
            c.thread("Deadeye • seizing",loop,.0074,hemp,parent,1,True)
        # 三つの孔を往復し、行きと帰りを別の面に出す。
        path=[]
        for a,b in zip(sorted(lower,key=right.dot),sorted(upper,key=right.dot)):
            path.extend([a+.059*up-.071*front,a-.052*front,a+.049*front,
                         a+.021*up+.064*front,b-.025*up+.071*front,b+.05*front,
                         b-.053*front,b-.031*up-.068*front])
        c.thread("Deadeye • lanyard",path,.011,hemp,parent,2)


def ratlines(parent,legs):
    """横索を支索ごとに巻き留め、結び目の間だけ自重でたるませる。"""
    tar=rigging.hemp(.172,True)
    shader=next(n for n in tar.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs['Sheen Weight'].default_value=.084
    for k in range(1,24):
        points=[]
        width=.0124*(1.+.038*math.sin(k*4.31))
        fraction=k/28.
        knots=[a.lerp(b,fraction) for a,b,r in legs]
        across=(knots[-1]-knots[0]).normalized()
        for i,(a,b,radius) in enumerate(legs):
            up=(b-a).normalized()
            front=across.cross(up).normalized()
            run=up.cross(front)
            centre=knots[i]+up*(.009*math.sin(k*1.12+i*1.301))
            reach=radius+.89*width
            # 毛羽の厚みを除いた巻き径。二周の中で渡りを表に出し、端を下にくぐらせる。
            turn=[]
            for u in np.linspace(0.,1.,47):
                angle=math.tau*(2.*u-.015)
                radial=front*math.cos(angle)+run*math.sin(angle)
                step=2.223*(2.*u-1.)+.294*math.sin(angle)
                over=math.exp(-((u-.509)/.073)**2)
                turn.append(centre+up*(step*width)+radial*(reach+.98*width*over))
            if points:
                head=points[-1]
                length=(turn[0]-head).length
                fall=(.031+.023*(1.+math.sin(i*3.46+k*2.17)))*length
                for t in np.linspace(0.,1.,max(10,int(131.*length)))[1:-1]:
                    points.append(head.lerp(turn[0],t)-nau.UP*(4.*t*(1.-t)*fall))
            points.extend(turn)
        # 撚り目は曲がりに沿って運ぶ。結び目で上下が反転しないよう平行移動。
        c.thread("Ratlines • heart",points,width*.756,tar,parent,1)
        cords=[[],[],[]]
        phase=k*.27
        normal=nau.UP.copy()
        for j,pt in enumerate(points):
            tangent=(points[min(j+1,len(points)-1)]-points[max(j-1,0)]).normalized()
            normal=(normal-tangent*tangent.dot(normal)).normalized()
            other=tangent.cross(normal)
            if j:
                phase+=math.tau*(pt-points[j-1]).length/(width*11.27)
            for lay,carry in enumerate(cords):
                angle=phase+math.tau*lay/3.
                carry.append(pt+width*.521*(math.cos(angle)*normal+math.sin(angle)*other))
        for carry in cords:
            c.thread("Ratlines • lay",carry,width*.525,tar,parent,1)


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
    legs=[]
    for i in range(5):
        base,tip,_=anchors(i)
        radius=.0287-.0011*(i%3)
        shroud(base,tip,radius,line,parent,.29+i*.351)
        legs.append((base,tip,radius))
    ratlines(parent,legs)
    sail = bpy.data.objects["Course • raised canvas"]
    corner = max((v.co for v in sail.data.vertices),key=lambda p:p.x*.8-p.z)

    return corner
