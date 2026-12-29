"""支持・把持・筆記の実測。非等間隔の高密度差分と通常の一コマ間隔の速度を区別。"""
from basis04 import *
sys.path[:0]=[str(LOCAL.parent/'scene02')]
import numpy as np
from lab import plot
from collections import Counter
def samples():
    with (HAND/'complete.jsonl').open() as src:return [json.loads(line)for line in src]
def norm(a):return np.linalg.norm(a,axis=-1)
def span(data,t):
    i,j=np.nanargmin(data),np.nanargmax(data)
    return dict(min=float(data[i]),min_f=float(t[i]),max=float(data[j]),max_f=float(t[j]))
def quaternion_rate(q,t):
    x=q/norm(q)[:,None]
    x[1:]*=np.cumprod(np.sign((x[1:]*x[:-1]).sum(axis=1)))[:,None]
    dx=np.gradient(x,t/30,axis=0)
    return 2*(dx[:,1:]*x[:,:1]-dx[:,:1]*x[:,1:]-np.cross(dx[:,1:],x[:,1:]))
def run():
    info=read(HAND/'complete_spec.json')
    D=samples()
    F=np.array([x['f']for x in D])
    assert np.array_equal(F,info['times'])and len(F)==6401
    assert not [x['issues']for x in D if x['issues']]
    window=lambda a,b:(F>=a)&(F<=b)
    uniform=F%1==0
    get=lambda fn:np.array([fn(x)for x in D])
    measure=lambda key:get(lambda r:r['d'].get(key,np.nan))
    floor=lambda key:get(lambda r:r['floor'].get(key,[np.nan])[0])
    spanf=lambda x,w:span(x[w],F[w])
    speed=lambda x:np.gradient(x,F/30,axis=0)
    series={'f':F}
    raw=set().union(*(r['overlaps']for r in D))
    assert not set(('LArm/LArm','RArm/RArm'))&raw
    overlaps={k:span(get(lambda r:r['overlaps'].get(k,0)),F)for k in sorted(raw)}
    counts={k:sum(r['inside'][k]>0 for r in D)for k in D[0]['inside']}
    out=dict(times=len(F),source=sha(HAND/'complete.jsonl'),spec=sha(HAND/'complete_spec.json'),
        faults=0,legacy=overlaps,inclusion=counts,limit_command_error=span(get(lambda r:r['error']),F))
    # 評価骨のLOCAL XYZと、親を除いた実三次元角速度
    angles={}
    margins={}
    for name,(lo,hi) in info['limits'].items():
        x=get(lambda r:r['angles'][name])
        gap=np.minimum(x-lo,hi-x)
        rate=speed(x)
        accel=speed(rate)
        series[name+'_local_deg']=x
        series[name+'_margin_deg']=gap
        series[name+'_velocity_deg_s']=rate
        series[name+'_accel_deg_s2']=accel
        margins[name]=span(gap.min(axis=1),F)
        delta=np.gradient(x[uniform],1/30,axis=0)
        angles[name]=dict(limit=[lo,hi],axes=[span(w,F)for w in x.T],margin=margins[name],
            max_local_dps=span(norm(rate),F),max_local_dps2=span(norm(accel),F),
            unfiltered_30_dps=span(norm(delta),F[uniform]),unfiltered_30_dps2=span(norm(np.gradient(delta,1/30,axis=0)),F[uniform]))
    out['angles']=angles
    out['nearest_limit']=min((v['min'],k,v['min_f'])for k,v in margins.items())
    out['wrist']={}
    for side in 'LR':
        bend=get(lambda r:r['wrist'][side]['bend'])
        name=side+'_PalmControl'
        a=series[name+'_local_deg']*np.array([-1 if side=='L'else 1,1,1])
        p,e,h=[get(lambda r:r['arms'][side+'_'+k][0])for k in ('Upperarm','Forearm','Hand')]
        v=h-p
        axis=v/norm(v)[:,None]
        y=e-p
        b=y-axis*(y*axis).sum(axis=1)[:,None]
        pole=b/norm(b)[:,None]
        series[side+'_pole']=pole
        series[side+'_bend_deg']=bend
        series[side+'_wrist_world_rad_s']=omega=quaternion_rate(get(lambda r:r['arms'][side+'_Hand'][1]),F)
        series[side+'_wrist_world_rad_s2']=speed(omega)
        out['wrist'][side]=dict(flex=span(a[:,0],F),twist=span(a[:,1],F),deviation=span(a[:,2],F),
             bend=span(bend,F),rest_bend=spanf(bend,F<=130),writing_bend=spanf(bend,window(269,307.5)),
             upper_mm=span(norm(y)*1000,F),forearm_mm=span(norm(e-h)*1000,F),pole_distance=span(norm(b),F),
             omega=span(norm(omega),F),alpha=span(norm(speed(omega)),F),speed_m_s=span(norm(speed(h)),F))
        q=F<=440
        show=lambda g:{k:v[q]for k,v in g.items()}
        plot(HAND/f'wrist_{side}.png',side+'　手首の評価値と掌軸、机から見た肘と手首',F[q],[
            ('deg',show(dict(flexion=a[:,0],twist=a[:,1],deviation=a[:,2],bend=bend))),
            ('m/s',show(dict(wrist=norm(speed(h)),elbow=norm(speed(e))))),
            ('rad/s',show(dict(wrist=norm(omega),pole=norm(speed(pole))))),
            ('m',show(dict(wrist_x=h[:,0],wrist_y=h[:,1],wrist_z=h[:,2],elbow_z=e[:,2]))),
            ('deg',show({d:series[side+'_'+d+'1_local_deg'][:,0]for d in ('Thumb','Index','Mid','Ring','Pinky')}))],
            [130,136,168,182,198,207,270,307.5,312.5,381])
        q=window(128,220)
        plot(HAND/f'pads_{side}.png',side+'　指の全節、屈曲軸の実評価角　F128〜220',F[q],[
            ('deg',show({d+str(i):series[side+'_'+d+str(i)+'_local_deg'][:,0]for i in (1,2,3)}))
            for d in ('Thumb','Index','Mid','Ring','Pinky')],[131,137,176,179,182,191,198,207])
    contacts={}
    for label,key,a,b in [('jaw','LIndex/face',0,130),('mid','LMid/face',0,130),('thumb','LThumb/face',0,130),
        ('elbow','paper/LElbow',0,130),('paper','paper/RHand',0,137),('wrist','desk/RArm',0,137),
        ('rest','paper/pencil',0,182),('press','LLimb/ruler',191,381),('writing','paper/pencil',269,307.5),
        ('tip','pencil/ruler',269,307.5),('rule','paper/ruler',191,381),('hands','LLimb/RLimb',0,494)]:
        arr=(floor if key.startswith(('paper/','desk/')) else measure)(key)
        contacts[label]=spanf(arr,window(a,b))
    out['contacts_mm']=contacts
    out['clearance_mm']={k:span(floor(k),F)for k in sorted(set.union(*(set(r['floor'])for r in D)))}
    out['grip']={}
    for name,start in [('RIndex',176),('RThumb',179),('RMid',198)]:
        k=name+'/pencil'
        d=measure(k)
        q=window(start,494)
        g=get(lambda r:r.get('grip',{}).get(name,[np.nan]*3))
        series[name+'_grip_mm']=g
        series[name+'_gap_mm']=d
        s=window(208,494)
        normals=get(lambda r:r['surfaces'].get(k,[np.nan]*15)[9:])
        dot=(normals[:,:3]*normals[:,3:]).sum(axis=1)
        out['grip'][name]=dict(first_near=float(F[np.flatnonzero(d<.5)[0]]),clearance=spanf(d,q),
            contact_normal_dot=spanf(dot,q),regrip_axial=spanf(g[:,2],window(start,207)),
            stable_axial=spanf(g[:,2],s),stable_drift=spanf(norm(g-g[np.flatnonzero(s)[0]]),s),
            max_nearest_pair_switch=span(norm(np.diff(g[q],axis=0)),F[q][1:]))
    a=series['RIndex_grip_mm'][:,:2];b=series['RThumb_grip_mm'][:,:2]
    out['pinch_angle_deg']=spanf(np.rad2deg(np.arccos(np.clip((a*b).sum(axis=1)/norm(a)/norm(b),-1,1))),window(179,190))
    pos=get(lambda r:r['tip'])
    length=get(lambda r:r['length'])
    lateral=get(lambda r:r['lateral'])
    w=window(270,307.5)
    out['stroke_mm']=dict(length=float(length[w][-1]-length[w][0]),lateral=spanf(lateral,w),
       minimum_delta=float(np.diff(length[w]).min()),tip_lift=float(1000*(pos[F==312.5][0,2]-pos[F==307.5][0,2])),
       ruler_shift=spanf(norm(get(lambda r:r['ruler'][0])-D[np.flatnonzero(w)[0]]['ruler'][0])*1000,w))
    out['sweep_mm']={k:span(get(lambda r:r.get('sweep_mm',{}).get(k,0)),F)for k in D[1]['sweep_mm']}
    series['tip_velocity_m_s']=speed(pos)
    np.savez_compressed(HAND/'rates.npz',**series)
    q=window(148,220)
    plot(HAND/'hold.png','鉛筆と支持の交代　単位mm、軸からの最近距離、紙面からの高さ',F[q],[
        ('mm',show({k:np.minimum(8,measure(k+'/pencil'))for k in ['RIndex','RThumb','RMid']})),
        ('mm',show({k:np.minimum(.6,measure(k+'/pencil'))for k in ['RIndex','RThumb','RMid']})),
        ('mm',show(dict(pencil=floor('paper/pencil'),right=floor('paper/RHand'),left=floor('paper/LHand')))),
        ('mm',show(dict(jaw=measure('LHand/face'),rule=measure('LLimb/ruler')))),
        ],[176,179,182,191,198,207])
    q=window(179,220)
    plot(HAND/'regrip.png','持ち替え　六角軸の最近点を芯から測る（中指が着くのはF198）',F[q],[
        ('mm',show({k:series[k+'_grip_mm'][:,i]for k in ['RIndex','RThumb','RMid']}))for i in (2,0,1)],[182,191,198,207])
    q=window(255,316)
    plot(HAND/'line.png','線分と離紙　実測　垂直距離と紙上の射影',F[q],[
        ('mm',show(dict(stroke=length,height=floor('paper/pencil')))),
        ('mm',show(dict(lateral=lateral,tip=np.minimum(.2,floor('paper/pencil'))))),
        ('mm/s',show(dict(stroke=speed(length),lift=1000*speed(pos[:,2]))))],[269,270,275,302.5,307.5,312.5])
    dump(HAND/'result.json',out)
    print(out['wrist'],out['stroke_mm'],out['nearest_limit'])
if __name__=='__main__':run()
