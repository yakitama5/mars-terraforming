"""Bの投げ、3人の握り、腕と槍の世界変換を撮影用リグに焼く。"""
import sys,bpy
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'v3'),str(HERE.parents[1])]
from runners import *
import render
sc=bpy.context.scene
render.metal(sc)
folder=OUT/'motion01'
import bmesh
sc.frame_set(722)
a,s,b,w=list(grip.actors(sc))[1]
bm=bmesh.new()
bm.from_mesh(b.data)
layer=bm.verts.layers.deform.verify()
upper={b.vertex_groups[g].index for g in ('R_Upperarm','R_Forearm')}
from contact import absolute
ev=b.evaluated_get(bpy.context.evaluated_depsgraph_get())
xyz=absolute(ev)
wp=a.matrix_world@a.pose.bones['R_Hand'].head
rad=np.linalg.norm(xyz-np.array(wp),axis=1)
region=[v for v in bm.verts if .135<rad[v.index]<.267 and any(v[layer].get(g,0)>.03 for g in upper)]
print('PATCH',len(region),flush=True)
bmesh.ops.remove_doubles(bm,verts=region,dist=.000001)
inside={v for v in region if v.is_valid}
bad=[e for e in bm.edges if all(v in inside for v in e.verts) and not e.is_contiguous]
for e in bad[:30]:
    print('OPEN',len(e.link_faces),[v.index for v in e.verts],[[v.index for v in f.verts] for f in e.link_faces],flush=True)
print('TOTAL',len(bad),flush=True)
# 複製されていた縫い目を閉じると3面共有の縁が1本残る。外へ突出した孤立三角形のみ外す。
flap={v for e in bad for v in e.verts if len(v.link_faces)==1 and len(v.link_edges)==2}
assert len(flap)==1
bmesh.ops.delete(bm,geom=list(flap),context='VERTS')
inside={v for v in region if v.is_valid}
assert all(e.is_contiguous for e in bm.edges if all(v in inside for v in e.verts))
bm.normal_update()
bm.to_mesh(b.data)
bm.free()
b.data.update()
sc.frame_set(720)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'cast_clean.blend'),compress=False)
