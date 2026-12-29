"""I02j 断面と接触の計測。"""
import sys,pathlib,ctypes
sys.dont_write_bytecode=True
ctypes.CDLL(None).pthread_set_qos_class_self_np(0x09,0)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mane_verify import *
import mane_verify,mane_measure,mane_light,mane_series,mane_timing
OUT=BASE/'mane02'
OUT.mkdir(exist_ok=True)
for mod in [mane_verify,mane_measure,mane_light,mane_series,mane_timing]:mod.OUT=OUT

def sample():
    body=bodies[-1]
    for o in sc.objects:
        if o.type=='MESH' and o not in (body,bodies[0]):o.hide_viewport=True
    xyz=get_xyz(body.data.vertices)
    ids,rows=mane.sites(body,xyz)
    keep=~np.isin(ids,c.read(BASE/'mane01/roots.json')['reject'])
    ids,rows=ids[keep],rows[:,keep]
    for f in [612,639,655]:
        settime(f)
        q=evaluated(body)
        a,b,d,e=q[rows]
        norm=np.cross(a-b,d-e)
        norm/=np.linalg.norm(norm,axis=1,keepdims=True)
        np.savez(OUT/f'support{f}',ids=ids,xyz=xyz[ids],world=q[ids],uv=project(q[ids],f),normal=norm,m=np.array(body.matrix_world))
    arm=next(actors(sc))[0]
    for f in range(650,662):
        settime(f)
        b=arm.pose.bones['R_Thigh']
        print(f,list(b.vector.normalized()),list(b.matrix.col[1]),flush=True)

if __name__=='__main__':sample()

