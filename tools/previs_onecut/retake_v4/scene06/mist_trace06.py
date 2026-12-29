"""試写・本番の実FCurve転写後、撮影寸法で両境界と月面の固定を再検査する。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mist06 import *
import camera06,movement06
folder,args=start()
preview=args[0]=='proxy'
for key,center in [('entry',0),('exit',N)]:
    sc=plate05.empty('Smoke Lens'if not center else'Moon Lens',1280,720)
    if not center:
        h=read(LAST5/'handoff.json')
        extend(sc,folder,h)
        assert sha(folder/'drift.json')==sha(HOME/'atmosphere01/drift.json')
    else:
        sc.view_settings.exposure=-.55
        camera06.bake(sc,folder)
        movement06.fixed_check(sc,folder)
        assert read(folder/'fixed.json')==read(HOME/'measure06/fixed.json')
    if preview:
        sc.render.resolution_x,sc.render.resolution_y=854,480
        sc.render.pixel_aspect_x,sc.render.pixel_aspect_y=1.,1281/1280
    rows=[camera_trace.sample(sc,j/8,center,G0)for j in range((-130 if center else -128),(3011 if center else 251))]
    result=camera_trace.measure(rows,center)
    dump(folder/(key+'.json'),result)
    print('VERIFIED',key,len(rows),result['terminal']['pixel_aspect'],flush=True)
