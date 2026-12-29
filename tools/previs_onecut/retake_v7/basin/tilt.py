"""最後の一歩から追走までのチルト。脚の上下動と三脚の振動を分けて扱う。"""
import numpy as np

START,STOP=541.5,556.25
TICKS=np.arange(int(START*8)-2,int(STOP*8)+3)


def press(f):
    u=np.clip((f-391.)/136.,0.,1.)
    return 1.+.073*u**3*(10.+u*(-15.+6.*u))


def orientation(curve):
    # カメラ台は水平軸と天頂軸だけを使う。画角が広がってもロールを生じさせない。
    tilt,yaw,_=curve.T*.5
    w,x=np.cos(tilt),np.sin(tilt)
    a,b=np.cos(yaw),np.sin(yaw)
    return np.array([a*w,a*x,b*x,b*w]).T


def peak(q,lens):
    v=np.diff(q/np.linalg.norm(q,axis=1)[:,None],axis=0)*8.
    speed=np.linalg.norm(v,axis=1)
    # 1/8コマ間隔の単位四元数どうしの弦長から回転の大きさを出す。
    degrees=np.rad2deg(4.*np.arcsin(speed/16.))*8.
    return dict(degrees_frame=float(degrees.max()),
                change_frame2=float(np.max(np.abs(np.diff(degrees)))*8.),
                mm_frame=float(np.max(np.abs(np.diff(lens)))*8.))


def follow(quat,lens):
    n=len(TICKS)
    assert quat.shape==(n,4) and lens.shape==(n,) and np.min(quat[:,0])>0.
    # 6歩目の踏み込みが終わるまで画角を保つ。556.25から旧版の追走に接続する。
    # 旧版の広角への切替は早い。元の軌道を目標として少しずつ重みを送る。
    u=np.clip((TICKS/8.-START)/(555.-START),0.,1.)
    target=np.log(lens*(1.+.073*(1.-u**3*(10.+u*(-15.+6.*u)))))
    ref=np.array([2*np.arctan2(quat[:,1],quat[:,0]),
                  2*np.arctan2(quat[:,3],quat[:,0]),target]).T
    assert np.max(np.abs(orientation(ref)-quat))<2.e-6
    # 角度と対数焦点距離で加速度・加速度の変化・元の軌道との距離を同時に抑える。
    # 両端3点は固定。露光端で位置、1階差分、2階差分を連続にする。
    eye=np.eye(n)
    d2=np.diff(eye,n=2,axis=0)*64.
    d3=np.diff(d2,axis=0)*8.
    energy=d2.T@d2+.45*(d3.T@d3)
    h=energy+.002*eye
    core=slice(3,-3)
    revised=ref.copy()
    revised[core]+=np.linalg.solve(h[core,core],-(energy@ref)[core])
    q=quat.copy()
    mm=np.exp(target)
    q[core]=orientation(revised[core])
    mm[core]=np.exp(revised[core,2])
    keys=np.c_[TICKS/8.,q,mm]
    old=peak(quat,lens)
    new=peak(q,mm)
    assert new['degrees_frame']<old['degrees_frame']*.85
    assert new['mm_frame']<old['mm_frame']*.55
    assert new['change_frame2']<old['change_frame2']*.44
    return dict(before=old,after=new,curve=keys.tolist())


def replay(rows):
    ref={round(r['source']*8):r for r in rows if START-.25<=r['source']<=STOP+.25}
    group=[ref[i] for i in TICKS]
    assert all(r['source']==r['frame']==k/8 for k,r in zip(TICKS,group))
    return follow(np.array([r['quaternion']for r in group]),np.array([r['lens']for r in group]))
