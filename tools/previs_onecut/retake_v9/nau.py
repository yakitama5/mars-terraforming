"""カラックの帆装。前檣と主檣に横帆と上帆、後檣にラティーンを掛ける。"""
import math
import numpy as np
from mathutils import Vector
import bpy

import craft as c
import stage as s
import rigging as rig
from clock9 import ease,smooth
from mathutils.bvhtree import BVHTree
from clock9 import check

UP=Vector((0.,0.,1.))


def point(v):
    return Vector(tuple(float(q) for q in v))


class Loft:
    def __init__(self,root,sc):
        self.root=root
        self.end=sc.frame_end
        vessel=next(x.instance_collection.objects[0] for x in root.children if x.instance_collection)
        self.hull=BVHTree.FromPolygons(
            [v.co*vessel.scale.x+vessel.location for v in vessel.data.vertices],
            [p.vertices[:] for p in vessel.data.polygons])
        self.anchors=[]
        self.line=rig.hemp(.51,True)
        self.sheets=rig.hemp(.78,True)
        self.timber=c.wood(axis=2,dark=.51)
        # 前檣は光に近い新しい布、主檣は使い込んだ麻布、後檣は薄手。
        self.fabric = {
            "main": rig.canvas(tone=.961,transmission=-.024),
            "fore": rig.canvas(tone=1.124,transmission=.035),
            "upper": rig.canvas(tone=.897,transmission=-.048),
            "lateen": rig.canvas(tone=.835,transmission=.033),
        }
        self.iron=s.pigment("Blackened iron",(.034,.027,.023),.82,.39)[0]

    def mooring(self,x,y,z=None):
        # 舷側は船殻断面、甲板は上からの最初の交点に留める。
        direction=Vector((0.,-math.copysign(1.,y),0.)) if z is not None else -UP
        origin=Vector((x,y,12. if z is None else z))
        p=self.hull.ray_cast(origin,direction)[0]
        if z is not None:
            for shift in (.085,-.082,-.18,-.291,-.418,-.54):
                if p is not None and p.y*y>8.:
                    break
                p=self.hull.ray_cast(origin+UP*shift,direction)[0]
            check(p is not None and p.y*y>8.,(x,y,z,p))
        check(p is not None,(x,y,z))
        self.anchors.append(list(p))
        return p

    def belay(self,x,y):
        p=self.mooring(x,y)
        self.shaft(p-UP*.16,p+UP*.17,.059,mat=self.iron)
        self.shaft(p+UP*.12,p+UP*.18,.094,mat=self.iron)
        return p+UP*.09

    def rope(self,a,b,r=.024,sag=.02):
        # 静索はわずかにたわみ、動索は帆桁の重さを受ける。
        x=Vector(a)
        y=Vector(b)
        points=[x.lerp(y,float(v))-UP*(4.*v*(1.-v)*sag) for v in np.linspace(0.,1.,15)]
        return c.thread("Standing rig",points,r,self.line,self.root,1)

    def shaft(self,a,b,r,r2=None,mat=None):
        return c.rod("Spar",a,b,r,mat or self.timber,self.root,r if r2 is None else r2,16)

    def mast(self,x,step,cap,top,rake,diameter):
        def axis(z):
            return Vector((x+rake*(z-step),0.,z))
        self.shaft(axis(step-.67),axis(cap+.56),diameter*.54,diameter*.35)
        self.shaft(axis(cap-.5),axis(top),diameter*.33,diameter*.135)
        for z in np.arange(step+.44,cap-.55,1.34):
            r=diameter*(.55-.19*(z-step)/(cap-step))
            self.shaft(axis(z),axis(z+.168),r+.019,mat=self.line)
        for z in (top-.41,top-.13):
            self.shaft(axis(z),axis(z+.095),diameter*.179,mat=self.iron)
        radius=diameter*1.81
        base=axis(cap)
        hoop=[base+Vector((radius*math.cos(t),radius*math.sin(t),.58)) for t in np.arange(0.,math.tau-.1,math.tau/15.)]
        c.thread("Fighting top",hoop,.061,self.timber,self.root,2,True)
        for pt in hoop:
            self.shaft(pt-UP*.565,pt,.051)
        self.shaft(base-UP*.36,base,radius*.55,radius)
        self.shaft(base,base+UP*.105,radius*1.035)
        axis.top=top
        axis.rail=hoop
        return axis

    def shrouds(self,axis,foot,cap,span):
        for side in (-1,1):
            legs=[]
            for f in np.linspace(0.,1.,5):
                # 斜め後方の鎖板からマスト上の檣楼へ。
                x=axis(foot).x-(.88 if span<2.4 else 1.035)*span+float(f)*span
                pad=self.mooring(x,side*6.,foot)
                heel=self.mooring(x,side*6.,foot-.67)
                bottom=pad+Vector((0.,side*(1.11 if span<2.4 else .55),.02))
                out=Vector((0.,side,0.))
                self.shaft(pad-out*.16,bottom,.092)
                self.shaft(heel-out*.12,bottom+UP*.24,.053,mat=self.iron)
                peak=axis(cap-.32)+Vector(((f-.5)*.15,side*.289,0.))
                legs.append((bottom,peak))
                self.rope(bottom,peak,.033,.018)
                self.shaft(bottom+UP*.25,bottom+UP*.42,.134,mat=self.iron)
                self.shaft(bottom-UP*.07,bottom+UP*.32,.051,mat=self.iron)
            left,right=legs[0],legs[-1]
            for d in np.arange(.73,cap-foot-1.3,.451):
                k=d/(cap-foot-.32)
                self.rope(left[0].lerp(left[1],k),right[0].lerp(right[1],k),.014,.048)
            for i in (2,6):
                self.rope(axis.rail[side*i],axis(min(cap+3.86,axis.top-.16)),.019,.022)

    def dynamic(self,o,bell,normal,amount,phase):
        extra=amount*bell[...,None]*np.asarray(normal)
        gust=lambda n: .63*math.sin(.072*n+phase)+.23*math.sin(.142*n-.76*phase)
        rig.deformation(o,"Wind in the sail",extra,gust,self.end)
        u,v=np.mgrid[0:1:complex(len(bell)),0:1:complex(bell.shape[1])]
        for j in (0.,math.pi*.5):
            ripples=np.sin(13.4*u+14.*v+1.8*np.sin(v*7.)+j)
            rig.deformation(o,"Travel",extra*ripples[...,None]*.258,
                       lambda n: math.cos(.189*n+j+phase),self.end)

    def square(self,axis,z,foot,width,height,angle,phase,tail,yard=None):
        top=yard is not None
        a=math.radians(angle)
        along=Vector((math.sin(a),-math.cos(a),-.028 if top else -.049)).normalized()
        normal=Vector((math.cos(a),math.sin(a),0.))
        mid=axis(z)+normal*(.28 if top else .443)
        radius=.093 if top else .148
        start=mid-along*(width*.551)
        finish=mid+along*(width*.551)
        self.shaft(start,mid,radius*.47,radius).name='Yard'
        self.shaft(mid,finish,radius,radius*.52).name='Yard'
        # 上縁は桁に結び、裾を左右のシートで引く。下辺中央は風で高くなる。
        u,v=np.meshgrid(np.linspace(-1.,1.,205),np.linspace(0.,1.,119))
        side=u*width*.5*(1.+(.41 if top else .121)*v)
        fullness=(.65+.35*(1.-u*u))*np.sin(v*math.pi*.933)
        belly=fullness*height*(.34 if top else .391)+v*(.22 if top else .31)-.85*u*u*v**4
        # 桁と帆脚の三方向の張力。局所的なひだは取付点を起点にして腹の手前で消す。
        turn = v*(1.-v)
        strain = (u+.15*v*(1.-u*u))*width
        anchor = np.sin(math.pi*(u+1.)*17.+v*(4.+1.5*np.sin(phase+u*2.)))
        tuck = (.081*np.exp(-np.square(anchor/.41))-.021)*np.exp(-5.1*v)
        belly += tuck*(1.-np.exp(-44.*v))
        for side_ in (-1.,1.):
            spread = 1.-side_*u
            dy = (1.-v)*height
            trace = spread*width*.5-(.42+.136*np.sin(.68*dy+phase+side_))*dy
            envelope = np.exp(-dy*.34-spread*1.11)
            pleat = .218*np.exp(-np.square(trace/(.179+.038*dy)))
            pleat -= .137*np.exp(-np.square((trace-.38)/(.29+.051*dy)))
            pleat += .096*np.sin(trace*4.35+.89*dy+phase)*np.exp(-np.square(trace/2.14))
            belly += envelope*pleat*np.minimum(.99,dy*2.41)
        belly += turn*(.191*np.cos(11.*u-4.3*v+phase)+.204*np.sin(21.*u+6.1*v-1.74*phase))
        belly += .048*np.sin(phase+1.7*strain+1.6*np.sin(v*4.1+u))*np.sin(v*math.pi)
        if top:
            belly+=.85*v**4*(1.-u*u)**6
        down=-height*v+.098*height*(1.-u*u)*v**2+.071*np.sin(10.*u+phase)*v
        positions=np.array(mid)+side[...,None]*np.array(along)+belly[...,None]*np.array(normal)
        positions[:,:,2]+=down
        fabric = self.fabric['upper' if top else 'main' if tail<0. else 'fore']
        sail=s.grid("Topsail" if top else "Course",positions,fabric,parent=self.root)
        rig.bind_uv(sail,u*width*.5+phase,height*v)
        self.dynamic(sail,np.maximum(0.,1.-u*u)**.56*np.sin(math.pi*v*.91),normal,height*.047,phase)
        for edge in [0,-1]:
            c.thread("Leech",positions[:,edge],.031,self.line,self.root,1)
            corner=point(positions[-1,edge])
            side=(-1 if edge else 1)
            tack=yard(-side*.86) if top else self.belay(tail,side*3.16)
            # 帆耳を包んだロープと木製ブロック。張ったシートは取り付けた舷側へ。
            pull=(tack-corner).normalized()
            self.shaft(corner-pull*.049,corner+pull*.178,.094,.079,self.timber)
            self.shaft(corner+pull*.013,corner+pull*.063,.1,mat=self.line)
            def sheet(t):
                return corner.lerp(tack,t)-UP*(.36*t*(1.-t))
            c.thread("Sheet", [sheet(t) for t in np.linspace(0.,1.,17)],.045,self.sheets,self.root,2)
            clew=point(positions[0,edge])
            self.rope(clew,axis(z+(1.48 if top else 1.15)),.024,.106)
            self.rope(clew,self.belay(tail,side*2.49),.023,.72)
        for j in range(0,len(positions[0]),6):
            v0=point(positions[0,j])
            self.shaft(v0-along*.058,v0+along*.058,radius+.013,mat=self.line)

        return lambda k:mid+along*(k*width*.5)

    def lateen(self,mizzen):
        # 斜桁は手前を通り、帆の角は船尾楼の上へ。
        high=Vector((-16.09,-.71,20.41))
        low=Vector((-6.87,-3.68,8.85))
        aft=Vector((-16.93,-3.16,10.37))
        stick=(low-high).normalized()
        self.shaft(high-stick*.26,low+stick*.94,.097,.135).name='Yard • lateen'
        u,v=np.meshgrid(np.linspace(.0,1.,109),np.linspace(.0,.999,81))
        head=(1.-u[...,None])*np.array(high)+u[...,None]*np.array(low)
        positions=head+(np.array(aft)-head)*v[...,None]
        mask=np.sin(u*math.pi)*np.sin(v*math.pi)
        positions[:,:,1]-=mask*(1.31+.052*np.sin(33.*u+7.*v))
        positions[:,:,2]+=.32*v*(1.-v)+.91*np.sin(v*math.pi)*u
        positions[:,:,0]+=np.sin(v*math.pi)*(1.71-1.62*u)
        positions[:,:,1]-=np.sin(v*math.pi)*(.85-.48*u)
        sail=s.grid("Mizzen • lateen",positions,self.fabric['lateen'],parent=self.root)
        # 三角帆の縫い目は斜桁へ直交させる。
        cloth = positions-np.array(high)
        warp = cloth[:,:,0]*stick.x+cloth[:,:,2]*stick.z
        weft = -cloth[:,:,0]*stick.z+cloth[:,:,2]*stick.x
        rig.bind_uv(sail,warp,weft)
        self.dynamic(sail,mask,Vector((.15,-1.,.03)),.39,3.23)
        for edge in (0,-1):
            c.thread("Leech • lateen",positions[:,edge],.032,self.line,self.root,1)
        self.rope(high,mizzen(18.9),.027,.13)
        self.rope(aft,self.belay(-14.71,-1.64),.029,.093)
        self.rope(low,self.belay(-7.53,-2.65),.047,.058)
        self.rope(mizzen(17.),low.lerp(high,.647),.074,.045)
        self.rope(mizzen(16.03),low.lerp(high,.431),.045,.082)

    def rig(self):
        main=self.mast(-2.18,2.8,18.92,27.8,-.034,.58)
        fore=self.mast(8.27,2.74,15.62,22.47,.024,.486)
        aft=self.mast(-9.79,3.77,16.37,19.15,-.023,.441)
        self.shrouds(main,3.,18.92,3.61)
        self.shrouds(fore,3.51,15.62,3.04)
        self.shrouds(aft,4.12,16.37,2.19)
        mainyard=self.square(main,17.18,2.72,15.42,11.74,7.6,.4,-6.84)
        self.square(main,25.55,17.44,8.58,7.63,8.7,1.13,-5.21,mainyard)
        foreyard=self.square(fore,14.66,3.31,11.77,9.05,2.8,2.3,4.38)
        self.square(fore,20.87,14.83,7.04,5.67,3.4,1.76,5.18,foreyard)
        self.lateen(aft)
        tip=Vector((21.73,0.,11.83))
        base=Vector((9.23,0.,3.52))
        self.shaft(base,tip,.263,.132)
        for i in np.arange(.46,.98,.118):
            self.shaft(base.lerp(tip,i),base.lerp(tip,i+.014),.288-.127*i,mat=self.line)
        for peak,foot,r,d in [(fore(21.98),tip,.037,.46),(fore(15.52),tip.lerp(base,.31),.054,.28),
                              (main(27.35),fore(21.92),.039,.84),(main(26.99),fore(15.66),.028,.36),
                              (main(18.66),fore(10.41),.048,.41),(aft(18.99),main(26.31),.031,.63),
                              (aft(17.62),main(15.76),.029,.78),(aft(17.39),self.belay(-14.,1.),.03,.29)]:
            self.rope(peak,foot,r,d)
        for k in (-1,1):
            self.rope(tip,self.belay(10.,k*2.48),.024,.18)
            self.rope(main(27.),self.belay(-8.05,3.*k),.022,.34)
            self.rope(fore(22.),self.belay(3.54,3.16*k),.021,.27)
        self.lamp()

    def lamp(self):
        # 船尾灯だけを暖色に。遠景で基部が舷側から離れない位置まで下げる。
        base=self.mooring(-14.77,-1.77)-UP*.12
        self.shaft(base,base+UP*.81,.082,mat=self.iron)
        self.shaft(base+UP*.68,base+UP*.79,.281,mat=self.iron)
        glass,bs,_=s.pigment("Lantern glass",(.36,.125,.026),.15,.31)
        s.feed(glass,bs,"Emission Color",(1.,.264,.028,1.))
        s.feed(glass,bs,"Emission Strength",6.7)
        self.shaft(base+UP*.81,base+UP*1.38,.16,.21,mat=glass)
        self.shaft(base+UP*1.03,base+UP*1.063,.211,mat=self.iron)
        self.shaft(base+UP*1.38,base+UP*1.61,.283,.051,mat=self.iron)
        for a in np.arange(0.,math.tau-.1,math.pi/3.):
            dx=Vector((math.cos(a),math.sin(a),0.))
            self.shaft(base+UP*.78+dx*.18,base+UP*1.39+dx*.229,.022,mat=self.iron)
        light=s.light("Stern light","POINT",(1.,.337,.073),147.,base+UP*.88+Vector((-.16,-.414,0.)),base)
        light.parent=self.root
        light.data.shadow_soft_size=.38
        self.lantern=base+UP*1.09
