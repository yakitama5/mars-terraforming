"""担当区間だけの試写。左からV7と第2・3章の差分、音は同じGのV7効果音。"""
import argparse
from collections import deque
from fractions import Fraction
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import time

import cv2 as cv
import numpy as np

from audit import OUT, FIRST, LAST, SYNC, image
import develop
import daylight
import plates as p
import retread

FF = ['ffmpeg','-hide_banner','-nostdin','-loglevel','error','-filter_threads','1',
      '-filter_complex_threads','1']
N = LAST-FIRST+1
SOURCE = p.V7/'sound/master.wav'
CUT = f'atrim=start_sample={(FIRST-1)*1600}:end_sample={LAST*1600},asetpts=PTS-STARTPTS'


def input_frames(folder):
    return ['-threads','1','-framerate','30','-start_number',str(FIRST),
            '-i',str(folder/'%04d.png')]


def encode(filename,pair=True,reference=p.ORIG):
    filename.parent.mkdir(parents=True,exist_ok=True)
    target = filename.with_suffix('.writing.mov')
    inputs = input_frames(develop.PLATES)
    if pair:
        inputs += input_frames(reference/'plates')
        picture = f'[1:v]trim=end_frame={N},setpts=PTS-STARTPTS[ref];[ref][0:v]hstack=inputs=2:shortest=1,'
    else:
        picture = '[0:v]'
    picture += ('scale=in_range=full:out_color_matrix=bt709:out_range=limited,format=yuv420p,'
                'setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=limited[clip]')
    inputs += ['-i',str(SOURCE)]
    command = [*FF,'-y',*inputs,
               '-filter_complex',picture,'-map','[clip]','-map','2:a' if pair else '1:a',
               '-af',CUT,'-c:a','pcm_f32le','-c:v','libx264','-crf','10','-preset','fast','-threads','2',
               '-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709',
               '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
               '-g','1','-video_track_timescale','15360','-movflags','+faststart',str(target)]
    subprocess.run(command,check=True)
    target.replace(filename)


def probe(path,*fields):
    data = subprocess.check_output(['ffprobe','-v','error',*fields,'-of','json',str(path)])
    return json.loads(data)


def pcm(path,trim=False):
    args = ['-af',CUT] if trim else []
    return subprocess.check_output([*FF,'-i',str(path),'-map','0:a',*args,'-c:a','pcm_f32le','-f','f32le','-'])


def wave(data):
    samples = np.frombuffer(data,'<f4').reshape(-1,2)
    assert len(samples)==1600*N and np.isfinite(samples).all()
    panels,details = [],[]
    for g in [*SYNC,906,912,923,928,967,971,1038,1045,1048,1050,1083,1087,1117,1136,1143]:
        lo = (g-FIRST-5)*1600
        stereo = samples[lo:lo+10*1600]
        img = np.zeros((120,800,3),np.uint8)
        img[...] = (20,16,12)
        detail = img.copy()
        scale = 1./max(float(np.abs(stereo).max()),1.e-6)
        marks = stereo.reshape(800,20,2)
        x = 400
        for i in range(800):
            if i%80==0:
                img[:,i] = (76,75,71)
                detail[:,i] = (76,75,71)
            for channel,origin in enumerate((39,91)):
                peaks = marks[i,:,channel]
                top,bottom = np.max(peaks),np.min(peaks)
                for board,gain in ((img,1.),(detail,scale)):
                    high = origin-int(top*26.*gain)
                    low = origin-int(bottom*26.*gain)
                    board[high:low+1,i] = (148,213,220)
        img[:,x] = (41,138,245)
        detail[:,x] = (41,138,245)
        cv.putText(img,f'G{g}   sample {(g-1)*1600}',(6,14),0,.39,(220,226,226))
        cv.putText(detail,f'G{g}   sample {(g-1)*1600}   x{scale:.2f}',(6,14),0,.39,(220,226,226))
        panels.append(img)
        details.append(detail)
    image(OUT/'wave.png',np.vstack(panels))
    image(OUT/'wave_detail.png',np.vstack(details))
    return dict(samples=len(samples),channels=2,rate=48000,peak=float(np.abs(samples).max()),
                start=(FIRST-1)*1600,end_exclusive=LAST*1600,sha=hashlib.sha256(data).hexdigest())


def target(g,pair,reference=p.ORIG):
    # 8×8画素をまとめたBT.709の輝度像で、コマ数・時刻以外に絵の順番も検査する。
    def small(folder):
        bgr = cv.imread(str(folder/f'{g:04}.png'))
        tiny = cv.resize(bgr,(160,90),interpolation=cv.INTER_AREA)
        coeff = np.array([[.0722,.7152,.2126]],'f')
        return cv.transform(tiny.astype('f'),coeff)*(219./255.)+16.
    right = small(develop.PLATES)
    return np.hstack([small(reference/'plates'),right]) if pair else right


def inspect(filename,pair=True,reference=p.ORIG):
    info = probe(filename,'-show_streams')['streams']
    video = next(r for r in info if r['codec_type']=='video')
    sound = next(r for r in info if r['codec_type']=='audio')
    width = p.W*(2 if pair else 1)
    assert (video['width'],video['height'])==(width,p.H)
    assert Fraction(video['r_frame_rate'])==Fraction(video['avg_frame_rate'])==30
    assert all(video[k]=='bt709' for k in ('color_space','color_primaries','color_transfer'))
    assert sound['channels']==2 and int(sound['sample_rate'])==48000
    assert video['start_pts']==sound['start_pts']==0
    assert all(s['duration_ts']*Fraction(s['time_base'])==Fraction(N,30) for s in (video,sound))
    times = probe(filename,'-select_streams','v:0','-show_entries','frame=pts')['frames']
    assert len(times)==N
    assert all(t['pts']*Fraction(video['time_base'])==Fraction(i,30) for i,t in enumerate(times))
    before = pcm(SOURCE,True)
    after = pcm(filename)
    assert before==after
    audio = wave(before)
    unique = set()
    args = [*FF,'-threads','2','-i',str(filename),'-map','0:v','-pix_fmt','yuv420p','-f','rawvideo','-']
    stride = width*p.H*3//2
    alignment = []
    previous,here = None,target(FIRST,pair,reference)
    with subprocess.Popen(args,stdout=subprocess.PIPE) as movie:
        for g in range(FIRST,LAST+1):
            blob = movie.stdout.read(stride)
            assert len(blob)==stride
            unique.add(hashlib.sha256(blob).hexdigest())
            later = target(g+1,pair,reference) if g<LAST else None
            y = np.frombuffer(blob,dtype='u1',count=width*p.H).reshape(p.H,width)
            tiny = cv.resize(y.astype('f'),(width//8,90),interpolation=cv.INTER_AREA)
            # 左右のどちらかだけが1コマ先行・遅延していないか、それぞれ調べる。
            for x in range(0,width//8,160):
                def error(ref):
                    return float(np.abs(tiny[:,x:x+160]-ref[:,x:x+160]).mean())
                loss = min(error(ref) for ref in (previous,later) if ref is not None)
                alignment.append(dict(G=g,side=x//160,mae=error(here),neighbor=loss))
            previous,here = here,later
        assert not movie.stdout.read(1)
        assert movie.wait()==0
    assert len(unique)==N
    p.save(OUT/(filename.stem+'_match.json'),alignment)
    assert all(row['mae']<row['neighbor'] for row in alignment)
    worst = max(row['mae'] for row in alignment)
    gap = min(row['neighbor']-row['mae'] for row in alignment)
    return dict(mov=filename.name,mae_max=worst,gap_min=gap,checksum=p.sha(filename),first=FIRST,last=LAST,frames=N,
                distinct=len(unique),resolution=[width,p.H],fps=30,time_base=video['time_base'],
                color='BT.709',channels=audio,old_audio=p.sha(SOURCE),order=p.sha(p.OUT/'order.json'),
                reference=p.sha(reference/'order.json') if pair else None)


def movement(name,sides,first=retread.FIRST,last=retread.LAST):
    # 変更した区間の前後に6コマを足す。3コマの同一点と前後5コマの近傍で明滅を判定。
    paths = sys.path[:]
    sys.path.insert(0,str(p.BASE/'retake_v7/review'))
    try:
        import cadence
    finally:
        sys.path[:] = paths
    info = p.read(OUT/f'{name}.json')
    path = OUT/info['mov']
    assert info['checksum']==p.sha(path) and info['order']==p.sha(p.OUT/'order.json')
    assert info['resolution']==[2*p.W,p.H] and info['frames']==N
    lo,hi = first-6,last+6
    w,h = cadence.WIDTH,cadence.HEIGHT
    crop = f'trim=start_frame={lo-FIRST}:end_frame={hi-FIRST+1}'
    args = [*FF,'-threads','2','-i',str(path),'-map','0:v',
            '-vf',f'{crop},extractplanes=y,scale={2*w}:{h}:flags=area',
            '-fps_mode','passthrough','-f','rawvideo','-pix_fmt','gray','-']
    window = deque(maxlen=3)
    rows = {key:[] for key in sides.values()}
    with subprocess.Popen(args,stdout=subprocess.PIPE) as reader:
        for g in range(lo,hi+1):
            current = reader.stdout.read(2*w*h)
            assert len(current)==2*w*h
            window.append(np.frombuffer(current,'u1').reshape(h,2*w))
            if len(window)==3:
                for k,label in sides.items():
                    strip = [frame[:,k*w:(k+1)*w] for frame in window]
                    row = cadence.movement(g-1,*strip)
                    # 画面を横切った部分と画面全体の増光を区別。左上・右上・左下・右下の順。
                    tiles = strip[1].reshape(2,h//2,2,w//2)
                    row['quadrants'] = tiles.mean(axis=(1,3)).ravel().tolist()
                    rows[label].append(row)
        assert not reader.stdout.read(1) and reader.wait()==0
    result = {}
    for label,track in rows.items():
        notes = cadence.observations(track)
        assert notes['total']==hi-lo-1
        result[label] = dict(movie=info['checksum'],luma=track,observations=notes)
        print(label,notes['reliable'],'/',notes['total'],notes['pulses'],notes['review'])
    return result


def review_motion():
    match = p.read(OUT/'revision/report.json')
    assert p.read(OUT/'compare.json')['reference']==p.sha(p.ORIG/'order.json')
    assert p.read(OUT/'revision.json')['reference']==match['baseline']
    assert match['order']==p.sha(p.OUT/'order.json')
    data = movement('compare',{0:'V7'})
    data.update(movement('revision',{0:'RunA',1:'RunB'}))
    span = daylight.FIRST, daylight.LAST
    clouds = movement('compare',{0:'V7'},*span)
    clouds.update(movement('revision',{0:'RunA',1:'current'},*span))
    clouds['tracking'] = daylight.follow_cloud(decoded('revision',520,730))
    data['daylight'] = clouds
    p.save(OUT/'revision/motion.json',data)


def decoded(name,start,end):
    info = p.read(OUT/f'{name}.json')
    width,height = info['resolution']
    path = OUT/info['mov']
    assert p.sha(path)==info['checksum'] and info['order']==p.sha(p.OUT/'order.json')
    trim = f'trim=start_frame={start-FIRST}:end_frame={end+1-FIRST}'
    args = [*FF,'-threads','2','-i',str(path),'-map','0:v',
            '-vf',f'{trim},scale=in_color_matrix=bt709:in_range=limited:out_range=full,format=bgr24',
            '-fps_mode','passthrough','-pix_fmt','bgr24','-f','rawvideo','-']
    with subprocess.Popen(args,stdout=subprocess.PIPE) as reader:
        for g in range(start,end+1):
            slab = reader.stdout.read(width*height*3)
            assert len(slab)==width*height*3
            yield g,np.frombuffer(slab,'u1').reshape(height,width,3)
        assert not reader.stdout.read(1) and reader.wait()==0


def check_edges():
    # 原画で修正した月の上端と、G922 の左の空・右の毛を試写の復号後にも確認。
    import revision
    import rise
    receipts = p.read(p.OUT/'production.json')['rows']
    root = OUT/'revision'
    stats,tips = [],[]
    for g,frame in decoded('landscape',rise.START,rise.END):
        before = cv.imread(str(p.ORIG/f'plates/{g:04}.png'))
        original = cv.imread(str(develop.PLATES/f'{g:04}.png'))
        values = [before,original,frame]
        stats.append(revision.rim(g,values,receipts[g-FIRST]))
        if 1130<=g<=1135:
            tips.append(np.hstack([cv.resize(im[:22,934:1010],(380,110),interpolation=cv.INTER_NEAREST)
                                   for im in values]))
    image(root/'decoded_tip.png',np.vstack(tips))
    p.save(root/'decoded_tip.json',dict(columns=['V7','RunB','landscape.mov'],rim=stats))
    legs = []
    for _,frame in decoded('revision',918,925):
        a,b = np.hsplit(frame,2)
        crops = [im[454:687,45:302] for im in (a,b)]+[im[480:713,798:1046] for im in (a,b)]
        legs.append(np.hstack(crops))
    image(root/'decoded_legs.png',np.vstack(legs))
    # 中層雲の色と星の消え方。比較試写の左右を復号して原画と同じ点を測る。
    import day
    probes = []
    points = set(daylight.LEFT) | set(daylight.STARS)
    for g,frame in decoded('revision',min(points),max(points)):
        if g not in points:
            continue
        pair = np.hsplit(frame,2)
        if g in daylight.STARS:
            row = daylight.star(g,pair)
        else:
            with np.load(p.OUT/f'projection/{g:04}.npz',allow_pickle=False) as ground:
                sky = ground['tag']==0
            direct,shade = day.layers(day.render(g))[:2]
            row = daylight.inspect(g,pair,sky,direct,shade)
        probes.append(row)
    p.save(OUT/'daylight/decoded.json',dict(columns=['RunA','current'],probes=probes))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--single',action='store_true')
    options.add_argument('--baseline',type=Path,help='RunA を左側に置いて改訂箇所を確認する')
    options.add_argument('--movement',action='store_true',help='比較映像を2本とも書き出した後の動き検査')
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    if args.movement:
        review_motion()
        check_edges()
        raise SystemExit(0)
    reference = args.baseline or p.ORIG
    path = OUT/('revision.mov' if args.baseline else ('landscape.mov' if args.single else 'compare.mov'))
    start = time.monotonic()
    if not args.check:
        encode(path,not args.single,reference)
    record = inspect(path,not args.single,reference)
    record['seconds'] = time.monotonic()-start
    p.save(path.with_suffix('.json'),record)
    print(record)
