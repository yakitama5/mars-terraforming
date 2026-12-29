"""FBX埋込画像の実寸と部品の向き。Cycles、ビューのレンダーは行わない。"""
from pathlib import Path
import sys,hashlib,json
import numpy as np
import bpy
P=Path(__file__).resolve().parents[2]
OUT=P/'assets/v6_retake_assets/tripo26'
FILE=P/'assets/tripo_blender/s05_hydraulic_manifold_8k_v6.fbx'
PIN='b1113849c3ee09b964bff8a449041e075d8b6db246799110fec939021e8844ff'
def acquire():
    assert hashlib.sha256(FILE.read_bytes()).hexdigest()==PIN
    early=set(bpy.data.objects)
    # 5.3.1 の FBX インポータは静止部品でもファイルの時基をシーンに転記する。
    # 外部部品の時基はショットのモーションと独立。分母も含め復帰する。
    render=bpy.context.scene.render
    initial=render.fps,render.fps_base
    try:
        result=bpy.ops.import_scene.fbx(filepath=str(FILE),use_anim=False,use_image_search=False)
        print('FBX RATE',initial,(render.fps,render.fps_base),flush=True)
    finally:
        render.fps,render.fps_base=initial
    assert (render.fps,render.fps_base)==initial
    assert 'FINISHED' in result
    change=set(bpy.data.objects)-early
    meshes=[obj for obj in change if obj.type=='MESH']
    assert len(meshes)==1
    obj=meshes[0]
    assert len(obj.data.materials)==1
    material=obj.data.materials[0]
    pic,=[n for n in material.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
    return obj,pic,change

def report():
    obj,pic,added=acquire()
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    shape=obj.data
    linked=[]
    for im in bpy.data.images:
        if im.type=='IMAGE':
            linked.append([im.name,list(im.size),bool(im.packed_file)])
    print('TEXTURE',linked,flush=True)
    p=np.empty((len(shape.vertices),3),'f')
    shape.vertices.foreach_get('co',p.ravel())
    m=np.array(obj.matrix_world)
    v=p@m[:3,:3].T+m[:3,3]
    shape.calc_loop_triangles()
    ix=np.empty((len(shape.loop_triangles),3),'i')
    shape.loop_triangles.foreach_get('vertices',ix.ravel())
    info=dict(sha256=PIN,images=linked,minimum=v.min(0).tolist(),maximum=v.max(0).tolist(),
        transform=m.tolist(),vertices=len(v),faces=len(ix),objects=[ob.name for ob in added],
        uv=len(shape.uv_layers),blender=bpy.app.version_string)
    print('MODEL',str(info)[:598],flush=True)
    np.savez(OUT/'mesh.npz',vertices=v,triangles=ix)
    (OUT/'import.json').write_text(json.dumps(info,indent=2)+'\n')
    img=pic.image
    if img.packed_file:
        src=bytes(img.packed_file.data)
        (OUT/'palette.bin').write_bytes(src)
    assert min(img.size)>=8192 and len(shape.uv_layers)>0

if __name__=='__main__':report()
