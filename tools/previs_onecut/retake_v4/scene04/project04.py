"""承認済み静止の照明登録順と実機撮影記録を照合し、実尺の映像へ。F0は検査用。"""
from gallery04 import *
import movie,replay,preview_checks,subprocess,re
from movie import FF,FFMPEG
from fractions import Fraction
SURVEY=CACHE/'survey01'
STILL=CACHE/'still01c'
END=636
T={r['frame']:r for r in read(SURVEY/'trace.json')['rows']}
def prior(take):
    return PREVIOUS.parent/'preview01'if take.name.startswith('preview')else PREVIOUS
def approved(take):
    vote=read(LOCAL/'review.json')['stills'][-1]
    assert vote['take']==STILL.name and vote['verdict']=='PASS'and vote['cuts']==['PASS']*5
    for key,p in [('validation',STILL/'qa/validation.json'),('capture',STILL/'qa/capture.json'),
         ('trace',SURVEY/'trace.json'),('controls',SURVEY/'controls.json'),('prior',PREVIOUS/'handoff.json'),
         ('registration',STILL/'registration.json'),('entrance',STILL/'entrance.json'),('settings',STILL/'settings.json'),
         ('complete',HAND/'complete.jsonl'),('skin',HAND/'skin.json'),('spec',HAND/'complete_spec.json')]:
        assert sha(p)==vote[key+'_sha256'],key
    validation=read(STILL/'qa/validation.json')
    for key in ('results','sources'):
        for p,h in validation[key].items():assert sha(BASE/p)==h,p
    cfg=read(take/'settings.json')
    assert cfg['preview']==take.name.startswith('preview')
    def compare(p,excluded):
        a,b=read(take/p),read(STILL/p)
        assert set(a)==set(b)
        changed={k for k in a if a[k]!=b[k]}
        assert not changed-set(excluded),(p,changed)
    compare('settings.json',['resolution','pixel','preview','atmosphere'])
    compare('registration.json',['entrance'])
    compare('entrance.json',['basis'])
    assert sha(take/'entrance.json')==read(take/'registration.json')['entrance']
    assert sha(take/'settings.json')==read(take/'entrance.json')['basis']
    assert cfg['atmosphere']==sha(prior(take)/'settings.json')
    assert cfg['patch']==read(SURVEY/'controls.json')['sha256']
    x,y=cfg['pixel']
    w,h=cfg['resolution']
    assert [w,h]==([854,480]if cfg['preview']else[1280,720]) and abs(x*w/y/h-16/9)<1e-6
    return cfg
def check_pose(cam,q,frame):
    fields=('camera_world','position_m','rotation_quaternion_wxyz','lens_mm','focus_m','dof_enabled','fstop',
          'exposure_ev','global_frame','global_time_s','clip_m','shift','sensor_mm','look','view_transform')
    for k in fields:assert cam[k]==q[k],(frame,k,cam[k],q[k])
    err=[float(np.max(abs(np.subtract(cam[k],q[k]))))for k in ('projection','fov_x_rad','fov_y_rad','sensor_height_mm')]
    assert max(err)<2.e-5 and cam['shutter_position']=='CENTER'and cam['shutter_frames']==.5 and cam['fps']==30
    return err
def audit(take):
    qa=take/'qa'
    qa.mkdir(exist_ok=True)
    cfg=approved(take)
    reg=read(take/'registration.json')
    additional=[str(p.relative_to(take))for p in (take/'decoded').glob('*.png')]
    check=proof(take,'fixed04',additional)
    files=read(qa/'entry_capture.json')['files']
    assert sorted(r['frame']for r in check)==list(range(END+1))
    assert len(list((take/'frames').glob('*.json')))==END+1
    old=read(STILL/'qa/capture.json')['files']
    packets={}
    for b in (take/'fixed04.log').read_text().split('BEGIN_FRAME ')[1:]:
        label,idx=b.splitlines()[0].split()
        if f'SHOT {label} {idx} ' not in b:continue
        vals=[int(v)for v in re.findall(r'Rendered (\d+) samples in [\d.]+ seconds\s*$',b,re.M)]
        packets[label,int(idx)]=vals
    records=[]
    poses=[]
    for f in range(END+1):
        key=f'frames/{f:04}.png'
        data=read((take/key).with_suffix('.json'))
        cam=data['camera']
        assert cam['global_frame']==data['global_frame']==data['grain']==1416+f
        assert abs(cam['global_time_s']-(1415+f)/30)<1.e-10
        delta=check_pose(cam,T[f],f)
        for domain in ('night','day'):
            order=reg[domain]
            assert [k for k in data['lights']if k in order]==[k for k in order if k in data['lights']],f
        assert data['path']==('exterior'if f<=16 else 'split'if f<=56 else 'standard')
        assert (data['samples'],data['min_samples'],round(data['threshold'],4))==((16,6,.055) if cfg['preview']else (32,8,.031))
        samples=packets['frames',f]
        assert samples and max(samples)<=data['samples']
        old_sha=None
        if key in old:
            ref=read((STILL/key).with_suffix('.json'))
            old_sha=sha(STILL/key)
            assert old_sha==old[key]['sha']==ref['sha256']
            for k in ('lights','room','grain','launch','sky','sea','bounces','clamp','volume_rate','volume_steps','texture_limit'):
                assert ref[k]==data[k],(f,k)
        poses.append(dict(f=f,camera=cam,delta=delta,still=old_sha,room=data['room'],path=data['path'],mesh=data['mesh_error_mm']))
        records.append(dict(**files[key],sha256=data['sha256'],reports=samples,layers=len(files[key]['gpu']['Path tracing on:'])))
    times=np.array([r['seconds']for r in records[1:]])
    stats={}
    for a,b in [(1,636),(1,16),(17,56),(57,130),(131,220),(221,318),(319,494),(495,574),(575,633),(634,636)]:
        v=times[a-1:b]
        stats[f'{a}-{b}']=dict(total=v.sum(),mean=v.mean(),median=np.median(v),p95=np.percentile(v,95),max=v.max(),peak=int(np.argmax(v))+a)
    dump(qa/'poses.json',dict(max_error=np.max([r['delta']for r in poses],axis=0).tolist(),matched=sum(bool(r['still'])for r in poses),rows=poses))
    dump(qa/'capture.json',dict(log=sha(take/'fixed04.log'),settings=sha(take/'settings.json'),poses=sha(qa/'poses.json'),
         entrance=sha(take/'entrance.json'),registration=sha(take/'registration.json'),ledger=sha(qa/'entry_capture.json'),
         stats=stats,records=records[1:],zero=records[0]))
    print('CAPTURE',stats,flush=True)
def ledger(take,n):
    data=read(take/'qa/capture.json')
    assert data['settings']==sha(take/'settings.json')and data['log']==sha(take/'fixed04.log')
    assert len(data['records'])==n==END and data['records'][0]['frame']==1
    return dict(size=read(take/'settings.json')['resolution']),data['records']
def encode(take):
    movie.audit=ledger
    if not (take/'movie.json').exists():
        movie.encode(take,END)
    meta=read(take/'movie.json')
    assert meta['capture_sha256']==sha(take/'qa/capture.json') and meta['decode_sha256']==sha(take/'qa/decoded.json')
    assert meta['sha256']==sha(take/meta['mp4'])
    replay.END=preview_checks.END=END
    replay.decode(take)
    preview_checks.timed(take)

def edge(take):
    qa=take/'qa'
    old=prior(take)
    width,height=read(take/'settings.json')['resolution']
    menu=[]
    frames=[]
    for root,first,last in [(old,286,300),(take,1,15)]:
        data=read(root/'movie.json')
        assert data['size']==[width,height] and data['fps']==30
        p=root/data['mp4']
        assert sha(p)==data['sha256']
        assert sha(root/'qa/decoded.json')==data['decode_sha256']
        assert sha(root/'qa/capture.json')==data['capture_sha256']
        menu.append(p)
        records=read(root/'qa/decoded.json')
        raw=read(root/'qa/capture.json')
        if root==old:
            images=[r for r in raw['records']if r['group']=='frames']
        else:images=raw['records']
        for i in range(first,last+1):
            j=i-1
            record=records[j]
            png=root/f'frames/{i:04}.png'
            rgb=root/f'decoded/{j:04}.png'
            assert sha(png)==images[j]['sha256']
            assert hashlib.sha256(Image.open(rgb).convert('RGB').tobytes()).hexdigest()==record['rgb_sha256']
            frames.append(dict(source=str(root.relative_to(BASE)),F=i,G=(1116 if root==old else 1416)+i,
                k=len(frames),md5=record['md5'],source_sha=sha(png),decoded_sha=sha(rgb),rgb_sha=record['rgb_sha256']))
    assert [r['G']for r in frames]==list(range(1402,1432))
    out=qa/'edge.mp4'
    sar=Fraction(16*height,9*width)
    filters=f'[0:v]trim=start_frame=285:end_frame=300,setpts=PTS-STARTPTS[a];[1:v]trim=end_frame=15,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0,setsar=ratio={sar.numerator}/{sar.denominator}:max=10000[v]'
    cmd=[*FFMPEG,'-i',menu[0],'-i',menu[1],'-filter_complex',filters,'-map','[v]','-c:v','libx264','-crf','0','-pix_fmt','yuv420p',
         '-color_range','tv','-color_primaries','bt709','-colorspace','bt709','-color_trc','iec61966-2-1','-r','30','-movflags','+faststart',out]
    subprocess.run(cmd,check=True)
    decoded=subprocess.run([*FFMPEG,'-loglevel','info','-i',out,'-vf','showinfo','-fps_mode','passthrough','-f','framemd5','-'],capture_output=True,text=True,check=True)
    (qa/'edge.framemd5').write_text(decoded.stdout)
    (qa/'edge.log').write_text(decoded.stderr)
    assert '#tb 0: 1/30' in decoded.stdout
    checks=[r.split(',')for r in decoded.stdout.splitlines()if r and r[0]!='#']
    assert len(checks)==len({r[-1]for r in checks})==30
    assert all(int(row[2])==j and int(row[3])==1 and row[-1].strip()==frames[j]['md5']for j,row in enumerate(checks))
    assert decoded.stderr.count('color_range:tv color_space:bt709 color_primaries:bt709 color_trc:iec61966-2-1')==30
    assert f'SAR {sar.numerator}:{sar.denominator} DAR 16:9' in decoded.stderr
    dump(qa/'edge.json',dict(command=list(map(str,cmd)),sha256=sha(out),prior=sha(menu[0]),current=sha(menu[1]),
              ffmpeg=sha(Path(FF)),unique=30,raw_yuv_exact=True,rows=frames))
    print('EDGE',sha(out),flush=True)

if __name__=='__main__':
    take=CACHE/sys.argv[1]
    audit(take)
    encode(take)
    edge(take)
