"""手の輪郭と柄に対し爪と手首のマスクがどこに残るかを評価メッシュから検査する。"""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
from settle import BASE
import numpy as np
import grip
from footing import get_xyz,world
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def sample():
    sc=c.bpy.context.scene
    a,s,b,w=list(grip.actors(sc))[1]
    out=BASE/'wrist01'
    for o in sc.objects:
        if o.type in ('MESH','VOLUME') and o not in (b,w):o.hide_viewport=True
    f=c.source(639)
    sc.frame_set(int(f),subframe=f%1)
    graph=c.bpy.context.evaluated_depsgraph_get()
    hand=b.evaluated_get(graph)
    obj=hand.data
    raw=world(get_xyz(obj.vertices),hand)
    attrs={}
    for name in ('nails','knuckle_coordinates','finger_pad'):
        data=obj.attributes[name]
        v=name=='knuckle_coordinates'
        attr=np.empty((len(raw),3)if v else (len(raw),),'f')
        data.data.foreach_get('vector'if v else 'value',attr.ravel())
        attrs[name]=attr
    local=grip.xyz(hand,s)
    local[:,0]-=s['holds']['R']
    act=np.linalg.norm(local,axis=1)<.185
    print('nails',np.sum(attrs['nails'][act]>.25),int(act.sum()),np.max(attrs['nails'][act]))
    for name in ('thumb','tip'):
        camera=np.array(c.read(BASE/f'sun02/views/0639-{name}.json')['camera'])
        p=(raw-camera[:3,3])@camera[:3,:3]
        xy=np.array([427.,240.])+p[:,:2]/(-p[:,2:])*58*854/36*np.array([1,-1])
        np.savez(out/f'{name}.npz',screen=xy[act],xyz=p[act],local=local[act],**{k:x[act]for k,x in attrs.items()})
    print('done')
if __name__=='__main__':sample()
