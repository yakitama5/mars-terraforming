"""撮影機の共通排他の中でのみ実行する。別版の原画を再使用しない。"""
import os
import sys
sys.dont_write_bytecode = True
from library8 import HERE, BASE, ASSETS, OUT, ENTRY, EXIT, PULL, RETURN, sha, load, write


def frames(spec):
    for token in spec.split(','):
        if '..' in token:
            a,b = map(int,token.split('..'))
            assert b>=a
            yield from range(a,b+1)
        else:
            yield int(token)


def main():
    if os.environ.get('MARS_SERIAL_LOCK') != str(ASSETS/'v6_retake_assets/cycles.lock'):
        raise RuntimeError('retake_v6/serial.py 経由で実行してください。')
    name, spec = sys.argv[1:]
    selected = tuple(frames(spec))
    assert name in (PULL, RETURN) and selected and len(selected)==len(set(selected))
    assert min(selected)>=ENTRY and max(selected)<=EXIT
    rig = BASE/'retake_v7/workshop'
    files = [HERE/n for n in ('library8.py','blocking8.py','camera8.py','relay8.py','run.py','lens_probe.py')]
    files += [rig/n for n in ('capture.py','skin_bounce.py','cradle/capture.py','cradle/pose.py',
                             'cloth/soft_light.py','cloth/textile.py')]
    files += [OUT/'depth.json', BASE/'retake_v4/scene04/launch04.py']
    recipe = {str(p.relative_to(BASE)):sha(p) for p in files}
    path = OUT/name/'settings8.json'
    if path.exists():
        assert load(path)==recipe
    else:
        write(path,recipe)
    sys.path.insert(0,str(BASE/'retake_v4/scene04'))
    import launch04
    launch04.LOCAL = HERE
    source = ASSETS/'v4_retake_assets/scene03/motion01/land.blend'
    launch04.work('relay8',source,OUT/name,['7','frames:'+spec])


if __name__=='__main__':
    main()
