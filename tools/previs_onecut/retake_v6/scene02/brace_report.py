"""骨格・投射・体表の比較。引数は brace_lab の出力先。"""
import json,sys
import numpy as np
from pathlib import Path
out=Path(sys.argv[-1])
def read(name):
    return json.loads((out/(name+'.json')).read_text())
def length(p):
    return np.linalg.norm(p,axis=-1)
def angle(p,q):
    return np.degrees(np.arctan2(length(np.cross(p,q)),np.sum(p*q,axis=-1)))
def span(v):
    return [float(np.min(v)),float(np.max(v))]
basis=np.asarray([[.986,-.165,0],[.165,.986,0],[0,0,1.]])
basis/=length(basis)[:,None]
def peak(t,v):
    i=np.argmax(v)
    return dict(value=float(v[i]),frame=float(t[i]))
def kin(label):
    rows=read(label)
    t=np.array([r['frame']for r in rows])
    z={k:np.array([r[k]for r in rows])@basis.T for k in rows[0] if k not in ('frame','shaft')}
    plant=(t>=684.375)&(t<=688.)
    middle=(t>=684.75)&(t<=691.25)
    release=np.where(t==688)[0][0]
    knee=z['L_Calf']
    hip=z['L_Thigh']
    pelvis=(hip+z['R_Thigh'])*.5
    ankle=z['L_Foot']
    flex=angle(hip-knee,ankle-knee)
    shin=np.rad2deg(np.arctan2((knee-ankle)[:,1],(knee-ankle)[:,2]))
    sh,el,wr=[z[k]for k in ('R_Upperarm','R_Forearm','R_Hand')]
    elbow=180.-angle(sh-el,wr-el)
    pelvic_v=np.gradient(pelvis,t/30,axis=0)
    speed={k:peak(t[middle][1:],length(np.diff(z[k][middle],axis=0))*1920)for k in ('R_Upperarm','R_Forearm','R_Hand','grip')}
    support=z['left'][plant,:2]
    d=dict(speed=speed,elbow_deg=elbow[release],reach_mm=length(sh-wr)[release]*1000,
           plant_drift_mm=length(support-support[0]).max()*1000,
           shin_range_deg=span(shin[plant]),knee_range_deg=span(flex[plant]),
           lengths_mm={key:span(length(delta)*1000) for key,delta in zip(('left_thigh','left_calf','upperarm','forearm'),(hip-knee,knee-ankle,sh-el,wr-el))},
           max_knee_flex=peak(t[plant],180-flex[plant]),min_hip_mm=1000.*(hip-ankle)[plant,2].min(),
           right_knee_deg=span(angle(z['R_Thigh']-z['R_Calf'],z['R_Foot']-z['R_Calf'])),
           angular_at_release_deg=flex[release],shin_at_release_deg=shin[release],
           shoulder_lag_mm=(sh-pelvis)[release,1]*1000,
           peaks={k:peak(t[1:],length(np.diff(z[k],axis=0))*30/np.diff(t))for k in ('R_Calf','R_Foot','L_Calf','L_Foot','right','L_Hand','L_Forearm')if k in z},
           lag_ms=1000*(688-speed['R_Forearm']['frame'])/30,
           table=[dict(frame=f,knee=flex[i],shin=shin[i],hip_mm=list((hip-ankle)[i]*1000),pelvis_mps=list(pelvic_v[i]))
                  for i,f in enumerate(t)if not f%.5])
    z['shaft']=np.array([r['shaft']for r in rows])
    return d,z
def surface(label):
    data=read(label+'_surface')
    t=np.array([r['frame']for r in data])
    p=(t>=684.375)&(t<=688.)
    z=np.array([r['center']for r in data])@basis.T
    v=np.gradient(z,t/30,axis=0)
    v4=(z[8:]-z[:-8])*30
    a4=np.diff(v4,axis=0)*240
    gaps=np.array([r['gap_mm']for r in data])
    hits=[r['overlap']for r in data if 'overlap'in r]
    group={}
    visible={}
    local=[]
    for row in hits:
        for name,n in row['regions'].items():
            group[name]=group.get(name,0)+n
        for name,n in row.get('rays',{}).get('groups',{}).items():
            visible[name]=visible.get(name,0)+n
        local.extend(row.get('rays',{}).get('segments',[]))
    return dict(lower_regions=group,visible_regions=visible,visible_hits=len(local)if 'rays' in hits[0]else None,
                visible_length_local_mm=sum(r[1]for r in local)if 'rays'in hits[0]else None,
                forearm_leg=sum(n for k,n in group.items()if ('L_Hand'in k or 'L_Forearm'in k) and ('Waist'in k or 'Thigh'in k)),
                volume_l=span([r['volume_l']for r in data]),sole_mm=span(gaps[p,0]),
                overlap={k:sum(r[k]for r in hits)for k in ('total','lower','arm','pelt')},
                center_a=span(a4[:,2]),center_v=span(v[p,1]),
                table=[dict(frame=f,forward_mps=v[i,1],vertical_mps=v[i,2],center=list(z[i]),sole_mm=gaps[i,0])for i,f in enumerate(t)if not f%.5])
before,x=kin('before')
after,y=kin('after')
changes={k:length(x[k]-y[k]).max()*1000 for k in x if k!='shaft'}
t=np.array([r['frame']for r in read('before')])
outside=(t<683.)|(t>=695.)
edges={k:length(x[k]-y[k])[outside].max()*1000 for k in x if k!='shaft'}
report=dict(outside_mm=edges,before=before,after=after,delta_mm=changes,shaft_delta=abs(x['shaft']-y['shaft']).max())
if (out/'after_surface.json').exists():
    for name in ('before','after'):report[name]['mesh']=surface(name)
    left,right=read('before_surface'),read('after_surface')
    delta=np.array([a['gap_mm']for a in left])-np.array([a['gap_mm']for a in right])
    late=np.array([a['frame']>=695. for a in left])
    report['next_step_delta_mm']=abs(delta[late]).max()
if (out/'grip.json').exists():
    rows=read('grip')
    report['grip']=dict(hits=sum(r['hits']for r in rows),slip_mm=max(r['slip_mm']for r in rows if r['frame']<=688.),
                        gap_mm=span([r['gap_mm']for r in rows if r['frame']<=688.]))
(out/'assessment.json').write_text(json.dumps(report,indent=2))
