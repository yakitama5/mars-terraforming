"""時計と換算は点火の撮影と共有し、組立プログラムをこのフォルダに限って変更。"""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
script=here.parent/'ignition26/run.py'
assert sys.argv[1].startswith('launch26WY')
text=script.read_text()
key='launch04.LOCAL=HERE'
assert text.count(key)==1
exec(compile(text.replace(key,'launch04.LOCAL=here'),str(script),'exec'),
     dict(here=here,__file__=str(script),__name__='__main__'))
