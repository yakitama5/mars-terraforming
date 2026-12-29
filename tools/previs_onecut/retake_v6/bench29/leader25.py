"""drawing25B のソースを署名検査後、追加材質だけを有効化。"""
from pathlib import Path
import sys,hashlib
sys.dont_write_bytecode=True
lab=Path(__file__).resolve().parent
sys.path.insert(0,str(lab))
src=lab.parent/'drawing25/leader25.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='dd219f520de0981e76a1f13eba2d4e3a4e470ced01eda7875409c9d7d5c35bf2'
hook='            instruments25.install(shot)'
code=src.read_text()
assert code.count(hook)==1
code=code.replace(hook,hook+'''
            import finish29
            finish29.install(shot)
            sources.extend(lab/item for item in ('finish29.py','leader25.py','run.py'))''')
code=code.replace("dict(__file__=str(studio),","dict(__file__=str(studio),lab=lab,")
# ベースの同名の入口と混ぜない。
code=code.replace("if p.parent not in (HERE,addon):continue","if p.parent not in (HERE,addon,lab):continue")
code=code.replace("exec(compile(script,", """script=script.replace('target=code/p.name',"target=code/(('bench29_'+p.name) if p.parent==lab else p.name)")
exec(compile(script,""")
exec(compile(code,str(src),'exec'),dict(__file__=str(src),__name__='__main__',lab=lab))
