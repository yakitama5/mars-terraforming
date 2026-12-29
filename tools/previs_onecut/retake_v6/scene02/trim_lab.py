"""着衣帯を除外するためリグと肌のローカル寸法を検査。"""
import sys,pathlib
sys.dont_write_bytecode=True
here=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from plate import c
from settle import BASE
from footing import FUR,get_xyz
import numpy as np,grip
sc=c.bpy.context.scene
for a,s,b,w in grip.actors(sc):
    print(b.name)
    for n in ['R_Upperarm','R_Forearm','R_Hand','L_Upperarm','L_Forearm']:
        p=b.matrix_world.inverted()@a.matrix_world@a.data.bones[n].head_local
        print(n,np.array(p).round(3))
    print([attr.name for attr in b.data.attributes])
for o in [sc.objects[FUR],sc.objects[FUR].parent,sc.objects['Ankle wool']]:
    print(o.name,[k.name for k in o.data.shape_keys.key_blocks])
    print('materials',[m.name for m in o.data.materials])
