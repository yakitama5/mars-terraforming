"""I04　角度は伸び切りが0°。速度の時刻は区間末、加速度は中央。"""
from pathlib import Path
import hashlib,json,sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=ROOT/sys.argv[-1]
def read(name):return json.loads((out/(name+'.json')).read_text())
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def norm(x):return np.linalg.norm(x,axis=-1)
def unit(x):return x/norm(x)[...,None]
def angle(a,b):return np.degrees(np.arccos(np.clip(np.sum(unit(a)*unit(b),axis=-1),-1,1)))
def rot(a,b):
    a,b=unit(a),unit(b)
    dot=np.abs(np.sum(a*b,axis=-1))
    cross=a[...,:1]*b[...,1:]-b[...,:1]*a[...,1:]+np.cross(a[...,1:],b[...,1:])
    return 2*np.arctan2(norm(cross),dot)
def cols(name):
    rows=read(name)
    return {k:np.asarray([r[k] for r in rows]) for k in rows[0]}
def peak(t,x):
    i=np.argmax(x)
    return [float(x[i]),float(t[i])]
def bounds(x):return [float(np.min(x)),float(np.max(x))]
def audit(data):
    s,e,w,g=[data[k]for k in ('shoulder','elbow','wrist','grip')]
    flex=angle(e-s,w-e)
    result=dict(elbow_deg=flex[z],reach_mm=norm(w[z]-s[z])*1000,upper_mm=bounds(norm(e-s)*1e3),
                fore_mm=bounds(norm(w-e)*1e3),release_to_half_deg=flex[z:z+33:8].tolist(),
                min_deg=min(flex),max_hold_mm=max(norm(data['socket'][:z+1]-w[:z+1])*1e3))
    result['elbow_rise_mm']=max(0,max(np.diff(e[z-16:z+33,2]).clip(min=0).cumsum()))*1000
    result['velocity']={}
    result['acceleration']={}
    for k,x in [('shoulder',s),('elbow',e),('wrist',w),('grip',g),('relative',w-g)]:
        v=np.diff(x,axis=0)*1920
        result['velocity'][k]=peak(t[1:],norm(v))
        if k=='relative':
            result['change']={}
            for j in [z,z+8,z+88]:
                result['change'][str(t[j])]=[float(norm(v[j]-v[j-1])),float(norm(1.5*(v[j]-v[j-1])-.5*(v[j+1]-v[j-2])))]
        acc={}
        for step in [1,2,4,8,16,32,64]:
            a=(x[2*step:]+x[:-2*step]-2*x[step:-step])*(1920/step)**2
            m=t[step:-step]
            inner=(m>=688)&(m<=689)
            acc[str(1920//step)]=dict(full=peak(m,norm(a)),post=peak(m[inner],norm(a)[inner]))
        result['acceleration'][k]=acc
    result['extension_dps']=peak(t[1:],-np.diff(flex)*1920)
    result['omega']={k:peak(t[1:],rot(data[k][1:],data[k][:-1])*1920)for k in ('shoulder_q','elbow_q','wrist_q','collar_q')}
    result['extension_mean']={}
    for hz in (98,196):
        ends=t[t>=t[0]+30/hz]
        result['extension_mean'][hz]=peak(ends,hz*(np.interp(ends-30/hz,t,flex)-np.interp(ends,t,flex)))
    return result

def digits(name):
    raw=read(name)
    seq=raw[1:]
    gates={k:next((r['frame'] for r in seq if r[k] is not None and r[k]>.5),None)for k in ('index','thumb','palm')}
    ans=dict(self_hits=sum(r['self_hits']for r in raw),shaft_hits=sum(r['shaft_hits']for r in raw),first_over=gates)
    for name in seq[0]['tips']:
        points=np.array([r['tips'][name]['point_mm']for r in seq])*.001
        dv=norm(np.diff(points,n=2,axis=0)*1920)
        f=np.array([r['frame']for r in seq])[1:-1]
        post=(f>=688)&(f<=689)
        ans[name]=dict(maximum=peak(f,dv),post=peak(f[post],dv[post]),
                       release=[dv[np.argmin(abs(f-frame))]for frame in (688,688.125,689.375)])
    return ans

# 同じ投影条件のカメラで肘が肩と手首を結ぶ直線からどれだけ離れるか測る。
camera={r['frame']:r for r in read('../cast05/trajectory')['rows']}
def screen(f,p):
    c=camera[f]
    w,x,y,z=np.array(c['quaternion'])/np.linalg.norm(c['quaternion'])
    rot=np.array(((1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)),
                  (2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)),
                  (2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y))))
    local=(p-c['position'])@rot
    return np.array([427,240])+local[:,:2]/(-local[:,2:])*854*c['lens']/36*np.array([1,-1])

def projections(d):
    rows=[]
    for i,f in enumerate(t):
        if f not in camera:continue
        s,e,w,h=screen(f,np.array([d[k][i]for k in ('shoulder','elbow','wrist','head')]))
        ray=unit(w-s)
        gap=abs(ray[0]*(e-s)[1]-ray[1]*(e-s)[0])
        rows.append(dict(frame=f,upper=norm(e-s),fore=norm(w-e),head_gap=norm(h-e),gap=gap,
                         elbow=e.tolist(),shoulder=s.tolist(),wrist=w.tolist(),head=h.tolist()))
    return rows

before,after=cols('before'),cols('after')
t=after['frame']
z=np.argmin(abs(t-688))
assert np.all(np.diff(t)==1/64) and np.array_equal(t,before['frame'])
results={'before':audit(before),'after':audit(after)}
delta={k:float(max(norm(after[k]-before[k]))*1e3)for k in ('collar','shoulder','elbow','head','neck','chest','support','wrist','grip')}
delta['wrist_held']=float(max(norm(after['wrist'][:z+1]-before['wrist'][:z+1]))*1e3)
results['delta_mm']=delta
results['delta_deg']={k:float(np.degrees(max(rot(before[k],after[k]))))for k in ('collar_q','shoulder_q','elbow_q','wrist_q','head_q','neck_q','chest_q','support_q','shaft')}
for mode in ('before','after'):
    stats=results[mode]
    stats['camera_px']=projections(before if mode=='before' else after)
    print(mode,stats['velocity'],stats['elbow_deg'],stats['fore_mm'],stats['extension_dps'],stats['omega'])
    print('acceleration', {k:v['1920']['full']for k,v in stats['acceleration'].items()})
    print('relative',stats['change'],stats['elbow_rise_mm'])
print(delta,results['delta_deg'])
if (out/'separation.json').exists():
    skin=read('separation')
    results['separation']={k:sum(r[k]for r in skin)for k in ('self_hits','head_hits')}
    if 'exposed_hits' in skin[0]:
        for k in ('exposed_hits','pelt_hits','fore_hits'):
            results['separation'][k]=sum(r[k]for r in skin)
        baseline=read('../extend08/before')
        assert [v['frame']for v in baseline]==[v['frame']for v in skin]
        results['reference']=dict(self_hits=sum(v['total']for v in baseline),
                                 exposed_hits=sum(len(v['arm_only'])for v in baseline),
                                 pelt_hits=sum(len(v['pelt_only'])for v in baseline),
                                 fore_hits=sum(len(v['fore'])for v in baseline))
    print(results['separation'])
if (out/'release.json').exists():
    results['before']['digits']=digits('../press10/release')
    results['after']['digits']=digits('release')
    print(results['after']['digits'])
    grip=read('grip')
    results['grip']={'hits':sum(r['hits'] for r in grip),'max_wrist_deg':max(r['wrist_from_rest_deg'] for r in grip),
                      'hold_palm_u_min':min(r['projected_palm_normal'][2] for r in grip if r['frame']<=688)}
    grip0=read('../press10/grip')
    index={k['frame']:k for k in grip0}
    assert len(grip)==len(grip0) and all(r['frame'] in index for r in grip)
    results['grip']['old_max_wrist_deg']=max(r['wrist_from_rest_deg'] for r in grip0)
    for name in ('grip','shaft_mid','shaft_axis','hand'):
        rows=[r for r in grip if name!='hand' or r['frame']<=688]
        results['grip'][name+'_delta']=max(float(norm(np.subtract(r[name],index[r['frame']][name])))for r in rows)
    results['grip']['axis_palm_pre_delta']=max(float(norm(np.subtract(r['projected_palm_normal'],index[r['frame']]['projected_palm_normal'])))for r in grip if r['frame']<=688)
    print(results['grip'])
results['hashes']={f.name:digest(f)for f in out.glob('*.json') if f.name!='assessment.json'}
results['hashes']['extension_report.py']=digest(Path(__file__))
(out/'assessment.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')
