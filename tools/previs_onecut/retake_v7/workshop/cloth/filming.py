"""排他中だけ、独立した材質試写を許可する。"""
import os
import sys
sys.dont_write_bytecode = True
from cloth_config import HERE, BASE, ASSETS, STORE, ORIGINAL, SHOTS, read, write, sha


def verify():
    proof = read(ORIGINAL/'proof.json')
    assert proof['samples'] == 284 and proof['max_collisions'] == 0
    assert proof['cloth']['flips'] == 0
    assert all(sha(ORIGINAL/k) == v for k,v in proof['checks'].items())
    files = read(ORIGINAL/'rig.json')
    assert all(sha(HERE.parent/k) == v for k,v in files.items())
    cpu = read(STORE/'preflight.json')
    assert cpu['shader'] == sha(HERE/'textile.py')
    for f in SHOTS:
        row = cpu['samples'][str(f)]
        assert row['vertices'] == 111079 and row['knuckle40'] and row['exposure'] == 1.
    for f in (45, 176, 177):
        assert cpu['samples'][str(f)]['exposure'] == 0.
    for name in ('filming.py','capture.py','textile.py','cloth_config.py','check.py','scan.py'):
        files['cloth/'+name] = sha(HERE/name)
    return files


def capture():
    if os.environ.get('MARS_SERIAL_LOCK') != str(ASSETS/'v6_retake_assets/cycles.lock'):
        raise RuntimeError('V6 との共有排他が必要です。')
    files = verify()
    receipt = STORE/'rig.json'
    if receipt.exists():
        assert read(receipt) == files
    else:
        write(receipt, files)
    sys.path.insert(0, str(BASE/'retake_v4/scene04'))
    import launch04
    launch04.LOCAL = HERE
    source = ASSETS/'v4_retake_assets/scene03/motion01/land.blend'
    launch04.work('capture', source, STORE, ['7', 'frames:'+','.join(map(str,SHOTS))])


if __name__ == '__main__':
    capture()
