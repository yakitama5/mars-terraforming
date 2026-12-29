"""bench29 と同じ20時刻で、室内の座標と照明に影響しないことを確認。"""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
bench=here.parent/'bench29'
sys.path[:0]=[str(here),str(here.parent)]
original=bench/'validate.py'
script=original.read_text().replace("OUT=check.OUT/'bench29'","OUT=check.OUT/'opal43'\nOUT.mkdir(exist_ok=True)")
script=script.replace('stats=finish29.install(sh)','stats=finish29.install(sh)\n    import emerald\n    stats["lamp"]=emerald.install(sh)')
script=script.replace("HERE.glob('*.py')","here.glob('*.py')")
exec(compile(script,str(original),'exec'),dict(__file__=str(original),__name__='__main__',here=here))
