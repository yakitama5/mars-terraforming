"""撮影・検査で使用する nanolize 原典を対象ファイルとGit blobの一致から復元する。"""
import hashlib
import json
from pathlib import Path
import sys
import tarfile

HERE=Path(__file__).resolve().parent
OUT=HERE.parent/'assets/v6_retake_assets'
REF=OUT/'reference'
KIT=REF/'kit'
INDEX=json.loads((HERE/'design/kit-index.json').read_text())
PIN='1eabee609a29f047d9212e2050ff4a72708984c3'
assert PIN==INDEX['commit']
FILES={x['file']:x for x in INDEX['files']}
USE=['craft.py','proofs.py','telemetry.py','prooftrack.py','people/routing.py','lensfilm/lensfilm.py']
USE+=[k for k in FILES if k.startswith('qc/')and k.endswith('.py')]

def validate(name,data):
    ent=FILES[name]
    key=f'blob {len(data)}\0'.encode()+data
    assert len(data)==ent['bytes']and hashlib.sha1(key).hexdigest()==ent['blob'],name
    return hashlib.sha256(data).hexdigest()

def extract():
    pending={k for k in USE if not (KIT/k).exists()}
    if not pending:return
    src=REF/'reference.tar.gz'
    with tarfile.open(src,'r|gz')as arc:
        for obj in arc:
            if not obj.isfile():continue
            rel=obj.name.split('/',1)[-1]
            prefix=INDEX['scope']+'/'
            if not rel.startswith(prefix):continue
            name=rel[len(prefix):]
            if name not in pending:continue
            raw=arc.extractfile(obj).read()
            validate(name,raw)
            path=KIT/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
            pending.remove(name)
            if not pending:break
    assert not pending,pending

def enable():
    paths={k:validate(k,(KIT/k).read_bytes())for k in USE}
    sys.path[:0]=[str(KIT),str(KIT/'lensfilm')]
    return paths

if __name__=='__main__':
    extract()
    hashes=enable()
    report=dict(commit=PIN,files=hashes,upstream='https://github.com/NVlabs/nanolize')
    (REF/'used.json').write_text(json.dumps(report,indent=2))
    print('VERIFIED',PIN,len(hashes))
