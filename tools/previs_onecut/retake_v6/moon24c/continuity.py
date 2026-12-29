"""初回指摘の連続フレームと、引きの実測速度を再検査する。"""
from pathlib import Path
import subprocess
import hashlib
import anchor as a
import cv2
import numpy as np
from timeline import dump,read,sha
from proof import write,label

def board(name,first,last,step=1):
    tiles=[]
    for g in range(first,last+1,step):
        path=a.ROOT/'plates'/f'{g}.png'
        tiles.append(label(cv2.resize(cv2.imread(str(path)),(240,135),interpolation=cv2.INTER_AREA),g))
    write(name,tiles,5)


def measure():
    track=read(a.ROOT/'track.json')['frames']
    prior=read(a.OUT/'moon24/track.json')['frames']
    speeds=[]
    for g in range(1208,1324):
        pos=g-1085
        def rate(rows,key):
            def radius(k):
                p=rows[pos+k]
                return p['observed']['r'] if key=='observed' else p['projected'][2]
            return (radius(0)-radius(5))/5
        speeds.append(dict(G=g,prior=rate(prior,'observed'),measured=rate(track,'observed'),
                           planned=rate(track,'projected')))
    v=np.array([p['planned'] for p in speeds])
    assert np.argmax(v)==len(v)-1-np.argmax(v[::-1])
    peak=np.argmax(v)
    assert np.diff(v[:peak+1]).min()>0 and np.diff(v[peak:]).max()<0
    print([p for p in speeds if p['G'] in (1246,1254,1267,1277)],speeds[peak])
    rows=track[1261-1085:1385-1085]
    video=a.ROOT/'compare.mp4'
    proc=subprocess.Popen(['ffmpeg','-threads','1','-filter_threads','1','-loglevel','error',
                            '-i',str(video),'-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE)
    frames=[]
    while b:=proc.stdout.read(1280*360*3):
        assert len(b)==1280*360*3
        frames.append(hashlib.sha256(b).hexdigest())
    assert proc.wait()==0 and len(frames)==len(set(frames))==540
    checks=dict(measured_deg=[fn(p['measured_deg'] for p in rows) for fn in (min,max)],
                star_px=max(np.linalg.norm(p['star']) for p in rows),
                landmark_px=max(np.linalg.norm(p['feature'][:2]) for p in rows),
                sea_max=max(p.get('sea_error',0) for p in rows))
    print(checks,sha(video))
    dump(a.ROOT/'motion.json',dict(track=sha(a.ROOT/'track.json'),movie=sha(video),unique=len(frames),
                                 code=sha(Path(__file__)),checks=checks,speeds=speeds))

if __name__=='__main__':
    cv2.setNumThreads(1)
    board('arrival.png',1181,1220)
    board('clouds.png',1221,1260)
    board('pullback.png',1261,1300)
    measure()
