"""原板とI02iの同時比較。Blender 背景計測のみ。"""
import sys,pathlib,ctypes
sys.dont_write_bytecode=True
ctypes.CDLL(None).pthread_set_qos_class_self_np(0x09,0)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mane_measure import *
import daylight,pelage,underfur
from mathutils import Vector

def prepare():
    original=underfur.prepare(sc)
    daylight.install(sc)
    pelage.install(sc)
    underfur.install(sc,original)
    b,ref=pair()
    meta=mane.install(sc)
    print(meta,flush=True)
    c.write(OUT/'install.json',meta)
    return b,ref

def project_light(f,name):
    fur=sc.objects[mane.EAR]
    head=sc.objects[FUR].parent
    path=evaluated(fur).reshape(-1,5,2,3)
    a=path.mean(2)
    ids=np.empty(len(fur.data.vertices),'i')
    fur.data.attributes['Root vertex'].data.foreach_get('value',ids)
    centers=evaluated(head)
    roots=centers[ids[::10]]
    key=sc.objects[mane.LIGHT]
    sun=np.array(key.matrix_world.to_3x3()@Vector((0,0,1)))
    m=scalar(fur.data,'Autumn shade')[::2].reshape(-1,5)
    np.savez(OUT/f'{name}-{f}',a=a,path=path,roots=roots,sun=sun,shade=m)
    print('ear',f,np.percentile(np.linalg.norm(a[:,0]-roots,axis=1)*1000,[0,50,100]),flush=True)
    return roots

if __name__=='__main__':
    b,ref=prepare()
    fs=[612,624,639,654,655,656]
    run(b,ref,fs,'integrated')
    for f in [612,639,655]:
        settime(f)
        project_light(f,'ear')
