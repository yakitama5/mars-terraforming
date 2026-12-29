"""室内の実頂点を読む。撮影禁止、Cycles無効。投影用の不透明な静物のみ出す。"""
from pathlib import Path
import bpy
import hashlib
import json
import numpy as np

P=Path(__file__).resolve().parents[2]
source=P/'assets/v4_retake_assets/scene04/stage01/room.blend'
out=P/'assets/v6_retake_assets/atmosphere/room.npz'
sc=bpy.context.scene
sc.render.engine='BLENDER_WORKBENCH'
assert bpy.app.background
def forbid(*args):
    raise RuntimeError('幾何測量は撮影禁止')
bpy.app.handlers.render_init.append(forbid)
with bpy.data.libraries.load(str(source),link=False)as (src,dst):
    dst.objects=src.objects
for ob in dst.objects:
    sc.collection.objects.link(ob)
# 配置後に照明担当が動かした分。v3/workshop.pyの最終配置と一致させる。
assert 'LAMP_SHIFT=-.118' in (P/'v3/workshop.py').read_text()
sc.objects['WS_Bankers_Lamp'].location.x-=.118
sc.objects['WS_Lamp_GlowingBulb'].location=(-.688,.603,1.057)
sc.frame_set(120)
dg=bpy.context.evaluated_depsgraph_get()
tr=sc.objects['Workshop_Root'].matrix_world.inverted()
items=[]
lookup={}
for ob in sorted(dst.objects,key=lambda o:o.name):
    if ob.type!='MESH' or ob.hide_render or not ob.visible_camera:continue
    cur=ob.evaluated_get(dg)
    local=np.asarray(tr@cur.matrix_world)
    xyz=np.empty(3*len(cur.data.vertices),'f')
    cur.data.vertices.foreach_get('co',xyz)
    xyz=xyz.reshape(-1,3)
    if len(xyz)==0:continue
    room=xyz@local[:3,:3].T+local[:3,3]
    t=np.asarray(cur.matrix_world)
    world=(xyz@t[:3,:3].T+t[:3,3]).astype('f')
    if room[:,2].max()<=.89:continue
    cur.data.calc_loop_triangles()
    ids=np.empty(len(cur.data.loop_triangles)*3,'i')
    cur.data.loop_triangles.foreach_get('vertices',ids)
    idx=len(items)
    lookup['v'+str(idx)]=world
    lookup['t'+str(idx)]=ids.reshape(-1,3)
    if ob.name.startswith('tripo_node_01a23598'):
        assert abs(room[:,0].min()+.8589233)<2e-5
    items.append(dict(i=idx,name=ob.name,low=room.min(axis=0).round(5).tolist(),
                      high=room.max(axis=0).round(5).tolist(),triangles=len(ids)//3))
assert sc.render.engine=='BLENDER_WORKBENCH' and not bpy.app.is_job_running('RENDER')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)==json.loads(source.with_suffix('.json').read_text())['room']
np.savez(out,**lookup)
out.with_suffix('.json').write_text(json.dumps(dict(objects=items,geometry=sha(out),source=sha(source),
    script=sha(Path(__file__)),version=bpy.app.version_string),ensure_ascii=False,indent=2)+'\n')
print('VERIFIED',len(items),out,flush=True)
