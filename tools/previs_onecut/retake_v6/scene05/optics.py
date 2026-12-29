"""実時間で立ち上がる機体をレンズで先導しすぎず、最後に噴煙と一緒に真上へ進む。"""
import math
import numpy as np
from mathutils import Vector
import orbit05 as rig
import projection as pr
from ascent import END, DELTA, OFFSET, RELEASE, height, smooth
from retime import curves

carry=rig.pose
legacy_timing=rig.timing
# 接続時の位置と微分は原画 F134。後退時は横へゆっくり弧を描き、上空に機体を送り出す。
# 時刻、距離、視点高、方位角、焦点距離、画面中央に対する狙い高、絞り、露出、水平補正
TRACK=[
 (134,19.80,1.45,-266,19.30,4.43,6.3,-.48,0.),
 (165,19.52,1.30,-265.7,19.10,4.57,6.3,-.59,-.12),
 (214,19.32,1.06,-263.6,18.90,4.71,6.8,-.735,-.52),
 (270,21.28,1.17,-259.15,18.36,5.01,7.1,-.90,-1.36),
 (337,25.56,1.43,-253.4,18.63,5.95,7.4,-.98,-2.02),
 (385,28.21,1.78,-250.68,19.33,6.32,7.4,-1.03,-2.22),
 (426,29.34,2.35,-249.68,20.08,5.28,7.1,-1.08,-2.27),
 (475,29.92,2.76,-249.46,20.81,2.62,7.1,-1.14,-2.58),
 (526,31.21,2.93,-250.53,22.27,3.56,7.1,-1.14,-2.75),
 (565,35.39,3.14,-252.44,23.58,6.83,7.,-1.16,-2.51),
 (612,43.78,3.55,-255.05,26.89,10.12,6.8,-1.11,-1.86),
 (656,49.09,3.4,-257.87,31.85,11.76,6.5,-1.08,-1.04),
 (685,47.21,3.07,-259.39,37.01,10.97,6.3,-1.12,-.81),
 (716,45.68,2.26,-261.45,37.74,7.01,5.84,-1.17,-.32),
 (732,45.31,1.56,-261.60,34.,1.14,4.13,-1.08,0.),
 (748,45.31,2.42,-261.60,30.,-4.21,1.35,-.84,0.)]
sweep=rig.spline(TRACK)
# 直下へ滑り込まず、防音散水を横から撮る。月冒頭と共通の蒸気座標へは平行移動のみ。
# 壁面近傍の蒸気・照明・カメラを同じだけ移す。単位・向き・接線は変えない。
PIVOT=math.radians(-261.60)
OFFSET_WATER=pr.ORBIT@Vector((45.31*math.cos(PIVOT),45.31*math.sin(PIVOT),0.))
assert abs(OFFSET_WATER.z)<.0001
OFFSET_WATER.z=0.

def pose(f,path):
    if f<=134:return carry(f,path)
    if f>=END-8:
        old=carry(f-DELTA,path)
        return (old[0]+OFFSET_WATER,old[1],30.,*old[3:])
    d,z,phi,lens,aim,stop,ev,lead=sweep(f)
    y=height(f)
    rise=math.degrees(math.atan2(y+aim-z,d))
    focus=math.hypot(d,max(0.,y+1.4-z))
    cam=pr.FOOT+pr.ORBIT@Vector((d*math.cos(math.radians(phi)),d*math.sin(math.radians(phi)),z))
    q=pr.ORBIT@pr.lens(phi+90+lead,rise)
    shot=(cam,q,lens,focus,stop,ev)
    if 166<=f<=676:return shot
    # 前後の既存の接線へ5次補間で戻す。煙内の位置・速度・粒子時計を守る。
    if f<166:
        old=carry(f,path)
        w=smooth(f,134,166)
    else:
        # 旧版の急峻なパン・ズームを使わず、煙幕の焦点へ送り直す。
        # 垂直方向だけ旧レールの加速を再計算。水平と望遠は元の速度を保つ。
        n=f-DELTA+97
        edge=carry(255.,path)
        moving=carry(max(244.,f-DELTA),path)
        a=max(0.,min(1.,(n-329.)/16.))
        h=1.45+.95/30*(16*a**4*(2.5-3*a+a*a)+max(0.,n-345))
        origin=pr.FOOT+OFFSET_WATER+pr.ORBIT@Vector((0.,0.,h))
        # 残り8fからは同一の軌道。合焦は距離の逆数で移す。
        q0=pr.ORBIT@pr.lens(-176,90.45+(n-360)*.029)
        move=smooth(f,692,737)
        turn=smooth(f,695,738)
        r=smooth(f,702,739)
        bridge=smooth(f,732,739)
        q0=q0.slerp(moving[1],bridge)
        p0=origin.lerp(moving[0]+OFFSET_WATER,bridge)
        aim_focus,aperture,level=[x+smooth(f,736,739)*(y-x)for x,y in zip(edge[3:],moving[3:])]
        # 既存の煙中の急な引き戻しをなくし、F739で終端と同じ30mmに一度で収束。
        mm=30.
        focal=1/((1-r)/focus+r/aim_focus)
        return (cam.lerp(p0,move),q.slerp(q0,turn),lens+(mm-lens)*r,
                focal,stop+(aperture-stop)*r,ev+(level-ev)*r)
    return old[0].lerp(cam,w),old[1].slerp(q,w),*(a+w*(b-a)for a,b in zip(old[2:],shot[2:]))

def timing(shot):
    legacy_timing(shot)
    # 退避する支持腕3本は元の時計。機体の押さえだけを離床へ動かす。
    for index,o in enumerate(shot.hinges):
        action=o.animation_data.action
        for fc in curves(action):
            if fc.data_path=='rotation_euler':
                for k in fc.keyframe_points:
                    k.co.x=RELEASE+(k.co.x-145.75)*.682
                fc.update()
        action.update_tag()
    hero=shot.cape.hero
    action=hero.animation_data.action
    for fc in curves(action):
        if fc.data_path!='location':continue
        pts=fc.keyframe_points
        pts.clear()
        ts=np.arange(8*(RELEASE-2),8*(END+16)+1)/8
        xyz=[height(f) for f in ts] if fc.array_index==2 else np.zeros(len(ts))
        pts.add(len(ts))
        pts.foreach_set('co',np.column_stack((ts,xyz)).astype('f').ravel())
        for k in pts:k.interpolation='LINEAR'
        fc.update()
    action.update_tag()

def install():
    rig.END=END
    rig.G5=OFFSET
    rig.pose=pose
    # rig.poseを呼ぶ既存bakeだけを再利用。投影の固定された境界条件を全標本で再検査。
