"""試写・本番の撮影台帳。原画の照合後に符号化し、表示順と色を確認して全枚を再抽出する。"""
from proof05 import *
from approve05 import STILL,MEASURE,LAB
import movie,subprocess,time
from movie import FF,FFMPEG
from fractions import Fraction
T={r['frame']:r for r in read(MEASURE/'trace.json')}

def check_camera(camera,f):
    ref=T[f]
    for k in ('camera_world','position_m','rotation_quaternion_wxyz','lens_mm','focus_m','dof_enabled','fstop',
            'exposure_ev','global_frame','global_time_s','clip_m','shift','sensor_mm','look','view_transform'):
        assert camera[k]==ref[k],(f,k)
    err={k:np.max(np.abs(np.subtract(camera[k],ref[k])))for k in ('projection','fov_x_rad','fov_y_rad','sensor_height_mm')}
    assert max(err.values())<2.e-5 and camera['shutter_position']=='CENTER'and camera['shutter_frames']==.5 and camera['fps']==30
    return err
def log_path(take):
    return take/('window05.log'if (take/'window.json').exists()else 'reel05.log')
def index(take):
    if not (take/'window.json').exists():return collect(take)
    label=read(take/'window.json')
    frm=HERE/label['take']
    for p,v in label['files'].items():assert sha(take/p)==sha(frm/p)==v
    assert sha(frm/'reel05.log')==label['log'] and sha(SRC/'window05.py')==label['source']
    a,b=label['range']
    checked=collect(take,True)
    assert len(checked)==b-a+3 and all(a<=r['frame']<=b for r in checked.values())
    for path,r in collect(frm).items():
        if not a<=r['frame']<=b:checked[path]=dict(r,log='../'+frm.name+'/'+r['log'],cache=frm.name)
    assert len(checked)==END+1+12
    return checked
def audit(take):
    qa=take/'qa'
    qa.mkdir(exist_ok=True)
    sig=read(take/'approved.json')
    assert sig['approval']==read(SRC/'review.json')['stills'][-1]
    for k,v in sig['keys'].items():assert sha(BASE/v)==sig['approval'][k]
    for p,v in sig['scripts'].items():assert sha(SRC/p)==v
    cfg=read(take/'settings.json')
    assert cfg['resolution']==[854,480]and cfg['preview']
    assert abs(cfg['pixel'][0]/cfg['pixel'][1]-1280/1281)<1.e-6
    assert sha(take/'track.json')==sha(STILL/'track.json')
    assert sha(take/'keys.json')==sha(STILL/'keys.json')
    frames=index(take)
    sequence=sorted((r for r in frames.values()if r['group']=='frames'),key=lambda r:r['frame'])
    assert len({r['sha256']for r in sequence})==len(sequence)==END+1
    assert [r['frame']for r in sequence]==list(range(END+1))
    log=log_path(take).read_text()
    resume=[int(f)for f in re.findall('VERIFIED RESUME frames (\\d+)',log)]
    window=read(take/'window.json')if (take/'window.json').exists()else None
    assert ({134,144,155}if window else {0,1,16,17,235,263})<=set(resume),resume
    proof={}
    poses=[]
    lights=read(take/'launch_order.json')['lamps']
    day=read(STILL/'registration.json')['day']
    for key,record in frames.items():
        row=read((take/key).with_suffix('.json'))
        f=row['frame']
        assert row['size']==cfg['resolution'] and row['G']==G5+f and row['K']==636+f and row['n']==97+f
        assert row['camera']['global_frame']==row['G'] and row['exposure_clock']==row['camera']['global_time_s']
        critical=bool(window and window['range'][0]<=f<=window['range'][1])
        if critical:assert row['sampling_override']==sha(take/'window.json')
        assert row['seed']==0 and not row['animated']and row['samples']==(32 if critical else 16 if f<=16 else 14)
        assert row['adaptive'] and row['minimum']==(8 if critical else 6) and abs(row['threshold']-(.031 if critical else .055))<1.e-6
        assert row['approved']==sha(take/'approved.json')
        delta=check_camera(row['camera'],f)
        assert [k for k in row['lights']if k in day]==day
        if f>16:
            assert list(row['lights'])==[k for k in lights if k in row['lights']],f
            v=row['vfx']
            assert not v['day']['masked'] and v['film']['clock']==G5+f and v['front']['t']==f-263
            assert row['clamp']==[13.,6.] and row['volume'][2]==88 and row['bounces']==[10,2,3]
            if f>=247:
                layers=read(LAB/f'survey_b/{f:04}.json')['state']
                for o in layers['components']:
                    if o['visible']:assert row['evaluated'][o['name']]==hashlib.sha256(np.array(o['matrix'],'f').tobytes()).hexdigest(),(f,o['name'])
        if record['group']=='frames':
            old=STILL/f'frames/{f:04}.json'
            if old.exists():
                ref=read(old)
                for k in ('assembly','sea','lights','seed','tree','layers','mode','inputs','bounces','volume','clamp'):
                    assert row[k]==ref[k],(k,f)
                if f>16:
                    for k in ref['vfx']:
                        if k not in ('film','flow'):assert row['vfx'][k]==ref['vfx'][k],(f,k)
            poses.append(dict(frame=f,delta=delta,shared=old.exists(),camera=row['camera']))
        else:
            assert record['group']=='restart'
            orig=read(take/f'frames/{f:04}.json')
            diff=[k for k in orig if k not in ('seconds','sha256','group')and row[k]!=orig[k]]
            assert not set(diff)-{'vfx'},(f,diff)
            if 'vfx'in diff:assert {k for k in orig['vfx']if row['vfx'][k]!=orig['vfx'][k]}=={'flow'}
            proof[f]=dict(before_update=diff,after_equal=orig['evaluated']==row['evaluated'],
               image=pair(image(take,f),image(take,f,'restart')),before=orig['sha256'],repeat=row['sha256'])
    assert set(proof)=={0,16,17,45,84,123,144,151,235,241,261,263}
    poses.sort(key=lambda r:r['frame'])
    dump(qa/'poses.json',dict(rows=poses,max_error={k:max(r['delta'][k]for r in poses)for k in poses[0]['delta']},matched=sum(r['shared']for r in poses)))
    dump(qa/'restarted.json',dict(skipped=resume,rerendered=proof))
    times=np.array([r['seconds']for r in sequence[1:]])
    stats={}
    for a,b in [(1,263),(1,54),(55,143),(144,203),(204,263),(1,16),(17,45),(235,241),(242,263)]:
        x=times[a-1:b]
        stats[f'{a}-{b}']=dict(total=x.sum(),mean=x.mean(),median=np.median(x),maximum=x.max(),peak=int(np.argmax(x))+a,p95=np.percentile(x,95))
    dump(qa/'capture.json',dict(files=frames,records=sequence[1:],zero=sequence[0],stats=stats,
           log=sha(log_path(take)),cache_log=window['log']if window else None,settings=sha(take/'settings.json'),source=sha(take/'approved.json'),cameras=sha(qa/'poses.json')))
    print('VERIFIED',len(frames),'TIME',stats['1-263'],flush=True)

def ledger(folder,n):
    rec=read(folder/'qa/capture.json')
    assert rec['log']==sha(log_path(folder)) and len(rec['records'])==n
    return dict(size=read(folder/'settings.json')['resolution']),rec['records']
def inspect_stream(file,qa,name,size,count):
    out=subprocess.run([*FFMPEG,'-loglevel','info','-i',file,'-vf','showinfo','-fps_mode','passthrough','-f','framemd5','-'],
                capture_output=True,check=True,text=True)
    (qa/(name+'.framemd5')).write_text(out.stdout)
    (qa/(name+'.log')).write_text(out.stderr)
    w,h=size
    sar=Fraction(16*h,9*w)
    assert f'SAR {sar.numerator}:{sar.denominator} DAR 16:9'in out.stderr
    assert '#tb 0: 1/30'in out.stdout and f'{w}x{h}'in out.stdout
    rows=[s.split(',')for s in out.stdout.splitlines()if s and not s.startswith('#')]
    assert len(rows)==len(set(row[-1]for row in rows))==count
    assert all(int(r[2])==i and int(r[3])==1 for i,r in enumerate(rows))
    pts=re.findall(r'n:\s*(\d+) pts:\s*(\d+) pts_time:([^ ]+).*?iskey:(\d) type:(\w)',out.stderr)
    assert len(pts)==count and all(int(n)==i and abs(float(t)-i/30)<.0001 for i,(n,p,t,a,b)in enumerate(pts)),len(pts)
    assert all(int(p)==i*int(pts[1][1])for i,(_,p,*_)in enumerate(pts))
    assert out.stderr.count('color_range:tv color_space:bt709 color_primaries:bt709 color_trc:iec61966-2-1')==count
    return [dict(frame=j+1,decoded=j,pts=int(row[1]),time_s=j/30,key=bool(int(row[3])),kind=row[4],md5=rows[j][-1].strip())for j,row in enumerate(pts)]
def decode(file,folder,size,count,original):
    qa=folder/'qa'
    w,h=size
    rec=inspect_stream(file,qa,'decode',size,count)
    path=folder/'decoded'
    path.mkdir(exist_ok=True)
    cmd=[*FFMPEG,'-i',file,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE)as video:
        before=ref=None
        for j,r in enumerate(rec):
            raw=video.stdout.read(w*h*3)
            assert len(raw)==w*h*3
            frame=Image.frombytes('RGB',size,raw)
            p=path/f'{j:04}.png'
            frame.save(p,compress_level=1)
            assert Image.open(p).convert('RGB').tobytes()==raw
            source=y(image(folder,j+1))
            current=y(frame)
            err=np.abs(current-source)
            r.update(rgb_sha256=hashlib.sha256(raw).hexdigest(),png=sha(p),source=sha(folder/f'frames/{j+1:04}.png'),
              mean=current.mean(),mae=err.mean(),p99=np.percentile(err,99),max_error=err.max(),src_mean=source.mean(),
              src_delta=None if j==0 else abs(source-ref).mean(),delta=None if j==0 else abs(current-before).mean())
            before,ref=current,source
        assert not video.stdout.read(1)
    assert not video.returncode and len({r['rgb_sha256']for r in rec})==count
    dump(qa/'decoded.json',rec)
    return rec
def encode(take):
    qa=take/'qa'
    movie.audit=ledger
    movie.decode=decode
    if not (take/'movie.json').exists(): movie.encode(take,END)
    rec=read(take/'movie.json')
    assert rec['capture_sha256']==sha(qa/'capture.json') and rec['decode_sha256']==sha(qa/'decoded.json')
    assert rec['sha256']==sha(take/rec['mp4'])
    for row in read(qa/'decoded.json'):
        assert sha(take/f"decoded/{row['decoded']:04}.png")==row['png']
    cmd=[*FFMPEG,'-readrate','1','-readrate_initial_burst','0','-i',take/rec['mp4'],'-fps_mode','passthrough','-f','framemd5','-']
    start=time.monotonic()
    run=subprocess.run(cmd,capture_output=True,text=True,check=True)
    dt=time.monotonic()-start
    (qa/'timed.framemd5').write_text(run.stdout)
    parts=lambda text:[r.split(',')for r in text.splitlines()if r and not r.startswith('#')]
    assert parts(run.stdout)==parts((qa/'decode.framemd5').read_text())
    dump(qa/'timed.json',dict(seconds=dt,frames=len(parts(run.stdout)),source=rec['sha256'],command=list(map(str,cmd))))
    print('CLOCK',dt,flush=True)
if __name__=='__main__':
    take=HERE/sys.argv[1]
    audit(take)
    encode(take)

