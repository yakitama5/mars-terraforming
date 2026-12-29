"""移動中の試写用。上映版の音を複製し、頭出し可能な7章を格納する。"""
from fractions import Fraction
from pathlib import Path
import subprocess
import sys

import numpy as np

from media import clk,tl,OUT,FILM,PREVIEW,encode,START,hash_audio,watch
from build import CHAPTERS


def outline(metadata):
    lines=[';FFMETADATA1','title=Dear Mars • Opening V7']
    for i,(title,_,_) in enumerate(CHAPTERS):
        lines.extend(['[CHAPTER]','TIMEBASE=1/30','START='+str(clk.HEAD[i]),
                     'END='+str(clk.HEAD[i+1]),'title='+title])
    metadata.write_text('\n'.join(lines)+'\n')


def shoot(src,dest,metadata):
    part=dest.with_suffix('.working.mp4')
    keys=','.join(f'{f/30:.09f}' for f in clk.HEAD[:-1])
    subprocess.run([*START,'-i',str(src),'-f','ffmetadata','-i',str(metadata),
                    '-map','0:v:0','-map','0:a:0','-map_chapters','1','-map_metadata','1',
                    '-c:v','libx264','-crf','18','-maxrate','6200k','-bufsize','11000k',
                    '-preset','slow','-threads:v','5','-profile:v','high','-level:v','4.1',
                    '-g','60','-pix_fmt','yuv420p','-force_key_frames',keys,*encode.FLAGS,
                    '-c:a','copy','-movflags','+faststart',*encode.TIMESCALE,str(part)],check=True)
    part.replace(dest)


def check(src,dest):
    probe=encode.probe(dest,'-show_streams','-show_chapters','-select_streams','v:0',
                       '-show_entries','frame=pts,key_frame')
    v,=probe['streams']
    assert v['width']==1280 and v['height']==720 and v['codec_name']=='h264' and v['level']==41
    assert v['time_base']=='1/15360' and v['duration_ts']==clk.N*512 and v['start_pts']==0
    assert encode.COLOR.items()<=v.items() and v['sample_aspect_ratio']=='1:1'
    frames=probe['frames']
    assert [r['pts'] for r in frames]==list(range(0,clk.N*512,512))
    for i,(chapter,source) in enumerate(zip(probe['chapters'],CHAPTERS,strict=True)):
        assert frames[clk.HEAD[i]]['key_frame']==1
        assert chapter['tags']['title']==source[0]
        for j,key in enumerate(['start','end']):
            assert abs(Fraction(chapter['time_base'])*chapter[key]-Fraction(clk.HEAD[i+j],30))<=.001
    a=encode.probe(dest,'-show_streams','-select_streams','a:0')['streams'][0]
    assert a['start_pts']==0 and a['duration_ts']*Fraction(a['time_base'])==Fraction(clk.N,30)
    audio=hash_audio(dest)
    assert audio==hash_audio(src)
    proof=set()
    psnr=[]
    for orig,view in zip(watch.frames(src,1280,720,clk.N),watch.frames(dest,1280,720,clk.N),strict=True):
        proof.add(watch.digest(view))
        y0,y1=(np.frombuffer(a,np.uint8,count=1280*720) for a in (orig,view))
        mse=np.mean(np.square(y0.astype('f')-y1))
        psnr.append(float(10.*np.log10(255.**2/max(1.e-5,float(mse)))))
    result=dict(source=tl.sha(src),sha256=tl.sha(dest),audio=audio,chapters=probe['chapters'],
                n=len(psnr),unique=len(proof),bytes=dest.stat().st_size,
                luma_min=min(psnr),luma_median=float(np.median(psnr)),lowest=int(np.argmin(psnr))+1)
    tl.dump(dest.with_suffix('.json'),result)
    print(dest.name,result['n'],result['unique'],result['bytes'],round(result['luma_min'],2),
          round(result['luma_median'],2),result['lowest'],flush=True)
    assert result['n']==clk.N and result['luma_median']>35.
    return result


def run(folder,src):
    folder.mkdir(exist_ok=True,parents=True)
    dst=folder/PREVIEW
    metadata=folder/'chapters.txt'
    outline(metadata)
    if not dst.exists():
        shoot(src,dst,metadata)
    return check(src,dst)


if __name__=='__main__':
    tag,=sys.argv[1:]
    assert tag.isidentifier()
    home=OUT/'prints'/tag
    assert tl.sha(home/FILM)==tl.read(home/'encoded.json')['sha256']
    run(home,home/FILM)
