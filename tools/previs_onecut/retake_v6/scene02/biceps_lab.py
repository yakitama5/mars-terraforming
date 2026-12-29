"""全頂点を同じ時刻で前後比較。手首と衣装まで平滑化が漏れないことを確認する。"""
import pathlib,sys
sys.dont_write_bytecode=True
sys.path[:1]=[str(pathlib.Path(__file__).resolve().parent),*sys.path[:1]]
from plate import c
from settle import BASE
import numpy as np
from footing import world,get_xyz
import grip,daylight,pelage,underfur,biceps,casting,press,follow,transfer
out=BASE/sys.argv[-1]
out.mkdir(exist_ok=True)
sc=c.bpy.context.scene
a,s,body,w=list(grip.actors(sc))[1]
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o!=body:o.hide_viewport=True
orig=underfur.prepare(sc)
daylight.install(sc)
pelage.install(sc)
underfur.install(sc,orig)
if '--throw'in sys.argv:
    press.polish(sc)
    casting.solve(sc,True,True,True)
    follow.install(sc)
    transfer.install(sc)
print(biceps.attach(body,a,sc),flush=True)
graph=c.bpy.context.evaluated_depsgraph_get()
u=get_xyz(body.data.vertices)
near=(abs(u[:,2]-.62)<.12)&(u[:,1]<-.106)
mask=underfur.scalar(body.data,'After flexion')
target=body.modifiers[-1]
checks=[]
for n in [600,612,624,639,649,655,685,688]:
    path=BASE/('sun08'if n not in (655,688) else 'grip05')/f'frames/{n:04}.json'
    m=c.read(path)['camera']
    mat=np.array(m['camera_world'])
    focal=854*m['lens_mm']/36
    t=c.source(n)
    sc.frame_set(int(t),subframe=t%1)
    def geo(on):
        target.show_viewport=on
        graph.update()
        ev=body.evaluated_get(graph)
        return world(get_xyz(ev.data.vertices),ev)
    before=geo(False)
    after=geo(True)
    delta=np.linalg.norm(after-before,axis=1)
    assert len(delta)==len(mask) and delta[mask==0].max()<.000001 and .0002<delta.max()<.03
    p=(after-mat[:3,3])@mat[:3,:3]
    xy=np.array([427.,240.])+p[:,:2]/(-p[:,2:])*focal*np.array([1,-1])
    np.savez_compressed(out/f'{n}.npz',xy=xy[near],depth=p[near,2])
    info=dict(f=n,max_mm=delta.max()*1000.,offset_mm=delta[mask==0].max()*1000.,
         light=list(sc.objects['Hunt | gold bounce card'].matrix_world.translation),body=list(a.matrix_world@a.pose.bones['Waist'].head))
    print('CHK',info,flush=True)
    checks.append(info)
c.write(out/'rig.json',checks)
