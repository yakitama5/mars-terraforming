"""手首・目の位置、リグの向きとPBR原本の寸法を再現用に採寸する。"""
from pathlib import Path
import sys
import argparse

import bpy
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"retake_v9"))
from clock9 import OUT, ASSETS, sha, save, check
from hull import points

HEIGHTS={"navigator":1.76,"astronomer":1.73}


def source(person,rigged=False):
    suffix='_rigged' if rigged else ''
    return ASSETS/f"tripo_blender/voyage_p13_{person}_8k{suffix}.fbx"


def inspect(person,rigged):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    path=source(person,rigged)
    digest=sha(path)
    base=OUT/"Pattern13"/"Tripo"/person
    side='rig' if rigged else 'body'
    bpy.ops.wm.fbx_import(filepath=str(path),use_anim=False)
    bpy.context.view_layer.update()
    meshes=[m for m in bpy.context.scene.objects if m.type=='MESH']
    folders={m.name:dict(dim=list(m.dimensions),vertices=len(m.data.vertices),
        faces=len(m.data.polygons),matrix=[list(line) for line in m.matrix_world],
        modifiers=[mod.type for mod in m.modifiers],groups=list(m.vertex_groups.keys()))
        for m in meshes}
    check(len(meshes)>=1, '人物メッシュ')
    actor=max(meshes,key=lambda m:len(m.data.vertices))
    m=actor.matrix_world
    xyz=(np.array(m)[:3,:3]@points(actor).T).T+np.array(m)[:3,3]
    origin=(xyz.max(0)+xyz.min(0))*.5
    origin[2]=xyz[:,2].min()
    scale=HEIGHTS[person]/float(np.ptp(xyz[:,2]))
    xyz=(xyz-origin)*scale
    np.save(base/f"{side}_xyz.npy", xyz.astype('f'))
    rows=[]
    for z in np.arange(.0,HEIGHTS[person],.0125):
        indices=abs(xyz[:,2]-z)<.00625
        if not indices.any():continue
        samples=xyz[indices]
        rows.append([round(float(e),5) for e in (z,*samples.min(0)[:2],*samples.max(0)[:2])])
    bones={}
    for arm in bpy.context.scene.objects:
        if arm.type!='ARMATURE':continue
        for b in arm.data.bones:
            co=[(np.array(arm.matrix_world@p)-origin)*scale for p in (b.head_local,b.tail_local)]
            bones[b.name]=dict(parent=b.parent.name if b.parent else '',
                               head=co[0].round(6).tolist(),tail=co[1].round(6).tolist())
    imgs={image.name:[list(image.size),bool(image.packed_file),image.colorspace_settings.name]
          for image in bpy.data.images}
    materials={m.name:[[ln.from_node.name,ln.from_socket.name,ln.to_node.name,ln.to_socket.name]
                       for ln in m.node_tree.links] for m in actor.data.materials if m.node_tree}
    save(base/f'{side}_scan.json',dict(source=path.name,sha256=digest,height=HEIGHTS[person],
         meshes=folders,ranges=rows,scale=scale,origin=origin.tolist(),images=imgs,
         materials=materials,bones=bones))
    print(path.name,digest,len(bones),len(xyz),origin,scale)
    print(imgs)
    print(xyz.min(0),xyz.max(0))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("person",choices=HEIGHTS)
    cli.add_argument("--rigged",action="store_true")
    args=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    inspect(args.person,args.rigged)
