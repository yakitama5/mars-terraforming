"""親指の支持を変えても初期の運指と接触を原型に照合する。"""
from pathlib import Path
src=Path(__file__).resolve().parents[1]
test=src/'opposition77/cohesion.py'
body=test.read_text()
def swap(key,value):
    global body
    assert body.count(key)==1
    body=body.replace(key,value)
swap('from opposition77 import angles,thumb','''from opposition77 import angles
    from rest81 import fold as thumb
    from relief80 import ridge''')
swap('    tissue.install(sh)','''    tissue.install(sh)
    ridge.install(sh,web=True)''')
swap('angles,thumb,grip,load,tissue','angles,thumb,grip,load,tissue,ridge')
swap('check.OUT/"opposition77"','check.OUT/"rest81"')
swap("OUT/'probes.json'","OUT/'contact84.json'")
exec(compile(body,str(test),'exec'),dict(__file__=str(test),__name__='__main__'))
