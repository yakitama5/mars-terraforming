"""映像の煙幕から月面まで、マスターとAAC復号後の帯域を独立に比較する。"""
from pathlib import Path
import subprocess, sys
import numpy as np
from bands import band_audit
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'master'))
from timeline import OUT, SOUND, json
from hashlib import file_digest

def measure(path):
    raw=subprocess.check_output(['ffmpeg','-loglevel','error','-nostdin','-i',str(path),'-map','0:a:0',
        '-af','atrim=start_sample=4216000:end_sample=4312000','-f','f32le','-ar','48000','-ac','2','-'])
    x=np.frombuffer(raw,'<f4').reshape((-1,2))
    assert x.shape==(96000,2)
    bins=band_audit(x)
    for k in ['20-100','2500-10000','full']:
        print(path.name,k,*[round(i[k],1)for i in bins])
    assert bins[0]['full']-bins[11]['full']>30
    assert bins[0]['2500-10000']-bins[8]['2500-10000']>30
    assert bins[0]['20-100']-bins[8]['20-100']>10
    with path.open('rb') as f:
        return dict(sha256=file_digest(f,'sha256').hexdigest(),rows=bins)

def examine(gate):
    trial=OUT/'sound/trials/monitor03'
    target=OUT/'D'/gate if gate else OUT/'master_tests'
    files=(OUT/'sound/master.wav',SOUND) if gate else (trial/'master.wav',trial/'preview.m4a')
    rec=dict(beginFrame=2636,beginSample=4216000,sampleRate=48000,window='Hann 125 ms',
             pcm=measure(files[0]),decoded=measure(files[1]))
    (target/'smoke_fade.json').write_text(json.dumps(rec,indent=2)+'\n')
if __name__=='__main__':examine(*sys.argv[1:]or[''])
