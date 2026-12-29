"""書斎。母指の先と付け根、橈側の稜、額にかかる眉の質感。"""
from pathlib import Path
base=Path(__file__).resolve().parents[1]
previous=base/'still79/leader25.py'
script=previous.read_text()

def swap(anchor, change):
    global script
    assert script.count(anchor)==1,anchor
    script=script.replace(anchor,change)

swap('from opposition77 import thumb','from rest81 import fold as thumb')
swap('        tissue.install(shot)','''        tissue.install(shot)
        from relief80 import ridge
        ridge.install(shot,web=True)''')
swap('        brow.install(shot)','''        brow.install(shot)
        from brow82 import arch
        arch.install(shot)
        sources.extend(root/name for name in ('relief80/ridge.py','rest81/fold.py','brow82/arch.py',
                                               'still83/run.py','still83/leader25.py'))''')
swap("root/'still79'):continue","root/'still79',root/'still83',root/'relief80',root/'rest81',root/'brow82'):continue")
swap("if p.parent==root/'still79' else p.name","if p.parent==root/'still79' else 'still83_'+p.name if p.parent==root/'still83' else p.name")
exec(compile(script,str(previous),'exec'),dict(__file__=str(previous),__name__='__main__'))
