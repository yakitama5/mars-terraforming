"""通しの入力PTS、変換行列、表示比、ストリームと全パケットを照合する。"""
from timeline import *
from gates import approvals,book
from fractions import Fraction
import numpy as np
import shutil
import subprocess

FF=shutil.which('ffmpeg')
FP=shutil.which('ffprobe')
VIDEO=[FF,'-hide_banner','-nostdin','-xerror','-v','error']
COLOR=dict(color_range='tv',color_space='bt709',color_primaries='bt709',color_transfer='iec61966-2-1')
FLAGS=['-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1']
TIMESCALE=['-movie_timescale','48000','-video_track_timescale','15360']

def probe(path,*args):
    return json.loads(subprocess.check_output([FP,'-v','error','-of','json',*args,str(path)]))

def inspect(path,n=N,proxy=False,audio=False,deep=True):
    streams=probe(path,'-show_streams','-show_data_hash','sha256')['streams']
    assert [r['codec_type']for r in streams]==(['video','audio']if audio else ['video'])
    st=streams[0]
    w,h,sar=(854,480,'1280:1281') if proxy else (1280,720,'1:1')
    required=dict(codec_name='h264',codec_tag_string='avc1',width=w,height=h,profile='High',
                  display_aspect_ratio='16:9',sample_aspect_ratio=sar,pix_fmt='yuv420p',r_frame_rate='30/1',
                  avg_frame_rate='30/1',nb_frames=str(n),start_pts=0,time_base='1/15360',level=41 if proxy else 50,**COLOR)
    assert required.items()<=st.items(),{k:(v,st.get(k))for k,v in required.items() if st.get(k)!=v}
    assert st['duration_ts']==n*512
    if audio:
        a=streams[1]
        assert a['codec_name']=='aac'and int(a['sample_rate'])==SR and a['channels']==2
        assert a['start_pts']==0 and a['duration_ts']*Fraction(a['time_base'])==Fraction(n,FPS)
    packets=probe(path,'-select_streams','v:0','-show_entries','packet=dts,pts,size,duration,flags,pos,data_hash','-show_data_hash','sha256')['packets']
    assert len(packets)==n and 'K'in packets[0]['flags']
    assert sorted(p['pts']for p in packets)==list(range(0,n*512,512))
    assert all(p['duration']==512 and p['dts']==(i-2)*512 for i,p in enumerate(packets))
    decoded=[]
    if deep:
        keys='key_frame,pict_type,pts,width,height,pix_fmt,'+','.join(COLOR)
        decoded=probe(path,'-select_streams','v:0','-show_entries','frame='+keys)['frames']
        assert len(decoded)==n and decoded[0]['key_frame']==1
        for i,t in enumerate(decoded):
            assert t['pts']==i*512 and COLOR.items()<=t.items()and (t['width'],t['height'],t['pix_fmt'])==(w,h,'yuv420p')
    order=sorted(packets,key=lambda p:p['pts'])
    sizes=np.array([int(p['size'])for p in order])
    assert int(sizes.min())>0
    bits=np.convolve(sizes,np.ones(min(len(sizes),FPS)),mode='valid')*8
    payload=[p['data_hash']for p in order]
    fingerprint=hashlib.sha256(''.join(payload).encode('ascii')).hexdigest()
    return dict(streams=streams,packets=packets,decoded=decoded,peak_mbit=float(bits.max()/1e6),
                video_payload=fingerprint,sha256=sha(path),bytes=path.stat().st_size)

def convert(start,n,directory,proxy):
    w,h=(854,480)if proxy else(1280,720)
    filt=('scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,'
          'setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709,'
          f'setsar=ratio={16*h}/{9*w}:max=10000')
    return ['-framerate','30','-start_number',str(start),'-i',str(directory/'%04d.png'),
            '-frames:v',str(n),'-vf',filt,*FLAGS]

def render(directory,start,n,proxy,path):
    temp=path.with_name(path.stem+'.writing.mp4')
    # 元の粒子と細線が動く画でもコマ間で品質が脈動しにくい設定。
    params='keyint=120:scenecut=30:mbtree=0:ipratio=1.15:pbratio=1.08:aq-mode=3'
    cmd=[*VIDEO,'-y',*convert(start,n,directory,proxy),'-an','-c:v','libx264',
        '-preset','medium','-crf','10'if proxy else '8','-level:v','4.1'if proxy else'5.0',
        '-x264-params',params,'-maxrate','42M'if proxy else'144M','-bufsize','56M'if proxy else'165M',
        '-movflags','+faststart',*TIMESCALE,str(temp)]
    subprocess.run(cmd,check=True)
    summary=inspect(temp,n,proxy)
    if path.exists():assert sha(path)==summary['sha256']
    temp.replace(path)
    return dict(command=cmd,ffmpeg=subprocess.check_output([FF,'-version'],text=True).splitlines()[0],**summary)

def encode(stage,index):
    assert stage in ('B','C')
    root=book(stage,index)
    inputs=read(root/'print.json')
    assert approvals(stage)==inputs['approvals']and sha(root/'order.json')==inputs['order']
    for row in read(root/'order.json'):
        assert sha(root/f"plates/{row['G']:04}.png")==row['source']
    target=root/(SHORT if stage=='B'else SILENT.name)
    info=render(root/'plates',1,N,stage=='B',target)
    dump(root/'encoded.json',dict(print=sha(root/'print.json'),file=target,**info))
    print('VERIFIED',target,info['sha256'],info['peak_mbit'],flush=True)

if __name__=='__main__':encode(*sys.argv[1:])
