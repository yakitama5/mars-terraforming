"""槍の全頂点の離隔を実変換で走査し、最初の接地予測を照合。毛束の実評価値も保存する。"""
import sys,bpy
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent),str(HERE.parents[1]/'v3'),str(HERE.parents[1])]
from runners import *
import render
from contact import prune
from throw import shot
from load_check import surface

sc=bpy.context.scene
render.metal(sc)
take=OUT/sys.argv[sys.argv.index('--')+1]
sc.frame_set(720)
actor,s,b,w=list(grip.actors(sc))[1]
fur=sc.objects[FUR]
prune(sc,{fur,w})
shaft=grip.xyz(w,s)
drive=json.loads((OUT/'motion01/cast.json').read_text())
report=json.loads((take/'ballistic.json').read_text())
names=['Chest lag','Pelvis lag']+['Inertial response '+str(i) for i in range(4)]
response=[]
flight=[]
owner=fur.data.shape_keys
bag=owner.animation_data.action.layers[0].strips[0].channelbag(owner.animation_data.action_slot).fcurves
tracks=[bag.find(owner.key_blocks[n].path_from_id("value"))for n in names]
for tick in range(520*8,759*8+1):
    f=tick/8
    values=[fc.evaluate(f)for fc in tracks]
    response.append([f,*values])
    if f in (541.,551.,564.,674.,720.):
        sc.frame_set(int(f))
        assert np.allclose([owner.key_blocks[n].value for n in names],np.clip(values,-1.,1.),atol=1.e-5)
    if f<720:continue
    if f==720:fur.hide_viewport=True
    sc.frame_set(int(f),subframe=f%1)
    m=np.array(s.matrix_world)
    pts=shaft@m[:3,:3].T+m[:3,3]
    floor=surface(pts)
    index=int(np.argmin(floor))
    actual=ground(pts[index])
    assert abs(actual-floor[index])<.00005
    flight.append([f,actual,index])
    if tick%80==0:print('FLIGHT',f,actual,flush=True)
# 再構成した自由飛行姿勢に対し、Zでの候補削減を外し全点に同じ地形関数を適用。
def minimum(f):
    p,q=shot(f,Vector(drive['initial']),Vector(drive['v']))
    pts=(shaft-np.array([s['holds']['R'],0,0]))@np.array(q.to_matrix()).T+np.array(p)
    floor=surface(pts)
    hits=np.flatnonzero(floor<=floor.min()+.0001)
    return min((ground(pts[i]),int(i)) for i in hits)
i=next(k for k,row in enumerate(flight) if row[1]<0)
assert flight[i-1][0]>=756.25
lo,hi=flight[i-1][0],flight[i][0]
for j in range(20):
    mid=(lo+hi)*.5
    if minimum(mid)[0]<0:hi=mid
    else:lo=mid
assert abs(hi-report['ground_f'])<.0001
assert min(np.ptp(np.asarray(response)[:,1:],axis=0))>.005
save(take/'clearance.json',dict(shaft_vertices=len(shaft),crossing=hi,bracket=[flight[i-1],flight[i]],
              samples=flight,fur_names=names,fur=response))
print('VERIFIED',hi,flight[i-1],flight[i],len(shaft),np.ptp(np.asarray(response)[:,1:],axis=0),flush=True)
