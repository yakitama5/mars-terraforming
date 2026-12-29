"""I02j リグで毛束を追跡し、中央露光で入射量を測る。"""
import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mane_j import *
from underfur import scalar

def test():
    prepare()
    ear=sc.objects[mane.EAR]
    head=sc.objects[FUR].parent
    keys=np.empty(len(ear.data.vertices),'i')
    ear.data.attributes['Root vertex'].data.foreach_get('value',keys)
    active=scalar(ear.data,'Free tips')[::10]>.5
    rows=[]
    for f in [612,639,655]:
        rows.append(mane_light.measure(f))
        c.write(OUT/'light.json',rows)
    for o in sc.objects:
        if o.type=='MESH' and o not in (head,ear):o.hide_viewport=True
    for f in [612,639,655]:
        frames=f+np.arange(-4,5)/16
        paths=[]
        for t in frames:
            settime(t)
            path=evaluated(ear).reshape(-1,5,2,3)
            roots=evaluated(head)[keys[::10]]
            paths.append((path,roots))
        np.savez(OUT/f'live{f}',frames=frames,active=active,
                 path=np.array([p[0] for p in paths]),roots=np.array([p[1] for p in paths]))
        print('anchored',f,flush=True)

if __name__=='__main__':test()
