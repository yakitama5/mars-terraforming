"""全噴口を検査して旧式の折れ線が見える水束を置き換える。"""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
script=here.parent/'ignition26/run.py'
assert sys.argv[1].startswith('launch26WYZ')
text=script.read_text()
key='launch04.LOCAL=HERE'
assert text.count(key)==1
exec(compile(text.replace(key,'launch04.LOCAL=here'),str(script),'exec'),
     dict(here=here,__file__=str(script),__name__='__main__'))
