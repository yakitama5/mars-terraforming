"""IKを更新した原板の体幹、掌、槍の近接と侵入をCPUだけで調べる。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
from settle import BASE
import grip,contact_check,casting
sc=c.bpy.context.scene
arm,staff,body,wood=list(grip.actors(sc))[1]
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in (body,wood):o.hide_viewport=True
import daylight,pelage,manus
daylight.install(sc)
pelage.install(sc)
print('PROBE',manus.polish(sc),flush=True)
out=BASE/'wrist01'
whip='--whip'in sys.argv
c.write(out/f'ik-{int(whip)}.json',casting.solve(sc,True,whip,True))
rows=contact_check.measure(sc,contact_check.times())
c.write(out/f'grip-{int(whip)}.json',rows)
print('Wrist',[(q['frame'],q['hits']) for q in rows if q['hits']][:12])
print('F639',next(q for q in rows if q['frame']==639)['wrist_from_rest_deg'])
