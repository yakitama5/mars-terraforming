"""原板ファイルはそのまま、撮影プロセス内で材質の初期化とレシピだけを拡張。"""
from pathlib import Path
import sys,hashlib
sys.dont_write_bytecode=True
addon=Path(__file__).resolve().parent
sys.path.insert(0,str(addon))
import leader
studio=addon.parent/'scene04/studio.py'
assert hashlib.sha256(studio.read_bytes()).hexdigest()=='523662356bca0900dfb5913bbbec413def06b9f58ff9b6ff92d419cb1e74833b'
script=studio.read_text()
hook='        dimension.install(sc)'
assert script.count(hook)==1
script=script.replace(hook,hook+'''
        leader.install(shot)
        if folder.name not in ('drawing25A','previewDrawing25A'):
            import instruments25
            instruments25.install(shot)
            sources.extend(addon/name for name in ('instruments25.py','graduations.py','graduations.png'))
        sources.extend(addon/name for name in ('leader.py','leader25.py','run.py'))
        sources.append(BASE/'assets/textures_v4/tex_saturn_v_blueprint_clean.png')''')
script=script.replace('if p.parent!=HERE:continue','if p.parent not in (HERE,addon):continue')
exec(compile(script,str(studio),'exec'),dict(__file__=str(studio),__name__='__main__',leader=leader,addon=addon))
