"""支給された v40 のみから衣装込みの原型と表情用原画を再構成する。"""
from pathlib import Path
import bpy
import sys
import hashlib
import json
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
ROOT=HERE.parent/'assets'
MODEL=ROOT/'v3_retake_models/char_von_braun_v40'
DATA=ROOT/'motion_cache_v3/designer'
SOURCE=DATA/'source.blend'
BODY='WS_Engineer_VonBraunV40_Body'
RIG='WS_Engineer_VonBraunV40_Rig'
GROUP='Desk coordinates'
FACE=dict(f14=145,f15=223,f16=343,f17=435,f_end=515)
MARKS=dict(f14=92,f15=172,f16=256,f17=328,f_end=432)


def sha(path):
    with path.open('rb') as fd:
        return hashlib.file_digest(fd,'sha256').hexdigest()


def inputs():
    source=HERE.parents[2]/'docs/opening-previs/tripo_blender.sha256'
    paths={}
    for row in source.read_text().splitlines():
        if '/char_von_braun_v40/' in row:
            h,p=row.strip().split(maxsplit=1)
            file=MODEL/p.split('char_von_braun_v40/')[1]
            if sha(file)!=h:
                raise ValueError('v40 の元データが異なる '+str(file))
            paths[str(file.relative_to(HERE.parent))]=h
    if len(paths)!=5:
        raise ValueError('v40 のモデルとマップの不足')
    for f in [Path(__file__),*(HERE.parent/'v4'/name for name in ('s04_von_braun_v40.py','s04_workshop.py'))]:
        paths[str(f.relative_to(HERE.parent))]=sha(f)
    return paths


def main():
    from v4 import s04_von_braun_v40 as v40,s04_workshop as ws
    manifest=inputs()
    DATA.mkdir(parents=True,exist_ok=True)
    out=DATA/'source.json'
    if SOURCE.exists() and out.exists() and json.loads(out.read_text())==dict(source=manifest,bank=sha(SOURCE)):
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    root=bpy.data.objects.new(GROUP,None)
    sc.collection.objects.link(root)
    facial=v40.v40_face_curves
    v40.v40_face_curves=lambda frames:facial(FACE)
    person=v40.build_v40_engineer(ws_root=root,tripo_dir=MODEL.parent,frames=MARKS,
                        pose_fn=ws._pose_engineer_frame,moon_local_target=Vector((0,50,11)))
    for name in ('p15','p16'):
        pose=person[name]
        root[name+'_tip']=list(pose['pencil_tip'])
        root[name+'_orientation']=list(pose['pencil_rot'].to_quaternion())
    for im in bpy.data.images:
        if im.source=='GENERATED' and im.name.startswith('S04_'):
            im.pack()
            if not im.packed_file:
                raise RuntimeError('毛髪マップ未保存')
    sc.frame_end=515
    sc.render.fps=30
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)
    out.write_text(json.dumps(dict(source=manifest,bank=sha(SOURCE)),indent=2))


if __name__=='__main__':
    main()
