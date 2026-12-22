"""草の生成とレンダーを省いて走行と槍の接触を検査する。"""
from pathlib import Path
import sys
import bpy

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent)]
import hunt
import huntqa
import column_check
import contact_audit
import motion2
sc=bpy.context.scene
folder=Path(sys.argv[-1])
folder.mkdir(parents=True,exist_ok=True)
hunt.build(sc)
column_check.inspect(sc,folder)
if not contact_audit.measure(folder):
    raise ValueError('接地検査不合格')
huntqa.scan(sc,folder,True)
motion2.analyze(folder)
import acting_report
if not acting_report.analyze(folder):
    raise ValueError('演技の検査に不合格')
