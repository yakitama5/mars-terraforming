"""月面本線の原画台帳と前後15枚の4:2:0無劣化接続検査。"""
from accept06 import *
from proof06 import *
from grade06 import pages
from analysis06 import timeline
from shots06 import PRIMARY
from gate06 import beam
from fractions import Fraction
from projection05 import movie,FFMPEG,inspect_stream,decode
from edge05 import frames,md5
import subprocess,time
MOTION=HOME/'measure06'
def dims(take):return (1280,720)if take.name.startswith('final')else(854,480)
def predecessor(take):return LAST5 if dims(take)[1]==720 else P5
def camdiff(a,b):
    for k in ('camera_world','position_m','rotation_quaternion_wxyz','lens_mm','focus_m','dof_enabled','fstop',
              'exposure_ev','global_time_s','clip_m','shift','sensor_mm','look','view_transform','shutter_frames','shutter_position','fps'):
        assert a[k]==b[k],(k,a[k],b[k])
    errors={k:np.max(np.abs(np.subtract(a[k],b[k])))for k in ('projection','fov_x_rad','fov_y_rad','sensor_height_mm')}
    assert max(errors.values())<.00002,errors
    return errors
def audit(take):
    qa=take/'qa'
    actual=capture(take)
    cfg=read(take/'camera.json')
    width,height=dims(take)
    assert cfg['resolution']==[width,height,100]and cfg['pixel']==[1.,float(np.float32(9*width/(16*height)))]
    assert cfg['shutter']==[True,.5,'CENTER']and cfg['fps']==30 and cfg['hardware']==['Apple M5 Pro (GPU - 20 cores)']
    assert cfg['clamp']==[13.,6.]and cfg['lights']==['Lunar noon']and cfg['seed']==0 and not cfg['animated']
    assert cfg['samples']==(14 if height==480 else 36)and cfg['device']=='GPU' and cfg['denoiser']=='OPENIMAGEDENOISE'
    atm=HOME/cfg['smoke']
    assert sha(take/'handles.json')==sha(STILL/'handles.json')==sha(MOTION/'handles.json')
    assert sha(take/'track.json')==sha(MOTION/'track.json')and sha(take/'shift.json')==sha(MOTION/'shift.json')
    common=read(MOTION/'fixed.json')[str(height)]
    assert common['max_mm']==0 and common['max_px']==0
    _,states,cameras=timeline(MOTION)
    lines=[]
    def field(a):
        data=np.ones((height,width,4),'f')
        data[:,:,:3]=a
        return hashlib.sha256(data.tobytes()).hexdigest()
    for t in range(361):
        frame=f'frames/{t:04}'
        item=actual[frame+'.png']
        r=read(take/(frame+'.json'))
        assert r['variant']=='main'and r['G']==G0+t and item['sha256']==r['sha256']
        same=r['body']['geometry']['tripo_node_01a28cb2']['geometry']==states[t]['geometry']
        assert same and r['body']['sun']==float(np.float32(7.247))and r['body']['lights']==cfg['lights']
        measured=camdiff(r['camera'],cameras[t])
        assert r['camera']['pixel_aspect']==cfg['pixel']
        if t<=94:
            fixed=common['baseline']
            for k,v in fixed.items():
                if k not in ('frame','time_s','global_time_s','relative_frame'):assert r['camera'][k]==v,(k,t)
        if t in PRIMARY:
            approved=read(STILL/f'main/{t:04}.json')
            assert approved['body']==r['body'],t
        noise,filmmeta=film(t,width,height)
        optics=r['optics']
        assert optics['film']['hash']==field(noise[:,:,None])
        if t<=29:
            F,T,glow,sourceinfo=source(atm,t)
            assert optics['identity']==sourceinfo
            f,tr=(F+glow)[::-1],T[::-1]
            front=read(atm/f'front/{t:04}.json')['state']
            before=read(HOME/f'atmosphere01/front/{t:04}.json')['state']
            assert front['front']==before['front']and front['objects']==before['objects']
            camdiff(front['camera'],before['camera'])
        else:f,tr=0.,1.
        assert optics['F']==field(f)and optics['T']==field(tr)
        lines.append(dict(t=t,G=t+G0,metadata=sha(take/(frame+'.json')),track=measured,geometry=states[t]['geometry'],
                     action=states[t]['action'],verified=same,pressure=r['body']['press'],dust=r['body']['dust']['count'],film=optics['film'],
                     source=r['sha256'],seconds=r['seconds']))
    assert len({r['source']for r in lines[1:]})==360
    dump(qa/'lineage.json',lines)
    print('VERIFIED linear clock',len(lines),'max projection',max(r['track']['projection']for r in lines),flush=True)
def encode(take):
    qa=take/'qa'
    def ledger(folder,n):
        report=read(folder/'qa/capture.json')
        records=[report['frames'][f'frames/{t:04}.png']for t in range(1,n+1)]
        assert all(r['frame']==i for i,r in enumerate(records,1))
        return dict(size=dims(folder)),records
    movie.audit=ledger
    movie.decode=decode
    if not (take/'movie.json').exists():movie.encode(take,N)
    meta=read(take/'movie.json')
    assert meta['capture_sha256']==sha(qa/'capture.json')and meta['decode_sha256']==sha(qa/'decoded.json')
    assert meta['sha256']==sha(take/meta['mp4'])
    for r in read(qa/'decoded.json'):
        assert sha(take/f"decoded/{r['decoded']:04}.png")==r['png']
    timed(take/meta['mp4'],qa,'decode')
def timed(path,qa,name):
    cmd=[*FFMPEG,'-readrate','1','-readrate_initial_burst','0','-i',path,'-fps_mode','passthrough','-f','framemd5','-']
    start=time.monotonic()
    run=subprocess.run(cmd,capture_output=True,text=True,check=True)
    dt=time.monotonic()-start
    (qa/(name+'_timed.framemd5')).write_text(run.stdout)
    parts=lambda text:[r.split(',')for r in text.splitlines()if r and not r.startswith('#')]
    assert parts(run.stdout)==parts((qa/(name+'.framemd5')).read_text())
    dump(qa/(name+'_timed.json'),dict(seconds=dt,frames=len(parts(run.stdout)),source=sha(path),command=list(map(str,cmd))))
    print('CLOCK',dt,flush=True)
def edge(take):
    qa=take/'qa'
    size=list(dims(take))
    LAST=predecessor(take)
    w,h=size
    sar=Fraction(16*h,9*w)
    keys=[]
    planes=[]
    recipe=[]
    for src,first in [(LAST,249),(take,1)]:
        mov=read(src/'movie.json')
        source=src/mov['mp4']
        assert sha(source)==mov['sha256'] and sha(src/'qa/decoded.json')==mov['decode_sha256']
        assert sha(src/'qa/capture.json')==mov['capture_sha256']
        track=read(src/'qa/decoded.json')
        samples,cmd=frames(source,first-1,first+14,mov['size'])
        recipe.append(dict(path=str(source.relative_to(BASE)),sha256=mov['sha256'],command=cmd))
        normalized=samples
        assert mov['size']==size
        for i,(b,c)in enumerate(zip(samples,normalized)):
            f=first+i
            assert md5(b)==track[f-1]['md5']
            keys.append(dict(scene=5 if src==LAST else 6,frame=f,G=G0+f-(263 if src==LAST else 0),hash=sha(src/f'frames/{f:04}.png'),
                        input_yuv=md5(b),normalized=md5(c)))
            planes.append(c)
    target=qa/'boundary.mp4'
    cmd=[*FFMPEG,'-s',f'{w}x{h}','-pix_fmt','yuv420p','-r','30','-f','rawvideo','-i','-',
         '-vf',f'setparams=range=tv:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709,setsar=ratio={sar.numerator}/{sar.denominator}:max=10000','-color_range','tv','-colorspace','bt709','-color_primaries','bt709',
         '-color_trc','iec61966-2-1','-c:v','libx264','-preset','medium','-crf','0','-movflags','+faststart',target]
    subprocess.run(cmd,input=b''.join(planes),check=True)
    rows=inspect_stream(target,qa,'edge',size,30)
    assert [k['G']for k in keys]==list(range(2301,2331))
    rgb=subprocess.run([*FFMPEG,'-i',target,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'],
                       capture_output=True,check=True).stdout
    framebytes=w*h*3
    assert len(rgb)==30*framebytes
    before=None;entries=[]
    for j,m in enumerate(rows):
        assert keys[j]['normalized']==m['md5']
        cur=Image.frombytes('RGB',size,rgb[j*framebytes:(j+1)*framebytes])
        src=keys[j]
        entries.append((f"S{src['scene']} F{src['frame']}   G{src['G']}",cur))
        current=y(cur)
        m.update(src,Y=current.mean(),difference=None if before is None else np.abs(current-before).mean(),
                 bias=None if before is None else (current-before).mean(),rgb_sha256=hashlib.sha256(cur.tobytes()).hexdigest())
        before=current
    for i in (0,15):sheet(qa/f'edge_{1+i//15}.png','5から6　左上より再生順　境界クリップの復号',entries[i:i+15],3,(500,281))
    dump(qa/'edge.json',dict(input=recipe,command=list(map(str,cmd)),file=target.name,sha256=sha(target),frames=30,sar=str(sar),
              raw_yuv_exact_after_scale=True,source=sha(Path(movie.FF)),rows=rows))
    print('EDGE',sha(target),rows[15]['difference'])
    timed(target,qa,'edge')
