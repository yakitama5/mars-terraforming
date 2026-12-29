"""旧手と新手の固定把持状態で同じ範囲を検査。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
from settle import BASE
import grip,carpus,press,nip
sc=c.bpy.context.scene
a,s,body,wood=list(grip.actors(sc))[1]
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in (body,wood):o.hide_viewport=True
out=BASE/sys.argv[-1]
out.mkdir(exist_ok=True)
module=carpus if '--old' in sys.argv else press
module.polish(sc)
d=nip.inspect(sc)
c.write(out/'static.json',d)
print(d[0])
