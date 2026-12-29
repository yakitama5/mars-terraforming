"""走者入り原板に接地と体幹運動、実測した遅れによる毛束を焼き付ける。"""
import sys,bpy
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'v3'),str(HERE.parents[1])]
from runners import *
import render
sc=bpy.context.scene
render.metal(sc)
folder=OUT/'motion01'
import load_check,groom
mute=[o for o in sc.objects if o.type in ('MESH','VOLUME') and not o.hide_viewport]
for o in mute:o.hide_viewport=True
sc.frame_set(444)
m=Motion(sc,folder)
m.bake()
load_check.check(sc,m)
for o in mute:o.hide_viewport=False
sc.frame_set(541)
sc.frame_end=GUARD-4
column.START,column.END=FIRST,GUARD
hunt.pelt(sc)
groom.ankle_coat(sc,m.body,sc.objects[FUR])
sc.frame_end=END
sc['continue_to']=GUARD
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'animal.blend'),compress=False)
