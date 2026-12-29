"""飛翔、手の送り、支持脚、腕、画面の前後差を共通の時刻で比較する。"""
import json,sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=Path(sys.argv[-1])
def read(name):return json.loads((p/(name+'.json')).read_text())
def norm(x):return np.linalg.norm(x,axis=-1)
def angle(u,v):return np.degrees(np.arctan2(norm(np.cross(u,v)),np.sum(u*v,axis=-1)))
def span(x):return [float(np.min(x)),float(np.max(x))]
def peak(t,v):
 i=np.argmax(v)
 return [float(v[i]),float(t[i])]
tele={r['frame']:r for r in read('../cast07/trajectory')['rows']}
def project(f,obj):
 c=tele[f]
 q=Rotation.from_quat(c['quaternion'],scalar_first=True).inv()
 loc=q.apply(obj-c['position'])
 return loc[:2]*(-854*c['lens']/36/loc[2])
D=np.array([.165,.986,0])
D/=norm(D)
def sample(data):
 t=np.array([r['frame']for r in data])
 z={k:np.array([r[k]for r in data])for k in data[0]if k!='frame'}
 s,e,w,h=[z[k]for k in ('R_Upperarm','R_Forearm','R_Hand','Head')]
 arm=180.-angle(s-e,w-e)
 lag=(w-e)@D*1000
 i=np.where((t>687)&(lag>0))[0][0]
 j=np.where(t==688)[0][0]
 step=(t>=685)&(t<=691)
 tf=t[step]
 peaks={}
 for name in ('R_Upperarm','R_Forearm','R_Hand','grip'):
  v=np.diff(z[name][step],axis=0)*1920
  acc=norm(np.diff(v,axis=0))*1920
  peaks[name]=dict(v=peak(tf[1:],norm(v)),a=peak(tf[1:-1],acc))
 support=(t>=684.5)&(t<=688)
 knee=angle(z['L_Thigh']-z['L_Calf'],z['L_Foot']-z['L_Calf'])
 out=dict(peaks=peaks,arm_deg=arm[j],arm_min=arm[step].min(),lead_mm=lag[j],ahead=t[i],length=norm(w-e)[j]*1000,
          lengths_mm=[span(norm(v[step])*1000)for v in (w-e,s-e)],knee=knee[j],profile=[])
 if 'L' in z:
  u=z['L'][support,:2]
  out['drift_mm']=norm(u-u[0]).max()*1000
  out['socket_mm']=peak(t[t<=688],z['slip_mm'][t<=688])
 for f in [686,687,687.5,687.75,687.875,688,688.125,688.25,688.5,689]:
  k=np.where(t==f)[0][0]
  a,b,c,d=[project(f,x[k])for x in(s,e,w,h)]
  out['profile'].append(dict(frame=f,arm_deg=arm[k],ahead=lag[k],wrist_elbow_px=list(c-b),wrist_head_px=list(c-d),wrist_shoulder_px=list(c-a)))
 return out
report=dict(before=sample(read('../brace10/after')),after=sample(read('after')),
            flight_delta=float(np.max(abs(np.array(read('old'))-np.array(read('new'))))))
if (p/'grip.json').exists():
 rows=read('grip')
 report['contact']=dict(collisions=[(r['frame'],r['hits'])for r in rows if r['hits']],
                        socket_mm=max(r['slip_mm']for r in rows if r['frame']<=688),
                        sole=span([r['sole_gap_mm']for r in rows if 684.5<=r['frame']<=688.]),
                        lowest=min((r['sole_gap_mm'],r['frame'])for r in rows),flex=max(r['wrist_from_rest_deg']for r in rows if 685<=r['frame']<=691))
if (p/'after_surface.json').exists():
 r=read('after_surface')
 report['skin']=[(v['frame'],v['overlap']['exposed_names'])for v in r if v.get('overlap',{}).get('arm')]
(p/'report.json').write_text(json.dumps(report,indent=2))
