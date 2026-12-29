"""非描画の調査。F541の足底候補、F451のアカシアを抽出する。"""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import capture as c
import numpy as np
from types import SimpleNamespace
import footing as ft
sc=c.bpy.context.scene
out=Path(sys.argv[sys.argv.index('--')+1])
sc.frame_set(541)
body=sc.objects[ft.FUR].parent
graph=c.bpy.context.evaluated_depsgraph_get()
ids=ft.load_check.pads(SimpleNamespace(body=body))[3][0]
ob=body.evaluated_get(graph)
p=ft.world(ft.get_xyz(ob.data.vertices),ob)
idx=np.empty((len(ob.data.loop_triangles),3),'i')
ob.data.loop_triangles.foreach_get('vertices',idx.ravel())
use=np.isin(idx,ids).all(1)
print('SOLE',len(ids),use.sum(),p[ids].min(0),p[ids].max(0),flush=True)
np.savez(out/'pad.npz',points=p[ids],tris=np.searchsorted(ids,idx[use]))
sc.frame_set(451)
cam=c.read(c.V4/'frames/0451.json')['camera']
state=c.read(out.parent/'gate03/frames/0451.json')['camera']
eye=np.linalg.inv(state['camera_world'])
pr=np.array(state['projection'])
for tree in sc.objects:
    if not tree.name.startswith('Acacia ') or tree.hide_render:continue
    points=np.c_[np.array(tree.bound_box),np.ones(8)]@np.array(tree.matrix_world).T@eye.T@pr.T
    if points[:,3].min()<0:continue
    uv=(points[:,:2]/points[:,3:])*[640,-360]+[640,360]
    if uv[:,0].min()>790 or uv[:,0].max()<240:continue
    print('TREE',tree.name,tree.type,tree.matrix_world.translation,uv.min(0),uv.max(0),flush=True)
