import sys,pathlib,ctypes
sys.dont_write_bytecode=True
ctypes.CDLL(None).pthread_set_qos_class_self_np(0x09,0)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from plate import c
from footing import get_xyz,world,FUR
from grip import actors,faces
from timing import source
import numpy as np
sc=c.bpy.context.scene
BASE=pathlib.Path(__file__).resolve().parents[2]/"assets/v6_retake_assets/scene02"
OUT=BASE/'mane01'
OUT.mkdir(exist_ok=True)
def settime(f):
    t=source(f)
    sc.frame_set(int(t),subframe=t-int(t))
def project(p,f):
    cam=c.read(BASE/f'grip07/frames/{f:04}.json')['camera']
    m=np.asarray(cam['camera_world'])
    q=(p-m[:3,3])@m[:3,:3]
    return np.column_stack(([427.,240.]+q[:,:2]/-q[:,2:]*cam['projection'][0][0]*427*[1,-1],-q[:,2]))
graph=c.bpy.context.evaluated_depsgraph_get()
bodies=[b for _,_,b,_ in actors(sc)]+[sc.objects[FUR].parent]
def extract():
    for f in (655,):
        settime(f)
        for i,b in enumerate(bodies[:1]):
            obj=b.evaluated_get(graph)
            p=world(get_xyz(obj.data.vertices),obj)
            xyz=get_xyz(b.data.vertices)
            q=project(p,f)
            if f==655:
                print(i,b.name,xyz.shape,len(p),[(m.name,m.type) for m in b.modifiers],b.matrix_world.to_scale(),np.round(q.min(0),2),np.round(q.max(0),2),flush=True)
            np.savez(OUT/f'{i}-{f}',p=p,q=q,xyz=xyz,t=faces(obj),M=np.asarray(obj.matrix_world))
if __name__=='__main__':extract()
