"""散水が届く射場。既撮影の塔・機体に、撮影と同じライブラリから固定具と配管を足す。"""
from pathlib import Path
import sys,json
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
sys.path[:0]=[str(p) for p in (HERE,BASE/'v3',BASE)]
from types import SimpleNamespace
import bpy, numpy as np
import mobile,skirt,launch_bank
OUT=BASE/'assets/v6_retake_assets/scene05/steel01'
REF=OUT.parent/'previewJet16'
sc=bpy.context.scene
with bpy.data.libraries.load(str(launch_bank.BANK),link=False) as (src,dst):
    dst.objects=src.objects
for obj in dst.objects:sc.collection.objects.link(obj)
pad=sc.objects[launch_bank.PAD]
hero=sc.objects[launch_bank.HERO]
hero.location=(0,0,0)
hero.rotation_mode='QUATERNION'
hero.rotation_quaternion=(1,0,0,0)
pad.scale=(1.,)*3
bpy.context.view_layer.update()
mobile.detail(sc,pad)
rack=mobile.PipeRack(sc,pad)
skirt.tubes(SimpleNamespace(ports=[sc.objects[f'F1 port {i}'] for i in range(5)]),rack)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
inv=np.linalg.inv(np.array(pad.matrix_world))
print('HERO',inv@np.array(hero.matrix_world))
arms={o for j in range(4) for o in sc.objects[f'Pad_Clamp_{j}1'].parent.children_recursive}
vehicle=set(hero.children_recursive)
meta=[]
def add(name,group,t):
    # 対象域の外の三角形のみを除外する。元の面番号で照合できるように残す。
    lo=t.min(axis=1)
    hi=t.max(axis=1)
    ids=np.flatnonzero((hi[:,2]>=-.5)&(lo[:,2]<11.)&(hi[:,0]>=-57.)&(lo[:,0]<=57.)&(hi[:,1]>=-50.)&(lo[:,1]<=50.))
    if not len(ids):return
    t=t[ids]
    idx=len(meta)
    print(idx,group,name,len(t),t.min((0,1)).round(2),t.max((0,1)).round(2))
    meta.append(dict(name=name,group=group,n=len(t)))
    np.savez(OUT/f'mesh{idx}.npz',tri=t.astype('f'),ids=ids.astype('i'))
with np.load(REF/'passage.npz') as geo:
    add('Tower + fittings',4,geo['steel'][geo['plates']])
    add('Fins + fairing',5,geo['fairing'][geo['fins']])
for obj in sorted(pad.children_recursive,key=lambda o:o.name):
    if obj in arms or obj.type not in ('MESH','CURVE') or obj.hide_render:continue
    if obj.name.startswith(('Section 1 ','S04_Red_LUT_Tower')):continue
    o=obj.evaluated_get(dg)
    mat=inv@np.array(o.matrix_world)
    box=np.array(o.bound_box)@mat[:3,:3].T+mat[:3,3]
    if box[:,2].min()>11. or box[:,2].max()<-.5:continue
    m=o.to_mesh()
    m.calc_loop_triangles()
    v=np.empty(3*len(m.vertices),'f')
    m.vertices.foreach_get('co',v)
    ix=np.empty(3*len(m.loop_triangles),'i')
    m.loop_triangles.foreach_get('vertices',ix)
    o.to_mesh_clear()
    p=v.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
    add(obj.name,5 if obj in vehicle else 4,p[ix.reshape(-1,3)])
(OUT/'geometry.json').write_text(json.dumps(meta,indent=1))
