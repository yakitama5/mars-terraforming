"""既存の蒸気による散乱と遮蔽。露光の中心で読んだ格子を、シャッター内の視線ごとに再積分する。"""
from pathlib import Path
from functools import lru_cache
import numpy as np
import subprocess
from timeline import OUT
HOME=Path(__file__).resolve().parent
PYTHON='/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13'
FOLDER=OUT/'scene05/trench'

@lru_cache(maxsize=2)
def unpack(index,expected,field='density'):
    path=FOLDER/f'trace{index:04}.vdb'
    data=subprocess.check_output([PYTHON,'-I','-B',HOME/'grid.py',path,expected,field])
    a=np.frombuffer(data,dtype='f').reshape(144,216,320)
    assert a.shape==(144,216,320) and a.dtype==np.float32
    assert np.isfinite(a).all() and a.min()>=0 and a.flags.c_contiguous
    return a

EMPTY=np.zeros((1,),'f')

def material(row):
    record=row['vfx']['quench']
    if not record:return EMPTY,0.
    assert row['frame']+86==record['frame']
    value=row['screening']['pressure']['quench'] if 'screening' in row else record['gain']
    assert 0.<=value<=2.533
    if value<=.0001:return EMPTY,0.
    return unpack(record['frame'],record['sha256']),value
