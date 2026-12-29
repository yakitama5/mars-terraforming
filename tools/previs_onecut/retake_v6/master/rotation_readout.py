"""肩から肘への向きが変わった分を除き、腕を曲げる面がどれだけ戻るかを検査。"""
from timeline import *
from bend_plane import bend_plane
import numpy as np

def measure(name):
    directory=OUT/'scene02'/name
    lab=name.startswith('extend')
    path=directory/('after.json'if lab else'grip.json')
    pts=read(path)
    names=['R_Upperarm','R_Forearm','R_Hand']if lab else['shoulder','elbow','hand']
    pts=[q for q in pts if 688<=q['frame']<=691]
    t=np.array([r['frame']for r in pts])
    assert t[0]==688 and t[-1]==691
    m=bend_plane((t-688)/30,*[np.array([r[k]for r in pts])for k in names])
    v=np.array(m['cumulative_deg'])
    edges=np.flatnonzero(np.diff(np.sign(np.diff(v))))+1
    j=np.r_[0,edges,len(v)-1]
    m['extrema']=[[t[i],round(v[i],3)]for i in j]
    m.update(source=sha(path),engine=sha(HERE/'bend_plane.py'),frames=t.tolist())
    d=OUT/'master_tests'/'twist';d.mkdir(exist_ok=True)
    dump(d/(name+'.json'),m)
    print(name,len(pts),round(m['max_abs_velocity_deg_s']),round(m['total_variation_deg'],2),json.dumps(m['extrema'])[:140])
if __name__=='__main__':
    for key in sys.argv[1:]:measure(key)
