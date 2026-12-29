"""S4本番の最後15枚を表示比ごと合わせ、S5の先頭15枚と非可逆な再圧縮を挟まず連結。"""
from projection05 import *
import travel05
from maps05 import orbit
from join04 import slopes
from PIL import Image
def frames(src,start,stop,size):
    w,h=size
    n=w*h*3//2
    command=[*FFMPEG,'-i',src,'-vf',f'trim=start_frame={start}:end_frame={stop},setpts=PTS-STARTPTS','-frames:v',str(stop-start),
             '-fps_mode','passthrough','-pix_fmt','yuv420p','-f','rawvideo','-']
    data=subprocess.run(command,capture_output=True,check=True).stdout
    assert len(data)==n*(stop-start)
    return [data[i:i+n]for i in range(0,len(data),n)],list(map(str,command))
def md5(buf):return hashlib.md5(buf).hexdigest()
def delta(a,b,gain):
    return Image.fromarray(np.clip(np.abs(np.asarray(a,int)-np.asarray(b,int))*gain,0,255).astype('uint8'))
def edge(take):
    qa=take/'qa'
    size=read(take/'settings.json')['resolution']
    w,h=size
    sar=Fraction(16*h,9*w)
    keys=[]
    planes=[]
    recipe=[]
    for src,first in [(LAST,622),(take,1)]:
        mov=read(src/'movie.json')
        source=src/mov['mp4']
        assert sha(source)==mov['sha256'] and sha(src/'qa/decoded.json')==mov['decode_sha256']
        assert sha(src/'qa/capture.json')==mov['capture_sha256']
        track=read(src/'qa/decoded.json')
        samples,cmd=frames(source,first-1,first+14,mov['size'])
        recipe.append(dict(path=str(source.relative_to(BASE)),sha256=mov['sha256'],command=cmd))
        normalized=samples
        if mov['size']!=size:
            assert src==LAST and mov['size']==[1280,720]
            command=[*FFMPEG,'-s','1280x720','-pix_fmt','yuv420p','-r','30','-f','rawvideo','-i','-','-vf',
                      f'scale={w}:{h}:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709:in_range=tv:out_range=tv',
                      '-pix_fmt','yuv420p','-f','rawvideo','-']
            raw=subprocess.run(command,input=b''.join(samples),capture_output=True,check=True).stdout
            bytes_per_pixel=w*h*3//2
            assert len(raw)==bytes_per_pixel*15
            normalized=[raw[j:j+bytes_per_pixel]for j in range(0,len(raw),bytes_per_pixel)]
            recipe[-1]['rescale']=command
        for i,(b,c)in enumerate(zip(samples,normalized)):
            f=first+i
            assert md5(b)==track[f-1]['md5']
            keys.append(dict(scene=4 if src==LAST else 5,frame=f,G=2052+f-(636 if src==LAST else 0),hash=sha(src/f'frames/{f:04}.png'),
                        input_yuv=md5(b),normalized=md5(c)))
            planes.append(c)
    target=qa/'boundary.mp4'
    cmd=[*FFMPEG,'-s',f'{w}x{h}','-pix_fmt','yuv420p','-r','30','-f','rawvideo','-i','-',
         '-vf',f'setparams=range=tv:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709,setsar=ratio={sar.numerator}/{sar.denominator}:max=10000','-color_range','tv','-colorspace','bt709','-color_primaries','bt709',
         '-color_trc','iec61966-2-1','-c:v','libx264','-preset','medium','-crf','0','-movflags','+faststart',target]
    subprocess.run(cmd,input=b''.join(planes),check=True)
    rows=inspect_stream(target,qa,'edge',size,30)
    assert [k['G']for k in keys]==list(range(2038,2068))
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
    for i in (0,15):sheet(qa/f'edge_{1+i//15}.png','4から5　左上より再生順　境界クリップの復号',entries[i:i+15],3,(500,281))
    dump(qa/'edge.json',dict(input=recipe,command=list(map(str,cmd)),file=target.name,sha256=sha(target),frames=30,sar=str(sar),
              raw_yuv_exact_after_scale=True,source=sha(Path(FF)),rows=rows))
    print('EDGE',sha(target),rows[15]['difference'])
def camera(take):
    qa=take/'qa'
    h=read(LAST/'handoff.json')
    prior=h['samples']
    assert len(prior)==255 and h['global_last_frame']==G5
    fields=('global_time_s','camera_world','position_m','rotation_quaternion_wxyz','projection','lens_mm','fov_x_rad','fov_y_rad',
           'focus_m','fstop','exposure_ev','clip_m','velocity_world_m_s','angular_velocity_world_rad_s','lens_mm_s','fov_x_rad_s',
           'fov_y_rad_s','focus_m_s','fstop_s','exposure_ev_s')
    for a in prior:
        b=T[a['frame']-636]
        assert all(a[k]==b[k]for k in fields)
    old=read(LAST/'qa/handles.json')
    new=read(take/'outgoing.json')
    assert old['post']['rates']==h['actual_one_sided']
    assert new['post']['rates']==read(STILL/'outgoing.json')['post']['rates']
    assert not any(read(take/'shift.json')['max_eval_error'].values())
    travel05.guard(qa,T)
    travel05.route(qa,T)
    orbit(qa)
    for name in ['motion','boundaries']:
        assert sha(qa/f'{name}.json')==sha(MEASURE/f'qa/{name}.json'),name
    prev=read(LAST/'frames/0636.json')
    zero=read(take/'frames/0000.json')
    assert prev['channel']==zero['sea'] and prev['launch']==zero['assembly'] and prev['grain']==zero['G']==2052
    raw=image(take,0)
    scale=lambda prior:prior.resize(raw.size,Image.Resampling.LANCZOS)
    x=scale(image(LAST,636));z=image(LAST.parent/'preview01',636) if raw.size==(854,480) else x
    same=pair(raw,z)
    sheet(qa/'shared.png','共通露光　S4本番縮小、S4同解像度、S5のf0と収録先頭　差は絶対値',[
          ('S4 final F636',x),('S5 F0',raw),('x6',delta(x,raw,6)),('S4 matched F636',z),
          ('S5 F0',raw),('x16',delta(z,raw,16)),('S5 F1',image(take,1)),('S5 F2',image(take,2)),('S5 F3',image(take,3))],3,(510,287))
    dump(qa/'control.json',dict(handoff=sha(LAST/'handoff.json'),approved=sha(STILL/'qa/results.json'),match=pair(x,raw),same_size=same,
            previous=sha(LAST/'frames/0636.png'),same_size_reference=sha(LAST.parent/'preview01/frames/0636.png') if raw.size==(854,480)else sha(LAST/'frames/0636.png'),
            zero=sha(take/'frames/0000.png'),entry=slopes(old['post']),exit=slopes(new['post']),samples=len(prior),
            fields=fields,full_reference=sha(MEASURE/'trace.json'),grain=G5,assembly_identical=True,sea_identical=True,
            pose_error=read(qa/'poses.json')['max_error'],resolution=raw.size))
    print('CAMERA',same['luma']['mae'])
if __name__=='__main__':
    take=HERE/sys.argv[1]
    edge(take)
    camera(take)

