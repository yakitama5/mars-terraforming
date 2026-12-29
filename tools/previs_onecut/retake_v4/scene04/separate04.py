"""支持から寄せまでの投影余白、指離れ、運動範囲と紙端を候補ごとに検査。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from restage04 import *
from touch04 import Contacts
from collections import Counter
def run(sc):
    r=Curves(sc)
    options=read(HAND/'restage.json')
    thumb=read(HAND/'separated.json')
    r.point(115)
    s=Contacts(sc,r)
    results=[]
    for j in range(min(8,len(thumb))):
        r.chin[r.case]['digits'][4]=thumb[j][1]
        bad=Counter()
        for f in [0,74,130,132,134,*range(136,169,2)]:
            r.point(f)
            s.update()
            rec=s.scan(f)
            for k in rec['issues']:bad[k]+=1
            if f<=130 and rec['d']['LThumb/face']<.1:bad['touch']+=1
        print('thumb',j,bad,flush=True)
        if not bad:break
    for i,(score,p,q,*_)in enumerate(options[:32]):
        r.pose0=p;r.seat_turn=q
        t=[0,115,133,137,140,*range(143,167,2)]
        metric=[]
        for f in t:
            r.frame(f)
            ang=r.commands['R']
            metric.append((f,float(np.linalg.norm(ang)),ang.tolist()))
        bend=max(k[1]for k in metric)
        dev=max(abs(k[2][2])for k in metric)
        if bend>23 or dev>14.8:
            print('angle',i,bend,dev)
            continue
        bad=Counter();report=[]
        for f in t:
            r.point(f);s.update()
            rec=s.scan(f)
            for k in rec['issues']:bad[k]+=1
            a=s.zone['RArm'].floor((.00715,.47286,.7025,1.0575,.7812))[0]
            if a<.0001:bad['drawing']+=1
            if f<138 and not .05<rec['floor']['paper/RHand'][0]<.60:bad['floor']+=1
            report.append([f,a,rec['floor'].get('paper/RHand',[None])[0],rec['floor'].get('desk/RArm',[None])[0]])
            if bad:break
        print('pose',i,bad,bend,dev,report[0],flush=True)
        if not bad:results.append(dict(i=i,j=j,score=score,pose=p,seat=q,thumb=thumb[j][1],metric=metric,report=report))
        if len(results)>=3:break
    dump(HAND/'opening.json',results)
if __name__=='__main__':run(bpy.context.scene)
