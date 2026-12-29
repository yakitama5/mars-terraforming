"""境界−15〜15の実軌道、旧試写と本番の補間、同時刻の撮影を分けて検査。"""
from project03 import *
from sheets03 import tile,crop,LANCZOS
from lab import plot
from collections import defaultdict
import shutil
import exposure03

def vector(a):
    return np.linalg.norm(a,axis=-1)

def stats(a,b):
    d=np.asarray(a,float)-np.asarray(b,float)
    y=d@np.array([.2126,.7152,.0722])
    h,w=y.shape
    cell=y.reshape(12,h//12,2,w//2).mean(axis=(1,3))
    return dict(mae=float(abs(d).mean()),bias=float(y.mean()),Y_MAE=float(abs(y).mean()),
        p99=float(np.quantile(abs(y),.99)),max=float(abs(y).max()),region_max=float(abs(cell).max()))

def image(root,f,src):
    return Image.open(root/src/f'{f-int(src=="decoded"):04}.png').convert('RGB')

def prior_segment(take):
    return [(previous(take),i)for i in range(742,757)]+[(take,i)for i in range(1,16)]

def draw(take):
    qa=take/'qa'
    old=previous(take)
    width,height=read(take/'settings.json')['resolution']
    px=np.array([width/1280,height/720])
    data=read(old/'camera.json')['rows']
    samples=[r for r in data if 741<=r['frame']<=771]
    assert len(samples)==241 and [r['frame'] for r in samples]==np.arange(741,771.125,.125).tolist()
    fields=['position_m','camera_world','lens_mm','focus_m','fstop','exposure_ev','fov_x_rad','fov_y_rad','projection',
            'global_time_s','velocity_world_m_s','angular_velocity_world_rad_s']
    hand=read(PAST/'handoff.json')
    old_samples={r['frame']:r for r in hand['samples']}
    actors=defaultdict(list)
    values=defaultdict(list)
    deltas=defaultdict(list)
    frame_times=[]
    for r in samples:
        f=r['frame']-756
        frame_times.append(f)
        n=T[f]
        p=old_samples[r['frame']]
        for k in fields:
            assert np.array_equal(r[k],n[k]) and np.array_equal(p[k],n[k]),(k,f)
            values[k].append(n[k])
        for k,prior,current in [('mammoth',p['animal']['tripo::Head_1']['px'],n['cast']['prey']['tripo::Head_1']),
                        *[(name,p[name]['px']['Head'],n['cast'][name]['head'])for name in 'ABC'],
                        ('tip',p['B']['px']['tip'],n['cast']['B']['tip']),('butt',p['B']['px']['butt'],n['cast']['B']['butt'])]:
            actors[k].append(current*px)
            if f<=0:deltas[k].append(vector((np.array(prior[:2])-current)*px))
    t=np.asarray(frame_times)
    maximum={k:max(v)for k,v in deltas.items()}
    print('SUBJECTS',maximum,flush=True)
    assert max(maximum.values())<.1
    series={k:np.asarray(v)for k,v in values.items()}
    def rate(x):return np.gradient(x,t/30,axis=0,edge_order=2)
    def split(x):return {**dict(zip('xyz',x.T)),'norm':vector(x)}
    velocity=series['velocity_world_m_s']
    omega=series['angular_velocity_world_rad_s']
    acceleration=rate(velocity)
    vmin=float(vector(velocity).min())
    heading=float((velocity[1:]*velocity[:-1]).sum(axis=1).min())
    assert vmin>15 and heading>230
    spinmin=float(vector(omega).min())
    assert spinmin>.04
    fov={k:np.rad2deg(series['fov_'+k+'_rad'])for k in 'xy'}
    lens=series['lens_mm']
    plot(qa/'edge.png','Scene 2 → 3　原板S756共通時刻　実カメラ±15f、1/8f間隔　中心差分と実接線は別記',t,[
        ('m',split(series['position_m'])),('m/s',split(velocity)),('m/s2',split(acceleration)),
        ('rad/s',split(omega)),('rad/s2',split(rate(omega))),('deg',fov),('deg/s',{k:rate(x)for k,x in fov.items()}),
        ('mm',{'lens':lens}),('m',{'focus':series['focus_m']}),('f-stop',{'stop':series['fstop']}),
        ('EV',{'exposure':series['exposure_ev']})],[0,2.865591,5,10])
    panels=[]
    for i,k in enumerate(['x','y']):
        panels.append(('px '+k,{a:np.array(w)[:,i]for a,w in actors.items()}))
        panels.append(('px/s '+k,{a:rate(np.array(w)[:,i])for a,w in actors.items()}))
    panels.append(('px/s',{a:vector(rate(np.array(w)))for a,w in actors.items()}))
    plot(qa/'edge_subjects.png','被写体の画面位置と実画素毎秒　頭、3人の顔、穂先と石突き',t,panels,[0,2.865591,5,10])
    ctrl=read(SURVEY/'controls.json')
    old_ctrl=read(PAST/'qa/handles.json')
    before=old_ctrl['pre']['rates']
    after=old_ctrl['post']['rates']
    assert ctrl['entry']['measured']['rates']==after==hand['actual_one_sided']
    assert after['left']==after['right'] and ctrl['entry']['evaluated']==old_ctrl['output']
    preview=take.name.startswith('preview')
    actual=before['left']if preview else after['left']
    delta={k:float(np.linalg.norm(np.subtract(actual[k],after['right'][k])))for k in after['left']}
    for k in ('entry','exit'):
        for ext in ('png','json'):shutil.copyfile(SURVEY/f'{k}_exposure.{ext}',qa/f'{k}_exposure.{ext}')
    exposure=read(qa/'entry_exposure.json')
    assert exposure['handle']==old_ctrl['sha256'] and exposure['count']==4097
    dump(qa/'continuity.json',dict(samples=len(samples),time=t.tolist(),P=[r['frame']for r in samples],
         data=values,subjects={k:np.asarray(x).tolist()for k,x in actors.items()},accel=acceleration.tolist(),alpha=rate(omega).tolist(),
         prior_camera_sha256=sha(old/'camera.json'),shared_camera=sha(SURVEY/'trace.json'),controls=sha(SURVEY/'controls.json'),
         old_preview=before,prior_final=after,incoming=ctrl['entry']['measured']['rates'],outgoing=ctrl['post']['rates'],
         recorded_pair_delta=delta,corrected_C1=True,prior_preview_C1=False,observed_pair_C1=not preview,
         corrected_exposure_px_1280=exposure['peak_px'],scaled_px_bound=exposure['peak_px']*max(px),actor_delta_px=maximum,
         min_speed=vmin,min_dot=heading,min_spin=spinmin,peak_acceleration=max(vector(acceleration))))
    print('C1',preview,delta,flush=True)

def zero(take):
    qa=take/'qa'
    old=previous(take)
    native=image(take,0,'zero')
    width,height=native.size
    prev=image(old,756,'frames')
    basis=read(old/'qa/capture.json')['frames'][-1]
    frame=read(take/'zero/0000.json')
    for k in ('camera_world','projection','position_m','rotation_quaternion_wxyz','lens_mm','fov_x_rad','fov_y_rad',
              'focus_m','fstop','exposure_ev','global_time_s','shutter_frames','shutter_position','pixel_aspect'):
        assert frame['camera'][k]==basis['camera'][k],k
    assert all(frame['lamps'][k]==v for k,v in basis['lighting'].items())
    key='matched'
    refs={'previous':prev,'current':native,'prior_decoded':image(old,756,'decoded'),
          'next_frame':image(take,1,'frames'),'still':image(STILL,0,'frames').resize(native.size,LANCZOS)}
    if take.name.startswith('preview'):
        cal=take.with_name(take.name+'_tests')
        for label,idx in [('matched','output'),('linear','input')]:
            r=read(cal/label/'0000.json')
            assert r['exposures']==read(PAST/'qa/handles.json')[idx]
            assert all(r[k]==basis[k]for k in ('samples','min_samples','threshold'))
            refs[label]=image(cal,0,label)
    records={k+'_vs_'+m:stats(a,refs[m])for k,a in refs.items() for m in ('previous','current',key)if k!=m and m in refs}
    def diff(im):
        return Image.fromarray(np.clip(abs(np.array(im,int)-np.array(prev,int))*6,0,255).astype('uint8'))
    select=['previous','current','matched','linear'] if 'linear' in refs else ['previous','current','still','next_frame']
    tile(qa/'same_time.png','G1116　前作最終・共有時刻・同一標本・元の補間　右は前作との差6倍',
        [pair for k in select for pair in [(k,refs[k]),(k+'   x6',diff(refs[k]))]],2,640,360)
    dump(qa/'same_time.json',dict(prior_sample_limit=basis['samples'],current_sample_limit=frame['samples'],
            differences=records,all_pose_fields_equal=True,lamps=len(basis['lighting'])))
    print('F0',records['current_vs_previous'],records.get('linear_vs_previous'),flush=True)
    for group in ('frames','decoded'):
        sequence=prior_segment(take)
        images=[image(root,f,group)for root,f in sequence]
        for j in range(2):
            tile(qa/f'edge_{group}_{j+1}.png','同画角の連続原画　'+group+'　F0の挿入なし',[
                (f'G{i+1102}    S{2+j} F{sequence[i][1]}',images[i])for i in range(15*j,15*j+15)],3,448,252)
        y=np.array([np.asarray(a,'f')@np.array([.2126,.7152,.0722],'f')for a in images])
        dump(qa/f'edge_{group}.json',dict(mean=y.mean(axis=(1,2)).tolist(),delta=abs(np.diff(y,axis=0)).mean(axis=(1,2)).tolist()))

if __name__=='__main__':
    take=CACHE/sys.argv[1]
    draw(take)
    zero(take)
