from board import read,DEST
from transfer import arc,unit
from transfer_report import inspect
import numpy as np
seq=read(DEST/'cast03/grip.json')
camera={r['frame']:r for r in read(DEST/'cast03/trajectory.json')['rows']}
d=unit(np.array([.165,.986,0.]));u=np.array([0.,0.,1.]);m=np.stack([np.cross(d,u),d,u])
for r in seq:
    t=r['frame']
    e,w=np.array([r[k]for k in ('elbow_local','hand_local')])
    a,b=arc(t,e,w)
    r['elbow_local']=a.tolist();r['hand_local']=b.tolist()
    r['elbow']+=m.T@(a-e)
    r['hand']+=m.T@(b-w)
    if t<=688:r['grip']+=m.T@(b-w)
    r['wrist_from_rest_deg']=np.degrees(np.arccos(unit(m.T@(b-a))@unit(np.subtract(r['grip'],r['hand']))))
for k in ['elbow','hand','grip']:
    v=np.gradient([r[k]for r in seq],np.array([r['frame']for r in seq])/30,axis=0)
    for row,x in zip(seq,v):row[k+'_mps']=np.linalg.norm(x)
info=inspect(seq,camera)
for t,r in info.pop('arm').items():
    print(t,r['upper_px'],r['elbow_px'],r['grip_px'],r['wrist_deg'])
print(info)
