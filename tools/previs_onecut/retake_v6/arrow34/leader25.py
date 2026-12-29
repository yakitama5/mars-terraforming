"""撮影時は既存の書斎、道具、bench29 の順をそのまま使い、引出線だけ差し替える。"""
from pathlib import Path
import sys,hashlib
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
studio=here.parent/'scene04/studio.py'
drawing=here.parent/'drawing25'
bench=here.parent/'bench29'
sys.path[:0]=[str(d) for d in (here,bench,drawing)]
assert hashlib.sha256(studio.read_bytes()).hexdigest()=='523662356bca0900dfb5913bbbec413def06b9f58ff9b6ff92d419cb1e74833b'
script=studio.read_text()
hook='        dimension.install(sc)'
assert script.count(hook)==1
script=script.replace(hook,hook+'''
        import leader34, instruments25, finish29
        leader34.install(shot)
        instruments25.install(shot)
        finish29.install(shot)
        sources.extend(drawing/name for name in ('instruments25.py','graduations.py','graduations.png','run.py'))
        sources.append(bench/'finish29.py')
        sources.extend(here/name for name in ('leader34.py','leader25.py','run.py'))
        sources.append(BASE/'assets/textures_v4/tex_saturn_v_blueprint_clean.png')''')
script=script.replace('if p.parent!=HERE:continue','if p.parent not in (HERE,drawing,bench,here):continue')
script=script.replace('target=code/p.name',"target=code/('drawing25_run.py' if p==drawing/'run.py' else p.name)")
exec(compile(script,str(studio),'exec'),dict(__file__=str(studio),__name__='__main__',drawing=drawing,bench=bench,here=here))
