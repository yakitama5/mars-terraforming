"""月面単独の無音試写。全コマ再復号し、撮影番号とPTS、変換後の色を確認する。"""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
from quality import ASSETS, read, rgb, sha

FPS = 30
W,H = 1280,720
N = 360


def preview(take):
    if not take.isidentifier():
        raise ValueError(take)
    path = ASSETS/'scene06'/take
    qc = path/'qc'
    test = read(qc/'qc.json')
    assert test['frames']==N and not test['test']
    src = path/'frames'
    rows = read(qc/'frames.json')
    dest = qc/'lunar.mp4'
    if not dest.exists():
        part = qc/'lunar.part.mp4'
        # 字幕や編集工程を含まないS6原画専用の試写。配布版とは別。
        # V6 master/encode.py と同様に、Blender の sRGB 伝達を保持し、
        # 色行列と原色だけ BT.709 のリミテッドレンジに合わせる。
        transform = ('scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,'
                     'setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709')
        subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-framerate',str(FPS),'-start_number','1',
            '-i',str(src/'%04d.png'),'-frames:v',str(N),'-an','-c:v','libx264','-threads','4',
            '-crf','13','-preset','medium','-vf',transform,
            '-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1','-color_range','tv',
            '-movflags','+faststart',str(part)],check=True)
        part.rename(dest)
    info = json.loads(subprocess.check_output(
        ['ffprobe','-v','error','-select_streams','v:0','-show_streams','-show_frames','-show_entries',
         'frame=best_effort_timestamp:stream=width,height,nb_frames,avg_frame_rate,time_base,duration_ts,'
         'color_range,color_space,color_transfer,color_primaries,pix_fmt','-of','json',str(dest)]))
    stream, = info['streams']
    base = Fraction(stream['time_base'])
    assert int(stream['nb_frames'])==N==len(info['frames'])
    assert (stream['width'],stream['height'])==(W,H)
    assert Fraction(stream['avg_frame_rate'])==FPS
    assert stream['duration_ts']*base==Fraction(N,FPS)
    assert stream['color_space']==stream['color_primaries']=='bt709'
    assert stream['color_transfer']=='iec61966-2-1'
    assert stream['color_range']=='tv'
    unique = set()
    errors = []
    with subprocess.Popen(['ffmpeg','-v','error','-nostdin','-threads','4','-i',str(dest),'-vf',
        'scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24','-f','rawvideo','-'],
        stdout=subprocess.PIPE) as source:
        for j,frame in enumerate(info['frames']):
            assert frame['best_effort_timestamp']*base==Fraction(j,FPS)
            seq = source.stdout.read(H*W*3)
            decoded = np.frombuffer(seq,np.uint8).reshape(H,W,3)
            file = src/f'{j+1:04}.png'
            assert rows[j]['sha256']==sha(file)
            errors.append(float(np.mean(abs(decoded.astype(np.int16)-rgb(file)))))
            unique.add(hashlib.sha256(seq).hexdigest())
        assert not source.stdout.read(1) and source.wait()==0
    assert len(unique)==N and max(errors)<10.
    result=dict(stream=stream,duration_s=N/FPS,decode=N,unique=len(unique),first_pts=0,max_pts_error=0,
                raw_mae=np.percentile(errors,[0,50,95,100]).tolist(),sha256=sha(dest))
    (qc/'preview.json').write_text(json.dumps(result,indent=2))
    print('VERIFIED',result)


if __name__=='__main__':
    preview(*sys.argv[1:])
