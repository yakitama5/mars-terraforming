"""第7章の F271 からは監督版の噴射を保つ。材質は双方が組み上がった後で追加する。"""
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from takes import EARLY, HERE, LATE, REF, STORE, V6, frames

assert os.environ['MARS_SERIAL_LOCK'] == str(REF / 'cycles.lock')
args = sys.argv[sys.argv.index('--')+1:]
dest = Path(args[0])
assert dest.parents[1] == STORE and dest.name in (EARLY, LATE)
assert args[1] == 'native' and args[2].startswith('frames:')
assert args[3:] == ['--cycles-device', 'METAL']
frames(dest.name, args[2].removeprefix('frames:'))
if dest.name == EARLY:
    path = V6 / 'scene07/approach.py'
    call = 'shot.run(folder,*args)'
else:
    path = V6 / 'aurora30/approach.py'
    call = "shot.run(scope['folder'], *scope['args'])"
script, marker, remaining = path.read_text().rpartition('\n' + call)
assert marker and not remaining.strip()
env = {'__file__': str(path), '__name__': 'ship_v6'}
exec(compile(script, str(path), 'exec'), env)
scope = env if dest.name == EARLY else env['scope']
shot, shuttle = scope['shot'], scope['shuttle']
assert scope['folder'] == dest
if dest.name == LATE:
    assert env['vacuum'].distribution == env['ballistic'].distribution
    assert env['thrusters'].beam == env['vacuum'].beam
import coatings


skin, code0 = shuttle.skin, shot.code


def surface(ship, take):
    report = skin(ship, take)
    report['hull'] = coatings.install(ship.items, shuttle, 7)
    return report


def signature():
    return {**code0(), **shot.signature(path, HERE / 'returning.py', *coatings.scripts())}


shuttle.skin = surface
shot.code = signature
shot.run(dest, *scope['args'])
