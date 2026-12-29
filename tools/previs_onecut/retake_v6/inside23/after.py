import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from base import *
import reverse_hold as r
for j in range(687,722):
    frame(j)
    print(j,[(d.name,round(d.value,3)) for d in b.data.shape_keys.key_blocks if d.value>.0001])
