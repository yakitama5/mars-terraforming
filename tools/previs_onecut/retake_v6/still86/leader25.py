"""背景色の上書きを廃し、本人の肌の材質と同じ光に眉を置く。"""
from pathlib import Path
base=Path(__file__).resolve().parents[1]
previous=base/'still83/leader25.py'
script=previous.read_text()

def swap(anchor,change):
    global script
    assert script.count(anchor)==1
    script=script.replace(anchor,change)

swap('from brow82 import arch','from still86 import follicle as arch')
swap("'still83/run.py','still83/leader25.py'","'still83/run.py','still83/leader25.py','still86/follicle.py','still86/run.py','still86/leader25.py'")
swap("root/'brow82'):continue","root/'brow82',root/'still86'):continue")
swap("if p.parent==root/'still83' else p.name","if p.parent==root/'still83' else 'still86_'+p.name if p.parent==root/'still86' else p.name")
exec(compile(script,str(previous),'exec'),dict(__file__=str(previous),__name__='__main__'))
