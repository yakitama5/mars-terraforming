"""7番を加えた光と金具の組立を引き継ぎ、さらに7口分を同じ流速で分裂させる。"""
from pathlib import Path
here=Path(__file__).resolve().parent
original=here.parent/'glare59/measured.py'
text=original.read_text()
assert text.count('from surf59 import water')==1
assert text.count('record=dict(record,primary=')==1
text=text.replace('from surf59 import water','from aerosol68 import water')
text=text.replace('record=dict(record,primary=',"record=dict(record,preassembly=rig.base.sha(original),primary=")
exec(compile(text,str(original),'exec'),dict(original=original,__file__=str(here/'measured.py'),__name__='__main__'))
