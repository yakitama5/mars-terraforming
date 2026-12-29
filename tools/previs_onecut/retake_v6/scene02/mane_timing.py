"""露光中の実測。F656の速度変化を補間区間内で細分する。"""
import sys,pathlib,ctypes
sys.dont_write_bytecode=True
ctypes.CDLL(None).pthread_set_qos_class_self_np(0x09,0)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mane_verify import *

def timing():
    b,ref=prepare()
    ear=sc.objects[mane.EAR]
    head=sc.objects[FUR].parent
    keep=(ear,b,ref,head)
    for o in sc.objects:
        if o.type=='MESH' and o not in keep:o.hide_viewport=True
    index=np.zeros(len(ear.data.vertices),'i')
    ear.data.attributes['Root vertex'].data.foreach_get('value',index)
    index=index[::10]
    paths=[]
    for base in [612,639,655]:
        times=base+np.arange(-4,5)/16
        for f in times:
            settime(f)
            path=evaluated(ear).reshape(-1,5,2,3).mean(2)
            pts=evaluated(head)[index]
            paths.append(np.stack([path[:,0],path[:,-1],pts]))
        print('ear',base,flush=True)
    np.savez(OUT/'anchors',frames=[612,639,655],coords=np.array(paths).reshape(3,len(times),3,-1,3))
    ear.hide_viewport=True
    head.hide_viewport=True
    raw=get_xyz(ref.data.vertices)
    idx=np.flatnonzero((get_xyz(b.data.vertices)!=raw).any(1))
    times=656+np.arange(-4,33)/64
    rows=[]
    for f in times:
        settime(f)
        rows.append((evaluated(b)[idx],evaluated(ref)[idx]))
    np.savez(OUT/'fine',times=times,coords=np.array(rows),xyz=raw[idx])
if __name__=='__main__':timing()
