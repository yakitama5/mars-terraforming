"""二本を別々に再生して生じるずれを避ける。比較用だけ左右を一つの映像に格納。"""
from readout import *
from fractions import Fraction
import os
import contextlib

MEDIA=MASTER/'media'
CROSS=MEDIA/'comparison.mp4'
PRIOR=MEDIA/ORIGINAL.name
WIDTH=1280
HEIGHT=720


def bind(source,link):
    link.parent.mkdir(parents=True,exist_ok=True)
    if not link.exists():os.link(source,link)
    assert sha(link)==sha(source)
    return link


def planes(data):
    return np.frombuffer(data,dtype='uint8').reshape(HEIGHT*3//2,WIDTH)


def stack(raw,old):
    out=np.empty((HEIGHT*3//2,WIDTH*2),dtype='uint8')
    for j,data in enumerate((old,raw)):
        slab=planes(data)
        out[:HEIGHT,j*WIDTH:(j+1)*WIDTH]=slab[:HEIGHT]
        # 4:2:0 の U,V はYの半分の行幅で独立して結合。
        out[HEIGHT:].reshape(-1,WIDTH)[:,j*WIDTH//2:(j+1)*WIDTH//2]=slab[HEIGHT:].reshape(-1,WIDTH//2)
    return out.tobytes()


def paired(rows):
    pos=0
    previous_k=0
    with contextlib.closing(blocks(ORIGINAL,'yuv420p',WIDTH,HEIGHT,sum(BEFORE)))as v4, \
         contextlib.closing(blocks(SILENT,'yuv420p',WIDTH,HEIGHT,len(rows)))as v5:
        for row,data in zip(rows,v5,strict=True):
            g=row['G']
            k=round(row['old_G'])
            assert k>previous_k and row['k']==g-1
            while pos<k:
                buf=next(v4)
                pos+=1
            assert reference()[pos-1]['yuv_sha256']==digest(buf) and row['yuv_sha256']==digest(data)
            previous_k=k
            yield g,k,buf,data
        assert pos==sum(BEFORE) and next(v4,None) is None


def encode(rows):
    stage=CROSS.with_suffix('.pending.mp4')
    # パイプで渡すYUVにはコンテナ側の色指定がない。値を変換せず、各フレームに復号元と同じ属性を戻す。
    signal='setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709,setsar=1'
    cmd=[*VIDEO,'-y','-f','rawvideo','-pixel_format','yuv420p','-video_size','2560x720','-framerate','30',
         '-i','-','-i',str(SOUND),'-map','0:v:0','-map','1:a:0','-map_metadata','-1','-c:v','libx264',
         '-preset','medium','-crf','10','-pix_fmt','yuv420p','-g','45','-threads','10','-level:v','5.1',
         '-vf',signal,*FLAGS,'-c:a','copy',*TIMESCALE,'-movflags','+faststart',str(stage)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE)as proc:
        try:
            for g,k,a,b in paired(rows):
                proc.stdin.write(stack(b,a))
                if g%300==0:print('左右の比較',g,k,flush=True)
            proc.stdin.close()
            assert proc.wait()==0
        finally:
            if proc.poll() is None:proc.kill()
    return stage,cmd


def audio_packets(movie):
    packets=probe(movie,'-select_streams','a:0','-show_packets','-show_data_hash','sha256')['packets']
    return [(p['pts'],p['duration'],p['data_hash'])for p in packets]


def test(path,rows):
    n=len(rows)
    v,a=probe(path,'-show_streams')['streams']
    assert [v['width'],v['height'],v['nb_frames'],v['avg_frame_rate']]==[2560,720,str(n),'30/1']
    assert COLOR.items()<=v.items() and a['codec_name']=='aac' and v['sample_aspect_ratio']=='1:1'
    assert a['sample_rate']=='48000' and a['channels']==2
    assert audio_packets(path)==audio_packets(SOUND)
    tb=Fraction(v['time_base'])
    seq=probe(path,'-show_entries','frame=pts,'+','.join(COLOR),'-select_streams','v:0')['frames']
    assert len(seq)==n and all(p['pts']*tb==Fraction(k,30) for k,p in enumerate(seq))
    assert all(COLOR.items()<=p.items() for p in seq)
    mae=[]
    for (g,k,left,right),both in zip(paired(rows),blocks(path,'yuv420p',2560,720,n),strict=True):
        raw=np.frombuffer(both,dtype='uint8').reshape(-1,2560)
        source=np.frombuffer(stack(right,left),dtype='uint8').reshape(-1,2560)
        y=cv2.absdiff(raw[:720],source[:720])
        err=[float(y[:,:1280].mean()),float(y[:,1280:].mean()),float(cv2.absdiff(raw[720:],source[720:]).mean())]
        mae.append(err)
        if g%500==0:print('比較の復号',g,flush=True)
    data=np.array(mae)
    assert data.max()<5
    return dict(pts=n,audio_copy=True,color=COLOR,v4_v5_chroma_mae=data.mean(axis=0).tolist(),
                peak=data.max(axis=0).tolist(),worst_g=(data.argmax(axis=0)+1).tolist())


def compare(index):
    refs=before('E')
    folder=book('E',index)
    folder.mkdir(parents=True,exist_ok=True)
    bind(ORIGINAL,PRIOR)
    assert sha(PRIOR)==ORIGINAL_SHA and SILENT.is_file() and SOUND.is_file()
    rows=read(MASTER/'frames.json')
    identity=dict(both=[sha(SILENT),sha(SOUND)],prior=ORIGINAL_SHA,frames=sha(MASTER/'frames.json'))
    assert [round(r['old_G'])for r in rows]==[round(r['old_G']) for r in records()]
    if CROSS.is_file() and (folder/'comparison.json').is_file():
        previous=read(folder/'comparison.json')
        assert previous['inputs']==identity and previous['sha256']==sha(CROSS)
        return
    stage,cmd=encode(rows)
    report=test(stage,rows)
    stage.replace(CROSS)
    save(folder/'comparison.json',dict(sha256=sha(CROSS),inputs=identity,
        verification=report,approvals=refs,cmd=cmd,script=sha(Path(__file__))))
    print('比較版',report,flush=True)


if __name__=='__main__':compare(*sys.argv[1:])
