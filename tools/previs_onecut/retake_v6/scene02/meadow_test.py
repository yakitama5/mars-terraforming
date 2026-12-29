import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from meadow_probe import *
import meadow
print(meadow.apply(sc))
