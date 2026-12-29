"""F656.2 前後の原板の姿勢・接地を追跡。編集しない。"""
import sys,pathlib,ctypes
sys.dont_write_bytecode=True
ctypes.CDLL(None).pthread_set_qos_class_self_np(0x09,0)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mane_measure import *
from load_check import surface
from stride import BONES

def measure(suffix):
    arm,_,b,_=next(actors(sc))
    for o in sc.objects:
        if o.type=='MESH' and o!=b:o.hide_viewport=True
    raw=get_xyz(b.data.vertices)
    legs=[np.flatnonzero((raw[:,2]<.14)&(s*raw[:,1]>0)) for s in [-1,1]]
    names=[s+'_'+bone for s in ('L','R') for bone in BONES]+['Waist']
    target=np.argmin(np.linalg.norm(raw-[-.040699,-.125656,.423202],axis=1))
    print(names,'marks',arm['plant_contacts'][:],arm['first_right'],[(b.vertex_groups[g.group].name,g.weight) for g in b.data.vertices[int(target)].groups],flush=True)
    curves=[]
    for obj in [arm,arm.parent]:
        ad=obj.animation_data
        bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
        for fc in bag:
            if obj==arm and not any(n in fc.data_path for n in names):continue
            keys=[(k.co.x,k.co.y,k.interpolation) for k in fc.keyframe_points if 681<=k.co.x<=682.5]
            if keys:curves.append([fc.data_path,fc.array_index,keys])
    c.write(OUT/f'curves{suffix}.json',curves)
    rows=[]
    times=np.unique(np.r_[(np.array([681.75,682.])*108+18240)/140,np.arange(655.5,657.0625,1/32),np.arange(656.1875,656.234375,1/1024)])
    for f in times:
        settime(f)
        p=evaluated(b)
        floor=[]
        for ids in legs:
            h=surface(p[ids])
            j=ids[np.argmin(h)]
            floor.append(dict(id=j,mm=h.min()*1000,world=p[j].tolist(),px=project(p[[j]],656)[0].tolist(),center=p[ids].mean(0).tolist()))
        poses={n:dict(p=list(arm.matrix_world@arm.pose.bones[n].head),q=list(arm.pose.bones[n].rotation_quaternion)) for n in names}
        rows.append(dict(f=f,source=source(f),root=list(arm.parent.matrix_world.translation),world=p[target].tolist(),
                         px=project(p[[target]],656)[0].tolist(),legs=floor,pose=poses))
    c.write(OUT/f'legs{suffix}.json',rows)
if __name__=='__main__':
    measure('')
    print(mane.thigh(next(actors(sc))[0]),flush=True)
    measure('After')
