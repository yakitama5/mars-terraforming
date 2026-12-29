"""撮影なし。支給した前半の .blend から火星と外気層の変換だけを実時刻で読み戻す。"""
import bpy
import json
import hashlib
from pathlib import Path

P=Path(__file__).resolve().parents[2]
origin=P/'assets/v4_retake_assets/scene02/motion01/stage.blend'
out=P/'assets/v6_retake_assets/atmosphere/mars.json'
sc=bpy.context.scene
sc.render.engine='BLENDER_WORKBENCH'
assert bpy.app.background
def forbid(*args):
    raise RuntimeError('この計測は撮影禁止')
bpy.app.handlers.render_init.append(forbid)
names=['Mars','Mars_atmosphere']
with bpy.data.libraries.load(str(origin),link=False)as (src,dst):
    assert 'Mars'in src.objects
    dst.objects=[k for k in names if k in src.objects]
def attach(obj):
    if obj.name not in sc.objects:sc.collection.objects.link(obj)
    if obj.parent:attach(obj.parent)
for ob in dst.objects:attach(ob)
assert sc.render.engine=='BLENDER_WORKBENCH' and not bpy.app.is_job_running('RENDER')
table=[]
for i in range(0,166):
    sc.frame_set(i)
    row=dict(f=i)
    for ob in dst.objects:
        row[ob.name]=dict(matrix=[list(v) for v in ob.matrix_world],dimensions=list(ob.dimensions),
                        hidden=ob.hide_render)
    table.append(row)
    if i in (0,28,38,60,76,96,120,141,158):print('TEST',i,row['Mars']['matrix'][0],row['Mars']['dimensions'],flush=True)
with origin.open('rb')as fd:source=hashlib.file_digest(fd,'sha256').hexdigest()
out.write_text(json.dumps(dict(source=source,version=bpy.app.version_string,rows=table))+'\n')
print('VERIFIED',out,len(table),flush=True)
