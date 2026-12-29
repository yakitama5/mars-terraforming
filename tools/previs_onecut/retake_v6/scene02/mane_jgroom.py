"""足首で長く外れた房と近傍の毛先を、足の運動後に比較。"""
import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mane_j import *
def scan():
    obj=sc.objects[underfur.COVER]
    mesh=obj.data
    ids=np.zeros(len(mesh.vertices),'i')
    mesh.attributes['Root vertex'].data.foreach_get('value',ids)
    roots=get_xyz(obj.parent.data.vertices)[ids[::10]]
    path=np.zeros((len(mesh.vertices),3),'f')
    mesh.attributes['Path'].data.foreach_get('vector',path.ravel())
    path=path.reshape(-1,5,2,3)
    rise=scalar(mesh,'Rise').reshape(-1,5,2)
    for f in [541,542,543]:
        settime(f)
        pts=evaluated(obj).reshape(-1,5,2,3)
        xy=project(pts.reshape(-1,3),f).reshape(-1,5,2,3) if f==541 else None
        np.savez(OUT/f'groom{f}',coords=pts,roots=roots,ids=ids[::10],path=path,rise=rise,uv=xy)
        if f==541:
            for j in [19130,25538,21466]:
                print(j,roots[j],path[j,-1].mean(0),rise[j,:,0],np.round(xy[j].mean(1),1),flush=True)

if __name__=='__main__':
    prepare()
    scan()
