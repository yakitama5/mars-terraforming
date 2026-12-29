"""機体上と無限遠の方向を追跡し、同じ領域で色、細部、露光を照合する。"""
from functools import lru_cache
import sys

import cv2
import numpy as np

from lens_run import BASE, OUT, HULL, STORE
from review import S1, camera, project, label
from develop import dump, read, sha, write, get, stock
from device_log import collect

sys.path.append(str(BASE / 'retake_v4/scene02'))
from linear import layers

SELECTED = STORE / 'Selected'
STAGE = {r['G']: r for r in read(SELECTED / 'index.json')}
PARTS = read(HULL / 'recipe.json')['silver']['hull']['bounds']
PIXEL = np.array([639.5, 359.5])


def sky(xy, f):
    # G230 の恒星方向を各時刻のカメラへ投影し直す。無限遠なので並進は掛けない。
    before, after = S1[230], S1[f]
    a, b = [np.asarray(c['camera_world'])[:3, :3] for c in (before, after)]
    uv = (np.array(xy) - PIXEL) * [1., -1.]
    ray = np.r_[uv / (1280*before['lens_mm']/before['sensor_mm']), -1.]
    v = np.linalg.solve(b, a @ ray)
    scale = -1280*after['lens_mm']/(after['sensor_mm']*v[2])
    return PIXEL + v[:2]*[1., -1.]*scale


def center(f):
    return np.array(S1[f]['bounds']).mean(axis=0) * [1280, 720]


def rect(xy, w, h):
    x, y = np.rint(xy).astype(int)
    assert w <= x <= 1280-w and h <= y <= 720-h
    return np.s_[y-h:y+h, x-w:x+w]


@lru_cache
def regions(f):
    return dict(ship=rect(center(f), 34, 15),
                near=rect(sky([370, 523], f), 35, 21),
                stars=rect(sky([260, 360], f), 53, 51),
                sky=rect(sky([200, 185], f), 70, 63),
                mars=rect(sky([827, 203], f), 90, 95))


def pose(f):
    r = S1[f]
    near, far = (f-.5, f+.5)
    lens = r['lens_mm']
    coc = (lens*lens / r['fstop'] / (1000*r['focus_m']-lens)) * 1280 / r['sensor_mm']
    screen = {}
    for name in ('wing_aft_L', 'wing_aft_R'):
        xyz = np.mean(PARTS[name]['corners'], axis=0)
        a, b = [project(xyz, camera(1,t)) for t in (near, far)]
        screen[name] = dict(xy=project(xyz, camera(1,f)).tolist(), speed=float(np.linalg.norm(b-a)))
    d, _ = stock.skyplate.surface(1, f, 720, 1280)
    x, y = center(f)
    limb = np.where(d[int(y)] > 0)[0]
    boundary = float(limb[0] - S1[f]['bounds'][1][0]*1280) if len(limb) else None
    return dict(lens=lens, coc_px=coc, focus=r['focus_m'], fstop=r['fstop'],
                ev=r['exposure_ev'], shutter=r['shutter_frames'], rotation=r['pan_deg_s'],
                star_speed=float(np.linalg.norm(sky([370,523], far)-sky([370,523], near))),
                center=[x, y], parts=screen, gap_px=boundary)


def metrics(image, f):
    y = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype('f') if image.ndim == 3 else image.astype('f')
    lap = cv2.Laplacian(y, cv2.CV_32F)
    grad = sum(cv2.Sobel(y, cv2.CV_32F, j, 1-j, ksize=1)**2 for j in (1,0))
    data = {}
    for name, region in regions(f).items():
        a = y[region]
        edge = float(lap[region].std())
        slope = float(np.sqrt(grad[region].mean()))
        data[name] = dict(mean=float(a.mean()), peak=float(a.max()), rms=float(a.std()),
                          edge=edge, slope=slope, sharp=edge/max(.01, slope))
    return data


def hardware(root, name, groups):
    lines = (root / (name + '.log')).read_text(errors='replace').splitlines()
    rows, segment = [], []
    for line in lines:
        if not line.startswith('SHOT '):
            segment.append(line)
            continue
        _, mode, n, seconds = line.split()
        f = int(n)
        assert (mode, f) == groups[len(rows)]
        entry, = collect([*segment, f'SHOT {n} {seconds}'], [f], 'Apple M5 Pro')
        segment.clear()
        ticket = root / f'{mode}/{f:04}.json'
        data = read(ticket)
        assert abs(entry['seconds']-data['seconds']) <= .00051
        assert sha(ticket.with_suffix('.exr' if mode == 'area' else '.png')) == data['sha256']
        rows.append(dict(frame=f, group=mode, seconds=entry['seconds'], ticket=sha(ticket)))
    assert len(rows) == len(groups)
    return rows


def display(image, f, title):
    crop = rect(center(f) + [-22, 0], 87, 36)
    close = cv2.resize(image[crop], None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    return label(close, f'G{f}   {title}')


def camera_check(first=218, last=249):
    data = []
    for f in range(first, last+1):
        row = STAGE[f]
        raw = BASE / row['input']
        final = SELECTED / f'plates/{f:04}.png'
        assert sha(raw) == row['raw_sha256'] and sha(final) == row['sha256']
        data.append(dict(G=f, camera=pose(f), raw=metrics(get(raw), f),
                         selected=metrics(get(final), f)))
    dump(OUT/'diagnosis/camera.json', data)
    return data


def passes(path, f):
    data = layers(path)
    result = {}
    for name, token in (('linear', 'Noisy Image'), ('oidn', 'Combined')):
        # 両方を同じ線形輝度の平方根に写す。AgX・グレア・レンズ粒状の処理前。
        prefix = next(k[:-1] for k in data if k.endswith(f'.{token}.G') and not k.startswith('Composite'))
        y = sum(weight * data[prefix+c] for c, weight in zip('RGB', [.2126, .7152, .0722]))
        value = 255 * np.sqrt(np.clip(y, 0., 1.))
        result[name] = metrics(value, f)
    for k, v in data.items():
        if 'Sample Count' in k:
            result['samples'] = {name: np.percentile(v[region], [0, 25, 50, 75, 100]).tolist()
                                 for name, region in regions(f).items()}
    return result


def check(take):
    root = OUT/take
    recipe = read(root/'settings.json')
    config = [(k,f) for k in recipe['modes'] for f in recipe['frames']]
    checks = hardware(root, 'camera_probe', config)
    records, pages = [], []
    for f in recipe['frames']:
        control = get(BASE/STAGE[f]['input'])
        item = dict(G=f, hull=metrics(control,f))
        line = [display(control, f, 'Hull01')]
        for group in recipe['modes']:
            file = root / f'{group}/{f:04}.png'
            meta = read(file.with_suffix('.json'))
            frame = get(file)
            row = dict(agx=metrics(frame,f), mean=float(cv2.absdiff(control, frame).mean()))
            if 'exr' in meta:
                exr = file.with_suffix('.exr')
                assert sha(exr) == meta['exr']
                row.update(passes(exr, f))
            item[group] = row
            line.append(display(frame, f, group))
        records.append(item)
        pages.append(np.hstack(line))
    write(root/'probe.png', np.vstack(pages))
    dump(root/'measure.json', dict(hardware=checks, records=records))
    print('VERIFIED', len(checks), root/'probe.png')


if __name__ == '__main__':
    camera_check()
    if len(sys.argv) > 1:
        check(sys.argv[1])
