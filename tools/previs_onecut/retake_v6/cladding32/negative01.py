"""第1章の新規720p原画を master/negative.fresh と同じ形式で引き渡す。"""
from functools import lru_cache
from pathlib import Path

from timeline import BASE, OUT, read, sha
from cladding32.run import FIRST, LAST

ORIGINAL = BASE/'assets/v4_retake_assets/scene01/final01'


@lru_cache(None)
def setup(folder):
    assert folder.parent == OUT/'cladding32'
    config = folder/'settings.json'
    recipe = folder/'recipe.json'
    a, r = read(config), read(recipe)
    assert a['blender'] == '5.3.1' and a['device'] == 'GPU'
    assert a['oidn_gpu'] and a['denoiser'] == 'OPENIMAGEDENOISE'
    assert not a['preview'] and a['resolution'] == [1280,720] and a['fps'] == 30
    assert a['shutter'] == .5 and a['position'] == 'CENTER'
    assert a['samples'] == 32 and a['min_samples'] == 4 and abs(a['threshold']-.025) < 1.e-6
    assert a['original'] == sha(ORIGINAL/'settings.json')
    assert a['camera'] == sha(ORIGINAL/'camera.json') == sha(folder/'camera.json')
    assert sha(ORIGINAL/'end_state.json') == sha(folder/'end_state.json')
    assert r['settings'] == sha(config) and r['silver']['unit'] == 'AUR_silver_MLI'
    assert all(sha(BASE/k) == v for k,v in r['scripts'].items())
    return r['settings'], sha(recipe)


def fresh(folder, s, f, proxy):
    assert s == 1 and FIRST <= f <= LAST and not proxy
    settings, recipe = setup(Path(folder))
    path = Path(folder)/f'frames/{f:04}.png'
    receipt = path.with_suffix('.json')
    t = read(receipt)
    assert t['G'] == t['frame'] == f and t['sha256'] == sha(path)
    assert t['settings'] == settings and t['recipe'] == recipe
    assert t['samples'] == 32 and t['motion_blur'] and t['seconds'] > 0
    return path, dict(input_hash=t['sha256'], receipt=sha(receipt), settings=settings,
                      recipe=recipe, samples=t['samples'], seconds=t['seconds'])
