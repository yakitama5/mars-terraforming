"""試写と再撮影の差を原寸で全探索し、再現する原画だけを採用する。"""
import sys, subprocess,json,shutil
from pathlib import Path
from itertools import combinations
import numpy as np
D=Path(__file__).resolve().parent/'assets/v2_gallery_models/_pipeline_runs/scene05'
it=sys.argv[-1]
ff=(D.parent/'scene01/ffmpeg.path').read_text().strip()
cache=D/f'agreement_{it}.json'
old=json.loads(cache.read_text()) if cache.exists() else {}
compare={}
more=[]
def read(src):
    return np.frombuffer(subprocess.check_output([ff,'-loglevel','error','-i',str(src),'-pix_fmt','rgb24','-f','rawvideo','-']),np.uint8).reshape(-1,3).astype(np.int16)
def delta(a,b):
    d=np.abs(a-b)
    return [int((d.max(axis=1)>28).sum()),float(d.mean())]
for row in json.loads((D/f'repeat_{it}.json').read_text()):
    f=row['frame']
    name='end.png' if f==288 else f'frame_{(f+1)//2:04d}.png'
    src=D/f'preview_{it}'/name
    orig=D/f'transient_{it}'/name
    orig.parent.mkdir(exist_ok=True)
    if not row['pixels_gt28']:
        compare[f]=dict(pair=['preview','verify'],error=[0,row['rgb_mad']])
        continue
    if str(f) in old and not old[str(f)]['error'][0]:
        compare[f]=old[str(f)]
        continue
    if not orig.exists():shutil.copy2(src,orig)
    paths=[orig,D/f'verify_{it}'/name]
    paths.extend(sorted(D.glob('pass*_'+it+'/'+name)))
    arr=[read(path) for path in paths]
    score,a,b=min((delta(arr[a],arr[b]),a,b) for a,b in combinations(range(len(paths)),2))
    compare[f]=dict(pair=[paths[a].parent.name,paths[b].parent.name],error=score)
    if score[0]:more.append(f)
    else:shutil.copy2(paths[b],src)
cache.write_text(json.dumps(compare,indent=2))
(D/f'pending_{it}.txt').write_text(' '.join(map(str,more)))
print('PENDING',more)
