"""撮影前の形状検査。CPUで評価メッシュに近面が食い込まないことを確認する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
import daylight,pelage,tremor,lens_clearance
from settle import BASE
sc=c.bpy.context.scene
out=BASE/'hair01'
tremor.calibrate(c.read(BASE/'oat05/rail.json')['chosen'])
c.shot_path.PathCurve=tremor.Tripod
c.shot_path.make(sc)
tremor.bake(sc.camera)
daylight.install(sc)
print('PROBE',pelage.install(sc),flush=True)
result=lens_clearance.inspect(sc)
c.write(out/'clearance.json',result)
print('HITS',sum(o['hits']for r in result for o in r['surfaces'].values()),flush=True)
