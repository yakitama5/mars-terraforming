"""脚の矢状面を解く。角度は鉛直下向きから進行方向を正、長さは任意の共通単位。"""
from math import sin,cos,pi,radians,asin,hypot,atan2,isfinite
from dataclasses import dataclass

KNEE_CAP=35.
CARPAL_CAP=15.
SIDE_EPS=.01
LIFT_CAP=.20
# 変形後の接地面までの長さで正規化した周期曲線。
# 2項は着地点と支持率、9項は関節のフーリエ係数。残りは足の前進、底面ピッチと離床高。
# 前後脚の接地・角速度と骨盤および肩の上下加速度を一緒に最小二乗調整したもの。
HIND=(0.319784296,0.321046555,
    18.730492452,-4.48353192,0.943662539,-4.66948486,9.451542511,
    -2.350968785,-3.322478672,1.763430326,1.108355009,
    -0.354355044,-0.090743078,-0.182181818,-0.032323015,
    -1.475964535,10.009479328,-6.993338058,0.944179796,
    0.165412327,-0.110143172,0.015994349,0.014774761,-0.044096369,-0.004706136,-0.00494198)
FORE=(0.236240065,0.321622573,
    16.211692745,1.090268061,5.301821338,-3.827286307,7.244060536,
    -1.941392,0.627423051,0.322544232,1.256654234,
    -0.005276151,-0.247090127,0.087370191,-0.200000978,
    -5.941861823,12.789394772,-6.215611044,-1.439900441,
    0.107420196,0.038598813,-0.055633053,0.057055321,-0.080178944,-0.027886223,-0.003233551)
DUTY=(HIND[1],FORE[1])*2
STEP=2.408
LAG_UNIT=.055


def polynomial(x,coeff):
    a=b=0.
    for c in reversed(coeff[1:]):
        a,b=c+2*x*a-b,a
    return coeff[0]+a*x-b


@dataclass(frozen=True)
class Stroke:
    upper:float
    bend:float
    wrist:float
    run:float
    drop:float


def ease(x):
    t=min(1.,max(0.,x))
    return t*t*(3-2*t)


def phase_pose(i,t):
    # 前肢は肘が後方、後肢は膝が前方を向く。支持期に地上速度を正確に相殺。
    sign=1 if i%2 else -1
    p=FORE if i%2 else HIND
    u=t if i%2 else (p[1]-t)%1.
    s=max(0.,(u-p[1])/(1.-p[1]))
    base=16*s*s*(1-s)**2
    shift=ease(s)+base*polynomial(2*s-1,p[11:15])
    # 離地後のわずかな土壌の沈み込みを解消してから水平移動を始める。
    # 着地時は逆の順。足裏がまだ土に触れている間は並進も回転もさせない。
    distance=min(s,1-s)
    release=ease((distance-.014)/.023)
    shift=round(s)+(shift-round(s))*release
    dx=sign*(p[0]+(shift-u)*STEP)
    toe=radians(sign*base*polynomial(2*s-1,p[15:19]))*release
    bend=p[2]+sum(p[2*j+1]*cos(2*pi*j*u)+p[2*j+2]*sin(2*pi*j*u) for j in range(1,5))
    lift=base*polynomial(2*s-1,p[19:])
    if i%2 and .625<u<.96:
        # 手根側が地面に近づく途中の二重の上下動を除く。
        weight=ease((u-.625)/.105)*ease((.96-u)/.09)
        lift+=weight*(.071-.30*(u-.737)-lift)
    # 遊脚入りの極小の負のオーバーシュートは接地面のまま。
    lift=max(0.,lift)+.0095*ease(distance/.033)*(1-ease((distance-.03)/.13))
    return dx,lift,toe,radians(sign*bend)


def solve(a,b,c,dx,beta,toe):
    # dx = a sin(α−β) + b sin α + c sin(toe)
    # 到達しない位置で回転を丸めると肩と骨盤が分離するため、解けない姿勢は拒否。
    x,y=a*cos(beta)+b,a*sin(beta)
    lower=asin((dx-c*sin(toe))/hypot(x,y))+atan2(y,x)
    upper=lower-beta
    if abs(toe-lower)>radians(CARPAL_CAP) or abs(beta)>radians(KNEE_CAP):
        raise ValueError('矢状面の可動域から外れた歩幅')
    return Stroke(upper,beta,toe-lower,
                  a*sin(upper)+b*sin(lower)+c*sin(toe),
                  a*cos(upper)+b*cos(lower)+c*cos(toe))


def violations(knee,wrist,side,twist,ratio,sole_tilt,support,drift,polarity):
    numbers=(knee,wrist,side,twist,ratio,sole_tilt,drift,polarity)
    if not all(map(isfinite,numbers)):
        return ['nonfinite']
    checks={'knee':abs(knee)>KNEE_CAP,'carpal':abs(wrist)>CARPAL_CAP,
            'lateral':abs(side)>SIDE_EPS,'twist':abs(twist)>SIDE_EPS,
            'lift':ratio>LIFT_CAP,'sink':ratio<-.009,
            'tilted_support':support and abs(sole_tilt)>.28,
            'suspended':support and ratio>.001,'length':abs(drift)>.0001,
            'inverted':polarity<0}
    return [k for k,fail in checks.items() if fail]
