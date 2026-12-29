from motion11Pose import adjust as previous
from candidate import RIG,revise,ease,radians,Quaternion,HAND
import json
def adjust(sc):
    tracks=previous(sc)
    b=sc.objects[RIG].pose.bones
    with (HAND/'complete.jsonl').open()as file:
        axes={x['f']:x['arms']['L_Forearm'][1] for x in map(json.loads,file)if 130<=x['f']<=185}
    # 支持肘の位置を保ち、顎から離す回転と紙への降下を別の時刻で開始する。
    def release(f,q):
        amount=2.9*ease(f,133,144)+8.1*ease(f,142,158)-11*ease(f,159,178)
        if abs(amount)<1e-6:return
        space=Quaternion(axes[f])
        sink=5.8*(ease(f,142,154)-ease(f,156,171))
        return q@space.inverted()@Quaternion((-1,0,0),radians(sink))@Quaternion((-.28,-1,0),radians(amount))@space
    revise(b['L_Forearm'],'L_Forearm',release)


    # 支えを手放す。母指を先に開き、示指と中指を順に伸ばして紙へ向かう。
    for key,start,amount in [('Thumb1',136,3.1),('Thumb2',137,3.6),('Index2',139,5.4),('Mid2',141,4.2),('Ring2',143,3.2),('Pinky2',144,2.7)]:
        def relax(t,q):
            w=ease(t,start,start+14)-ease(t,start+16,start+30)
            if w:
                r=q.to_euler('XYZ')
                r.x+=radians(amount*w)
                return r.to_quaternion()
        revise(b['L_'+key],key,relax)
    # 掌の返しを示指の根元と第二関節の逆方向の曲げで受ける。
    shifts={'PalmControl':(2.0,.9,-.4),'Index1':(-9.71,0,0),'Index2':(8.64,0,0),
            'Mid1':(-1.45,0,1.25),'Thumb1':(1.,3.7,-3.2),'Thumb2':(-2.7,0,0),'Thumb3':(-1.1,0,0)}
    for key,(x,y,z) in shifts.items():
        def pose(t,q):
            delay=2.1 if key.startswith('Thumb')else .65 if key.startswith('Mid')else 0.
            w=ease(t-delay,310.15,322.)-ease(t-delay,324.,339.)
            if not w and not (key=="Thumb1" and 310<t<324):return
            r=q.to_euler('XYZ')
            if key=='Thumb1':r.x-=radians(1.1*(ease(t,310.,316.)-ease(t,316.,324.)))
            r.x+=radians(x*w)
            r.y+=radians(y*w)
            r.z+=radians(z*w)
            return r.to_quaternion()
        revise(b['L_'+key],key,pose)
    return tracks
