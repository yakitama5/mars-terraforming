"""現像済みのV6・V7を同じ画角で並べる。納品原画には文字や枠を加えない。"""
import argparse
import json
import cv2
import numpy as np

from develop import ROOT, PRINTS, dump, get, number, sha, numbers


def previous(f):
    return get(PRINTS/f'{number(4, f):04}.png')


def panel(image, label, newer):
    h, w = image.shape[:2]
    result = np.full((h+30, w+4, 3), [26, 22, 18], dtype='uint8')
    result[28:-2, 2:-2] = image
    color = (177, 195, 209) if not newer else (141, 197, 252)
    cv2.putText(result, label, (9,20), cv2.FONT_HERSHEY_SIMPLEX, .52,
                color, 1, cv2.LINE_AA)
    return result


def tile(dest, rows, cols):
    while len(rows)%cols:
        rows.append(np.zeros_like(rows[0]))
    image = np.vstack([np.hstack(rows[i:i+cols]) for i in range(0,len(rows),cols)])
    assert cv2.imwrite(str(dest), image, [cv2.IMWRITE_PNG_COMPRESSION, 2])


def comparison(folder, contacts, frames):
    rows = []
    records = json.loads(contacts.read_text())
    positions = {r['frame']: np.array(r['tip']['Hand']['uv']) for r in records}
    for f in frames:
        x,y = np.rint(positions[f]).astype(int)
        x = np.clip(x-110, 0, 1280-250)
        y = np.clip(y-122, 0, 720-212)
        for label, image in [('V6', previous(f)), ('V7', get(folder/f'plates/{f:04}.png'))]:
            patch = image[y:y+212, x:x+250]
            view = cv2.resize(patch, (375, 318), interpolation=cv2.INTER_CUBIC)
            rows.append(panel(view, f'{label}   G{number(4,f)}   F{f:03}', label=='V7'))
    tile(folder/'comparison.png', rows, 4)


def track(old, new, before, after):
    """支持中の手に対して、露光と投影のコマ間移動を比較。単位はpx。"""
    old = cv2.cvtColor(old, cv2.COLOR_BGR2GRAY)
    new = cv2.cvtColor(new, cv2.COLOR_BGR2GRAY)
    grid = np.array([(x,y) for y in range(-16,17,4) for x in range(-16,17,4)])
    out = {}
    for name in ('Hand', 'Index', 'Thumb'):
        p = np.array(before['tip'][name]['uv'])
        q = np.array(after['tip'][name]['uv'])
        points = np.ascontiguousarray(grid+p, dtype='f')
        moved, ok, error = cv2.calcOpticalFlowPyrLK(
            old, new, points, None, winSize=(25,25), maxLevel=2)
        use = (ok[:,0] == 1) & (error[:,0] < 16.) & (points[:,0] < 1270)
        assert use.any(), (name, before['frame'])
        observed = np.median((moved-points)[use], axis=0)
        out[name] = float(np.linalg.norm(observed-(q-p)))
    return out


def delivery(folder, contacts):
    raw = json.loads((folder/'development.json').read_text())
    probe = {r['frame']: r for r in json.loads(contacts.read_text())}
    capture = folder/raw['take']
    receipt = json.loads((capture/'rig.json').read_text())
    assert all(sha(contacts.parent/name) == receipt[name]
               for name in ('chin_support.py', 'skin_bounce.py'))
    rows = []
    stats = []
    last = None
    for f in range(43, 180):
        path = folder/f'plates/{f:04}.png'
        old = previous(f)
        current = get(path) if 45<=f<=177 else old
        if 129<=f<=177 and f%2==1:
            view = cv2.resize(current[184:624,710:1190], (288, 264), interpolation=cv2.INTER_AREA)
            rows.append(panel(view, f'G{number(4,f)}    F{f:03}', True))
        if last is not None:
            motion = cv2.absdiff(last, current)
            assert motion.max() > 0, f
            delta = cv2.absdiff(old, current)
            stat = dict(F=f, G=number(4,f), frame_mae=float(motion.mean()),
                        V6_mae=float(delta.mean()), V6_max=int(delta.max()))
            if 45<=f<=177:
                record = json.loads((capture/f'frames/{f:04}.json').read_text())
                geometry = record['knuckle40']
                nearest = min(gap[0] for gap in probe[f]['gaps'].values())
                actual = geometry['contacts']['chin']['after']
                stat.update(contact_mm=actual, measurement_difference_mm=abs(actual-nearest),
                            cuff_mm=geometry['linen']['gap_mm'])
                assert stat['measurement_difference_mm'] < .02, (f, actual, nearest)
            if 68<=f<=130:
                stat['motion_error_px'] = track(last, current, probe[f-1], probe[f])
            stats.append(stat)
        last = current
    tile(folder/'release.png', rows, 5)
    dump(folder/'image_motion.json', stats)
    assert len(raw['frames'])==133 and all(
        sha(folder/'plates'/r['file'])==r['sha256'] for r in raw['frames'])
    print('VERIFIED', len(raw['frames']), 'plates and adjacent images')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('probe')
    parser.add_argument('--take')
    parser.add_argument('--frames', default='72,87,120,133,138,144,149,153,159,163,168,173')
    args = parser.parse_args()
    assert args.probe.isidentifier() and (not args.take or args.take.isidentifier())
    dest = ROOT/args.take if args.take else ROOT
    contacts = ROOT/args.probe/'contacts.json'
    comparison(dest, contacts, numbers(args.frames))
    if not args.take:
        delivery(dest, contacts)
