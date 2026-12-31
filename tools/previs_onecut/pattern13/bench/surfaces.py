"""木工と紙。照明角が変わるときも導管、年輪、蝋のしみを同じ座標に残す。"""
import math

import craft as c
import stage as s


def chestnut(axis=0, tone=1., seed=0., wax=False):
    m,bs,p = s.pigment("Chestnut • joinery")
    p = s.vec(m,'ADD',p,(seed,.31*seed,.117*seed))

    def mad(a,b,c):
        return s.mathnode(m,"MULTIPLY_ADD",a,b,c)

    def stretch(f):
        dims = [1.,1.,1.]
        dims[axis] = f
        return s.vec(m,'MULTIPLY',p,dims)

    twist = s.noise(m,stretch(.435),3.43,4.,.529,.118)
    bend = s.noise(m,stretch(.35),11.4,3.,.57,.33)
    offset = mad(twist,.039,mad(bend,.0041,-.0171))
    grain = s.vec(m,'ADD',stretch(.047),s.vec(m,'MULTIPLY',offset,(.74,1.,.582)))
    ring = s.noise(m,grain,61.6,4.1,.581,.131)
    fibre = s.noise(m,grain,476.,3.21,.554,.13)
    pore = s.noise(m,stretch(.126),913.,3.,.54,.11)
    shade = mad(ring,.432,mad(fibre,.332,mad(twist,.537,-.156)))
    ridges = s.ramp(m,ring,[(.173,(.315,)*3),(.394,(1.,)*3),(.428,(.839,)*3),
                             (.486,(.992,)*3),(.584,(.886,)*3),(.642,(.583,)*3),
                             (.688,(.69,)*3),(.852,(.841,)*3)])
    rgb = s.ramp(m,shade,[(.167,(.017,.006,.003)),(.339,(.069,.022,.008)),
                         (.447,(.143,.052,.02)),(.54,(.221,.094,.034)),
                         (.622,(.272,.149,.057)),(.71,(.396,.238,.119)),(.867,(.464,.319,.206))])
    knots = s.vec(m,'MULTIPLY',ridges,rgb)
    stains = s.noise(m,p,19.,4.3,.59,.245)
    s.feed(m,bs,'Base Color',s.vec(m,'MULTIPLY',knots,mad(stains,.24,tone-.147)))
    s.feed(m,bs,'Roughness',mad(stains,.29,.289 if wax else .419))
    s.feed(m,bs,'Specular IOR Level',.247)
    if wax:
        s.feed(m,bs,'Coat Weight',mad(stains,.116,.047))
        s.feed(m,bs,'Coat Roughness',.287)
    s.bump(m,bs,mad(ridges,.266,mad(fibre,.537,mad(pore,.476,.0))),.00134,.678)
    return m


def hide(name, color):
    m, bs, p = s.pigment(name)
    worn = s.noise(m,p,71.,4.,.579,.33)
    grain = s.noise(m,p,973.,3.1,.594,.31)
    skin = s.grain_cell(m,p,1291.)
    s.feed(m,bs,'Base Color',s.vec(m,'MULTIPLY',color,s.mathnode(m,'MULTIPLY_ADD',worn,1.37,.28)))
    s.feed(m,bs,'Roughness',s.mathnode(m,'MULTIPLY_ADD',grain,.25,.328))
    s.bump(m,bs,s.mathnode(m,'MULTIPLY_ADD',grain,.566,skin),.000216,.49)
    return m


def paper():
    m,bs,p = s.pigment("Rag paper • lampblack and umber")
    age = s.noise(m,p,11.1,6.,.626,.317)
    linen = s.noise(m,s.vec(m,'MULTIPLY',p,(.7,1.,.38)),1457.,3.,.59,.12)
    tone=s.ramp(m,age,[(.168,(.255,.112,.023)),(.338,(.431,.278,.125)),(.523,(.641,.493,.296)),
                       (.619,(.738,.629,.472)),(.808,(.837,.759,.617))])
    s.feed(m,bs,'Base Color',tone)
    s.feed(m,bs,'Roughness',.803)
    s.bump(m,bs,linen,.000392,.394)
    return m
