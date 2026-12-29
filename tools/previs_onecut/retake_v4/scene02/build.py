"""元のパック済みシーンから走者の調整用キャッシュを作る。"""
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
folder.mkdir(exist_ok=True)
sc.frame_set(445)
terrain_setup(sc)
plant(sc)
sockets(sc,folder)
sc.frame_set(700)
for i,(a,staff,arms) in actors(sc).items():
    print('ACTOR',i,list(a.matrix_world.translation),list(a.matrix_world@a.pose.bones['R_Upperarm'].head),[list(r)for r in list(arms.values())[0][0]],flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'people.blend'),compress=False)
