"""書見台の左に光学書と羽根ペン。棚には小型の単眼鏡、皿の手前に組立部品。"""
from math import cos,sin,pi,tau
import random
import numpy as np
from mathutils import Vector

import craft as c
import stage as s
from bench.candle import DESK_Z
from bench.instruments import brass_ring,circle,strokes


def volume(room):
    root=s.obj("Astronomy • open folio",parent=room.root)
    root.location=(-.418,-.323,DESK_Z)
    root.rotation_euler.z = -.173
    ink=room.dark
    hair=[]
    for side in (-1,1):
        c.box("Binding",(side*.078,0.,.0031),(.155,.191,.0061),room.bindings[2],root,.0011)
        def page(u,v,d=1.):
            a=.012+.016*sin(pi*u)**.631+.009*u
            z=.0062+a*d+.00081*(v*v)*sin(u*8.74)
            return side*(.003+d*.002+.145*u),.091*v,z
        for j in range(9):
            form=[]
            for v in np.linspace(-1.,1.,9):
                line=[]
                for u in np.linspace(0.,1.,35):
                    x,y,z=page(u,v,(j+2)/10.)
                    line.append((x,y,z))
                form.append(line)
            ply=s.grid("Leaf",np.asarray(form),room.paper,parent=root)
            ply.modifiers.new("Fibre • leaf",'SOLIDIFY').thickness=.0011
        for edge in (-1.,1.):
            form=[[page(u,edge,d) for u in np.linspace(0.,1.,35)] for d in (0.,.972)]
            s.grid("Block • end",np.asarray(form),room.page_block,parent=root)
        form=[[page(1.,v,d) for v in np.linspace(-1.,1.,9)] for d in (0.,.969)]
        s.grid("Block • fore-edge",np.asarray(form),room.page_block,parent=root)
        def mark(u,v):
            x,y,z=page(u,v)
            return x,y,z+.000298
        if side==-1:
            for r in (.151,.214,.298,.328,.39):
                hair.append([mark(.5+r*cos(t),.11+1.6*r*sin(t)) for t in np.linspace(0.,tau,75)])
            for k in range(12):
                t=k*tau/12.
                hair.append([mark(.5+r*cos(t),.11+1.6*r*sin(t)) for r in (.08,.395)])
        else:
            rng=random.Random(432)
            for k in range(28):
                v=-.831+k*.058
                start=.117
                while start<.861:
                    n=rng.randint(3,9)
                    hair.append([mark(start+.0051*j,v+rng.uniform(-.009,.014)) for j in range(n*2)])
                    start+=n*.0102+.018
        for v in (-.831,.841):
            hair.append([mark(u,v) for u in np.linspace(.081,.91,31)])
    strokes("Treatise • oak gall ink",hair,.000246,ink,root)


def pen(room):
    root=s.obj("Scribe • gall ink",parent=room.root)
    root.location=(-.526,-.063,DESK_Z+.0006)
    c.lathe("Inkwell",[(0.,.001),(0.,.031),(.013,.034),(.037,.033),(.046,.024),
            (.048,.014),(.062,.013),(.063,.019),(.068,.019),(.068,.011),
            (.044,.01),(.041,.001)],room.bottles[1],root,48)
    brass_ring(root,"Well • binding",.064,.019,.006,room.brass)
    c.rod("Ink",(.0,.0,.041),(.0,.0,.044),.012,room.dark,root)
    dye=room.bindings[4]
    def shaft(t):
        return Vector((-.107*t+.019*t*t,.011*t+.021*t*t,.057+.195*t))
    for j in range(20):
        t=j/20.
        c.rod("Quill",shaft(t),shaft(t+.05),.00189-.00157*t,room.paper,root,.0018-.00151*t,8)
    strands=[]
    for side in (-1,1):
        form=[]
        for k,t in enumerate(np.linspace(.146,.999,126)):
            w=side*(.018 if side>0 else .013)*sin(pi*(t-.146)/.854)**.74
            w*=1.+.094*sin(k*1.676)
            if k%34 in (1,2):w*=.663
            p=shaft(t)
            q=p+Vector((w,.24*w,.512*w+.79*abs(w)))
            form.append([p,q])
            if k%3==1:strands.append([p,q])
        s.grid("Quill • vane",np.asarray(form),dye,parent=root)
    strokes("Quill • barbs",strands,.000176,room.page_block,root)


def spyglass(room,pos,tilt):
    root=s.obj("Finder • tabletop",parent=room.root)
    root.location=pos
    c.lathe("Foot • finder",[(0.,.0001),(0.,.079),(.004,.08),(.008,.066),(.01,.042),
        (.025,.024),(.03,.013),(.127,.01),(.13,.018),(.138,.017),(.144,.001)],room.brass,root,48)
    for sign in (-1,1):
        c.rod("Fork",(0.,0.,.119),(0.,.029*sign,.163),.008,room.iron,root,.005)
    tube=s.obj("Finder",parent=root)
    tube.location=(0.,0.,.167)
    tube.rotation_euler=(0.,pi*.5+tilt,.081)
    c.lathe("Sleeve • caulk",[(-.206,.015),(-.205,.023),(-.18,.024),(-.179,.021),
            (.127,.016),(.127,.012),(.207,.012),(.207,.008)],room.brass,tube,48)
    c.lathe("Shade", [(-.201,.0001),(-.201,.018),(-.205,.018),(-.205,.0001)],room.dark,tube,36)
    for z in (-.172,-.137,-.006,.113,.19):
        r=.023 if z<-.071 else .018 if z<.13 else .013
        brass_ring(tube,"Collar • finder",z,r+.002,.017,room.dark,.005)
        brass_ring(tube,"Band • finder",z,r+.0024,.008,room.brass)


def components(room):
    root=s.obj("Optical bench • loose fittings",parent=room.root)
    root.location=(.0,.0,DESK_Z+.00013)
    seat=s.obj("Retainer • 78 mm",parent=root)
    seat.location=(.056,-.326,.0)
    brass_ring(seat,"Cell retaining ring",.0059,.0407,.0118,room.brass,.0049)
    for a in (.0023,.0097):
        brass_ring(seat,"Reeded ring",a,.0414,.00126,room.brass,.00134)
    for k in range(52):
        a=tau*k/52.
        b=Vector((cos(a),sin(a),0.))
        c.rod("Knurl",b*.04078+Vector((0.,0.,.003)),
              b*.04078+Vector((0.,0.,.009)),.000294,room.dark,seat,sides=5)
    # 外した押さえねじを三本。外筒の手前に、工具と同じ向きに置く。
    for k in range(3):
        pivot=Vector((-.003+.017*k,-.38-.0016*k,.0033))
        direction=Vector((.531,.848,.0))
        c.rod("Stem",pivot,pivot+direction*.013,.0014,room.iron,root)
        c.rod("Screw",pivot,pivot-direction*.003,.00341,room.brass,root)
    shaft=Vector((-.116,-.423,.0061))
    direction=Vector((.966,.259,.0))
    c.rod("Spanner • handle",shaft,shaft+direction*.093,.006,room.bindings[1],root,.0042)
    c.rod("Spanner • bit",shaft+direction*.091,shaft+direction*.14,.003,room.iron,root,.0021)
    c.rod("Spanner • tang",shaft+direction*.087,shaft+direction*.101,.0048,room.brass,root,.0043)
    m,bs,p = s.pigment("Spare crown",(.818,.918,.908),rough=.067)
    s.feed(m,bs,'Transmission Weight',.986)
    s.feed(m,bs,'IOR',1.52)
    crown=c.lathe("Trial glass",[(.0,.0001),(.001,.018),(.002,.026),(.0027,.03),(.0033,.031),
            (.0066,.031),(.007,.03),(.008,.024),(.009,.011),(.0091,.0001)],m,root,76)
    crown.location=(-.051,-.273,.0)
    c.thread("Optical blank • rim",[(x-.051,y-.273,z) for x,y,z in circle(.031,.0057,72)],
             .00038,room.page_block,root,closed=True)


def stool(room):
    root=s.obj("Stool",parent=room.root)
    root.location=(.068,.527,.0)
    timber=room.timbers[2]
    c.lathe("Seat",[(.398,.0001),(.398,.167),(.401,.187),(.407,.199),(.428,.199),
            (.434,.193),(.436,.161),(.435,.0001)],room.timbers[0],root,72)
    for j in range(4):
        t=.25*pi+.5*pi*j
        a=Vector((cos(t),sin(t),.0))
        c.rod("Leg",a*.211,a*.157+Vector((0.,0.,.407)),.024,timber,root,.032)
        b=Vector((-sin(t),cos(t),.0))
        c.rod("Brace",a*.191+Vector((0.,0.,.141)),b*.191+Vector((0.,0.,.141)),
              .015,timber,root)


def dress(room):
    stool(room)
    volume(room)
    pen(room)
    spyglass(room,(-.324,1.788,1.234),.228)
    # 月から視線を戻す横顔の後ろ。書架のこの場所には巻紙や光る金具を置かない。
    # 折り畳んだ図面を収めた革貼りの箱と、同じ革で包んだ低い蓋。
    case=s.obj("Portfolio • covered drawings",parent=room.root)
    case.location=(1.694,1.798,1.664)
    case.rotation_euler.z=-.073
    leather=room.bindings[0]
    c.box("Portfolio • coffer",(.0,.0,.034),(.301,.186,.068),leather,case,.0036)
    c.box("Portfolio • slip lid",(.0,.0,.078),(.307,.192,.02),leather,case,.0027)
    for sign in (-1,1):
        c.box("Portfolio • strap",(sign*.098,-.0953,.045),(.012,.0045,.079),
              room.bindings[6],case,.0014)
    components(room)
