"""同じEEVEE設定の別プロセスで順番を変えた画像と原寸比較。"""
from pathlib import Path
import subprocess,sys,json
import numpy as np
p=Path(__file__).resolve().parent/"assets/v2_gallery_models/_pipeline_runs/scene04"
ff=(p.parent/"scene01/ffmpeg.path").read_text().strip()
i=sys.argv[-1]
def source(folder):
    with subprocess.Popen([ff,"-loglevel","error","-framerate","12","-start_number","1","-i",str(p/folder/"frame_%04d.png"),"-pix_fmt","rgb24","-f","rawvideo","-"],stdout=subprocess.PIPE) as proc:
        for n in range(216):
            yield np.frombuffer(proc.stdout.read(854*480*3),dtype=np.uint8).reshape(480,854,3).astype(np.int16)
        assert proc.wait()==0
    yield np.frombuffer(subprocess.check_output([ff,"-loglevel","error","-i",str(p/folder/"end.png"),"-pix_fmt","rgb24","-f","rawvideo","-"]),dtype=np.uint8).reshape(480,854,3).astype(np.int16)

rows=[]
for n,(a,b) in enumerate(zip(source("preview_"+i),source("verify_"+i))):
    x=np.abs(a-b)
    score=x.max(axis=2)
    row=dict(frame=n*2+1 if n<216 else 432,peak=int(score.max()),rgb_mad=round(float(x.mean()),6),pixels_gt8=int((score>8).sum()),pixels_gt28=int((score>28).sum()),pixels_gt64=int((score>64).sum()))
    if row["pixels_gt28"]:
        y,x=np.where(score>28)
        row["bounds"]=[int(x.min()),int(y.min()),int(x.max()),int(y.max())]
        row["gain"]=round(float(np.mean(a[y,x]-b[y,x])),3)
    rows.append(row)
assert len(rows)==217
(p/f"repeat_{i}.json").write_text(json.dumps(rows,indent=2))
print('peak > 8',[(r['frame'],r['peak'],r['pixels_gt28'],r.get('gain')) for r in rows if r['peak']>8])
