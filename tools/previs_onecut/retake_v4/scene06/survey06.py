from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base06 import *
import bpy,numpy as np,eva,pennant,lunar_stage
from render import metal
sc=bpy.context.scene
folder,args=start()
metal(sc)
print('STEP original',sc.frame_current,sc.render.fps,len(sc.objects),flush=True)
sc=lunar_stage.prepare(sc)
sc.frame_set(84)
arm=sc.objects['Armature']
body=sc.objects[eva.BODY]
objects=[arm,body,*[sc.objects[k]for k in [*eva.CREW,eva.GLASS,eva.SHELL]]]
def meta(o):
    return dict(name=o.name,parent=o.parent.name if o.parent else None,source=mat(o.matrix_world),basis=mat(o.matrix_basis),
          inverse=mat(o.matrix_parent_inverse),scale=list(o.scale),dimensions=list(o.dimensions),mode=o.rotation_mode,modifiers=[x.name for x in o.modifiers],
          children=[x.name for x in o.children],action=o.animation_data.action.name if o.animation_data and o.animation_data.action else None)
settings={o.name:meta(o)for o in objects}
a=arm.matrix_world
bones={b.name.split(':')[-1]:dict(world=mat(a@b.matrix),rest=mat(a@b.bone.matrix_local),basis=mat(b.matrix_basis),length=b.length,mode=b.rotation_mode,
        parent=b.parent.name if b.parent else None,tail=list(a@b.tail),constraints=[x.name for x in b.constraints])for b in arm.pose.bones}
grp=[g.name.split(':')[-1] for g in body.vertex_groups]
p=eva.located(body.data,body.matrix_world)
w=np.zeros((len(p),len(grp)),'f')
for v in body.data.vertices:
    for g in v.groups:w[v.index,g.group]=g.weight
tri=body.data
tri.calc_loop_triangles()
ids=np.empty((len(tri.loop_triangles),3),'i')
tri.loop_triangles.foreach_get('vertices',ids.ravel())
parts={}
for t in [1,44,84,100,192]:
    sc.frame_set(t)
    graph=bpy.context.evaluated_depsgraph_get()
    parts[t]=dict(head=mat(sc.objects[eva.HEAD].matrix_world),suit=mat(sc.objects[eva.SUIT].matrix_world),matrices={k.name.split(':')[-1]:mat(arm.matrix_world@k.matrix)for k in arm.pose.bones})
    row=body.evaluated_get(graph)
    x=eva.located(row.data,row.matrix_world)
    np.save(folder/f'pose{t}.npy',x)
np.savez(folder/'raw.npz',points=p,weights=w,tri=ids)
dump(folder/'rig.json',dict(objects=settings,bones=bones,groups=grp,parts=parts))
print('STEP data',len(p),len(x),len(grp),len(bones),flush=True)
flag,paths=pennant.load(sc,S)
proof=eva.equipment(sc,S)
np.save(folder/'flag.npy',eva.raw(flag.data))
dump(folder/'proof.json',proof)
print('VERIFIED visor',str(proof)[:140],flush=True)
