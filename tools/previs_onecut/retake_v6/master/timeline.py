"""章時計と出典。整数コマ、映像PTS、PCM標本の始点を明示し、v5の原画を上書きしない。"""
from pathlib import Path
from functools import lru_cache
from itertools import accumulate
import hashlib
import json
import sys
import cv2

HERE=Path(__file__).resolve().parent
SRC=HERE.parent
BASE=SRC.parent
sys.path[:0]=[str(SRC),str(BASE/'retake_v5/scene06'),str(SRC/'scene05')]
import film,ascent
from nanokit import OUT
PREV=BASE/'assets/v5_retake_assets'
V5=PREV/'master'
OLD_SFX=V5/'Dear_Mars_720p30_mb_v5_sfx.mp4'
OLD_SHA='f93f0d18a4a4cbd3e19c2e27efb662bb976709e6dbe81b8ec1e21bfcd75551e9'
MASTER=OUT/'master'
SILENT=MASTER/'Dear_Mars_720p30_mb_v6.mp4'
SOUND=MASTER/'Dear_Mars_720p30_mb_v6_sfx.mp4'
ROOM=MASTER/'index.html'
SHORT='Dear_Mars_480p30_mb_v6.mp4'
FPS=30
SR=48000
BEFORE=(360,724,300,549,263,360,560)
AFTER=(*BEFORE[:4],ascent.END,*BEFORE[5:])
N=sum(AFTER)
HEAD=tuple(accumulate((0,*AFTER)))
OLD=tuple(accumulate((0,*BEFORE)))
assert HEAD[4]==ascent.OFFSET and N==3600 and HEAD[5:]==(2680,3040,3600)and OLD[-1]==3116
assert SR//FPS==1600

def sha(path):
    with Path(path).open('rb')as src:
        return hashlib.file_digest(src,'sha256').hexdigest()

def read(path):
    return json.loads(Path(path).read_text())

def dump(path,payload):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.writing')
    tmp.write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False,indent=2,
        default=lambda x:str(x.relative_to(BASE))if isinstance(x,Path)else x.item())+'\n')
    tmp.replace(path)

def number(s,f):
    assert 0<s<=7 and 1<=f<=AFTER[s-1]and int(f)==f
    return HEAD[s-1]+f

def frame_clock(s,f):
    g=number(s,f)
    return dict(scene=s,frame=f,G=g,k=g-1,pts=(g-1)*512,sample=(g-1)*1600)

def sequence():
    for s,n in enumerate(AFTER,1):
        for f in range(1,n+1):yield frame_clock(s,f)

def emulsion(s,f):
    if s==5:return f-ascent.END
    return film.clock(s,f)

def plate(s,f):
    assert f<=BEFORE[s-1]
    return PREV/'C/01/plates'/f'{OLD[s-1]+f:04}.png'

@lru_cache(maxsize=1)
def prior():
    index=read(V5/'frames.json')
    assert len(index)==OLD[-1]and sha(OLD_SFX)==OLD_SHA
    return index

def old(s,f):
    index=prior()[OLD[s-1]+f-1]
    assert index['scene']==s and index['frame']==f
    path=plate(s,f)
    assert path.is_file()and sha(path)==index['source'],(s,f,path)
    return path

def get(path):
    raw=cv2.imread(str(path),cv2.IMREAD_COLOR)
    assert raw is not None and raw.shape in ((720,1280,3),(480,854,3)),path
    return raw

def audit():
    import concurrent.futures
    import numpy as np
    with concurrent.futures.ThreadPoolExecutor(4)as pool:
        def verify(entry):
            s,f=entry['scene'],entry['frame']
            raw=BASE/entry['input']
            original=old(s,f)
            assert sha(raw)==entry['input_hash']
            return [s,f,str(original.relative_to(BASE)),entry['source']]
        index=prior()
        result=list(pool.map(verify,index))
    assert len({r[-1]for r in result})==len(result)
    dump(OUT/'baseline/v5_plates.json',dict(cuts=OLD,sound=OLD_SHA,plates=result))
    dump(OUT/'clock.json',dict(fps=FPS,frequency=SR,timescale=15360,offsets=HEAD,
                                duration=120,frames=list(sequence())))
    print('VERIFIED plates',len(index),'clock',N,'samples',N*1600,flush=True)

if __name__=='__main__':audit()
