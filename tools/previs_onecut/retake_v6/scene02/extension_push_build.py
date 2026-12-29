"""保存した試算から撮影用の定数表を生成。"""
import sys,json
from pathlib import Path
p=Path(__file__).resolve().parent
d=json.loads((p.parents[1]/'assets/v6_retake_assets/scene02'/sys.argv[-1]/'result.json').read_text())
s=(p/'extension.py').read_text()
s=s[:s.index('# extension_fit')]+'''from extension import settle

# 離手の世界座標と全ての飛翔キーを固定。走者の軌道に対して右手と柄を一緒に前へ運ぶ。
# 各行は原板時刻の差、値、接線。PUSH と WRIST は右・前・上の順で mm と mm/コマ。
'''+''.join(k.upper()+'=[\n'+''.join('    '+repr(tuple(row))+',\n'for row in d[k])+']\n' for k in ('clavicle','yaw','pole','push','wrist'))+s[s.index('\n\ndef install'):s.index('\n\ndef settle')]
s=s.replace('肩を沈めて肘を先に通し、柄の離手時に右腕を伸ばす。','左足に踏み込む位置を変え、肩から手首までの送りを早める。')
s=s.replace('    def displaced(t):','''    def offset(t):
        return sum((axis*(.001*interpolate(t,[(v[0],v[j],v[j+3])for v in PUSH]))
                    for j,axis in enumerate((R,D,U),1)),Vector())
    def displaced(t):''')
s=s.replace('        d=wrist-shoulder','''        if t<=0:wrist+=offset(k/32)
        d=wrist-shoulder''').replace('        elbow=n*x+','''        if l1<=x:raise ValueError(f"腕の長さを超えた {time} {length}")
        elbow=n*x+''')
s=s.replace('            # 手はwhipの既存範囲を維持し、接触中の位置を変えない。','''            # 保持中の手は、全身移動と柄の補正をまとめて後段で加える。
            if i==3:value=wrist-offset(0)''')
s=s.replace('    return dict(start=717','''    step=offset(0)
    def ease(x):
        x=max(0.,min(1.,x))
        return x*x*(3.-2.*x)
    def stride(t):
        # 右足が地面を離れた後に軌道を寄せる。支持中はオフセットを一定とする。
        return .47*ease((t-690)/4)+.53*ease((t-700)/5)-ease((t-732)/5)
    def runner(t):
        a=math.floor(t)
        return -step*((a+1-t)*stride(a)+(t-a)*stride(a+1)) + .001*U*(ease((t-701)/3)-ease((t-711)/4))
    def move(obj):
        ac=obj.animation_data
        bag=ac.action.layers[0].strips[0].channelbag(ac.action_slot)
        for i in range(3):
            fc=bag.fcurves.find('location',index=i)
            for key in fc.keyframe_points:
                t=key.co.x
                if obj==hand and 718.5<=t<=723:continue
                if t<=690 or t>=739 or (obj==staff and t>=720):continue
                delta=runner(t)
                held=obj!=arm.parent and t<=720
                if held:delta+=offset(t-720)
                # 原板のベジェ接線に押しの接線を加算。離手点では押しの相対速度がゼロ。
                slope=(offset(t-720+.001)-offset(t-720-.001))[i]*500 if held and 717.5<t<720 else 0.
                if key.handle_left_type=='FREE':
                    left,right=key.handle_left.copy(),key.handle_right.copy()
                    left.y+=delta[i]+slope*(left.x-t)
                    right.y+=delta[i]+slope*(right.x-t)
                    key.co.y+=delta[i]
                    key.handle_left=left
                    key.handle_right=right
                else:key.co.y+=delta[i]
            fc.update()
            if obj!=arm.parent:
                # 旧1/8キーの間でも押しの曲線を上腕の球面解と1/32間隔で合わせる。
                knots=[]
                for j in range(717*32+17,718*32+16):
                    if j%4==0:continue
                    t=j/32
                    t0=math.floor(t*8)/8
                    v=offset(t-720)-offset(t0-720).lerp(offset(t0+.125-720),(t-t0)*8)
                    knots.append((t,fc.evaluate(t)+v[i]))
                for t,value in knots:
                    pt=fc.keyframe_points.insert(t,value,options={'FAST'})
                    pt.interpolation='LINEAR'
                fc.update()
    for obj in (arm.parent,staff,hand):move(obj)
    return dict(push=PUSH,start=717''')
s=s.replace("    for (obj,name),keys in zip(channels,tracks):","""    # 離手で接触していた手首と柄の接線は共通のため、既存の左右ハンドルを維持。
    def handles():
        ad=hand.animation_data
        bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
        for i in range(3):
            fc=bag.fcurves.find('location',index=i)
            yield next(k for k in fc.keyframe_points if k.co.x==720)
    velocity=[(k.handle_left.copy(),k.handle_right.copy())for k in handles()]
    for (obj,name),keys in zip(channels,tracks):""").replace("    step=offset(0)","""    for key,(a,b) in zip(handles(),velocity):
        key.handle_left=a
        key.handle_right=b
    step=offset(0)""")
(p/'extension_push.py').write_text(s)
