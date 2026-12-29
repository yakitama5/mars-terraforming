"""肩掛けがUV境界で分離しないことを全頂点で確認。描画はしない。"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from plate import c
import daylight, pelage, grip, underfur
from footing import get_xyz
from settle import BASE


def gaps(points,latent):
    xyz=np.rint(points.astype('d')*1e7).astype(np.int32)
    order=np.lexsort(xyz.T)
    k=np.flatnonzero((xyz[order[1:]]==xyz[order[:-1]]).all(axis=1))
    a,b=order[k],order[k+1]
    shift=np.linalg.norm(latent[a]-latent[b],axis=1)*1e3
    return dict(shared=len(a),split=int((shift>.001).sum()),max_mm=float(np.max(shift,initial=0.)))

def check():
    out=BASE/'anatomy08'
    out.mkdir(exist_ok=True)
    sc=c.bpy.context.scene
    daylight.install(sc)
    pelage.install(sc)
    rows=[]
    for i,(_,_,o,_)in enumerate(grip.actors(sc)):
        q=get_xyz(o.data.vertices)
        rec=underfur.separate(o,i)
        p=get_xyz(o.data.vertices)
        actual=gaps(q,p-q)
        print('CLOSED',o.name,rec,actual,flush=True)
        assert actual['split']==0
        rows.append(dict(name=o.name,seams=actual,inputs=rec))
    c.write(out/'seams.json',dict(hunters=rows,program=c.digest(Path(underfur.__file__))))

if __name__=='__main__':check()
