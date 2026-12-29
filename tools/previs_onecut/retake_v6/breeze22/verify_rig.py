"""調整前後の風の数値を原板のまま読み出す。レンダー・保存・画面更新なし。"""
from pathlib import Path
import sys
import json
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import breeze

out=HERE.parents[1]/'assets/v6_retake_assets/scene02/breezeTest'
out.mkdir(exist_ok=True)
r=breeze.rephase(bpy.context.scene)
(out/'rig.json').write_text(json.dumps(r))
print('WIND CHECK',[(k,[(round(v['former_peak_rate'],4),round(v['peak_rate'],4),v['outside_error'])for v in rows])for k,rows in r.items()])
