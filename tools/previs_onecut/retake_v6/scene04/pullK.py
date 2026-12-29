"""I06k  引き鎖。中心線は灯具ローカル、単位mm。既存の玉飾りと上座はそのまま。"""
import numpy as np
from math import pi,cos,sin,acos
from shadeJ import Mesh,ceiling
CENTER=np.array([67.44,5.16])
PEAK=ceiling(CENTER)-.12
LOW,HIGH=-151.56,PEAK-17.
COUNT=41
PITCH=(HIGH-LOW)/COUNT
HALF=.93
BALL=.83
SEAT=.843
OUTER=2.2
INNER=1.93
STEM=.305
BORE=.675
N=40
theta=2*pi*np.arange(N)/N
RADIAL=np.column_stack((np.cos(theta),np.sin(theta)))
def lathe(m,profile,closed=False):
    last=None
    for entry in profile:
        if isinstance(entry,np.ndarray):
            row=m.add(entry,polish=.3)
        else:
            h,r,w=entry
            row=m.add(np.column_stack((CENTER+r*RADIAL,np.full(N,h))),polish=w)
        if last is None:
            first=row
            if not closed:m.close(row)
        else:m.link(last,row)
        last=row
    if closed:m.link(last,first)
    else:m.close(last)

def shell(mid,i):
    # 緯度の赤道を含め、口元は実際に内へ巻き込む。暗い縁は酸化した受け座。
    patina=.46+.105*sin(i*2.39996)
    a=acos(.86/OUTER)
    outside=[(OUTER*sin(t),OUTER*cos(t),patina)for t in np.linspace(0,a,12)]
    curl=[(2.042,.806,.55),(2.041,.765,.46),(2.015,.712,.26),(1.974,.684,.13),
          (1.906,BORE,.04),(1.515,BORE,.01),(1.462,.679,.01)]
    # 凹球面が膨らんだ軸頭を受ける。内殻へ戻るフレアで引張りを受ける。
    lip=[(HALF+SEAT*cos(t),SEAT*sin(t),.04)for t in np.deg2rad(np.linspace(55,76,8))]
    back=[(1.10,.881,.06),(1.092,.976,.06),(1.102,1.144,.06),(1.153,1.408,.08),(1.166,1.49,.08)]
    inner=[(INNER*sin(t),INNER*cos(t),.09)for t in np.linspace(.615,0,7)]
    top=outside+curl+lip+back+inner
    return [(mid+h,r,w)for h,r,w in top]+[(mid-h,r,w)for h,r,w in top[-2:0:-1]]

def head(mid,sign):
    # 径1.66のかしめ頭。玉の中心側から連結軸の方向へ輪郭をたどる。
    part=[(mid+sign*BALL*cos(t),BALL*sin(t),.13)for t in np.deg2rad(np.linspace(174,27,22))]
    part.extend((mid+sign*z,r,.18)for z,r in [(.765,.34),(.795,.318),(.849,STEM)])
    return part

def parts():
    beads,pins,ends=Mesh(),Mesh(),Mesh()
    mids=LOW+PITCH*(np.arange(COUNT)+.5)
    for i,h in enumerate(mids):
        lathe(beads,shell(h,i),True)
        if i:
            lathe(pins,head(mids[i-1]+HALF,1)+head(h-HALF,-1)[::-1])
    # 下のつまみと上の金具は旧版の各断面を再利用。両端の軸を金具の一部とする。
    from shadeJ import pull
    base=pull().points
    rings=base[np.arange(len(base))!=48][:-1].reshape(-1,48,3)
    assert len(rings)==10+7*COUNT+19+8
    # 鎖部分の軸も両端だけ48分割にそろえる。
    t=2*pi*np.arange(48)/48
    unit=np.column_stack((np.cos(t),np.sin(t)))
    def turn(seq):return [np.column_stack((CENTER+r*unit,np.full(48,z)))for z,r in seq]
    def pin(h,s):return turn([(z,r)for z,r,w in head(h,s)])
    lathe(ends,[*rings[:10],*turn([(LOW+.035,.61),(LOW+.093,.43),(LOW+.175,.332),(LOW+.253,STEM)]),
                *pin(mids[0]-HALF,-1)[::-1]])
    lathe(ends,[*pin(mids[-1]+HALF,1),*turn([(HIGH-.25,STEM),(HIGH-.172,.34),(HIGH-.088,.43),(HIGH-.035,.6)]),
                *rings[10+7*COUNT:]])
    return [m.clean() for m in (ends,beads,pins)]

def install(shot):
    """opalineJ.install 後に呼ぶ。照明受け、所属、親子関係を変更しない。"""
    from opalineJ import build
    from materials import material
    ob=shot.sc.objects['Pull • return spring']
    brass=ob.data.materials[0]
    def alloy(name,wire):
        mat,s,out=material(name)
        sheen=s.node('Attribute',attribute_name='Ridge polish').outputs['Fac']
        wear=s.range(sheen,.06,.59)
        p=s.node('BsdfPrincipled')
        edge=(.148,.070,.025) if wire else (.427,.220,.078)
        tint=s.mix(wear,(.096,.039,.012),edge)
        rough=s.range(wear,0.,1.,.482,.371 if wire else .286)
        s.set(p,Metallic=.906,Base_Color=tint,Roughness=rough)
        s.out(out,'Surface',p.outputs[0])
        return mat
    build(shot,ob,parts(),[brass,alloy('Drawn brass bead',False),alloy('Oxidised swivel pin',True)])
    shot.office.update()
