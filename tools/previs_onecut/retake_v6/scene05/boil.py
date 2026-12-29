"""点火前の流速を引き継ぎ、長い燃焼に合わせて蒸気・煤・熱を実時間で積分する。"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

BASE=Path(__file__).resolve().parents[2]
ROOT=BASE/'assets/v6_retake_assets'
OUT=ROOT/'scene05/trench'
SYS=BASE/'v3'
sys.path.insert(0,str(SYS))
import pressure

def source():
    # 格子時計 = Scene 5 F + 86、点火230、推力確立374、離床431。
    shader=(SYS/'pyro.swift').read_text()
    for a,b in [
        ('float power=smoothstep(229.f,242.f,f);',
         'float power=.153*smoothstep(229.f,248.f,f)+.847*smoothstep(231.f,374.f,f);'),
        ('float fade=1.-smoothstep(291.f,319.f,f);',
         'float fade=1.-smoothstep(502.f,591.f,f);'),
        ('smoothstep(256.f,302.f,f)','smoothstep(364.f,454.f,f)'),
        ('float4(.791,.429,.147,.0)','float4(.646,.396,.182,.0)')]:
        assert shader.count(a)==1
        shader=shader.replace(a,b)
    return shader

def volume(n,deck=True):
    assert deck
    return OUT/f'trace{n:04d}.vdb'

def prepare():
    assert os.environ['MARS_SERIAL_LOCK']==str(ROOT/'cycles.lock')
    OUT.mkdir(parents=True,exist_ok=True)
    swift=OUT/'trench.swift'
    text=source()
    if swift.exists():assert swift.read_text()==text
    swift.write_text(text)
    todo=[n for n in range(230,630) if not volume(n).with_suffix('.json').exists()
          and not (OUT/f'mix{n:04d}.bin').exists()]
    if todo:
        subprocess.run(['swiftc','-O','-module-cache-path',OUT/'modules',swift,'-o',OUT/'jet'],check=True)
        with (OUT/'integrate.log').open('a')as log:
            subprocess.run([OUT/'jet',OUT,'deck',*map(str,todo)],check=True,stdout=log)
    print('VERIFIED GPU',len(todo),hashlib.sha256(text.encode()).hexdigest())

def convert():
    pressure.volume=volume
    pressure.folder=lambda deck:OUT
    for n in range(230,630):
        if not pressure.validate(n,True):pressure.save(n,True)
    assert all(pressure.validate(n,True) for n in range(230,630))
    rows=[json.loads(volume(i).with_suffix('.json').read_text())for i in range(230,630)]
    (OUT/'simulation.json').write_text(json.dumps(dict(source=hashlib.sha256(source().encode()).hexdigest(),
        source_frame_offset=86,cells=320*216*144,step_seconds=1/60,frames=rows),indent=2))
    print('VERIFIED VDB',len(rows))

if __name__=='__main__':
    {'compute':prepare,'convert':convert}[sys.argv[1]]()
