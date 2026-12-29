"""右肩から掌までの位置を解き直す。接触中の柄と掌は同じ局所変換を共有。"""
from collections import defaultdict
from math import radians, degrees, sqrt, sin
from mathutils import Matrix, Vector, Quaternion
from runners import actors, R, D, U, curve
from throw import world, action, X
from timing import source
import numpy as np
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).resolve().parents[1]))
import nanokit
KIT=nanokit.enable()
import craft


def camera(lens,shot_path,refined=False):
    import lash
    start,stop=(643,657) if refined else (649,665)
    # 先行走者を含めた横からの広い画を保ち、狙いを定める手だけを追って肩へ寄る。
    old=lens.Lens
    class Chase(old):
        def __init__(self,data):
            super().__init__(data)
            self.side=shot_path.__dict__['V6Side'](data)
        def __call__(self,t):
            close=super().__call__(t)
            if not self.chasing:return close
            if t>=source(stop):return lash.lens(close,t) if refined else close
            wide=self.side(t)
            w=curve(t,source(start),source(stop)-source(start))
            return wide+w*(close-wide)
    shot_path.V6Side=shot_path.PathCurve
    lens.Lens=Chase


def hand_pose(t,original,offset,shoulder,grip,whip):
    # 柄の中心線を回転軸にして小指側をやや高く上げ、親指側を顔に向ける。
    q=original.to_quaternion()
    p=original@Vector((offset,0,0))
    load=curve(t,565,21)*(1-curve(t,707,10.625))
    roll=0.
    if grip:
        roll=radians(-41+3*sin((t-588)*.117)+6*curve(t,669,23))*load
        carry=1-curve(t,672,25)
        p+=load*((-.088+.029*carry)*R+(.046+.168*carry-.065*curve(t,688,10)+.053*curve(t,702,9))*U+(.024+.036*carry)*D)
        # 外旋を前腕へ逃がす。古い柄の回転を保持して石刃と接触面の対応を変えない。
        q=q@Quaternion(X,roll)
    if whip:
        # 走りの速度を変えず、振りかぶりを遅らせ、手首を肩の後方に残す。
        prep=curve(t,670,8)*(1-curve(t,688,12))
        p+=prep*(.061*D-.027*U+.009*R)
        # 離手前の弾道と接線を守り、前腕を畳みながら肘を先に通す。
        bend=curve(t,698,17)*(1-curve(t,718.0,2.))
        p+=bend*(.078*D+.038*U-.018*R)
    return Matrix.LocRotScale(p-q@X*offset,q,None),roll


def solve(sc,grip,whip,refined=False):
    arm,staff,arms=actors(sc)[2]
    socket,chain,guides=arms['R']
    upper,fore,hand=guides
    offset=staff['holds']['R']
    if refined:
        import alignment
        rest=chain[1].bone.matrix_local.to_quaternion().inverted()@chain[2].bone.matrix_local.to_quaternion()
    silent=[o for o in sc.objects if not o.hide_viewport and o.type in ('MESH','VOLUME','CURVE')]
    for o in silent:o.hide_viewport=True
    block_info=None
    if refined and whip:
        import lash,block
        block_info=block.plant(sc,arm)
        arc=lash.Arc(sc,arm,staff,offset)
    tracks=defaultdict(list)
    positions=[]
    def add(obj,t,q,p=None):
        a=tracks[obj,'rotation_quaternion']
        if a:q.make_compatible(a[-1][1])
        a.append((t,q))
        if p is not None:tracks[obj,'location'].append((t,p))
    # 保存済みキーフレームと同じ始点・終点を使い、区間外はその値を維持。
    fc=next(fc for fc in craft.curves(staff) if fc.data_path=='location' and fc.array_index==0)
    first,last=(round(fc.keyframe_points[i].co.x*8) for i in (0,-1))
    for k in range(first,last+1):
        t=k/8
        sc.frame_set(int(t),subframe=t%1)
        orig=staff.matrix_world.copy()
        qu=upper.rotation_quaternion.copy()
        qf=fore.rotation_quaternion.copy()
        if refined and whip and 720.625<t<729:
            # 石突が手を通過してから肩を軸に腕全体を前下方へ返す。
            shoulder=world(arm,'R_Upperarm')
            angle=alignment.smooth(t,720.625,3.5)*(1-alignment.smooth(t,724.125,4.875))
            swing=Quaternion(D.cross(-U),radians(14*angle))
            add(staff,t,staff.rotation_quaternion.copy(),staff.location.copy())
            add(hand,t,swing@hand.rotation_quaternion,shoulder+swing@(hand.location-shoulder))
            add(upper,t,swing@qu)
            add(fore,t,swing@qf)
            continue
        if t<=565 or t>=720:
            add(staff,t,staff.rotation_quaternion.copy(),staff.location.copy())
            add(hand,t,hand.rotation_quaternion.copy(),hand.location.copy())
            add(upper,t,qu)
            add(fore,t,qf)
            continue
        s,e,w=[world(arm,'R_'+j) for j in ('Upperarm','Forearm','Hand')]
        if refined:
            pose,roll=alignment.gesture(t,orig,offset,R,D,grip,False)
            if grip:alignment.carry_pose(t,s,pose,offset,R,D)
            if whip:arc.apply(t,s,pose,offset)
            wrist,elbow,fore_q,reach,adjust,deviation=alignment.align(t,s,e,w,qf,pose,socket,rest,R,D,whip,end_pole=arc.end_pole if whip else None)
            arm_q=(e-s).rotation_difference(elbow-s)@qu
        else:
            pose,roll=hand_pose(t,orig,offset,s,grip,whip)
            wrist=(pose@socket).translation
            l1,l2=(e-s).length,(w-e).length
            target=wrist-s
            n=target.normalized()
            adjust=max(0.,target.length-l1-l2+.006)
            pose.translation-=n*adjust
            wrist=(pose@socket).translation
            reach=(wrist-s).length
            along=(l1*l1-l2*l2+reach*reach)/(2*reach)
            # 扇の開きは肘の平面で与える。距離は骨長2本で拘束。
            pole=e-s
            if whip:
                lead=curve(t,705,12)*(1-curve(t,718.7,1.3))
                pole=pole.lerp(.104*R+.211*D+.167*U,lead)
            elbow=s+n*along+(pole-n*pole.dot(n)).normalized()*sqrt(max(0.,l1*l1-along*along))
            arm_q=(e-s).rotation_difference(elbow-s)@qu
            fore_q=Quaternion((wrist-elbow).normalized(),.36*roll)@(w-e).rotation_difference(wrist-elbow)@qf
        add(staff,t,pose.to_quaternion(),pose.translation)
        add(hand,t,(pose@socket).to_quaternion(),wrist)
        add(upper,t,arm_q)
        add(fore,t,fore_q)
        positions.append(dict(source=t,roll=degrees(roll),reach_mm=1000*reach,adjust_mm=1000*adjust))
    for (obj,channel),values in tracks.items():action(obj,channel,values)
    for o in silent:o.hide_viewport=False
    return dict(first=first/8,last=last/8,rows=positions,craft_sha256=KIT['craft.py'],commit=nanokit.PIN,block=block_info)
