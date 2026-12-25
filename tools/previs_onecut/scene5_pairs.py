"""画像を加工せず、再レンダー間でRGB差が最小の組に属する原画を採る。"""
from pathlib import Path
from itertools import combinations
import subprocess,sys,json,shutil
import numpy as np
p=Path(__file__).resolve().parent/"assets/v2_gallery_models/_pipeline_runs/scene05"
ff=(p.parent/"scene01/ffmpeg.path").read_text().strip()
i=sys.argv[-1]
def read(q):
    return np.frombuffer(subprocess.check_output([ff,"-loglevel","error","-i",str(q),"-pix_fmt","rgb24","-f","rawvideo","-"]),dtype=np.uint8).reshape(-1,3).astype(np.int16)
def delta(a,b):
    x=np.abs(a-b)
    return int((x.max(axis=1)>28).sum()),float(x.mean())
cache=p/f"corroborate_{i}.json"
out=json.loads(cache.read_text()) if cache.exists() else {}
for witness in sorted((p/f"corroborate_{i}").glob("*.png")):
    options=[p/f"{stem}_{i}"/witness.name for stem in ("transient","verify","witness","corroborate","confirm","control","solo","other")]
    source=p/f"preview_{i}"/witness.name
    if not options[0].exists():shutil.copy2(source,options[0])
    options=[q for q in options if q.exists()]
    if out.get(witness.name,{}).get('names')==[q.parent.name for q in options]:continue
    images=[read(q) for q in options]
    scores=sorted((delta(images[a],images[b]),a,b) for a,b in combinations(range(len(images)),2))
    best=scores[0]
    print(witness.name,best)
    if best[0][0]<=5:shutil.copy2(options[best[2]],source)
    out[witness.name]=dict(names=[q.parent.name for q in options],scores=scores,best=options[best[2]].parent.name if best[0][0]<=5 else None)
(p/f"corroborate_{i}.json").write_text(json.dumps(out,indent=2))
