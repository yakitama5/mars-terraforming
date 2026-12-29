"""安定した書斎テイクを保持し、新しい3つの加工を撮影時だけ追加。"""
from pathlib import Path
here=Path(__file__).resolve().parent
studio=here.parent/'opal43/leader25.py'
script=studio.read_text()
def replace(where,how):
    global script
    assert script.count(where)==1,where
    script=script.replace(where,how)
replace('        fingers.install(shot)','''        fingers.install(shot)
        from palm56 import hand
        hand.install(shot)''')
replace('        emerald.install(shot)','''        emerald.install(shot)
        from cornea57 import optics
        from glass58 import links
        optics.install(shot)
        links.install(shot)
        sources.extend(root/name for name in ('palm56/hand.py','cornea57/optics.py','glass58/links.py','glass58/leader25.py','glass58/run.py'))''')
replace("root/'portrait41'):continue","root/'portrait41',root/'cornea57',root/'palm56',root/'glass58'):continue")
replace("else p.name)","else 'glass58_'+p.name if p.parent==root/'glass58' else p.name)")
exec(compile(script,str(studio),'exec'),dict(__file__=str(studio),__name__='__main__'))
