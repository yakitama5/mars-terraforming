"""撮影時のみ改修を組み込み、図面、灯具、顔、指の実体の署名を各原画に残す。"""
from pathlib import Path
import sys,hashlib
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
root=here.parent
studio=root/'scene04/studio.py'
drawing=root/'drawing25'
bench=root/'bench29'
arrow=root/'arrow34'
sys.path[:0]=[str(d)for d in (root,here,arrow,bench,drawing)]
assert hashlib.sha256(studio.read_bytes()).hexdigest()=='523662356bca0900dfb5913bbbec413def06b9f58ff9b6ff92d419cb1e74833b'
script=studio.read_text()
def inject(anchor,text):
    global script
    assert script.count(anchor)==1
    script=script.replace(anchor,anchor+text)
inject('        dimension.install(sc)','''
        import leader34, instruments25, finish29, emerald
        from knuckle40 import fingers
        from portrait41 import head
        leader34.install(shot)
        instruments25.install(shot)
        finish29.install(shot)
        fingers.install(shot)
        head.install(shot)
        emerald.install(shot)
        sources.extend(drawing/name for name in ('instruments25.py','graduations.py','graduations.png','run.py'))
        sources.append(bench/'finish29.py')
        sources.append(arrow/'leader34.py')
        sources.extend(here/name for name in ('emerald.py','leader25.py','run.py'))
        sources.extend(root/name for name in ('knuckle40/fingers.py','portrait41/head.py'))
        sources.append(BASE/'assets/textures_v4/tex_saturn_v_blueprint_clean.png')''')
inject("                row['graphite']=current(shot,k)","""
                if row['room'][1] and row['room'][2]:
                    row['knuckle40']=fingers.measure(shot)
                else:
                    row['outside40']=dict(actor=row['room'][1],props=row['room'][2])""")
inject("                    from occupied import export","\n                    fingers.include_in_matte()")
script=script.replace('if p.parent!=HERE:continue',"if p.parent not in (HERE,drawing,bench,here,arrow,root/'knuckle40',root/'portrait41'):continue")
script=script.replace('target=code/p.name',"target=code/('drawing25_run.py' if p==drawing/'run.py' else p.name)")
scope=dict(__file__=str(studio),__name__='__main__',drawing=drawing,bench=bench,here=here,arrow=arrow,root=root)
exec(compile(script,str(studio),'exec'),scope)
