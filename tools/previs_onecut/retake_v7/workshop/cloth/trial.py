"""5枚を同じ色工程で現像し、衣装・顔・髪・手と窓の遮蔽を比較する。"""
import sys
sys.dont_write_bytecode = True
import cv2
import numpy as np
from cloth_config import HERE, STORE, ORIGINAL, SHOTS, read, write, sha
from filming import verify
from zones import project, surfaces

sys.path[:0] = [str(HERE.parent), str(HERE.parents[1])]
from develop import develop, audit
from ocean import cradle, cradle_bake


def compare_matte(f, take):
    old = ORIGINAL/f'mattes/{f:04}.npz'
    new = take/f'mattes/{f:04}.npz'
    info = read(take/f'frames/{f:04}.json')['foreground']
    assert sha(new) == info['sha256']
    with np.load(new) as mask, np.load(old) as old_mask:
        coverage = mask['coverage']
        assert np.array_equal(coverage, old_mask['coverage'])
    assert int(np.count_nonzero(coverage)) == info['pixels']
    with np.load(STORE/f'scan{f}.npz') as data:
        tags = data['tags']
        left = np.isin(np.char.rstrip(tags,'123'),
                       ['L_Hand','L_Index','L_Mid','L_Ring','L_Pinky','L_Thumb'])
        tri = data['triangles']
        tri = tri[left[tri].all(1)]
        x, y, z = data['xyz'].T
        p = data['focal']
        pixel = np.stack((640.-x*p/z,360.+y*p/z,-z),axis=1)
        inside = np.isfinite(surfaces(pixel,tri,1280,720)[0])
        missing = int(np.count_nonzero(inside & (coverage == 0)))
        assert missing == 0 and int(inside.sum()) > 500
    return dict(sha256=sha(new), identical=sha(new) == sha(old),
                projected=int(inside.sum()), missing=missing, protected=info['pixels'])


def reflection(take, destination):
    # 旧版のファイルは読み取り専用。再投影した差分は試写フォルダにだけ置く。
    b = cradle_bake.module('bake')
    old_paths = b.paths

    def paths(g):
        f = g-1384
        if not 45 <= f <= 177:
            return old_paths(g)
        src = take if f in SHOTS else ORIGINAL
        return (src/f'plates/{f:04}.png', src/f'frames/{f:04}.json', src/f'mattes/{f:04}.npz')

    b.paths = paths
    b.MAPS = destination/'maps'
    b.MAPS.mkdir(exist_ok=True)
    b.LIB = cradle_bake.WORK/b.LIB.name
    assert b.LIB.is_file()
    test = cradle_bake.module('review')
    test.MAPS = b.MAPS
    test.b = b
    test.STILLS = destination/'window'
    test.STILLS.mkdir(exist_ok=True)

    def check(f):
        g = f+1384
        b.render(g)
        p = b.MAPS/f'{g:04}.png'
        diff = cv2.imread(str(p))
        old = cradle.MAPS/p.name
        before = cv2.imread(str(b.paths(g)[0]))
        after = cv2.addWeighted(before, 1., diff, 1., -128.)
        _, horizon, fg, x, _ = b.camera(g)
        row, _ = test.photo_checks(g, before, after, fg, horizon, x, horizon[round(x)])
        row['identical'] = sha(old) == sha(p)
        mismatch = cv2.absdiff(diff,cv2.imread(str(old)))
        row['difference_pixels'] = int(np.any(mismatch,axis=2).sum())
        row['difference_peak'] = int(mismatch.max())
        return row

    return check


def label(image, text, chosen=False):
    h,w = image.shape[:2]
    card = np.empty((h+28,w+4,3), np.uint8)
    card[:] = (21,18,15)
    card[26:-2,2:-2] = image
    cv2.putText(card,text,(9,18),cv2.FONT_HERSHEY_SIMPLEX,.51,
                (121,194,249) if chosen else (191,204,213),1,cv2.LINE_AA)
    return card


def region_metrics(f, a, b):
    fields = project(f)
    y0, y1 = [cv2.cvtColor(im.astype('f'), cv2.COLOR_BGR2GRAY) for im in (a,b)]
    delta = y1-y0
    low0, low1 = [cv2.GaussianBlur(y, (0,0), 1.4) for y in (y0, y1)]
    detail0 = low0-cv2.GaussianBlur(y0, (0,0), 5.5)
    detail1 = low1-cv2.GaussianBlur(y1, (0,0), 5.5)
    result = {}
    for name in ('arm','face','hair','hand','highlights','fold','ridge','empty'):
        if name == 'highlights':
            m = fields['face'] & (fields['sebum']>.36)
        elif name == 'fold':
            m = fields['arm'] & (fields['valley']>.91)
        elif name == 'ridge':
            m = fields['arm'] & (fields['valley']<-.91)
        elif name == 'empty':
            m = np.zeros((720,1280),bool)
            m[92:255,90:572] = True
        else:
            m = fields[name]
        mask = cv2.erode(m.astype('u1'),np.ones((7,7),'u1')) > 0
        if np.count_nonzero(mask) < 80:
            continue
        d = delta[mask]
        result[name] = dict(pixels=int(mask.sum()), Y_mean=float(y0[mask].mean()),
                            Y_shift=float(d.mean()), Y_mae=float(np.abs(d).mean()),
                            Y_p95=float(np.percentile(np.abs(d),95)),
                            detail=[float(z[mask].std()) for z in (detail0,detail1)],
                            new_clipped=int(np.sum((b[mask]==255)&(a[mask]<255))))
    return result


def tiles(a, b, f, control=False):
    # 実寸比較は同一の長方形から。明暗差の拡大は検査用の三列目だけ。
    starts = {67:(800,218),87:(800,203),125:(756,171),149:(730,117),160:(691,112)}
    x,y = starts[f]
    crop = np.s_[y:y+478,x:x+480]
    delta = np.clip(128.+(b.astype('f')-a)*5.,0.,255.).astype('u1')
    second_name = 'Control' if control else STORE.name
    first, second = label(a[crop],f'Cradle01   G{f+1384}'), label(b[crop],f'{second_name}   G{f+1384}',True)
    return np.hstack((first,second,label(delta[crop], f'5 x ({second_name} - Cradle01) + 128')))


def detail(a, b, f):
    # 比較用の2倍表示。シャープネスやトーンを変えない。
    boxes = {67: [(992,225,'Cheek')], 87: [(933,190,'Hair'),(986,459,'Linen')],
             149: [(872,323,'Response')], 160: [(811,300,'Turn')]}
    crops = []
    for x, y, name in boxes.get(f, []):
        cells = []
        for image, tag in ((a, 'Cradle01'), (b, STORE.name)):
            clip = image[y:y+236,x:x+288]
            assert clip.shape == (236,288,3)
            scale = cv2.resize(clip,(576,472), interpolation=cv2.INTER_LINEAR)
            cells.append(label(scale,f'{tag}   G{f+1384}   {name}   2x',tag==STORE.name))
        crops.append(np.hstack(cells))
    return crops


def assess(take, destination):
    destination.mkdir(exist_ok=True)
    check = reflection(take,destination)
    snapshots = []
    close = []
    frames = []
    for f in SHOTS:
        filename = f'{f:04}.png'
        b, info = develop(take, f)
        record = info['input'].with_suffix('.json')
        audit.check(record)
        prior = read(ORIGINAL/'frames'/record.name)
        row = read(record)
        for k in ('camera','sky','sea','lights','assembly_clock','knuckle40',
                  'settings','samples','grain','bounces','graphite','registration'):
            assert row[k] == prior[k], (f,k)
        a = cv2.imread(str(ORIGINAL/'plates'/filename))
        assert a.shape == b.shape == (720,1280,3) and b.dtype == np.uint8
        out = take/'plates'/filename
        if out.exists():
            assert np.array_equal(cv2.imread(str(out)), b)
        else:
            assert take == STORE
            out.parent.mkdir(exist_ok=True)
            assert cv2.imwrite(str(out),b,[cv2.IMWRITE_PNG_COMPRESSION,2])
        projection = compare_matte(f, take)
        reflection_row = check(f)
        tile = tiles(a,b,f,control=take==ORIGINAL)
        assert cv2.imwrite(str(destination/f'G{f+1384}.png'), tile)
        snapshots.append(tile)
        if take == STORE:
            close.extend(detail(a,b,f))
        frames.append(dict(frame=f, G=f+1384, plate=sha(out), capture_sha256=sha(record),
                           matte_sha256=projection['sha256'], projection=projection,
                           seconds=row['seconds'], chin_mm=row['knuckle40']['contacts']['chin']['after'],
                           sleeve_mm=row['knuckle40']['linen']['gap_mm'], foreground=row['foreground']==prior['foreground'],
                           ocean=reflection_row, regions=region_metrics(f,a,b)))
        print('VERIFIED', f, projection['projected'], reflection_row['difference_pixels'], flush=True)
    assert cv2.imwrite(str(destination/'comparison.png'),np.vstack(snapshots))
    if close:
        assert cv2.imwrite(str(destination/'detail.png'),np.vstack(close))
    write(destination/'comparison.json', frames)


if __name__ == '__main__':
    if sys.argv[1:] == ['--control']:
        # 同じ採用版同士で測定のゼロ点と旧海面の再現性を確認。
        dest = STORE/'control'
        assess(ORIGINAL, dest)
        for row in read(dest/'comparison.json'):
            assert row['ocean']['identical'] and row['foreground'] and row['projection']['identical']
            assert all(k['Y_mae']==0. for k in row['regions'].values())
    else:
        assert len(sys.argv)==1 and verify()==read(STORE/'rig.json')
        assess(STORE, STORE)
