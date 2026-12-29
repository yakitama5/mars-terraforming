"""窓の実際の面、マークと周囲の船体。元のメッシュを読み出すだけで撮影はしない。"""
from pathlib import Path
import bpy
import json
import hashlib
import numpy as np
import sys

P=Path(__file__).resolve().parents[2]
base=P/'assets/v2_gallery_models/_pipeline_runs/scene07/colab_bundle/scene07.blend'
dst=P/'assets/v6_retake_assets/scene07/port'
if '--samples' in sys.argv:dst=dst.parent/sys.argv[sys.argv.index('--samples')+1]
dst.mkdir(exist_ok=True)
sc=bpy.context.scene
sc.render.engine='BLENDER_WORKBENCH'
assert bpy.app.background
def forbidden(*args):
    raise RuntimeError('測量中は撮影禁止')
bpy.app.handlers.render_init.append(forbidden)
with bpy.data.libraries.load(str(base),link=False)as(src,tgt):
    tgt.objects=[v for v in src.objects if v.startswith(('AUR_glass_','AURORA_ROOT','tripo_node_01a28cea','cockpit_hull'))]
def link(obj):
    if obj.name in sc.objects:return
    sc.collection.objects.link(obj)
    if obj.parent:link(obj.parent)
for ob in tgt.objects:link(ob)
sc.frame_set(49)
xy=sc.objects['AURORA_ROOT'].matrix_world
rec=dict()
for ob in sorted(tgt.objects,key=lambda o:o.name):
    if ob.type!='MESH':continue
    data=ob.data
    xyz=np.empty((len(data.vertices),3),'f')
    data.vertices.foreach_get('co',xyz.ravel())
    data.calc_loop_triangles()
    tris=np.empty((len(data.loop_triangles),3),'i')
    data.loop_triangles.foreach_get('vertices',tris.ravel())
    m=np.array(xy.inverted()@ob.matrix_world)
    points=xyz@m[:3,:3].T+m[:3,3]
    mat=ob.active_material
    opts=dict(kind=ob.type,local=m.tolist(),n=len(points),mods=[m.type for m in ob.modifiers],
        material=mat.name if mat else None,nodes=[] if not mat or not mat.node_tree else [
        [n.name,None if n.type!='TEX_IMAGE' or not n.image else n.image.name, [link.from_node.name for k in n.inputs for link in k.links]]
        for n in mat.node_tree.nodes])
    if len(points)<120:
        opts['points']=points.tolist()
        opts['faces']=tris.tolist()
    else:
        np.savez(dst/(ob.name+'.npz'),xyz=points,local=xyz,tri=tris)
        if '--samples' in sys.argv:
            loops=np.empty_like(tris)
            data.loop_triangles.foreach_get('loops',loops.ravel())
            texcoord=np.empty((len(data.loops),2),'f')
            data.uv_layers.active.data.foreach_get('uv',texcoord.ravel())
            uv=np.mod(texcoord[loops].mean(1),1.)
            chosen=np.flatnonzero((points[tris,1].mean(1)>15.04)&(points[tris,2].mean(1)>.1))
            values=dict(faces=chosen)
            for node in mat.node_tree.nodes:
                if node.type!='TEX_IMAGE' or not node.image:continue
                tex=node.image
                w,h=tex.size
                print('MAP',tex.name,w,h,tex.colorspace_settings.name,flush=True)
                if not w or not h:continue
                vector=np.empty(w*h*4,dtype='f')
                tex.pixels.foreach_get(vector)
                x,y=(uv[chosen]*[w,h]).astype(int).T
                rgb=vector.reshape((h,w,4))[y,x,:3].copy()
                if tex.colorspace_settings.name=='sRGB':
                    rgb=np.where(rgb>.04045,((rgb+.055)/1.055)**2.4,rgb/12.92)
                values[tex.name.split('.')[0]]=rgb
                del vector
            np.savez(dst/'coating.npz',**values)
    print(ob.name,len(xyz),points.min(0).round(4),points.max(0).round(4),opts['mods'],flush=True)
    rec[ob.name]=opts
assert sc.render.engine=='BLENDER_WORKBENCH'and not bpy.app.is_job_running('RENDER')
with base.open('rb')as fh:source=hashlib.file_digest(fh,'sha256').hexdigest()
assert source==json.loads((P/'assets/v4_retake_assets/scene07/input.json').read_text())['inputs'][str(base.relative_to(P))]
(dst/'ship.json').write_text(json.dumps(dict(objects=rec,source=source),indent=2,ensure_ascii=False)+'\n')

if '--measure'in sys.argv:
    import sys
    from types import SimpleNamespace
    sys.path[:0]=[str(Path(__file__).parent),str(P/'retake_v6/scene06'),str(P/'retake_v4/scene06'),str(P/'v3')]
    import shuttle,laminate07 as canopy,look
    ship=SimpleNamespace(items={o.name:o for o in tgt.objects},root=sc.objects['AURORA_ROOT'],group=sc.collection)
    ob=sc.objects['tripo_node_01a28cea']
    a=canopy.contours(ship,ob)
    if '--samples' in sys.argv:
        lip=np.empty(len(ob.data.vertices),'f')
        ob.data.attributes['Frame rail'].data.foreach_get('value',lip)
        np.save(dst/'lip.npy',lip)
    b=canopy.reflection(ship)
    mat=ob.active_material
    look.weather(mat)
    canopy.paint(mat,lambda:shuttle.protect(mat,False,622),a['press']['chart'],'')
    assert sc.render.engine=='BLENDER_WORKBENCH'and not bpy.app.is_job_running('RENDER')
    (dst/'checks.json').write_text(json.dumps(dict(rail=a,glass=b),indent=2)+'\n')
    print('VERIFIED',a,len(mat.node_tree.nodes),flush=True)
