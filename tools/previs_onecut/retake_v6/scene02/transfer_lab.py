"""I04c の運動学。高速な区間のみを先に検査する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
from settle import BASE
import grip,contact_check,casting,follow,press,transfer,nip
sc=c.bpy.context.scene
a,s,body,wood=list(grip.actors(sc))[1]
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in (body,wood):o.hide_viewport=True
out=BASE/sys.argv[sys.argv.index('--')+1]
out.mkdir(exist_ok=True)
full='--full' in sys.argv
if full:
    import daylight,pelage,underfur
    orig=underfur.prepare(sc)
    daylight.install(sc)
    pelage.install(sc)
    underfur.install(sc,orig)
    press.polish(sc)
    casting.solve(sc,True,True,True)
else:
    import block
    block.plant(sc,a)
c.write(out/'follow.json',follow.install(sc))
if full:
    c.write(out/'transfer.json',transfer.install(sc))
    rows=contact_check.measure(sc,contact_check.times())
    c.write(out/'grip.json',rows)
    c.write(out/'pads.json',nip.inspect(sc))
    print('Wrist',[(q['frame'],q['hits']) for q in rows if q['hits']][:12])
