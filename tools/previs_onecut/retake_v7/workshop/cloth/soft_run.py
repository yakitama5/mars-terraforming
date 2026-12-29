"""Cloth02 の5コマ試写。採用条件の検査後だけ、残る128コマを収録する。"""
import os
import sys
sys.dont_write_bytecode = True
from soft_config import HERE, BASE, ASSETS, STORE, FIRST, ORIGINAL, SHOTS, FRAMES, read, write, sha
import filming


def verify():
    files = filming.verify()
    assert read(FIRST/'rig.json') == files
    cpu = read(STORE/'preflight.json')
    assert cpu['shader']==sha(HERE/'textile.py') and cpu['complexion']==sha(HERE/'soft_light.py')
    for f in SHOTS:
        row = cpu['samples'][str(f)]
        assert row['vertices']==111079 and row['knuckle40'] and row['exposure']==1.
    for f in (45,176,177):
        assert cpu['samples'][str(f)]['exposure']==0.
    for name in ('soft_light.py','soft_config.py','soft_checks.py','soft_capture.py','soft_run.py'):
        files['cloth/'+name]=sha(HERE/name)
    return files


def approved():
    gate = read(STORE/'approval.json')
    assert gate['accepted'] and gate['comparison']==sha(STORE/'comparison.json')
    assert gate['rig']==sha(STORE/'rig.json')
    comparison = read(STORE/'comparison.json')
    assert [r['frame'] for r in comparison]==list(SHOTS)
    for row in comparison:
        f = row['frame']
        assert sha(STORE/f'frames/{f:04}.json') == row['capture_sha256']
        assert sha(STORE/f'mattes/{f:04}.npz') == row['matte_sha256']
        assert sha(STORE/f'plates/{f:04}.png') == row['plate']
        assert -8. <= row['regions']['face']['Y_shift'] <= -4.
        assert row['projection']['missing']==0 and row['projection']['identical']
        assert row['foreground'] and not any(row['ocean']['protected'].values())
        assert row['ocean']['new_clip']==0
    return tuple(f for f in FRAMES if f not in SHOTS)


def main():
    assert len(sys.argv)==2 and sys.argv[1] in ('pilot','remaining')
    if os.environ.get('MARS_SERIAL_LOCK') != str(ASSETS/'v6_retake_assets/cycles.lock'):
        raise RuntimeError('V6 との共有排他が必要です。')
    files = verify()
    receipt = STORE/'rig.json'
    if receipt.exists():
        assert read(receipt) == files
    else:
        assert sys.argv[1]=='pilot'
        write(receipt,files)
    frames = SHOTS if sys.argv[1]=='pilot' else approved()
    assert len(frames)==(5 if sys.argv[1]=='pilot' else 128)
    sys.path.insert(0, str(BASE/'retake_v4/scene04'))
    import launch04
    launch04.LOCAL = HERE
    source = ASSETS/'v4_retake_assets/scene03/motion01/land.blend'
    launch04.work('soft_capture', source, STORE, ['7','frames:'+','.join(map(str,frames))])


if __name__ == '__main__':
    main()
