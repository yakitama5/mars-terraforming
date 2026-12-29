"""室内の退避、暖色灯、カメラ、旧作の塔組みをつなぐ1始まりの時計。"""
START=368
OVERHEAD=423
SKIP=87
END=636-SKIP
WIRE=511-SKIP
LIFT=520-SKIP
BUILT=585-SKIP


def ramp(f,a,b):
    u=max(0.,min(1.,(f-a)/(b-a)))
    return u**3*(10+u*(-15+6*u))


def source(f):
    # 手と道具は描き終わりまで原速。見切れ後の照明、紙面、模型、射場の時計。
    return f+SKIP*ramp(f,395,OVERHEAD)


def output(k):
    return min(range(1,END+1),key=lambda f:abs(source(f)-k))


def reuse(f):
    return f<START or f>OVERHEAD


def camera_sample(pr,f):
    if f<=START:
        return pr.move(None,f)
    if f>=OVERHEAD:
        return pr.move(None,f+SKIP)
    # 旧K450の真俯瞰とK510の紙面の間の小寄りを、俯瞰に入る動きへ合流させる。
    span=OVERHEAD-START
    u=(f-START)/span
    w=ramp(f,START,OVERHEAD)
    k=f+27*w
    room=pr.room_path
    def slope(t):
        return (room(t+.001)-room(t-.001))/.002
    xyz=room(k)+w*(room(510)-room(450))+span*(u-1)*u**3*(4-3*u)*(slope(510)-slope(450))
    x,y,z,yaw,alt,mm,inv,ap,ev=xyz
    return pr.space((x,y,z)),pr.ROOM_Q@pr.lens(yaw,alt),float(mm),float(1/inv),float(ap),float(ev)
