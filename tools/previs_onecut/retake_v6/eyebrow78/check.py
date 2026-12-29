"""旧版の純粋な配列計算だけ取り出して、支給原画で測定する。"""
import ast
from pathlib import Path
import cv2
import numpy as np
from brow import shape

root = Path(__file__).resolve().parents[1]
assets = root.parent / 'assets'
out = assets / 'v6_retake_assets/eyebrow78'
out.mkdir(exist_ok=True)


def functions(path, names):
    tree = ast.parse((root / path).read_text())
    tree.body = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name in names]
    ns = dict(np=np)
    exec(compile(tree, path, 'exec'), ns)
    return ns


raw, = (assets / 'v3_retake_models/char_von_braun_v40').glob('*.fbm/tripo_rgb_*.jpg')
rgb = cv2.imread(str(raw))[880:1880,4350:5250][::-1,::-1,::-1].copy()
hair = functions('portrait41/head.py', ['contours'])['contours']()[:,:,0]
old = functions('portrait66/pigment66.py', ['fade','masks'])['masks'](hair)
def save(name, arr):
    cv2.imwrite(str(out / (name+'.png')), np.uint8(np.clip(arr,0,255))[:,:,::-1])
roi = np.s_[390:500,100:780]
save('masks',np.vstack([rgb[roi], np.repeat(old[roi][:,:,1:2]*255,3,axis=2)]))
new = old.copy()
shape(new)
def proxy(field):
    r = rgb[roi].astype(float)/255
    base = ((r+.055)/1.055)**2.4
    hairmix = np.clip((hair[roi]-.018)/.452,0,1)[:,:,None]*.97
    oldcolor = base*(1-hairmix)+hairmix*[.033,.016,.009]
    weight = field[roi][:,:,0:1]*(.55-.48*np.clip((hair[roi]-.01)/.32,0,1)[:,:,None])
    color = (1-weight)*oldcolor+weight*.57*base
    tips = field[roi][:,:,1:2]
    return 255*(1.055*((1-tips)*color+tips*[.041,.019,.011])**(1/2.4)-.055)
a,b = proxy(old),proxy(new)
save('compare',np.vstack([rgb[roi],a,b]))
changed = (old!=new).any(2)
iy,ix = np.where(changed)
print(ix.min(),ix.max(),iy.min(),iy.max())
assert np.array_equal(old[:,:,2:],new[:,:,2:])
assert np.array_equal(old[490:],new[490:])
assert (old>=new).all() and (new>=0).all()
assert np.isfinite(new).all()
for col in [slice(20,285),slice(400,650)]:
    core = rgb[roi][:,col,0]<170
    means = [f[:,col,0][core].mean() for f in (a,b)]
    print('R', *means)
    assert abs(means[0]-means[1]) < 1


def islands(f):
    red = cv2.GaussianBlur(f[:,:,0],(5,5),1)
    stats = cv2.connectedComponentsWithStats(np.uint8(red<130))[2][1:]
    return stats[stats[:,4]<100]


print('islands', islands(a), islands(b))
assert np.array_equal(islands(a),islands(b))
gaps = cv2.connectedComponentsWithStats(np.uint8(old[:,:,1]-new[:,:,1]>.25))[2][1:]
print('gaps', gaps[gaps[:,4]>50])
assert len(gaps[gaps[:,4]>50]) == 8

for frame in [120,138]:
    path = assets / f'v6_retake_assets/scene04/still67A3/regard/{frame:04}.png'
    image = cv2.imread(str(path))[:,:,::-1]
    save(f'view{frame}', cv2.resize(image,(240,135),interpolation=cv2.INTER_AREA))
    save(f'crop{frame}', image[50:270,510:800])
