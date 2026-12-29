"""キーフレームをまたがない旧カットはビットストリームを複写。同じSPS/PPSで新しい原画と接続。"""
import hashlib
import json
import re
import shutil
import subprocess
from fractions import Fraction
import numpy as np
from printing import *

FF=shutil.which('ffmpeg')
FP=shutil.which('ffprobe')
BASELINE_HEADER='SHA256:6253a2b623a3c43660718bb3bbec96bd5cba89c28b5a5f3244697f13d61d4258'
VIDEO=[FF,'-hide_banner','-nostdin','-xerror','-v','error']
COLOR=dict(color_range='tv',color_space='bt709',color_primaries='bt709',color_transfer='iec61966-2-1')
FLAGS=['-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1']
TIMESCALE=['-movie_timescale','48000','-video_track_timescale','15360']
PREVIEW='Dear_Mars_480p30_mb_v5.mp4'


def output(args):
    return subprocess.check_output(args)


def probe(path,*args):
    return json.loads(output([FP,'-v','error','-of','json',*args,path]))


def inspect_video(path,n,proxy=False,with_audio=False,deep=True):
    streams=probe(path,'-show_streams','-show_data_hash','sha256')['streams']
    assert [r['codec_type']for r in streams]==(['video','audio']if with_audio else ['video'])
    stream=streams[0]
    w,h,sar=(854,480,'1280:1281') if proxy else (1280,720,'1:1')
    required=dict(codec_name='h264',codec_tag_string='avc1',width=w,height=h,profile='High',
                  display_aspect_ratio='16:9',sample_aspect_ratio=sar,pix_fmt='yuv420p',r_frame_rate='30/1',
                  avg_frame_rate='30/1',nb_frames=str(n),start_pts=0,**COLOR)
    assert required.items()<=stream.items(),{k:(v,stream.get(k))for k,v in required.items()if stream.get(k)!=v}
    if not proxy:assert stream['extradata_hash']==BASELINE_HEADER and stream['level']==50
    tb=Fraction(stream['time_base'])
    assert stream['duration_ts']*tb==Fraction(n,FPS)
    packets=probe(path,'-select_streams','v:0','-show_entries','packet=dts,pts,size,duration,flags,pos')['packets']
    dt=Fraction(1,FPS)/tb
    assert len(packets)==n and dt.denominator==1 and 'K'in packets[0]['flags']
    assert sorted(p['pts'] for p in packets)==list(range(0,n*int(dt),int(dt)))
    for i,p in enumerate(packets):
        assert p['duration']==dt and p['dts']==(i-2)*dt,(i,p)
    frames=[]
    if deep:
        frames=probe(path,'-select_streams','v:0','-show_entries','frame=key_frame,pict_type,pts,width,height,pix_fmt,'+','.join(COLOR))['frames']
        assert len(frames)==n and frames[0]['key_frame']==1
        for k,r in enumerate(frames):
            assert r['pts']==k*dt and COLOR.items()<=r.items() and (r['width'],r['height'],r['pix_fmt'])==(w,h,'yuv420p')
    return dict(streams=streams,packets=packets,frames=frames)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def slices(path,packets):
    """MP4の長さ接頭辞を構文通りたどり、エスケープや符号化順を変更せず比較。"""
    hashes=[]
    vcl=hashlib.sha256()
    video=hashlib.sha256()
    with path.open('rb') as source:
        for p in packets:
            source.seek(int(p['pos']))
            unit=source.read(int(p['size']))
            assert len(unit)==int(p['size'])
            video.update(unit)
            pos=0
            local=[]
            while pos<len(unit):
                size=int.from_bytes(unit[pos:pos+4],'big')
                pos+=4
                nal=unit[pos:pos+size]
                assert size==len(nal) and size>0
                pos+=size
                kind=nal[0]&31
                if kind in (1,5):
                    local.append(digest(nal))
                    assert ('K'in p['flags'])==(kind==5)
                    vcl.update(nal)
            assert pos==len(unit) and len(local)==1
            hashes.extend(local)
    return dict(vcl=vcl.hexdigest(),video=video.hexdigest(),slices=hashes)


def spans(rows):
    """旧版のIDRから次のIDR直前まで、全て無変更で連続する区間だけを選ぶ。"""
    ref=reference()
    split=[r['G']for r in ref if r['key']]+[len(ref)+1]
    candidates={int(r['old_G']):i for i,r in enumerate(rows) if not r['shoot'] and not r['emulsion']}
    use=[False]*len(rows)
    for a,b in zip(split,split[1:]):
        if a in candidates and all(candidates.get(g)==candidates[a]+g-a for g in range(a,b)):
            use[candidates[a]:candidates[a]+b-a]=[True]*(b-a)
    cut=[0]
    for i in range(1,len(use)):
        if (use[i]!=use[i-1] or
            (use[i] and rows[i]['old_G']!=rows[i-1]['old_G']+1) or
            (not use[i] and rows[i]['scene']!=rows[i-1]['scene'])):
            cut.append(i)
    cut.append(len(use))
    return [(i,j,int(rows[i]['old_G'])if use[i]else None)for i,j in zip(cut,cut[1:])]


def converted(folder,start,n,proxy):
    w,h=(854,480) if proxy else (1280,720)
    filt=f'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709,setsar=ratio={16*h}/{9*w}:max=10000'
    return ['-framerate','30','-start_number',str(start+1),'-i',str(folder/'plates/%04d.png'),
            '-frames:v',str(n),'-vf',filt,*FLAGS]


def compress(folder,start,n,s,proxy):
    args=converted(folder,start,n,proxy)+['-c:v','libx264','-preset','medium','-crf','10'if proxy else '8']
    if proxy:
        args+=['-level:v','4.1','-x264-params','keyint=150:scenecut=35']
    else:
        # PPS の初期QPを保持。紙の細線、粒状と金面は継続した符号量で保つ。
        factor={1:1.42,2:1.80,4:1.75,5:1.60,6:1.86,7:2.75}[s]
        style=('keyint=450:scenecut=0:mbtree=0:ipratio=1.0:pbratio=1.0:' if s in (5,6,7) else '')
        args+=['-level:v','5.0','-x264-params',f'{style}zones=0,{n-1},b={factor}']
    return args


def rates(packets):
    sizes=np.array([int(p['size']) for p in packets])
    assert len(sizes)>=FPS and int(sizes.min())>0
    budget=np.convolve(sizes,np.ones(FPS),mode='valid')*8/1e6
    q=peak=0.
    for size in sizes:
        q=int(size)*8+max(0.,q-168750000./FPS)
        peak=max(peak,q)
    return float(budget.max()),peak,int(sizes.max())


def master(stage,index):
    refs=before(stage)
    assert stage in ('B','C')
    proxy=stage=='B'
    folder=book(stage,index)
    rows=read(folder/'order.json')
    log=read(folder/'print.json')
    assert log['approvals']==refs and log['rows']==sha(folder/'order.json')
    assert log['film']==sha(SRC/'scene06/film.py') and log['clock']==sha(HERE/'clockwork.py')
    for r in rows:assert sha(folder/f"plates/{r['G']:04}.png")==r['source']
    original=inspect_video(ORIGINAL,sum(BEFORE),deep=False)
    old=slices(ORIGINAL,original['packets'])
    pieces=spans(rows) if not proxy else [(0,len(rows),None)]
    directory=folder/'parts'
    directory.mkdir(exist_ok=True)
    commands=[]
    units=[]
    names=[]
    for i,(a,b,reuse)in enumerate(pieces):
        n=b-a
        name=directory/f'{i:02}.mp4'
        tmp=directory/f'{i:02}.pending.mp4'
        if reuse:
            args=['-ss',f'{(reuse-1)/FPS:.9f}','-i',str(ORIGINAL),'-map','0:v','-frames:v',str(n),
                  '-c:v','copy','-map_metadata','-1','-avoid_negative_ts','disabled']
        else:
            args=compress(folder,a,n,rows[a]['scene'],proxy)
        cmd=[*VIDEO,'-y',*args,'-an',*TIMESCALE,'-movflags','+faststart',str(tmp)]
        print('組立',a+1,b,'旧G',reuse,flush=True)
        subprocess.run(cmd,check=True)
        piece=inspect_video(tmp,n,proxy,deep=False)
        att=slices(tmp,piece['packets'])
        if reuse:
            assert att['slices']==old['slices'][reuse-1:reuse-1+n]
            for r in rows[a:b]:
                r['copied']=True
                assert reference()[int(r['old_G'])-1]['source']==r['source']
        units.extend(att['slices'])
        commands.append(dict(start=a+1,end=b,original=reuse,command=cmd,vcl=att['vcl'],sha256=sha(tmp)))
        tmp.replace(name)
        names.append(f"file 'parts/{name.name}'\nduration {n/FPS:.9f}\n")
    listing=folder/'parts.txt'
    listing.write_text(''.join(names))
    tmp=folder/'assembly.pending.mp4'
    concat=[*VIDEO,'-y','-f','concat','-safe','0','-i',str(listing),'-map','0:v','-c:v','copy','-an',*TIMESCALE,
            '-movflags','+faststart',str(tmp)]
    subprocess.run(concat,check=True)
    report=inspect_video(tmp,len(rows),proxy)
    att=slices(tmp,report['packets'])
    assert att['slices']==units
    budget,peak,largest=rates(report['packets'])
    if not proxy:assert peak<168750000 and largest<3774873
    for r,pic in zip(rows,report['frames'],strict=True):
        r.update(key=bool(pic['key_frame']),kind=pic['pict_type'],pts=pic['pts'])
    movie=folder/(PREVIEW if proxy else SILENT.name)
    tmp.replace(movie)
    save(folder/'encoded.json',rows)
    info=dict(ffmpeg=sha(FF),ffprobe=sha(FP),script=sha(Path(__file__)),approvals=refs,
          source=sha(folder/'order.json'),movie=movie.name,sha256=sha(movie),
          copied=sum(r.get('copied',False)for r in rows),max_second_Mbps=budget,
          buffer_Mbit=peak/1e6,parts=commands,concat=concat,**report,**att)
    save(folder/'stream.json',info)
    print('H264',info['movie'],len(rows),info['copied'],round(info['max_second_Mbps'],3),info['sha256'])


if __name__=='__main__':
    master(*sys.argv[1:])
