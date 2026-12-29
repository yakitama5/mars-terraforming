"""原板の放物線、末端の柄位置、次章の槍先を再計算。"""
import json,sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
out=Path(sys.argv[-1])
old=out.parents[2]/'v4_retake_assets'
read=lambda p:json.loads(p.read_text())
initial=read(old/'scene02/final02/handoff.json')['spear']
contact=read(old/'scene03/motion01/impact.json')
origin=np.array(initial['initial_m'])
v=np.array(initial['v_m_s'])
g=np.array(initial['acceleration_m_s2'])
def ballistic(frame):
    t=(np.asarray(frame)-720)/30
    return origin+t[...,None]*v+.5*t[...,None]**2*g
a,b=[np.array(read(out/(name+'.json'))) for name in ('old','new')]
assert np.array_equal(a,b)
rotation=Rotation.from_quat(a[:,1:5],scalar_first=True)
held=rotation[0].inv().apply(origin-a[0,5:])
grip=a[:,5:]+rotation.apply(held)
error_mm=np.linalg.norm(grip-ballistic(a[:,0]),axis=1)*1000
impact=contact['time']
x=v+(impact-720)/30*g
x/=np.linalg.norm(x)
y=np.cross([0,0,1],x); y/=np.linalg.norm(y)
z=np.cross(x,y)
tip=ballistic(impact)+np.array([x,y,z]).T@(contact['pivot_local']-held)
stats=dict(samples=len(a),time_bounds=[a[0,0],a[-1,0]],delta_max=np.max(np.abs(a-b)),
           release=origin.tolist(),velocity=v.tolist(),speed=np.linalg.norm(v),g=g.tolist(),estimated_socket=held.tolist(),
           grip_error_mm=float(error_mm.max()),worst_frame=a[error_mm.argmax(),0],
           end_error_mm=error_mm[a[:,0]==756].item(),impact=impact,contact=tip.tolist(),
           target=contact['point'],target_gap_mm=1000*np.linalg.norm(tip-contact['point']))
print(stats)
(out/'flight.json').write_text(json.dumps(stats,indent=2))
