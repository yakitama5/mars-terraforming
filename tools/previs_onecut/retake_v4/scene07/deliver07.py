"""最終黒を時刻で選択し、実曲線・実露光・画角と状態を添付。入口のみがカメラ継ぎ目。"""
from native07 import *
from stream07 import dims
import math

def delta(a,b):
    p,q=np.asarray(a['rotation_quaternion_wxyz']),np.asarray(b['rotation_quaternion_wxyz'])
    if p@q<0:q=-q
    v=p[0]*q[1:]-q[0]*p[1:]-np.cross(q[1:],p[1:])
    norm=np.linalg.norm(v)
    out=dict(angular_velocity_world_rad_s=2*math.atan2(norm,p@q)*v/max(1e-30,norm),
             velocity_world_m_s=np.subtract(b['position_m'],a['position_m']))
    for key in ('lens_mm','fov_x_rad','fov_y_rad','focus_m','fstop','exposure_ev'):
        out[key+'_s']=b[key]-a[key]
    return out
def combine(*terms):
    return {k:np.asarray(sum(r[k]*w for w,r in terms)).tolist()for k in terms[0][1]}
def derivatives(trace):
    by={r['frame']:r for r in trace}
    end=by[560]
    result={}
    for h in (.25,.125):
        for s,label in ((-1,'left'),(1,'right')):
            result[label+'_'+str(h)]=combine((s*60/h,delta(end,by[560+s*h])),(-s*15/h,delta(end,by[560+s*2*h])))
    mid=combine((120,delta(by[559.875],by[560.125])))
    for k,x in mid.items():assert np.max(abs(np.subtract(x,end[k])))<1e-9,k
    return end,result,combine((30,delta(by[559],end))),mid
def freeze(folder):
    setup=read(CACHE/'input.json')
    master=read(folder/'source.json')
    inputs={}
    for group in (master['source'],master['inputs'],setup['inputs'],setup['source'],setup['code']):
        for k,v in group.items():
            path=folder/k[4:]if k.startswith('run/')else BASE/k
            assert sha(path)==v,k
            inputs[version(path)]=v
    saved={}
    for k,v in inputs.items():
        if not k.endswith('.py'):continue
        destination=folder/'sources'/k
        destination.parent.mkdir(exist_ok=True,parents=True)
        if not destination.exists():shutil.copyfile(BASE/k,destination)
        assert sha(destination)==v
        saved[version(destination)]=v
    return inputs,saved

def deliver(folder):
    assert folder.name=='final01'and dims(folder)==(1280,720)
    qa=folder/'qa';prior=read(PRIOR/'handoff.json')
    inp,frozen=freeze(folder)
    trace=read(MOTION/'trace.json')
    optical={r['frame']:r for r in read(MOTION/'optical.json')['rows']}
    guard=read(REPLAY/'terminal.json')
    entry=read(folder/'entry.json')
    assert not any(entry['delta'].values())and prior['global_last_index']==2674
    raws=read(qa/'actual.json');proof=read(qa/'cache.json')
    decoded=read(qa/'decoded.json')
    movie=read(folder/'movie.json')
    copy=read(qa/'codec/copy.json')
    assert len(raws)==561 and len(decoded)==560 and len(copy['rows'])==920
    assert sha(folder/movie['mp4'])==movie['sha256'] and sha(qa/'codec/compatibility.mp4')==copy['sha']
    assert decoded[-1]['source']==movie['end_sha256']==sha(folder/'frames/0560.png')==raws[560]['sha']
    assert sha(folder/'decoded/0559.png')==decoded[-1]['png']and decoded[-1]['rgb_sha256']==copy['rows'][-1]['rgb_sha256']
    samples=[]
    for p in trace['samples']:
        f=p['frame']
        if f<544:continue
        assert p['global_time_s']==(2674+f)/30 and p['shutter_position']=='CENTER'and p['shutter_frames']==.5
        samples.append(dict(p,relative_frame=f-560,global_frame=f+2675,global_index=f+2674,clock=optical[f]['clock'],
                            film_mix=0.,film_sigma=.016,fade=.5+.5*math.cos(math.pi*min(1,max(0,(f-533.)/27.)))))
    end,edge,last,central=derivatives(samples)
    assert end['global_time_s']==107.8 and end['global_frame']==3235 and end['fade']==0.
    assert end['clock']==[600]*4 and end['relative_frame']==0
    assert all(end[k]==v for k,v in guard['reference'].items()if k!='relative_frame')
    assert all(end[k]==v for k,v in raws[-1]['camera'].items()if k!='relative_frame')
    for k,x in guard['samples'].items():
        sample=next(r for r in samples if r['frame']==x['f'])
        assert len(x['objects'])==188 and len(x['bones'])==65
        assert all(sample[t]==v for t,v in x['camera'].items()if t!='relative_frame')
        assert np.linalg.norm(np.asarray(x['objects']['AURORA_ROOT'])[:3,3]-optical[x['f']]['ship'])<.0001
    state=read(folder/'frames/0560.json')['state']
    assert state['fade']==0 and state['sensor']['film']['mix']==0
    assert state['sensor']['film']['clock']==3235
    for name in ('Mars','AURORA_ROOT','Gold visor'):
        if name in guard['samples']['560.0']['objects']:
            assert guard['samples']['560.0']['objects'][name]==state['view']['actual'][name]['matrix']
    trajectory=signature(MOTION/'trace.json',MOTION/'optical.json',MOTION/'limits.json',REPLAY/'terminal.json',REPLAY/'evaluated.json',
        REPLAY/'recheck07.log',folder/'source.json',folder/'approval.json',folder/'reuse.json',folder/'guard/channels.json',folder/'guard/handles.json',
        folder/'frames/0560.json',folder/'frames/0000.json',folder/'entry.json',folder/'shoot07_local.log',STILL/'shoot07_local.log',
        PRIOR/'handoff.json',PRIOR/'qa/validation.json',STILL/'qa/validation.json',PRE/'qa/validation.json',
        CACHE/'contact02/flame.json',*[qa/(k+'.json')for k in ['cast','joint_actual','67','film','sensitivity','cache','capture','ledger','actual',
            'decoded','edge','codec/copy','encode','screen','key_change','delivery_check']])
    inherited={k:prior[k]for k in ['units','origin_formula','stage','stage_origin','stage_rotation','stage_velocity','stage_angular_velocity','stage_scale','stage_scale_per_s']}
    assert inherited['stage_scale']==14.5
    terminal=guard['terminal']
    record=dict(edition='retake_v4',scene=7,previous_scene=6,next_scene=None,take=folder.name,transition='fade_to_black',
       count=560,global_start_index=2675,global_last_index=3234,global_last_frame=3235,fps=30,shutter_frames=.5,shutter_position='CENTER',
       size=movie['size'],pixel_aspect=[1,1],mp4=movie['mp4'],mp4_sha256=movie['sha256'],end_png_sha256=movie['end_sha256'],
       decoded_end_sha256=decoded[-1]['png'],decoded_end_rgb_sha256=decoded[-1]['rgb_sha256'],capture_sha256=movie['capture_sha256'],
       decode_sha256=movie['decode_sha256'],trace_sha256=sha(MOTION/'trace.json'),source_sha256=sha(folder/'source.json'),
       trajectory=trajectory,inputs=inp,source_root='tools/previs_onecut',frozen_sources='sources',source_copies=frozen,
       camera_name=end['camera'],path='lunar → orbit',projection_max_error=max(max(p['projection_error_rad'])for p in trace['samples']),
       terminal=end,samples=samples,one_sided=edge,last_interval=last,centered=central,actual=terminal['rates'],
       actual_delta=terminal['delta'],channels=terminal['channels'],analytic=terminal['rates'],
       tangent_notes='末尾は黒。次景なし。解析値は各線形FCurveの左右別の勾配と正規化四元数の微分。中心差分、片側3点式、前1枚平均とは別。入口f0だけが前景とのC1条件。',
       entry=entry,guard=version(REPLAY/'terminal.json'),state=state,projections=[optical[p['frame']]for p in samples],
       body=guard['samples']['560.0'],clocks=['船体','カメラ','窓','火星'],grain=state['sensor'],lights=state['sources'],color=end['view_transform'],
       look=end['look'],encoding=movie['color'],codec=copy['headers'][1],time=dict(global_map='G=2675+f, PTS=(G-1)/30',local_last_s=559/30,
       global_last_s=3234/30,exposure_s=[3233.75/30,3234.25/30],duration_s=560/30,after_last_s=3235/30),render=proof['cost'],**inherited)
    dump(folder/'handoff.json',record)
    print('END',sha(folder/'handoff.json'),end['position_m'],central,terminal['delta'],len(inp),len(frozen))
if __name__=='__main__':deliver(CACHE/sys.argv[1])
