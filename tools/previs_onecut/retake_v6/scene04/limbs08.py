"""肩と頭部の距離、肘の高さ、左手の動きと尺の追従性を元の演技に対して測る。"""
from fitting import ROOT,json,np,rotation
from performance_review import extent
import sys

def get(name):
    return {r['f']:r for r in json.loads((ROOT/name/'report.json').read_text())}

def check(take):
    base=get('motion07')
    revised=get(take)
    def between(start,end,key):
        return extent(key(a,base[t])for t,a in revised.items() if start<=t<=end)
    def xyz(r,name):
        return np.array(r['arms'][name][0])*1.e3
    def relative(r):
        return (xyz(r,'L_Hand')-1000.*np.array(r['ruler'][0]))@rotation(r['ruler'][1])
    def posture(x,name):return rotation(x['arms'][name][1])
    def angle(matrix):return np.degrees(np.arccos(np.clip((np.trace(matrix)-1.)*.5,-1.,1.)))
    def readout(a,b):
        rep={}
        for label in ('R_Clavicle','R_Upperarm','R_Forearm','R_Hand','Head','L_Forearm','L_Hand'):
            p=revised[a]
            q=revised[b]
            rep[label]=dict(start_mm=xyz(p,label).tolist(),end_mm=xyz(q,label).tolist(),
                travel_mm=float(np.linalg.norm(xyz(q,label)-xyz(p,label))),
                angle_deg=float(angle(posture(q,label).T@posture(p,label))))
        return rep
    out=dict(actions={str(a):readout(a,b)for a,b in [(110,130),(130,137),(269,307.5),(307.5,325),(325,350),(350,370)]},
             old_relative_hand_position_error_mm=between(311,377,lambda a,b:np.linalg.norm(relative(a)-relative(b))),
             L_elbow_delta_mm=between(311,377,lambda a,b:np.linalg.norm(xyz(a,'L_Forearm')-xyz(b,'L_Forearm'))),
             R_elbow_delta_mm=between(311,377,lambda a,b:np.linalg.norm(xyz(a,'R_Forearm')-xyz(b,'R_Forearm'))),
             wrist_angle_thinking_deg=between(110,130,lambda a,b:a['wrist']['L']['bend']),
             wrist_angle_retraction_deg=between(311,377,lambda a,b:a['wrist']['L']['bend']),
             min_arm_table_mm=between(269,307.5,lambda a,b:min(v[0]for k,v in a['floor'].items() if k.endswith(('/band','/RArm','/RElbow')))),
             closest_finger_mm=between(269,307.5,lambda a,b:a['floor']['paper/LHand'][0]),
             min_guide_y_mm=between(310,381,lambda a,b:a['rule_y_min']),
             max_pencil_speed_mm_s=between(307.5,325,lambda a,b:a['sweep_mm']['pencil']/a['sweep_s']))
    print({n:v for n,v in out.items() if n!='actions'})
    (ROOT/take/'limbs.json').write_text(json.dumps(out,indent=2))
    assert out['old_relative_hand_position_error_mm'][-1]<.1
if __name__=='__main__':check(sys.argv[1])
