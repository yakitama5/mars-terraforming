"""8K 支給原画の反射領域を半径と線形色から測る。描画を伴わない。"""
from pathlib import Path
import hashlib, json, math, subprocess

assets = Path(__file__).resolve().parents[2]/'assets'
image, = (assets/'v3_retake_models/char_von_braun_v40').glob('*.fbm/*rgb*.jpg')
raw = subprocess.check_output(['ffmpeg','-v','error','-threads','2','-i',str(image),
                               '-vf','crop=512:128:4560:1270,hflip,vflip',
                               '-pix_fmt','rgb24','-f','rawvideo','-'])
assert len(raw) == 512*128*3


def smooth(a,b,x):
    t = max(0.,min(1.,(x-a)/(b-a)))
    return t**3*(10.+t*(6.*t-15.))


def mask(x,y,rx,ry):
    samples = []
    for j in range(128):
        for i in range(512):
            r = math.hypot((178.5+i-x)/rx,(482.5+j-y)/ry)
            if r >= 1.:
                continue
            off = (512*j+i)*3
            v = min(raw[off+1:off+3])/255.
            neutral = ((v+.055)/1.055)**2.4 if v > .04045 else v/12.92
            w = smooth(.052,.238,neutral)*(1.-smooth(.43,.76,r))
            samples.append((r,w))
    core = sum(w >= .5 for r,w in samples)
    assert 0 < core < .16*len(samples)
    assert not any(w for r,w in samples if r >= .76)
    return dict(core=core, disk=len(samples), peak=max(w for r,w in samples))


stats = dict(source=hashlib.sha256(image.read_bytes()).hexdigest(),
             L=mask(613,550,22,21),R=mask(258,542,25,23))
print(stats)
(assets/'v6_retake_assets/cornea57/sample.json').write_text(json.dumps(stats,indent=2)+'\n')
