"""試写と原画、前作の同じ解像度との接続、旧版との比較映像。表示時刻は全て30fpsの連番。"""
from sheets import *
from score import digest
from rushes import luma
import subprocess,re
sys.path.insert(0,str(HERE.parent))
from movie import FF,FFMPEG
from fractions import Fraction


def decode(take):
    info=read(take/'movie.json')
    assert info['count']==info['unique']==END and info['fps']==30
    source=take/info['mp4']
    assert digest(source)==info['sha256']
    output=take/'decoded'
    output.mkdir(exist_ok=True)
    tracks=read(take/'qa/decoded.json')
    assert digest(take/'qa/decoded.json')==info['decode_sha256']
    cmd=[*FFMPEG,'-i',source,'-fps_mode','passthrough','-pix_fmt','rgb24','-start_number','0',
         '-compression_level','1',output/'%04d.png']
    subprocess.run(cmd,check=True)
    assert len(list(output.glob('*.png')))==END
    for i,t in enumerate(tracks):
        assert t['frame']==i+1 and t['decoded']==i and abs(t['time_s']-i/30)<1e-10
        assert hashlib.sha256(image(output,i).tobytes()).hexdigest()==t['rgb_sha256'],i
    save(take/'qa/extraction.json',dict(frames=END,hash_equal=True,command=list(map(str,cmd))))
    print('DECODED',len(tracks),flush=True)


def play(path,frames,count,wide=False):
    iterator=iter(frames)
    first=next(iterator)
    w,h=first.size
    aspect=Fraction(16*h,9*w) if wide else Fraction(1)
    cmd=[*FFMPEG,'-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-framerate','30','-i','-',
         '-vf',f'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=ratio={aspect.numerator}/{aspect.denominator}:max=10000',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1',
         '-c:v','libx264','-preset','medium','-crf','8','-movflags','+faststart',path]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        proc.stdin.write(first.tobytes())
        for im in iterator:
            assert im.size==first.size and im.mode=='RGB'
            proc.stdin.write(im.tobytes())
    assert proc.returncode==0
    data=subprocess.run([*FFMPEG,'-i',path,'-fps_mode','passthrough','-f','framemd5','-'],capture_output=True,text=True,check=True)
    rows=[r.split(',')for r in data.stdout.splitlines() if r and r[0]!='#']
    assert len(rows)==count and all(int(r[2])==k and int(r[3])==1 for k,r in enumerate(rows))
    assert '#tb 0: 1/30' in data.stdout
    assert len(set(r[-1]for r in rows))==count
    print('PLAY',path.name,count,flush=True)
    return dict(sha256=digest(path),frames=count,unique=count,fps=30,sar=str(aspect),size=[w,h])


def captured(take,f,decoded=True):
    return image(take/('decoded' if decoded else 'frames'),f-int(decoded))


def previous(take):
    return S1.parent/'preview01' if take.name.startswith('preview') else S1


def joined(take,decoded=True):
    source=previous(take)
    earlier=read(source/'movie.json')
    assert 'match' in read(S1/'handoff.json')['transition']
    assert earlier['count']==360 and earlier['fps']==30
    assert digest(source/earlier['mp4'])==earlier['sha256']
    assert digest(source/'qa/decoded.json')==earlier['decode_sha256']
    assert digest(source/'qa/capture.json')==earlier['capture_sha256']
    old_frames=read(source/'qa/decoded.json')
    old_capture=read(source/'qa/capture.json')
    assert old_capture['camera']==digest(source/'camera.json')
    w,h=read(take/'settings.json')['size']
    assert earlier['size']==[w,h]
    frames=[]
    for i in range(346,361):
        prior=captured(source,i,decoded)
        assert prior.size==(w,h)
        assert digest(source/f'frames/{i:04}.png')==old_capture['frames'][i-1]['sha256']
        if decoded:assert hashlib.sha256(prior.tobytes()).hexdigest()==old_frames[i-1]['rgb_sha256']
        frames.append(prior)
    frames.extend(captured(take,i,decoded)for i in range(1,16))
    return frames


def boundary(take,shared=None):
    # 水平倍率は表示サイズだけを揃え、露出や速度の補正を加えない。差分はカットの両側で別々に取る。
    qa=take/'qa'
    qa.mkdir(exist_ok=True)
    outgoing=[r for r in read(S1/'handoff.json')['samples'] if -15.25<=r['relative_frame']<=.25]
    incoming=[r for r in read(take/'camera.json')['rows']if -.25<=r['frame']<=15.25]
    if shared is not None:
        incoming=[r for r in read(shared/'match.json')['samples']if -.25<=r['frame']<=15.25]
    source=previous(take)
    assert digest(source/'camera.json')==digest(S1/'camera.json')
    measured=[r for r in read(source/'camera.json')['rows']if 345<=r['frame']<=360]
    calibrated={r['frame']:r for r in outgoing}
    incoming_by_frame={r['frame']:r for r in incoming}
    assert len(measured)==31
    fields=['camera_world','position_m','lens_mm','focus_m','fstop','shutter_frames','exposure_ev','fps']
    rate_error=[]
    for r in measured:
        dense=calibrated[r['frame']]
        for k in fields:assert r[k]==dense[k],(k,r['frame'])
        rate_error.append(float(np.linalg.norm(np.subtract(r['angular_velocity_world_rad_s'],dense['angular_velocity_world_rad_s']))))
    sequence=take.name.startswith(('preview','final'))
    selected=range(1,16) if sequence else [1]
    for f in selected:
        shot=read(take/('frames' if sequence else 'keys')/f'{f:04}.json')['camera']
        for k in fields:assert shot[k]==incoming_by_frame[f][k],(k,f)
    save(qa/'edge_calibration.json',dict(source=str(source.relative_to(HOME)),movie=read(source/'movie.json'),transition='match_cut',
         camera_sha256=digest(source/'camera.json'),dense_reference_sha256=digest(S1/'handoff.json'),incoming_reference_sha256=digest(shared/'match.json') if shared else None,
         exact=fields,head_count=len(selected),tail_count=len(measured),tail_spacing_f=.5,max_angular_difference_rad_s=max(rate_error),
         description='S1 試写と本番のカメラ記録はファイル単位で一致。0.5fの実測と照合した引継ぎ曲線と、S2の冒頭に照合した共有時刻の曲線を0.125fで評価。火星の画面座標は1280×720換算。'))
    sides=[]
    for side,frames in enumerate((outgoing,incoming)):
        t=np.array([r['frame']for r in frames])-(0 if side else 360)
        assert np.all(np.diff(t)==.125)
        get=lambda k:np.array([r[k]for r in frames])
        p=get('position_m')
        v=get('velocity_world_m_s')
        w=np.degrees(get('angular_velocity_world_rad_s'))
        rows=dict(t=t.tolist(),p=p.tolist(),v=v.tolist(),a=np.gradient(v,t/30,axis=0,edge_order=2).tolist(),
                  w=w.tolist(),alpha=np.gradient(w,t/30,axis=0,edge_order=2).tolist(),
                  lens=get('lens_mm').tolist(),field=np.degrees(np.stack([get('fov_x_rad'),get('fov_y_rad')],axis=1)).tolist(),
                  field_rate=np.degrees(np.stack([get('fov_x_rad_s'),get('fov_y_rad_s')],axis=1)).tolist(),
                  focus=get('focus_m').tolist(),exposure=get('exposure_ev').tolist())
        if shared is not None:
            subject=get('mars_center_px')
            rows['mars']=subject.tolist()
            rows['screen']=np.gradient(subject,t/30,axis=0,edge_order=2).tolist()
        sides.append(rows)
    save(qa/'edge.json',dict(relative_frames='0 = G360 / S2 evaluation F0. S1 and S2 have independent derivatives.',outgoing=sides[0],incoming=sides[1]))
    names=[('p','位置 m'),('v','速度 m/s'),('a','加速度 m/s²'),('w','角速度 °/s'),('alpha','角加速度 °/s²'),
           ('field','画角 °'),('field_rate','画角変化 °/s'),('focus','合焦距離 m'),('exposure','露出 EV')]
    if shared is not None:names.extend([('mars','火星中心 px'),('screen','火星中心の画面速度 px/s')])
    chart=Image.new('RGB',(1630,76+len(names)*193),BG)
    d=ImageDraw.Draw(chart)
    d.text((22,12),source.name+' → '+take.name+'　G360 マッチカット。両側を独立に微分。0.125f刻み、帯は露光0.5f。',font=JP,fill=WHITE)
    d.text((21,47),'S1   F345〜360　　　　検査専用 F0 → 原画 F1〜15　　　　縦軸は境界の両側で共通',font=JP,fill=WHITE)
    for i,text in enumerate(['X / FOV-x','Y / FOV-y','Z','norm']):
        d.text((890+i*165,49),text,font=FONT,fill=AX[i])
    for j,(k,title) in enumerate(names):
        entries=[]
        for i,rows in enumerate(sides):
            arr=np.asarray(rows[k])
            if arr.ndim==1:arr=arr[:,None]
            if arr.shape[1]==3:arr=np.c_[arr,np.linalg.norm(arr,axis=1)]
            t=np.array(rows['t'])
            pick=(t>=0)&(t<=15)if i else (t<=0)&(t>=-15)
            entries.append((t[pick],arr[pick]))
        combined=np.vstack([a for t,a in entries])
        lo,hi=np.min(combined),np.max(combined)
        if hi-lo<1e-6:lo-=.01;hi+=.01
        y=j*193+107
        d.text((15,y-27),title,font=JP,fill=WHITE)
        d.rectangle((132,y,1602,y+134),fill=INK)
        for q in range(-15,16):
            x=867+49*q
            d.rectangle((max(x-12,132),y,min(x+12,1602),y+134),fill='#243549')
        for n,val in enumerate([hi,(hi+lo)*.5,lo]):
            d.text((12,y-9+n*67),f'{val:10.6g}',font=FONT,fill=WHITE)
            d.line((132,y+n*67,1602,y+n*67),fill='#394959')
        for q in range(-15,16,3):
            x=867+49*q
            d.line((x,y,x,y+134),fill='#ffca63'if q==0 else'#324354')
            d.text((x-27,y+138),f'F{360+q}' if q<0 else ('T / F0' if not q else f'F{q}'),font=SMALL,fill=WHITE)
        for t,arr in entries:
            for j0,a in enumerate(arr.T):
                d.line(list(zip(867+49*t,y+133-132*(a-lo)/(hi-lo))),fill=AX[j0],width=3)
    chart.save(qa/'edge.png')


def visual_edge(take,decoded):
    qa=take/'qa'
    name='decoded'if decoded else'source'
    frames=joined(take,decoded)
    rows=[]
    prior=None
    for n,im in enumerate(frames):
        im=im.resize((1280,720),Image.Resampling.LANCZOS)
        y=luma(im)
        rgb=np.asarray(im,dtype='f')
        patch=rgb[235:359,328:938]
        mask=(patch[...,2]>140)&(patch[...,0]>186)&(patch[...,1]>170)&(abs(patch[...,0]-patch[...,2])<60)
        yy,xx=np.where(mask)
        arc=[]
        for i,r in enumerate(rgb[34:599]):
            idx=np.flatnonzero((r[:,0]>66)&(r[:,0]>r[:,2]+15))
            idx=idx[(idx>651)&(idx<992)]
            if len(idx):arc.append([idx.max(),i+34])
        arc=np.array(arc)
        z=np.linalg.lstsq(np.c_[2*arc,np.ones(len(arc))],(arc*arc).sum(axis=1),rcond=None)[0]
        diameter=np.sqrt(z[2]+z[:2]@z[:2])*2
        rows.append(dict(global_frame=346+n,pts_s=(345+n)/30,center=z[:2].tolist(),diameter_px=diameter,
                     title_xyxy=[int(xx.min()+328),int(yy.min()+235),int(xx.max()+328),int(yy.max()+235)],
                     title_y=float(y[235:359,328:938][mask].mean()),sky_y=float(np.r_[y[:,:248],y[:,-248:]].mean()),
                     y=float(y.mean()),delta_y=None if prior is None else float(abs(y-prior).mean())))
        prior=y
    a,b=rows[14:16]
    print('BOUNDARY',name,b['delta_y'],a['diameter_px'],b['diameter_px'],a['title_xyxy'],b['title_xyxy'],flush=True)
    save(qa/f'edge_{name}.json',dict(normalized=[1280,720],frames=rows))
    montage(qa/f'edge_{name}.png',previous(take).name+' 末尾15枚 → '+take.name+' 冒頭15枚 ／ '+name,
            [(f'G{346+n}    F{346+n if n<15 else n-14}',im)for n,im in enumerate(frames)],420,236,5)
    return frames


if __name__=='__main__':
    take=OUT/sys.argv[1]
    boundary(take,OUT/sys.argv[2] if len(sys.argv)>2 and sys.argv[2].startswith('shared') else None)
    visual_edge(take,False)
    if 'source' not in sys.argv:
        decode(take)
        clip=play(take/'qa/edge.mp4',visual_edge(take,True),30,True)
        save(take/'qa/edge_movie.json',clip)
