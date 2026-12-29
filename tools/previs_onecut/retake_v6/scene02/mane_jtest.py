import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mane_j import *
arm=next(actors(sc))[0]
b=bodies[0]
prepare()
for f in range(652,661):
    settime(f)
    k=b.data.shape_keys.key_blocks['Rolling hem over right thigh']
    print(f,k.value,arm.pose.bones['R_Thigh'].vector.normalized().x)
for f in [612,639,655]:
    settime(f)
    project_light(f,'trial')
