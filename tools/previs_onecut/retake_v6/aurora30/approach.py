"""凍結済みの第7章の起動時に、噴流の関数と機体の仕上げだけを差し替える。"""
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.append(str(here))
import vacuum

original = here.parent/'scene07/approach.py'
setup, marker, tail = original.read_text().partition('\nshot.run(folder,*args)')
assert marker and not tail.strip()
scope = {'__file__': str(original), '__name__': 'aurora_approach'}
exec(compile(setup, str(original), 'exec'), scope)

shot = scope['shot']
if scope['folder'].name.startswith('aurora30D'):
    import ballistic
    vacuum.distribution=ballistic.distribution
elif scope['folder'].name.startswith('aurora30C'):
    import freejet
    vacuum.distribution=freejet.distribution
elif scope['folder'].name!='aurora30A':
    import dilation
    dilation.attach(vacuum)
import thrusters
assert (thrusters.START, thrusters.RING, thrusters.LENGTH) == (-1.411, -18., 24.)
thrusters.beam = vacuum.beam
scope['shuttle'].skin = vacuum.decorate(scope['shuttle'].skin)
# 元の撮影コードと今回の入口をどちらも再開署名に含める。
old_code = shot.code
def code():
    added=[here/'dilation.py'] if scope['folder'].name!='aurora30A' else []
    if scope['folder'].name.startswith('aurora30C'):added=[here/'freejet.py']
    if scope['folder'].name.startswith('aurora30D'):added=[here/'ballistic.py']
    return {**old_code(), **shot.signature(original, here/'run.py', here/'approach.py', here/'vacuum.py',*added)}
shot.code = code
shot.run(scope['folder'], *scope['args'])
