"""原本のFBXと原画、書き込み済み体裁を照合する。元の表情原画、机、小物のみを複製する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from basis04 import *
from designer_bank import *
def save(path):
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
def prepare():
    assert Path(bpy.data.filepath)==ORIG
    s=bpy.context.scene
    m=read(DATA/'source.json')
    assert m==dict(source=inputs(),bank=sha(SOURCE))
    assert m['bank']=='38bb29bca1facceb83eb3ce8dceb62a0016f395e0459b0e572c930c29f4a2c48'
    certified=proof(ORIG)
    assert certified['bank']=='01e1aaf1710d8cd7f3d668bb0d8ec03c115237fe3ce067527bb8caf6e38e1a5a'
    assert sha(ORIG)=='bafb2e012423432567720804205b51e589db95cc724414474a0aa5e4314eb7e0'
    pen=props(s)
    room=append(s,SOURCE)
    assert s.objects[RIG] and len(s.objects[RIG].pose.bones)==65
    obj=s.objects[BODY]
    obj.modifiers['S04_Subsurf'].levels=1
    obj.modifiers['S04_Subsurf'].render_levels=1
    s.render.use_simplify=False
    assert len(obj.data.vertices)==27297
    save(HAND/'original.blend')
    dump(HAND/'original.json',dict(original=m,reference=certified,bank=sha(HAND/'original.blend')))
    # 材質・テクスチャを外すのは数値計測のみに用いる診断用コピーだけ
    bpy.data.batch_remove(ids=list(bpy.data.images))
    save(HAND/'probe.blend')
if __name__=='__main__':prepare()
