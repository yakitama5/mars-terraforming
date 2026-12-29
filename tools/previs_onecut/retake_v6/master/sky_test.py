"""同一光路の透過率と画の変化を、前のカメラから投影する全コマの抜粋で照合。"""
from timeline import *
import skyplate as air
import clouds
import numpy as np
import cv2
import subprocess
from concurrent.futures import ThreadPoolExecutor

cv2.setNumThreads(1)
RANGES=[(1,356,360),(2,1,133),(3,119,136),(3,164,184),(3,246,300),(4,1,249),(7,507,560)]


def frame(args):
    s,f=args
    source=old(s,f)
    before=get(source)
    h,w=before.shape[:2]
    meta={}
    after=air.expose(before,s,f,meta)
    assert after.shape==before.shape
    d=np.mean(np.abs(cv2.subtract(after.astype('f'),before.astype('f'))),axis=2)
    p=dict(scene=s,frame=f,G=number(s,f),mae=float(d.mean()),p99=float(np.percentile(d,99)),
           changed=int(np.sum(d>2)),maximum=float(d.max()),source=sha(source),lens=meta)
    if s==3:
        src=read((BASE/prior()[OLD[2]+f-1]['input']).with_suffix('.json'))
        p['original_transmission']=src['sky']['transmission']['average']
        p['volume_error']=abs(meta['volume']['transmission']-p['original_transmission'])
        assert p['volume_error']<.018
    if s in (1,2,7)and 'center_px'in meta:
        x,y=meta['center_px']
        xx=int(round(x))
        yy=round(y-meta['radius_px'])
        if 11<yy<h-18 and 10<xx<w-10:
            p['ramp']=[]
            for pic in (before,after):
                a=pic[yy-11:yy+18,xx-4:xx+5,::-1]@np.array([.2126,.7152,.0722])
                p['ramp'].append(np.round(a.mean(1),3).tolist())
    return p,cv2.resize(np.hstack((before,after)),(1280,360),interpolation=cv2.INTER_AREA)

def run(name):
    test=OUT/'master_tests'/name/'test'
    test.mkdir(parents=True,exist_ok=True)
    timeline=[(s,n)for s,i,j in RANGES for n in range(i,j+1)]
    meta=[]
    out=test/'time.mp4'
    cmd=['ffmpeg','-y','-nostdin','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','1280x360','-r','30','-i','-',
         '-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-crf','9','-threads','2',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1',
         '-x264-params','colorprim=bt709:transfer=iec61966-2-1:colormatrix=bt709',str(out)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE)as stream,ThreadPoolExecutor(2)as pool:
        for j,(r,image)in enumerate(pool.map(frame,timeline,buffersize=4)):
            if j and meta[-1]['G']+1==r['G']:
                l,q=np.split(cv2.absdiff(image,last),2,axis=1)
                r['adjacent']=[float(l.mean()),float(q.mean())]
            meta.append(r)
            stream.stdin.write(image.tobytes())
            last=image
            if j%32==0:print('TEST',r['scene'],r['frame'],r['mae'],flush=True)
        stream.stdin.close()
        assert stream.wait()==0
    n=int(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-count_frames','-show_entries',
                'stream=nb_read_frames','-of','csv=p=0',out]))
    assert n==len(timeline)
    peak=max(r.get('volume_error',0.)for r in meta)
    dump(test/'measures.json',dict(segments=RANGES,n=n,peak_difference_transmission=peak,reference='v4 screen 54x54 disk vs 5 VDBs',
         code={k:sha(HERE/k)for k in ('skyplate.py','clouds.py','skylight.py','scatter.cpp')},
         filename=out,video=sha(out),frames=meta))
    print('VERIFIED',n,'exposures',peak,flush=True)

if __name__=='__main__':run(sys.argv[1])
