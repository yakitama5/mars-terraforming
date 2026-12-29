"""原板のCPU検査を再利用。完成材質を組み、矢じりと両方の線分を投影する。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
lab=Path(__file__).resolve().parent
src=lab.parent/'drawing25/inspect25.py'
sys.path[:0]=[str(lab),str(lab.parent/'bench29')]
import leader34 as leader
script=src.read_text().replace(', leader, vellum',', vellum')
script=script.replace("OUT/'drawing25qa'", "check.OUT/'arrow34'").replace("HERE/'leader.py'","lab/'leader34.py'")
script=script.replace('    leader.install(sh)','''    import instruments25, finish29
    leader.install(sh)
    instruments25.install(sh)
    finish29.install(sh)''')
script=script.replace("    names={BODY", """    elbow=pix(*leader.elbow(a,b))
    points['arrow']=np.vstack([np.linspace(pix(*c),elbow,16),np.linspace(elbow,pix(*a),16)])
    points['head']=np.array([pix(*p) for p in leader.triangle()])
    names={BODY""")
script=script.replace("grade['mark']=check.current","grade['paper']=m.tolist()\n        grade['mark']=check.current")
exec(compile(script,str(src),'exec'),dict(__file__=str(src),__name__='__main__',lab=lab,leader=leader))
