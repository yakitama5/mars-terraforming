"""still79 の姿勢で左前腕と甲の変化を照合。CPU の頂点検査だけを実行。"""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
fixture = root/'thenar75/test.py'
test = fixture.read_text().replace('OUT=check.OUT/"thenar75"', 'OUT=check.OUT/"relief80"')
test = test.replace('    compare_pose.install(sh)', '''    from opposition77 import thumb
    from fingers76 import grip
    from relief80 import ridge
    thumb.position()
    compare_pose.install(sh)''')
test = test.replace('    before={}', '''    grip.install(sh)
    tissue.install(sh)
    before={}''')
test = test.replace('    tissue.install(sh)\n    rows=[]', '    ridge.install(sh)\n    rows=[]')
test = test.replace("sha(Path(tissue.__file__))", "sha(Path(ridge.__file__))")
test = test.replace("fingers.read(m,'T75 force')", "fingers.read(m,'R80 area')")
test = test.replace("        if f>=155:", """        if f==120:
            mask=fingers.read(m,'R80 area')>.9
            print('AREA',mask.sum(),np.percentile(dx[mask],[25,50,75,95]),flush=True)
        if f>=155:""")
exec(compile(test, str(fixture), 'exec'), dict(__file__=str(fixture), __name__='__main__'))
