"""前シーン末尾の原画と、次シーンの同時刻で撮り直した検査専用の原画を突き合わせる。"""
import json
import sys
import subprocess
import numpy as np
from encode import OUT,command,digest
from run import HERE


def read(p):
    return json.loads(p.read_text())


def frame(path):
    pixels=subprocess.check_output(command('-i',path,'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'))
    return np.frombuffer(pixels,'u1').reshape(720,1280,3)


def luma(img):
    return img[:,:,0]*.2126+img[:,:,1]*.7152+img[:,:,2]*.0722


def summarize(a,b):
    d=luma(b)-luma(a)
    h,w=d.shape
    cells=d.reshape(h//20,20,w//20,20).mean(axis=(1,3))
    y,x=map(int,np.unravel_index(np.abs(cells).argmax(),cells.shape))
    return dict(mean=float(d.mean()),mad=float(np.abs(d).mean()),
              max_patch=[float(cells[y,x]),x*20,y*20],fraction_30=float((np.abs(d)>30).mean()))


def compare(take):
    root=OUT/take
    settings=read(root/'settings.json')
    scene=settings['source_scene']
    if settings['size']!=[1280,720] or settings['mode']!='keys':
        raise ValueError('720pの入口原画が必要')
    prev=read(HERE/('scene%02d'%(scene-1))/'review.json')
    src=OUT/prev['master']/('%04d.png'%prev['render']['frames'])
    last,guard,next_=[frame(p) for p in [src,root/'0000.png',root/'0001.png']]
    report=dict(source=src.name,source_sha=digest(src),guard_sha=digest(root/'0000.png'),
               first_sha=digest(root/'0001.png'),overlap=summarize(last,guard),
               seam=summarize(last,next_),following=summarize(guard,next_))
    if report['source_sha']!=prev['handoff']['end_png_sha256']:
        raise ValueError('参照原画の版が異なる')
    if scene==3:
        report['ridge']=summarize(last[:240],guard[:240])
        report['ridge']['over_30']=int((luma(guard[:240])-luma(last[:240])>30).sum())
    if scene==4:
        report['surface']=summarize(last[440:],guard[440:])
    (root/'duplicate.json').write_text(json.dumps(report,indent=2))
    subprocess.run(command('-i',src,'-i',root/'0000.png','-i',root/'0001.png','-filter_complex',
        '[0:v]split=2[a][d];[1:v]split=2[b][e];[d][e]blend=all_mode=difference,lutrgb=r=val*3:g=val*3:b=val*3[f];'
        '[a][b][f][2:v]xstack=inputs=4:layout=0_0|w0_0|0_h0|w0_h0[v]',
        '-map','[v]','-frames:v','1',root/'duplicate.png'),check=True)
    return report


if __name__=='__main__':
    print(compare(sys.argv[1]))
