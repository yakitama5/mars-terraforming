"""撮影セットのコピーにテクスチャを同梱し、保存後に各コピーを開き直す。"""
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clock9 import OUT, LENGTHS, check, save, sha


def inspect():
    sc = bpy.context.scene
    images = {}
    for img in bpy.data.images:
        if img.source != 'FILE' or not img.users:
            continue
        check(img.packed_file and min(img.size)>0, img.name)
        images[img.name] = list(img.size)
    check(sc.camera and sc.render.engine=='CYCLES', "カメラまたはエンジン")
    return dict(camera=sc.camera.name, length=sc.frame_end, start=sc.frame_current,
                objects=len(bpy.data.objects), images=images)


def room(take, dest):
    folder = OUT/dest
    folder.mkdir(parents=True,exist_ok=True)
    records = []
    for i in range(1,8):
        name = f"cut{i:02}.blend"
        src = OUT/take/name
        path = folder/name
        check(src.resolve()!=path.resolve(), "原本とは別に保存")
        bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
        for img in bpy.data.images:
            if img.source=='FILE' and img.users:
                if not img.packed_file:
                    img.pack()
                img.filepath_raw = "//textures/"+Path(img.name).name
        sc = bpy.context.scene
        sc.render.filepath = "//render/cut%02d/"%i
        sc.render.use_persistent_data = False
        info = inspect()
        check(info["length"]==(LENGTHS[i-1] if i<7 else sum(LENGTHS[-2:])),name)
        if not path.exists():
            bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,copy=True)
        bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
        check(inspect()==info,"セットの読み戻し "+name)
        print("SET",name,info,flush=True)
        records.append(dict(name=name,source=sha(src),sha256=sha(path),**info))
    save(folder/"sets.json",records)


if __name__=="__main__":
    room(*sys.argv[sys.argv.index("--")+1:])
