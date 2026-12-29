"""描画前の実際の形状キーの検査。レンダーエンジンの準備はしない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
import afterstep,tremor
from settle import BASE
sc=c.bpy.context.scene
folder=BASE/'branch02/check'
folder.mkdir(exist_ok=True)
tremor.calibrate(c.read(BASE/'oat05/rail.json')['chosen'])
afterstep.prepare(c)
c.lens.Lens=tremor.Tripod
c.shot_path.PathCurve=tremor.Tripod
c.shot_path.make(sc)
field=c.fields.Fields(sc)
hero=c.lens.seed(sc)
tremor.bake(sc.camera)
tremor.oats(sc,hero)
print('FIXED',afterstep.install(sc,hero,c,folder),flush=True)
foot,_=c.footing.prepare(sc,field)
print('MARGIN',foot['margin'],flush=True)
stalk=tremor.verify(sc,foot)
c.write(folder/'stalk.json',stalk)
c.write(folder/'foot.json',foot)
hits=sum(r['body_hits']or 0 for r in stalk['rows'])
print('DONE',hits,min(r['ear_gap_mm']for r in stalk['rows']),flush=True)
