"""静止・動作審査の再現検査。未撮影・欠測と合格を区別する。"""
from lab import *
from sheets import KEYS
import sys,math


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for b in iter(lambda:stream.read(1048576),b''):h.update(b)
    return h.hexdigest()


def capture(folder):
    log=folder/'cycles.log'
    shots={}
    labels=set()
    for index,line in enumerate(log.read_text().splitlines(),1):
        for token in ('Path tracing on:', 'Denoising on:'):
            if token in line:
                assert 'Apple M5 Pro' in line and '(Metal)' in line
                labels.add(token)
        if 'Type: OpenImageDenoise' in line:labels.add('OIDN')
        if line.startswith('SHOT '):
            assert len(labels)==3,line
            group,f=line.split()[1:3]
            shots[group,int(f)]=index
            labels.clear()
    records=[]
    for (group,f),num in sorted(shots.items()):
        im=folder/group/f'{f:04}.png'
        meta=read(im.with_suffix('.json'))
        assert meta['motion_blur'] and meta['frame']==f and meta['sha256']==digest(im)
        records.append(dict(group=group,frame=f,sha256=meta['sha256'],seconds=meta['seconds'],metal_log_line=num))
    assert records
    return dict(cycles_sha256=digest(log),frames=records)


def norm(a):return np.linalg.norm(a,axis=-1)
def speed(a):return np.gradient(np.asarray(a),axis=0)*240


def track(path,rows):
    qa=path/'qa'
    checks={}
    for i,(start,end,name) in enumerate([(406,590,'approach'),(590,725,'run'),(717,772,'rise')]):
        r=[a for a in rows if start<=a['frame']<=end]
        t=np.array([a['frame']for a in r])
        def arr(k):return np.array([a[k]for a in r])
        def axes(v,suffix='XYZ'):return {k:v[:,j]for j,k in enumerate(suffix)}
        p=arr('position_m')
        v=arr('velocity_world_m_s')
        w=np.degrees(arr('angular_velocity_world_rad_s'))
        pan=[('position m',axes(p)),('speed m/s',dict(**axes(v),norm=norm(v))),
             ('acc m/s2',dict(**axes(speed(v)),norm=norm(speed(v)))),
             ('spin deg/s',dict(**axes(w),norm=norm(w))),
             ('deg/s2',dict(**axes(speed(w)),norm=norm(speed(w)))),
             ('FOV deg',{k:np.degrees(arr('fov_'+k+'_rad')) for k in 'xy'}),
             ('FOV deg/s',{k:np.degrees(arr('fov_'+k+'_rad_s')) for k in 'xy'})]
        if i:
            relative=arr('camera_relative_rdu')
            pan.extend([('B + m',axes(relative,'RDU'))])
            for k in (0,1):
                targets={c:np.array([a[c]['px']['Head'][k]for a in r])for c in 'ABC'}
                targets.update({k0:np.array([a['B']['px'][k0][k]for a in r])for k0 in ('R_Hand','tip','butt')})
                pan.append(('screen '+('x','y')[k],targets))
        else:
            pan.extend([('lens mm',{'lens':arr('lens_mm')}),('focus m',{'focus':arr('focus_m')}),
                     ('ground px',{'u':arr('static_ground_px')[:,0],'v':arr('static_ground_px')[:,1]})])
        plot(qa/f'rail_{name}.png','カメラ世界座標と画角、被写体の画面軌跡 ／ 1/8 コマ',t,pan,[421,535.75,541,545.25,554,590,675,718.5,720,723,756])
        checks[name]={}
        for key,y in [('speed_m_s',v),('acc_m_s2',speed(v)),('spin_deg_s',w),('ang_acc_deg_s2',speed(w))]:
            data=norm(y)
            checks[name][key]=dict(maximum=data.max(),peak_frame=t[np.argmax(data)],minimum=data.min(),valley_frame=t[np.argmin(data)])
    return checks


def launch(path,rows):
    r=[a for a in rows if 700<=a['frame']<=756]
    t=np.array([a['frame']for a in r])
    pts={k:np.array([a['B']['points'][k]for a in r])for k in r[0]['B']['points']}
    s={name:norm(speed(pts[name]))for name in ('Pelvis','R_Upperarm','R_Forearm','R_Hand','grip')}
    forward={k:p@D for k,p in pts.items()}
    alt={k:p[:,2]+24 for k,p in pts.items()}
    cast=read(MOTION/'cast.json')
    initial=np.array(cast['initial'])
    v=np.array(cast['v'])
    dt=(t[t>=720]-720)[:,None]/30
    law=initial+v*dt-[0,0,4.905]*dt**2
    err=norm(pts['grip'][t>=720]-law)
    plot(path/'qa/cast.png','走者Bの関節と投擲 ／ 支持中心 F718.5、放出 F720、境界 F756',t,[
        ('speed m/s',s),('height m',{k:alt[k]for k in ('Pelvis','R_Hand','tip','grip','butt')}),
        ('travel m',{k:forward[k]for k in ('Pelvis','R_Hand','tip','grip','butt')}),
        ('range m',{'hand to shaft':norm(pts['R_Hand']-pts['grip'])}),
        ('ground m',{n:[a['flight_ground_m'][j]for a in r] for j,n in enumerate(('butt','center','tip'))})],
        [703,718.5,720,723,756])
    return dict(release_f=720,velocity=v.tolist(),horizontal_mps=norm(v[:2]),pitch_deg=np.degrees(np.arctan2(v[2],norm(v[:2]))),
         launch_m=initial.tolist(),peak_by_joint={k:[t[np.argmax(z)],z.max()]for k,z in s.items()},
         max_ballistic_error_mm=err.max()*1000,ground_at_end_m=r[-1]['flight_ground_m'])


def findings(path):
    p=read(path/'hands.json')
    out={}
    for i,name in enumerate('ABC'):
        series=[q[i]for q in p]
        grips=[g for r in series for g in r['grip'].values() if g['held']]
        bands=[g['bands'] for g in grips if g['bands']]
        out[name]=dict(samples=len(series),max_wrist_mm=max(g['mm']for g in grips),
                max_held_drift_mm=max(r.get('local_shift_mm',0)for r in series),
                max_axial_mm=max(g['axial_mm'] for g in grips),min_contact_count=min(g['count']for g in bands),
                max_hold_distance_mm=max(g['mm'] or 0 for g in bands),ground_min_m=min(r['ground']for r in series),
                shaft_hits=sum(q['hits']for q in series),body_hits=sum(q['other_hunter']for q in series),
                shaft_pairs=sum(q['other_staff']for q in series))
    return out


def assess(folder):
    summary=read(folder/'camera.json')
    rows=summary['rows']
    qa=folder/'qa'
    qa.mkdir(exist_ok=True)
    check=dict(tripod=[summary['tripod_samples'],summary['tripod_max_change']],
               camera=track(folder,rows),cast=launch(folder,rows))
    for lo,hi in [(590,723),(724,756)]:
        section=[r for r in rows if lo<=r['frame']<=hi]
        pixels=np.array([[r[x]['px']['Head'][:2]for x in 'ABC']for r in section])
        tips=np.array([[r['B']['px'][n][:2]for n in ('tip','butt')]for r in section])
        pairs={}
        for a,b in [(0,1),(0,2),(1,2)]:
            gap=norm(pixels[:,a]-pixels[:,b])
            pairs['ABC'[a]+'ABC'[b]]=dict(px=gap.min(),f=section[int(gap.argmin())]['frame'])
        check[f'framing_{lo}_{hi}']=dict(min_pair=pairs,min_xy=pixels.min(axis=(0,1)).tolist(),
            max_xy=pixels.max(axis=(0,1)).tolist(),tip_min_xy=tips.min(axis=(0,1)).tolist(),tip_max_xy=tips.max(axis=(0,1)).tolist())
    if (folder/'near.json').exists():
        near=read(folder/'near.json')
        low={}
        for key in ('terrain_m','surface_m','plane_lower_m','linear_sweep_lower_m','shaft_axis_m'):
            peak=min((float(np.min(x[key])),x['f'])for x in near if key in x)
            low[key]=dict(minimum=peak[0],f=peak[1],tests=sum(key in x for x in near))
        check['near']=low
        check['intersections']={k:sum(r.get(k,0)for r in near)for k in ('spear_vs_mammoth','ivory_vs_trunk','trunk_vs_foreleg')}
    if (folder/'ballistic.json').exists():check['ballistic']=read(folder/'ballistic.json')
    if (folder/'hands.json').exists():check['contacts']=findings(folder)
    save(qa/'motion.json',check)
    print(json.dumps(check,ensure_ascii=False))


if __name__=='__main__':assess(OUT/sys.argv[1])
