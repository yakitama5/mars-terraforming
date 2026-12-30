"""工房18.3秒の同時刻・同一動作を上映用PCMで確認する。原盤用の書き出しは統括側。"""
import hashlib
import json
from subprocess import check_output, run
import sys
import numpy as np

sys.dont_write_bytecode = True
from library8 import OUT, NEGATIVE, SEVEN, FIRST, LAST, load, sha, write
from reel8 import check, clock8
from closing8 import STAY, BEGIN, END


def sync(path, audio, a, b, *, full=False):
    """試写用 AAC を復号し、原音とのずれを両チャンネルと各秒の相関で測る。"""
    def samples(source, *args):
        raw = check_output(['ffmpeg','-v','error','-xerror','-i',str(source),'-map','0:a:0',
                            *args,'-f','f32le','-'])
        x = np.frombuffer(raw,dtype='<f4').reshape(-1,2).astype(np.float64)
        assert len(x)==b-a and np.isfinite(x).all()
        return x

    segment = ['-af',f'atrim=start_sample={a}:end_sample={b}']
    source = samples(audio,*segment)
    output = samples(path,*(segment if full else ()))
    score = []
    for i in range(0,len(source),48000):
        left,right = source[i:i+48000],output[i:i+48000]
        n = 2*len(left)
        cross = np.fft.rfft(left,n,axis=0).conj()*np.fft.rfft(right,n,axis=0)
        peaks = np.fft.irfft(cross,n,axis=0)
        shifts = (peaks.argmax(axis=0)+n//2)%n-n//2
        rho = peaks[0]/np.sqrt((left**2).sum(axis=0)*(right**2).sum(axis=0))
        assert np.max(abs(shifts))<=1 and rho.min()>.97,(i,shifts,rho)
        score.append(dict(first_sample=a+i,lag=shifts.tolist(),correlation=rho.tolist()))
    return dict(samples=len(output),peak=float(np.max(abs(output))),windows=score)


def decoded(path, paths, *, full=False, chapter=None):
    """上映用に復号した絵の左右を原画と前後のコマへ戻し、同じ動作に対応するか調べる。"""
    import cv2
    from subprocess import Popen, PIPE
    from library8 import ASSETS, ref
    from pencil8 import line, darkening
    from tube8 import locations, heights

    room = load(ASSETS/'v4_retake_assets/scene04/stage01/room.json')
    paper = load(OUT/'visibility/labels.json')['labels'].index('paper')
    measure = chapter is not None and any(r['take']==STAY for r in chapter)

    def source(folder, g):
        # 映像と同じBT.709の輝度で比較。全範囲の原画はY成分の復号時にも全範囲へ戻す。
        pic = cv2.imread(str(folder/f'{g:04}.png'))
        return cv2.transform(pic,np.array([[.0722,.7152,.2126]],'f'))

    segment = f'trim=start_frame={FIRST-1}:end_frame={LAST},' if full else ''
    args = ['ffmpeg','-nostdin','-v','error','-xerror','-i',str(path),'-map','0:v:0',
            '-fps_mode','passthrough','-vf',segment+'scale=in_range=tv:out_range=full,format=gray',
            '-f','rawvideo','-']
    width = 1280*len(paths)
    rows = [[] for _ in paths]
    with Popen(args,stdout=PIPE) as proc:
        stills = [{} for _ in paths]
        for g in range(FIRST,LAST+1):
            frame = np.frombuffer(proc.stdout.read(width*720),'u1').reshape(720,width)
            f = g+1-FIRST
            lines = None
            if measure and BEGIN<=f<=END:
                shot = chapter[f-1]
                assert shot['G']==g
                row = load(OUT/shot['take']/f'frames/{f:04}.json')
                lines,_ = locations(f,row)
            for i,folder in enumerate(paths):
                cache = stills[i]
                cache.pop(g-2,None)
                if g==FIRST:
                    cache[g] = source(folder,g)
                if g<LAST:
                    cache[g+1] = source(folder,g+1)
                actual = frame[:,i*1280:(i+1)*1280]
                match = {k:float(cv2.absdiff(actual,y).mean()) for k,y in cache.items()}
                rest = min(v for k,v in match.items() if k!=g)
                entry = dict(G=g,error=match[g],margin=rest-match[g])
                if lines is not None:
                    # BT.709の輝度にそろえ、圧縮の前後で同じ環と支柱を測る。
                    entry['wire'] = {key:heights(cv2.cvtColor(y,cv2.COLOR_GRAY2BGR),lines)
                                     for key,y in (('print',cache[g]),('decode',actual))}
                if 318<=f<=344:
                    base = load(ref(f)/f'frames/{f:04}.json')
                    uv,along = line(base['camera'],base['graphite']['millimetres'],room)
                    # 色差の間引きを含む最終ファイルの輝度成分で、筆圧の抜ける終端を追う。
                    frames = {'print':cache[g],'decode':actual}
                    grey = {k:cv2.cvtColor(y,cv2.COLOR_GRAY2BGR) for k,y in frames.items()}
                    entry['pencil'] = darkening(f,grey,uv,along,paper)
                rows[i].append(entry)
        assert proc.stdout.read(1)==b'' and proc.wait()==0
    return rows


def probe(path):
    raw = check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)])
    streams = json.loads(raw)['streams']
    v,a = streams
    assert v['r_frame_rate']==v['avg_frame_rate']=='30/1'
    assert (v['width'],v['height']) in ((1280,720),(2560,720))
    count = LAST+1-FIRST
    assert int(v['nb_frames'])==count and int(v['duration_ts'])==count*512
    assert v['time_base']=='1/15360' and v['color_space']=='bt709'
    assert v['color_range']=='tv' and v['color_primaries']=='bt709'
    assert v['color_transfer']=='iec61966-2-1'
    assert a['time_base']=='1/48000' and int(a['duration_ts'])==count*1600
    assert int(a['sample_rate'])==48000 and int(a['channels'])==2
    clock = check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
                          'frame=pts,duration','-of','json',str(path)])
    times = json.loads(clock)['frames']
    assert [(t['pts'],t['duration']) for t in times]==[(i*512,512) for i in range(count)]
    raw = check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:v:0',
                        '-fps_mode','passthrough','-f','framemd5','-']).decode()
    frames = [l.split(',') for l in raw.splitlines() if not l.startswith('#')]
    assert len(frames)==count and len({f[-1] for f in frames})==count
    assert [int(f[2]) for f in frames]==list(range(count))
    return dict(count=count,unique=count,dimensions=[v['width'],v['height']],
                audio_samples=int(a['duration_ts']),clock=v['time_base'],duration=v['duration'],
                decoded=hashlib.sha256(raw.encode()).hexdigest(),movie=sha(path))


def export(mode):
    assert mode in ('v7','v8','pair')
    root = OUT/'screen'
    root.mkdir(exist_ok=True)
    selected = OUT/'plates'
    old = mode=='v7'
    chapter = None if old else check(OUT)
    audio = (SEVEN if old else OUT.parent)/'sound/master.wav'
    if not old:
        description = load(audio.parent/'mix.json')
        assert description['master_sha']==sha(audio)
        calls = [item['G'] for item in description['word_clock'] if FIRST<=item['G']<=LAST]
        assert calls==list(clock8.CALLS[:3])
    paths = dict(v7=[NEGATIVE],v8=[selected],pair=[NEGATIVE,selected])[mode]
    cmd = ['ffmpeg','-nostdin','-y','-v','error']
    for folder in paths:
        cmd += ['-framerate','30','-start_number',str(FIRST),'-i',str(folder/'%04d.png')]
    cmd += ['-i',str(audio)]
    a,b = map(clock8.sample,(FIRST,LAST+1))
    count = LAST+1-FIRST
    graph = '[0:v][1:v]hstack=inputs=2:shortest=1,' if mode=='pair' else '[0:v]'
    graph += (f'trim=end_frame={count},scale=iw:ih:out_color_matrix=bt709:out_range=tv,'
              'format=yuv420p,setparams=range=limited:color_primaries=bt709:'
              'color_trc=iec61966-2-1:colorspace=bt709,setpts=PTS-STARTPTS[out];'
              f'[{len(paths)}:a]atrim=start_sample={a}:end_sample={b},asetpts=PTS-STARTPTS[mix]')
    path = root/f'{mode}.mp4'
    cmd += ['-filter_complex',graph,'-map','[out]','-map','[mix]','-threads','4',
            '-c:v','libx264','-preset','fast','-crf','15','-color_range','tv','-colorspace','bt709',
            '-color_primaries','bt709','-color_trc','iec61966-2-1','-c:a','aac','-b:a','320k',
            '-movie_timescale','48000','-video_track_timescale','15360','-movflags','+faststart',str(path)]
    run(cmd,check=True)
    report = probe(path)
    report.update(audio=sha(audio),start_sample=a,end_sample=b,sync=sync(path,audio,a,b))
    report['step_ticks'] = 512
    report['pictures'] = decoded(path,paths,chapter=chapter)
    write(path.with_suffix('.json'),report)
    for rows in report['pictures']:
        assert min(t['margin'] for t in rows)>0, min(rows,key=lambda t:t['margin'])
    print('VERIFIED',mode,report['count'],report['audio_samples'],report['movie'],flush=True)


def assembly(take, movie, index):
    """外装が閉じる前後の等倍比較。周回中のV7は新しい速さに対応する機構の時刻へ戻す。"""
    import cv2
    from library8 import BASE
    from review8 import original, caption
    from measure8 import luma
    from tube8 import locations, heights
    cards,rows = [],[]
    previous = None
    for g in range(LAST-3,LAST+13):
        entry = index[g-1]
        old = entry['v7']
        file = movie/f'plates/{g:04}.png'
        assert g==entry['G'] and sha(file)==entry['source']
        now = cv2.imread(str(file))
        pair = original(old),now
        cards.append(np.hstack([caption(pic[311:684,541:739],label)
                      for pic,label in zip(pair,(f'V7  G{old}',f'{take}  G{g}'))]))
        data = dict(G=g,v7=old,source=entry['source'])
        if previous is not None:
            data['step'] = float(cv2.absdiff(previous,luma(now)).mean())
        previous = luma(now)
        if g<=LAST:
            f = entry['F']
            shot = load(OUT/STAY/f'frames/{f:04}.json')
        else:
            f = g
            capture = entry['capture']
            path = BASE/capture['input']
            shot = load(path.with_suffix('.json'))
            assert shot['sha256']==capture['sha'] and shot['cut8']==capture['clock']
            assert old==LAST+shot['cut8']['mechanical']
        # 4枚目からは外板が下段を遮るので投影値を明暗差の判定に使わない。
        if g<=LAST+3:
            lines,_ = locations(f,shot)
            data['wire'] = heights(now,lines)
        rows.append(data)
    atlas = np.vstack([np.hstack(cards[i:i+4]) for i in range(0,len(cards),4)])
    path = OUT/'screen'/f'assembly_{take}.png'
    assert cv2.imwrite(str(path),atlas)
    return dict(sheet=sha(path),rows=rows)


def master(take):
    """統括側の音入り本編と採用原画を再照合し、章の両端を4コマずつ比較する。"""
    import cv2
    from review8 import original, caption
    from measure8 import luma
    assert take.isidentifier()
    movie = OUT.parent/'prints'/take
    path = movie/'Dear_Mars_720p30_mb_v8_sfx.mp4'
    master_audio = OUT.parent/'sound/master.wav'
    assert sha(master_audio)==load(master_audio.parent/'mix.json')['master_sha']
    chapter = check(OUT)
    records = load(movie/'order.json')
    assert len(records)==clock8.N
    for item in chapter:
        g = item['G']
        full = records[g-1]
        assert full['G']==g and full['scene']==4
        assert full['sample']==clock8.sample(g) and full['PTS']==(g-1)*512
        assert full['capture']['sha']==item['source'] and full['from_sha']==item['from_sha']
        plate = movie/f'plates/{g:04}.png'
        assert sha(plate)==full['source']
        if item['source']!=full['source']:
            assert np.array_equal(cv2.imread(str(plate)),cv2.imread(str(OUT/'plates'/plate.name)))
    borders = []
    for start in (FIRST,LAST+1):
        past = None
        views = []
        for g in range(start-4,start+4):
            file = movie/f'plates/{g:04}.png'
            assert sha(file)==records[g-1]['source']
            pair = (original(g),cv2.imread(str(file)))
            if past is not None:
                levels = [float(cv2.absdiff(luma(a),luma(b)).mean()) for a,b in zip(pair,past)]
                borders.append(dict(G=g,step=levels,source=sha(file)))
            past = pair
            views.append(np.vstack([caption(cv2.resize(im,(320,180),interpolation=cv2.INTER_AREA),
                          f'{name} G{g}') for name,im in zip(('V7','V8'),pair)]))
        board = np.vstack([np.hstack(views[:4]),np.hstack(views[4:])])
        assert cv2.imwrite(str(OUT/f'cross_{start}.png'),board)
    a,b = map(clock8.sample,(FIRST,LAST+1))
    frames, = decoded(path,[OUT/'plates'],full=True,chapter=chapter)
    assert len(frames)==len(chapter) and min(t['margin'] for t in frames)>0
    report = dict(master=take,movie=sha(path),audio=sha(master_audio),borders=borders,
                  pictures=frames,sync=sync(path,master_audio,a,b,full=True))
    if any(r['take']==STAY for r in chapter):
        report['assembly'] = assembly(take,movie,records)
    write(OUT/'screen'/f'chapter_{take}.json',report)
    print('VERIFIED 本編の第4章',take,len(frames),report['sync']['samples'],flush=True)


if __name__=='__main__':
    if sys.argv[1]=='master':
        master(sys.argv[2])
    else:
        export(sys.argv[1])
