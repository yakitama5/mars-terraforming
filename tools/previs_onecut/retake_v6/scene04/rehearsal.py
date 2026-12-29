"""原板の実測で選んだ指の曲げ量と荷重のかけ替え。角度は度、時刻は章内30fps。"""
import numpy as np

def ease(f,a,b):
    u=max(0.,min(1.,(f-a)/(b-a)))
    return u*u*u*(10.+u*(-15.+6.*u))

def corrections(f):
    # 腕の位置と肘の支持を残したまま、考え込んでいる間に人差し指へ少し体重が移る。
    # 通過中も顎に対する間隔がほぼ一定になるよう、細分後の指腹に合わせた補間。
    weight=1.22+.31*ease(f,86,115)-.18*ease(f,117,130)
    weight*=1.-ease(f,133,154)
    knots=[0,.917,1.714,2.428,2.91,3.424,3.972,4.487,4.935,5.417,5.931,6.444,7.06,7.962,8.905,9.849,11.489]
    index=float(np.interp(weight,np.arange(17)*.1,knots))
    ring=(.81+.17*ease(f,97,119))*(1.-ease(f,134,151))
    pinky=(.77+.21*ease(f,100,123))*(1.-ease(f,135,154))
    # 構えの示指から中指にも荷重を移し、描線が終わってから解く。
    press=(3.09+.073*ease(f,246,270)-.067*ease(f,307.5,316))*ease(f,190,205)*(1.-ease(f,323,333))
    free=ease(f,209,242)*(1.-ease(f,309,335))
    pose=dict(L_PalmControl=4*weight,L_Index1=2*weight,L_Index2=index,L_Index3=-4*weight,
                L_Thumb1=-2.6*weight,L_Mid2=5*weight,L_Mid1=-press,
                L_Ring1=-4*ring,L_Ring2=-3*ring,L_Ring3=-5*ring,
                L_Pinky1=-6*pinky,L_Pinky2=-7*pinky,L_Pinky3=-6*pinky,
                R_Pinky1=-2.8*free,R_Pinky2=-1.9*free,R_Ring2=-1.1*free)

    # 顎へ当てる面を広げ、親指へ荷重を分ける。
    load=1.-ease(f,132.,155.)
    ii=np.interp(weight*4.,[4.88,5.40,5.46,5.995,6.094,6.12],[4.64,3.97,3.91,3.36,3.08,3.02])
    for key,deg in {'L_Index1':-8.,'L_Index2':ii,'L_Index3':7.,'L_Thumb2':.94,'L_Mid1':-5.,'L_Mid2':8.,'L_Mid3':4.}.items():
        pose[key]=pose.get(key,0.)+deg*load
    # 示指と中指のDIPをPIPの逆向きに少し曲げて、把持位置を芯側へ送り出す。
    for key,curve,coeff in [
        ('R_Index',(-.62,1.38,-1.46,.73),(.83,-2.526,4.8)),
        ('R_Mid',(-.49,1.26,-1.54,.83),(1.57,-1.969,4.2)),
        ('R_Thumb',(-.68,1.42,-1.47,.72),(.425,-1.6,2.9))]:
        phase={'R_Index':0.,'R_Mid':1.6,'R_Thumb':-.8}[key]
        f0=f-phase
        g=sum(d*ease(f0,a,b)for d,(a,b)in zip(curve,[(206,258),(263,301),(305,318),(321,350)]))
        for n,amount in enumerate(coeff,1):pose[key+str(n)]=g*amount
    return pose

def pivot(f):
    # 支持を得るまでの下ろし、長い一筆に伴う肩の送出、離紙後の戻し。
    points=[(205,0.),(232,11.7),(256,9.6),(270,7.7),(275,9.65),(284,17.7),
            (294,20.95),(307.5,23.65),(320,13.),(340,4.),(370,0.)]
    if f<=points[0][0] or f>=points[-1][0]:return 0.
    for i,((a,x),(b,y)) in enumerate(zip(points,points[1:])):
        if f>b:continue
        def rate(j):
            if j<=0 or j>=len(points)-1:return 0.
            (p,u),(q,v),(r,w)=points[j-1:j+2]
            if (w-v)*(v-u)<=0:return 0.
            return 2./((q-p)/(v-u)+(r-q)/(w-v))
        h=b-a
        u=(f-a)/h
        return x+(y-x)*u*u*(3-2*u)+h*u*(1-u)*((1-u)*rate(i)-u*rate(i+1))
