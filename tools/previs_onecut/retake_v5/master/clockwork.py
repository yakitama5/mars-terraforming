"""旧原画番号 K、v5章内 F、通し G、復号番号 k の一対一台帳。"""
from pathlib import Path
from functools import lru_cache
from itertools import accumulate
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
BASE = SRC.parent
sys.path[:0] = [str(SRC/f'scene{i:02}') for i in (1,2,4,6)]
import timing01 as sun
import timing as grass
import timing04 as plan
import film

OLD = BASE/'assets/v4_retake_assets'
VAULT = BASE/'assets/v5_retake_assets'
ORIGINAL = OLD/'master/02/Dear_Mars_720p30_mb_v4.mp4'
ORIGINAL_SHA = 'c9c28de843094a201fbfd63b26c7ab87af62233629882a4865b814898576f89f'
MASTER = VAULT/'master'
SILENT = MASTER/'Dear_Mars_720p30_mb_v5.mp4'
SOUND = MASTER/'Dear_Mars_720p30_mb_v5_sfx.mp4'
FPS = 30
SKY = {1:'out03',2:'stars01'}
SKY_END = 217
BEFORE = (360,756,300,636,263,360,560)
LENGTHS = (360,grass.END,300,plan.END,263,360,560)
OFFSETS = tuple(accumulate((0,*LENGTHS)))
OLD_OFFSETS = tuple(accumulate((0,*BEFORE)))


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def save(path,data):
    path=Path(path)
    path.parent.mkdir(exist_ok=True,parents=True)
    tmp=path.with_suffix(path.suffix+'.part')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    tmp.replace(path)


@lru_cache(maxsize=1)
def reference():
    data=read(OLD/'master/01/frames.json')
    assert len(data)==sum(BEFORE)
    return data


def previous(scene,k):
    assert int(k)==k and 1<=k<=BEFORE[scene-1]
    return OLD/f'scene{scene:02}/final0{2 if scene==2 else 1}/frames/{int(k):04}.png'


def source(scene,f):
    if scene==2:
        return grass.source(f)
    if scene==4:
        return plan.source(f)
    return f


def special(scene,f):
    return sun.bridge(scene,f) or (scene==2 and 1<=f<=SKY_END)


def starlight(scene,f):
    # 星野が薄明へ消える間に、同じカメラ・同じ時刻・同じ被写体の旧原板へなだらかに戻す。
    # 別時刻のフレームを重ねない。両端の一次、二次微分とも0。
    return film.smooth(f,185,SKY_END+1) if scene==2 and 185<f<=SKY_END else 0.


def reshoot(scene,f):
    if special(scene,f):return True
    if scene==2:
        return not grass.reuse(f)
    if scene==4:
        return not plan.reuse(f)
    return scene==6


def global_frame(scene,f):
    assert 1<=scene<=7 and 1<=f<=LENGTHS[scene-1] and int(f)==f
    return OFFSETS[scene-1]+f


def timecode(g):
    sec,f=divmod(g-1,FPS)
    return f'{sec//60:02d}:{sec%60:02d}+{f:02d}'


def records():
    for scene,count in enumerate(LENGTHS,1):
        for f in range(1,count+1):
            g=global_frame(scene,f)
            v4=source(scene,f)
            t=film.clock(scene,f)
            yield dict(G=g,k=g-1,global_pts=f'{g-1}/{FPS}',frame=f,scene=scene,
                       old_frame=v4,old_G=OLD_OFFSETS[scene-1]+v4,
                       shoot=reshoot(scene,f),emulsion=film.opacity(t))


def inspect():
    assert sha(ORIGINAL)==ORIGINAL_SHA
    rows=list(records())
    assert len(rows)==sum(LENGTHS)
    assert all(i==r['k'] and r['old_G']<s['old_G'] for i,(r,s) in enumerate(zip(rows,rows[1:])))
    assert rows[-1]['old_G']==sum(BEFORE)
    items={}
    for s,n in enumerate(LENGTHS,1):
        for f in [*range(1,17),*range(n-15,n+1)]:
            k=source(s,f)
            assert k==(f if f<=16 else f+BEFORE[s-1]-n)
        items[s]=dict(start=OFFSETS[s-1]+1,end=OFFSETS[s],length=n,before=BEFORE[s-1],
            fresh=sum(reshoot(s,i) for i in range(1,n+1)),
            graded=sum(film.opacity(film.clock(s,i))>0 for i in range(1,n+1)))
    print(items)
    print('FRAMES',len(rows),'SECONDS',len(rows)/30,'ORIGINAL',sha(ORIGINAL))
    return items


if __name__=='__main__':
    inspect()
