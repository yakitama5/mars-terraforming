from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base07 import *
import bpy,orbital_ship,render
sc=bpy.context.scene;render.metal(sc)
h,d=verify()
names,q=orbital_ship.inventory(sc)
p=read(SRC6/'review.json')['finals'][-1]
print('VERIFIED sources',len(names),tuple(q),h['mp4_sha256'],flush=True)
crew=[o.name for o in sc.objects['S07 Pilot'].children_recursive]
source=signature(*[V3/k for k in ['shoot07.py','orbital_ship.py','last_light.py','thrusters.py','cabin.py','orbital_path.py','orbital_motion.py','orbital_checks.py','scene07/review.json','scene07/design_plan_v3.json']],
      PRIOR/'handoff.json',PRIOR/'relocated/phase.json',PRIOR/'relocated/world.json',SRC6/'extension.md',SRC7/'design.md',
      MOVIE/'trajectory.json',MOVIE/'optical_path.json',MOVIE.with_suffix('.mp4'),*[MOVIE/f'{i:04}.png'for i in range(1,601)])
seal(CACHE/'input.json',dict(names=names,rotation=list(q),crew=crew,scale=list(sc.objects['AURORA_ROOT'].scale),
    prior=p['take'],inputs=d,source=source,code=code(),clock=F0))

