"""同じ絵を3回描画したとき、各色の中央値から最も外れない原画をそのまま採用。"""
from pathlib import Path
import subprocess,sys,json,shutil
import numpy as np
p=Path(__file__).resolve().parent/"assets/v2_gallery_models/_pipeline_runs/scene04"
ff=(p.parent/"scene01/ffmpeg.path").read_text().strip()
i=sys.argv[-1]
def image(path):
    return np.frombuffer(subprocess.check_output([ff,"-loglevel","error","-i",str(path),"-pix_fmt","rgb24","-f","rawvideo","-"]),dtype=np.uint8).reshape(480,854,3).astype(np.int16)
def stats(x,y):
    diff=np.abs(x-y)
    peaks=diff.max(axis=2)
    return dict(gt8=int((peaks>8).sum()),gt28=int((peaks>28).sum()),gt64=int((peaks>64).sum()),peak=int(peaks.max()),mad=round(float(diff.mean()),7))
def order(x):
    return (x["gt28"],x["gt8"],x["gt64"],x["mad"])
records=[]
backup=p/f"transient_{i}"
backup.mkdir(exist_ok=True)
for witness in sorted((p/f"witness_{i}").glob("*.png")):
    name=witness.name
    src=p/f"preview_{i}"/name
    prior=backup/name if (backup/name).exists() else src
    ref=p/f"verify_{i}"/name
    paths=[prior,ref,witness]
    aa,bb,cc=imgs=[image(q) for q in paths]
    median=aa+bb+cc-np.minimum(np.minimum(aa,bb),cc)-np.maximum(np.maximum(aa,bb),cc)
    scores=[stats(x,median) for x in imgs]
    best=min(range(3),key=lambda k:order(scores[k]))
    if best!=0:
        if not (backup/name).exists():shutil.copy2(src,backup/name)
        shutil.copy2(paths[best],src)
    f=432 if name=="end.png" else int(witness.stem.split("_")[1])*2-1
    result=dict(frame=f,scores=scores,source=best,peers=[stats(imgs[best],imgs[j]) for j in range(3) if j!=best])
    records.append(result)
    print("VOTE",f,best,[x["gt28"] for x in scores],[x["gt28"] for x in result["peers"]])
(p/f"vote_{i}.json").write_text(json.dumps(records,indent=2))
