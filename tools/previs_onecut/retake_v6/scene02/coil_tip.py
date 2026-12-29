"""木部が非表示になる前に、先端の実座標を記録する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
import grip
sc=c.bpy.context.scene
a,s,b,w=list(grip.actors(sc))[1]
sc.frame_set(651)
for o in s.children_recursive:
    if o.type=='MESH':
        x=grip.xyz(o,s)[:,0]
        print(o.name,x.min(),x.max(),s['holds']['R'],flush=True)
