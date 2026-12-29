"""等倍の原画、銀箔を追う測光、照明変化、継ぎ目の前後をV6と同じ動作で確認する。"""
import sys

import cv2
import numpy as np

from develop import BASE, OLD, STORE, TAKES, KEYS, SILVER, EARLY, LATE
from develop import clock7, dump, folder, get, original, read, reference, sha, write
from flicker import flicker

KEYSHEET = {
    # 必ず左上原点、画素は原寸。章末は旧作の比較で使った部位を含める。
    1: [(90, 'MLI shoulder', 264, 508), (99, 'MLI creases', 412, 427),
        (106, 'MLI under the wing', 476, 368), (106, 'Aft panel', 715, 460),
        (106, 'Coating on the habitat', 724, 268), (115, 'Gold band', 508, 306)],
    7: [(227, 'Habitat joint', 132, 190), (253, 'Cell glass', 815, 324),
        (262, 'Insulation in motion', 39, 310), (279, 'MLI before the plume', 242, 277),
        (296, 'Three bells', 0, 440), (331, 'Plumes', 80, 406)]
}
JOINS = ((1, 61), (1, 80), (1, 255), (7, 185), (7, 271), (7, 560))
TRACKS = ((1, 98, 161), (7, 262, 359))
S1 = {row['frame']: row for row in read(reference(SILVER, 106) / 'camera.json')['rows']}
# 旧銀箔審査 silver06〜07 と aurora05 の目視箇所。センサー座標を変えず確認する。
HIGHLIGHTS = {90: (370, 660, 110, 60), 99: (575, 518, 86, 66),
              106: (658, 452, 64, 54), 115: (704, 404, 49, 42), 140: (610, 407, 30, 27)}
BELLS = {331: [(260, 468), (224, 478), (191, 489), (152, 500)],
         405: [(187, 553), (175, 575), (201, 576), (161, 561), (161, 570), (161, 580)]}


def label(im, value):
    cap = np.full((24, im.shape[1], 3), [30, 26, 18], np.uint8)
    cv2.putText(cap, value, (8, 17), cv2.FONT_HERSHEY_SIMPLEX, .47, (219, 231, 241),
                1, cv2.LINE_AA)
    return np.vstack((cap, im))


def measure(im):
    y = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype('f')
    line = y - cv2.GaussianBlur(y, (0, 0), 2.1)
    return dict(mean=float(y.mean()), deviation=float(y.std()), detail=float(line.std()),
                range=np.percentile(y, [1, 99]).tolist(), near_white=int((y >= 235).sum()),
                clipped=int((y == 255).sum()))


def camera(scene, f):
    if scene == 1:
        cam = S1[f]
        root = cam['ship_world']
    else:
        take = EARLY if f <= 270 else LATE
        ref = reference(take, f) / f'frames/{f:04d}.json'
        state = read(ref)['state']['view']
        cam = state['camera']
        assert not any(cam['shift'])
        root = state['actual']['AURORA_ROOT']['matrix']
    return np.linalg.solve(cam['camera_world'], root), 1280 * cam['lens_mm'] / cam['sensor_mm']


def project(points, lens):
    matrix, focal = lens
    view = (points @ matrix.T)[..., :3]
    # 半画素補正は remap で使う配列の中心と合わせる。
    return np.float32(np.asarray((639.5, 359.5)) + view[..., :2] / view[..., 2:3] * [-focal, focal])


def track_grid():
    # 銀箔の元の円筒座標。翼の付け根〜金帯の間にある面を同じ寸法で追跡する。
    z, u = np.mgrid[1.74:3.88:107j, 7.47:8.75:64j]
    phi = u / 2. - np.pi
    return np.stack([2. * np.cos(phi), -2.8 - z, 2. * np.sin(phi), np.ones_like(phi)], axis=-1)


def periodic(sequence, first):
    stack = np.stack(sequence)
    result = flicker(stack)
    for period in [2, 3]:
        data = result[f'period{period}']
        for row in data['windows'] + ([data['worst']] if data['worst'] else []):
            row['start'] += first
            row['end'] += first
    mean = stack.astype('f').mean(axis=(1, 2))
    curvature = np.abs(np.diff(mean, n=2))
    result['mean'] = mean.tolist()
    result['peak_second_difference'] = dict(F=first + 1 + int(curvature.argmax()),
                                            value=float(curvature.max()))
    return result


class Review:
    def __init__(self, name):
        self.control = name == 'control'
        self.final = name == 'Selected'
        self.dest = (STORE / 'survey/control' if self.control else STORE / 'Selected' if self.final
                     else folder(name) / 'print')
        self.work = self.dest / 'qa'
        self.rows = {} if self.control else {r['G']: r for r in read(self.dest / 'index.json')}
        self.source = None if self.control else read(self.dest / 'receipt.json')['hardware']

    def images(self, scene, f):
        g = clock7.HEAD[scene - 1] + f
        v6 = clock7.v6(g)
        old = OLD / f'plates/{v6:04d}.png'
        prior = original()[v6 - 1]
        assert prior['frame'] == f and prior['scene'] == scene and sha(old) == prior['source']
        a = get(old)
        if g not in self.rows:
            if self.final:
                assert not any(s == scene and lo <= f <= hi for s, lo, hi, _ in TAKES.values())
            return a, a
        record = self.rows[g]
        new = self.dest / f'plates/{g:04d}.png'
        assert record['F'] == f and record['v6'] == v6
        assert sha(new) == record['sha256'] and record['v6_sha256'] == prior['source']
        assert sha(BASE / record['input']) == record['raw_sha256']
        return a, get(new)

    def boards(self):
        stats = []
        for scene, patches in KEYSHEET.items():
            sheet = []
            for f, name, x, y in patches:
                g = clock7.HEAD[scene - 1] + f
                a, b = self.images(scene, f)
                crop = np.s_[y:y+210, x:x+396]
                delta = cv2.absdiff(a[crop], b[crop])
                header = f'S{scene} F{f}   {name}     '
                if self.control:
                    sheet.append(label(a[crop], header + 'V6'))
                else:
                    title = header + f'V6 G{clock7.v6(g)}   /   V7 G{g}   /   abs x3'
                    sheet.append(label(np.hstack((a[crop], b[crop], cv2.convertScaleAbs(delta, alpha=3.))), title))
                    write(self.work / f'pairs/{g:04d}.png', np.hstack((a, b)))
                stats.append(dict(scene=scene, F=f, G=g, name=name, region=[x, y, 396, 210],
                                  v6=measure(a[crop]), v7=measure(b[crop]), mae=float(delta.mean())))
            write(self.work / f'surface-{scene}.png', np.vstack(sheet))
            both = []
            for key in KEYS:
                s, _, _, sample = TAKES[key]
                if s != scene:
                    continue
                for f in sample:
                    if not self.control and clock7.HEAD[s-1]+f not in self.rows:
                        continue
                    pair = self.images(s, f)
                    versions = pair[:1] if self.control else pair
                    small = [cv2.resize(im, (240, 135), interpolation=cv2.INTER_AREA) for im in versions]
                    both.append(label(np.hstack(small), f'S{scene} F{f}    ' + ('V6' if self.control else 'V6 / V7')))
            if len(both) % 2:
                both.append(np.zeros_like(both[0]))
            write(self.work / f'subject-{scene}.png',
                  np.hstack(np.split(np.vstack(both), 2, axis=0)))
        dump(self.work / 'crops.json', stats)

    def boundaries(self):
        rows = []
        for scene, f in JOINS:
            strip = []
            last = None
            for n in range(f-3, min(f+3, clock7.FRAMES[scene-1]+1)):
                images = self.images(scene, n)
                down = [cv2.resize(a, (240,135), interpolation=cv2.INTER_AREA) for a in images]
                strip.append(label(np.vstack(down), f'S{scene} F{n}' + ('  *' if n == f else '')))
                if last is not None:
                    jumps = [float(cv2.absdiff(a, b).mean()) for a, b in zip(last, images)]
                    assert min(jumps) > 0., (scene, n)
                    rows.append(dict(scene=scene, F=n, entry=f == n,
                                     v6=jumps[0], v7=jumps[1], delta=jumps[1] - jumps[0]))
                last = images
            write(self.work / f'joins/S{scene}-{f:04d}.png', np.hstack(strip))
        dump(self.work / 'joins.json', rows)

    def motion(self):
        grid = track_grid()
        report = []
        for scene, start, end in TRACKS:
            tracks = ([], [])
            montage = []
            for f in range(start, end + 1):
                uv = project(grid, camera(scene, f))
                assert np.all((uv >= 0) & (uv < [1279, 719])), (scene, f)
                pair = self.images(scene, f)
                line = []
                for idx, image in enumerate(pair):
                    rgb = cv2.remap(image, uv, None, cv2.INTER_LINEAR)
                    tracks[idx].append(cv2.cvtColor(rgb, cv2.COLOR_BGR2GRAY))
                    line.append(rgb)
                if (f - start) % 5 == 0:
                    montage.append(label(np.hstack(line), f'F{f}'))
            report.append(dict(scene=scene, start=start, end=end, v6=periodic(tracks[0], start),
                               v7=periodic(tracks[1], start)))
            if len(montage) % 2:
                montage.append(np.zeros_like(montage[0]))
            write(self.work / f'patch-{scene}.png', np.vstack(np.split(np.hstack(montage), 2, axis=1)))
        dump(self.work / 'motion.json', report)

    def highlights(self):
        details = []
        for f, (x, y, w, h) in HIGHLIGHTS.items():
            pair = self.images(1, f)
            area = []
            for frame in pair:
                luminance = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                patch = luminance[y:y+h, x:x+w]
                clusters = {}
                for level in (230, 235, 240):
                    mask = (patch >= level).astype('B')
                    box = cv2.connectedComponentsWithStats(mask, connectivity=8)[2]
                    clusters[str(level)] = sorted(box[1:, 4].tolist(), reverse=True)[:4]
                data = dict(top=clusters, peak=int(patch.max()), mean=float(patch.mean()))
                if f == 90:
                    data['valley'] = luminance[682, [416, 428, 442]].tolist()
                area.append(data)
            details.append(dict(scene=1, F=f, rect=[x, y, w, h], v6=area[0], v7=area[1]))
        for f, points in BELLS.items():
            if not (self.control or clock7.HEAD[6]+f in self.rows):
                continue
            a, b = self.images(7, f)
            details.append(dict(scene=7, F=f, xy=points, v6=[a[y, x, ::-1].tolist() for x, y in points],
                                v7=[b[y, x, ::-1].tolist() for x, y in points]))
        dump(self.work / 'highlights.json', details)

    def distant(self):
        for scene, first, x, y, w, h in ((1, 227, 391, 418, 110, 64), (7, 401, 120, 520, 142, 88)):
            sheet = []
            for f in range(first, first+10):
                area = [a[y:y+h, x:x+w] for a in self.images(scene, f)]
                close = cv2.resize(np.hstack(area), None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
                sheet.append(label(close, f'S{scene} F{f}     V6 / V7     3x'))
            write(self.work / f'distant-{scene}.png', np.hstack(np.split(np.vstack(sheet), 2)))

    def overview(self):
        # 形状変更のない7部材を投影し、範囲外の二次反射、金帯、背景への差も保存する。
        rows = []
        edges, previous = [], None
        for g, rec in self.rows.items():
            scene, f = rec['scene'], rec['F']
            a, b = self.images(scene, f)
            if previous and previous[0] == g-1:
                before = float(cv2.absdiff(a, previous[1]).mean())
                after = float(cv2.absdiff(b, previous[2]).mean())
                assert min(before, after) > 0., (scene, f)
                edges.append(dict(scene=scene, F=f, G=g, v6=before, v7=after, delta=after-before))
            previous = (g, a, b)
            delta = cv2.absdiff(a, b)
            power = delta.max(axis=2)
            mask = np.zeros(a.shape[:2], np.uint8)
            lens = camera(scene, f)
            bounds = self.source[rec['key']]['settings']['bounds']
            for obj in bounds.values():
                xyz = np.asarray(obj['corners'])
                if (xyz @ lens[0].T)[:, 2].max() >= -.01:
                    mask[:] = 1
                    break
                uv = project(xyz, lens)
                pixels = np.rint(uv).astype('i')
                cv2.fillConvexPoly(mask, cv2.convexHull(pixels), 1)
            margin = cv2.dilate(mask, np.ones((49, 49), np.uint8)) == 0
            far = power[margin]
            maximum, where = cv2.minMaxLoc(power, mask=margin.astype('B'))[1::2]
            rows.append(dict(F=f, G=g, scene=scene, area=int(mask.sum()),
                             outside=int(margin.sum()), outside_gt8=int((far > 8).sum()),
                             outside_max=int(maximum), xy=where, peak=rec['peak'],
                             changed=rec['changed'], mae=rec['mae']))
        if self.final:
            assert len(edges) == len(rows)-2
        dump(self.work / 'steps.json', edges)
        dump(self.work / 'coverage.json', rows)

    def check(self):
        self.boards()
        self.highlights()
        if self.final or self.control:
            self.boundaries()
            self.motion()
            if self.final:
                self.distant()
        if not self.control:
            self.overview()
        print('VERIFIED', self.work, len(self.rows))


if __name__ == '__main__':
    Review(sys.argv[1]).check()
