"""部品の読み込みだけを検査。描画とプロジェクト保存はしない。"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import bpy
from ignition26 import check_bay

sc=bpy.context.scene
cfg=sc.render
cfg.fps,cfg.fps_base=30,1.
sc.frame_set(219,subframe=.25)
state=lambda:(cfg.fps,cfg.fps_base,sc.frame_current,sc.frame_subframe,sc.camera)
before=state()
item,tex,all_items=check_bay.acquire()
assert before==state()
assert list(tex.image.size)==[8192,8192]
print('VERIFIED',state(),len(item.data.vertices))
