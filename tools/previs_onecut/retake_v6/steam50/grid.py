"""露光に使われた格子を変更せずに取り出す。Blender付属のPython。"""
import hashlib
from pathlib import Path
import sys
import numpy as np
import openvdb

def load_grid(source,field):
    g=openvdb.read(str(source),field)
    assert g.transform.voxelSize()==(.224,)*3 and g.transform.indexToWorld((0,0,0))==(0.,)*3
    data=np.zeros((320,216,144),'f')
    g.copyToArray(data,ijk=(-160,-108,-72))
    return np.ascontiguousarray(data.transpose(2,1,0))

if __name__=='__main__':
    source=Path(sys.argv[1])
    assert hashlib.sha256(source.read_bytes()).hexdigest()==sys.argv[2]
    sys.stdout.buffer.write(memoryview(load_grid(source,sys.argv[3])).cast("B"))
