import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from blade_scan import *
import blade
for ob in sc.objects:
    if ob.name.startswith(blade.BANK):print(ob.name,ob.data.users,ob.data.shape_keys)
print(blade.apply(sc))
