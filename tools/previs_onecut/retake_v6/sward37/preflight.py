"""本番の各衣装と照明が入った時点で撮影をせずに止める。"""
import sys,runpy
from pathlib import Path
here=Path(__file__).resolve().parent
folder=here.parents[1]/'assets/v6_retake_assets/sward37/check'
folder.mkdir(parents=True,exist_ok=True)
p=runpy.run_path(str(here/'plate.py'))
p['prepare'](folder)
c=p['c']
# 正規の風と投影検査は、カメラ・照明・焦点の設定を終えてから実施する。
# 撮影を始める前、セット全体の検査が終了したら関数を抜ける。
class Ready(Exception):pass
c.metal=lambda sc:None
def check(sc,field):
    report=c.read(folder/'valley.json')
    assert report['script']==c.digest(here/'loam.py')
    print('READY',report['chapter'],report['added'],flush=True)
    raise Ready()
c.footing.prepare=check
try:p['inside']['host']['plate'].main(folder,'620','final','1234')
except Ready:pass
else:raise RuntimeError('非描画検査が終了しませんでした')
