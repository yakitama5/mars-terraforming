"""承認設定・全原画・実機ログから試写を起こす。境界動画は復号YUVのまま可逆圧縮。"""
import sys,re,time,subprocess,hashlib
from source03 import *
from audit03 import capture
from sheets03 import T,Image
import movie,replay,preview_checks
from movie import FF,FFMPEG
import numpy as np
from fractions import Fraction

STILL=CACHE/'still01d'
SURVEY=CACHE/'survey01'
N=300
def previous(take):
    return PAST.parent/'preview02' if take.name.startswith('preview')else PAST

def approve(take):
    vote=read(LOCAL/'review.json')['stills'][-1]
    assert vote['take']=='still01d' and vote['verdict']=='PASS' and vote['cuts']==['PASS']*3
    for key,p in [('manifest',STILL/'qa/manifest.json'),('capture',STILL/'qa/capture.json'),('settings',STILL/'settings.json'),
                  ('shared',STILL/'shared.json'),('camera',SURVEY/'trace.json'),('controls',SURVEY/'controls.json'),('prior',PAST/'handoff.json')]:
        assert vote[key+'_sha256']==sha(p),key
    cfg=read(take/'settings.json')
    still=read(STILL/'settings.json')
    changes=[k for k in cfg if cfg[k]!=still[k]]
    assert not set(changes)-{'resolution','pixel','preview'}
    assert sha(take/'shared.json')==vote['shared_sha256']
    assert abs(cfg['pixel'][0]*cfg['resolution'][0]/(cfg['pixel'][1]*cfg['resolution'][1])-16/9)<1e-6
    return cfg

def record(take):
    cfg=approve(take)
    qa=take/'qa'
    qa.mkdir(exist_ok=True)
    capture(take)
    manifest=read(qa/'capture.json')
    records=[r for r in manifest['records']if r['group']=='frames']
    assert [r['f']for r in records]==list(range(1,N+1))
    assert len(manifest['records'])==N+1
    assert len(list((take/'frames').glob('*.png')))==N
    assert len(list((take/'frames').glob('*.json')))==N
    old=read(STILL/'qa/capture.json')
    original={r['f']:r['sha256']for r in old['records']if r['group']=='frames'}
    errors=[]
    logs=[]
    for f in range(N+1):
        base=take/('frames' if f else 'zero')
        data=read(base/f'{f:04}.json')
        camera=data['camera']
        assert data['frame']==f and data['global_frame']==f+1116
        assert abs(camera['global_time_s']-(1115+f)/30)<1e-10
        assert data['ground']==(f<119) and bool(data['sea'])==(f>=162)
        assert camera['shutter_position']=='CENTER' and camera['shutter_frames']==.5 and camera['fps']==30
        assert camera['view_transform']=='AgX'
        for k in ('camera_world','position_m','rotation_quaternion_wxyz','lens_mm','focus_m','fstop','exposure_ev','clip_m'):
            assert camera[k]==T[f][k],(k,f)
        errors.append([float(np.abs(np.subtract(camera[k],T[f][k])).max())for k in ('projection','fov_x_rad','fov_y_rad')])
        if f in original:
            assert sha(STILL/f'frames/{f:04}.png')==original[f]
            same=read(STILL/f'frames/{f:04}.json')
            for k in ('lamps','grass','glare','grain','ground','sea','volume_rate','volume_steps'):
                assert same[k]==data[k],(k,f)
            for k,v in data['sky'].items():assert v==same['sky'][k],(f,k)
        logs.append(dict(frame=f,pose=camera,G=f+1116,samples=data['samples'],minimum=data['min_samples'],threshold=data['threshold'],
                    projection_delta=errors[-1],still=original.get(f),ground=data['ground'],ocean=bool(data['sea'])))
    assert np.max(errors)<2.e-5
    seconds=np.array([r['seconds']for r in records])
    metrics=dict(verification=dict(still=sha(STILL/'settings.json'),scene2=sha(PAST/'handoff.json'),shared=sha(take/'shared.json')),
        max_errors=np.max(errors,axis=0).tolist(),compared=len(original),limits=sorted(set(r['samples']for r in logs)),
        total_s=seconds.sum(),mean_s=seconds.mean(),median_s=np.median(seconds),p95_s=np.quantile(seconds,.95),
        sections_s=[r.mean()for r in (seconds[:98],seconds[98:195],seconds[195:])])
    dump(qa/'poses.json',dict(summary=metrics,rows=logs))
    print('POSES',metrics,flush=True)

def approved_capture(take,n):
    cfg=read(take/'settings.json')
    check=read(take/'qa/capture.json')
    assert check['settings']==sha(take/'settings.json') and check['log']==sha(take/'still03.log')
    assert check['summary']['unique']==n==N
    return dict(size=cfg['resolution']),[r for r in check['records']if r['group']=='frames']

def decoded(take):
    qa=take/'qa'
    movie.audit=approved_capture
    if not (take/'movie.json').is_file():
        movie.encode(take,N)
    else:
        info=read(take/'movie.json')
        assert sha(take/info['mp4'])==info['sha256']
        assert info['capture_sha256']==sha(qa/'capture.json')
        assert info['decode_sha256']==sha(qa/'decoded.json')
    replay.END=N
    replay.decode(take)
    preview_checks.END=N
    preview_checks.timed(take)

def edge(take):
    qa=take/'qa'
    old=previous(take)
    width,height=read(take/'settings.json')['resolution']
    menu=[]
    frames=[]
    for root,first,last in [(old,742,756),(take,1,15)]:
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
            assert raw['camera']==sha(root/'camera.json')
            images=raw['frames']
        else:images=[r for r in raw['records']if r['group']=='frames']
        for i in range(first,last+1):
            j=i-1
            record=records[j]
            png=root/f'frames/{i:04}.png'
            rgb=root/f'decoded/{j:04}.png'
            assert sha(png)==images[j]['sha256']
            assert hashlib.sha256(Image.open(rgb).convert('RGB').tobytes()).hexdigest()==record['rgb_sha256']
            frames.append(dict(source=str(root.relative_to(BASE)),F=i,G=(360 if root==old else 1116)+i,
                k=len(frames),md5=record['md5'],source_sha=sha(png),decoded_sha=sha(rgb),rgb_sha=record['rgb_sha256']))
    assert [r['G']for r in frames]==list(range(1102,1132))
    out=qa/'edge.mp4'
    sar=Fraction(16*height,9*width)
    filters=f'[0:v]trim=start_frame=741:end_frame=756,setpts=PTS-STARTPTS[a];[1:v]trim=end_frame=15,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0,setsar=ratio={sar.numerator}/{sar.denominator}:max=10000[v]'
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
    record(take)
    decoded(take)
    edge(take)
