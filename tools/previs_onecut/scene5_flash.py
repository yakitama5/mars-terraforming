"""EEVEE試写の原寸画素を前後時刻と比較し、一瞬だけ現れる色を抽出する。"""
from pathlib import Path
import subprocess,sys,json
import numpy as np
p=Path(__file__).resolve().parent/"assets/v2_gallery_models/_pipeline_runs/scene05"
i=sys.argv[-1]
ff=(p.parent/"scene01/ffmpeg.path").read_text().strip()
def read():
    with subprocess.Popen([ff,"-loglevel","error","-framerate","12","-start_number","1","-i",str(p/f"preview_{i}/frame_%04d.png"),"-pix_fmt","rgb24","-f","rawvideo","-"],stdout=subprocess.PIPE) as proc:
        for n in range(144):
            rgb=np.frombuffer(proc.stdout.read(854*480*3),dtype=np.uint8).reshape(480,854,3).astype(np.int16)
            yield rgb
        assert proc.wait()==0
frames=read()
a,b=next(frames),next(frames)
report=[]
for f,c in enumerate(frames):
    high=b-np.maximum(a,c)
    r,g,blue=b.transpose(2,0,1)
    regions={"red":(r>g+50)&(r>blue+50)&(high[:,:,0]>60),"green":(g>r+35)&(g>blue+28)&(high[:,:,1]>56),
             "blue":(blue>r+55)&(blue>g+44)&(high[:,:,2]>66),
             "white":(b.min(axis=2)>175)&(high.min(axis=2)>72)}
    row={"frame":2*f+3}
    for k,m in regions.items():
        row[k]=int(m.sum())
        if m.any():
            ys,xs=np.where(m)
            row[k+"_xy"]=[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())]
    report.append(row)
    a,b=b,c
for k in regions:
    print(k,sorted([(x[k],x["frame"]) for x in report if x[k]],reverse=True)[:12])
print("CHECKED",[x for x in report if x["frame"] in (133,169,229,271)])
(p/f"flash_{i}.json").write_text(json.dumps(report,indent=2))
