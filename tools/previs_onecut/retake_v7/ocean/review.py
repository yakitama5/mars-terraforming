"""差分マップの全コマ検査、同じ書斎原画を使った比較、原画の波による流れ補正。"""
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

if __package__:
    from . import bake as b
    from .glints import ROOT, MAPS, apply
else:
    import bake as b
    from glints import ROOT, MAPS, apply

STILLS = ROOT / 'stills'
KEYS = (1290, 1320, 1351, 1384, 1385, 1404, 1416, 1428, 1429, 1455,
        1471, 1500, 1544, 1567, 1590, 1615)
WATER = (1351, 1384, 1385, 1404)
WINDOW = (1416, 1429, 1455, 1471, 1500, 1544, 1590, 1615)
MOTION = (1351, 1384, 1404, 1429, 1455, 1471, 1500, 1561, 1615)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def frames(g):
    path = b.paths(g)[0]
    before = cv2.imread(str(path))
    s, f = (3, g-1084) if g <= 1384 else (4, g-1384)
    before.flags.writeable = False
    after = apply(before, s, f)
    assert after.shape == before.shape and after.dtype == before.dtype
    return before, after


def label(img, value):
    out = img.copy()
    for width, color in [(3, (0, 0, 0)), (1, (191, 226, 246))]:
        cv2.putText(out, value, (10, 22), cv2.FONT_HERSHEY_SIMPLEX, .55, color, width, cv2.LINE_AA)
    return out


def crop(img, x, y, w, h):
    u = int(np.clip(round(x)-w//2, 0, b.W-w))
    v = int(np.clip(round(y)-h//2, 0, b.H-h))
    return img[v:v+h, u:u+w]


def reel(before, after, g, x, h):
    panels = []
    for i, img in enumerate((before, after)):
        title = 'V7' if i else 'Base'
        full = cv2.resize(img, (640, 360), interpolation=cv2.INTER_AREA)
        panels.append(np.vstack((label(full, f'{title}   G{g}'), crop(img, x, h+77, 640, 360))))
    return np.hstack(panels)


def moon_clearance(g, x, fg):
    # 画面を斜めに横切る月の輪郭を、天球上の球と各視線の交差で調べる。
    camera, _, _, info = b.view(g)
    assert sha(b.paths(g)[2]) == info['foreground']['sha256']
    M = np.array(info['camera']['camera_world'])
    axis = M[:3, :3].T @ (np.array(info['sky']['center'])-M[:3, 3])
    length = np.linalg.norm(axis)
    axis /= length
    radius = info['sky']['radius']/length
    focal = camera[-2]
    y = 360+focal*axis[1]/axis[2]
    bound = round(radius*focal*1.5+5)
    top, bottom = max(0, round(y)-bound), min(b.H, round(y)+bound)
    left, right = max(0, round(x)-bound), min(b.W, round(x)+bound)
    if bottom <= top:
        return None
    row, col = np.ogrid[top:bottom, left:right]
    u, v = (col+.5-640)/focal, (360-row-.5)/focal
    disc = (axis[0]*u+axis[1]*v-axis[2]) > np.sqrt((1.-radius*radius)*(1.+u*u+v*v))
    if not disc.any() or not fg.any():
        return None
    distance = cv2.distanceTransform((~fg).astype('u1'), cv2.DIST_L2, 5)
    gap = float(distance[top:bottom, left:right][disc].min())
    assert gap > 0., ('月と前景', g)
    return gap


def photo_checks(g, before, after, fg, horizon, x, h):
    diff = cv2.absdiff(before, after)
    changed = np.any(diff > 0, axis=2)
    sky = np.arange(720)[:, None]+.5 <= horizon
    edge = cv2.dilate(fg.astype('u1'), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) > 0
    warm = before[:, :, 2] > before[:, :, 0]
    # 机は後半に一部が深度マットの外に出る。下縁の色を独立に照合する。
    if g >= 1530:
        assert not changed[452:].any(), ('机', g)
    touched = {name: int(np.count_nonzero(mask & changed))
               for name, mask in [('sky', sky), ('foreground', edge), ('warm', warm)]}
    assert not any(touched.values()), (g, touched)
    clipped = int(np.sum((after == 255) & (before < 255)))
    assert clipped == 0, ('白飛び', g, clipped)
    record = dict(g=g, moon_x=round(x, 3), horizon_y=round(h, 3),
                  changed=int(changed.sum()), max_delta=int(diff.max()),
                  protected=touched, new_clip=clipped,
                  source_sha256=sha(b.paths(g)[0]), map_sha256=sha(MAPS/f'{g:04}.png'))
    if g >= 1401:
        record['moon_clearance'] = moon_clearance(g, x, fg)
    if 1290 <= g <= 1590:
        v, u = round(h)+9, round(x)-120
        a, z = (img[v:v+33, u:u+240, 1].astype('f') for img in (before, after))
        center = np.maximum(0., z-72.)
        camera = b.view(g)[0]
        edge = int(np.ceil(h+camera[2]*camera[-2]/4800.-.5))
        band = after[edge-2:edge+2, round(x)-16:round(x)+16, 1].mean(axis=1)
        record['rim_drop'] = float(max(0., -np.diff(band).min()))
        record['axis'] = dict(
            before=float(a.mean()), after=float(z.mean()), gain=float((z-a).mean()),
            offset=float((center.sum(axis=0) @ (np.arange(240)+u+.5-x))/center.sum()))
    if g in KEYS:
        assert cv2.imwrite(str(STILLS/f'{g:04}.png'), after)
    return record, changed


def flow(prev, cur, x, h):
    # 同じ画面座標での差分と、V6 原画の波から測った運動で移動した差分を比較。
    left = int(np.clip(round(x)-192, 0, 1280-384))
    top = int(np.clip(round(h)-8, 0, 720-248))
    region = np.s_[top:top+248, left:left+384]
    a, da, ma = [v[region] for v in prev]
    z, dz, mz = [v[region] for v in cur]
    uv = cv2.calcOpticalFlowFarneback(z, a, None, .5, 4, 13, 3, 5, 1.2, 0)
    grid = np.indices(z.shape, dtype='f')[::-1].transpose(1, 2, 0)
    loc = grid + uv
    valid = (ma & mz) & (grid[:, :, 1]+top > h+9)
    valid &= (loc[:, :, 1]>1) & (loc[:, :, 1]<246) & (loc[:, :, 0]>1) & (loc[:, :, 0]<382)
    valid &= cv2.remap(ma.astype('u1'), loc, None, cv2.INTER_NEAREST) > 0
    held = np.abs(dz-da)[valid]
    moved = np.abs(dz-cv2.remap(da, loc, None, cv2.INTER_LINEAR))[valid]
    assert len(held) > 1000
    return dict(pixels=int(len(held)), fixed=float(held.mean()), tracked=float(moved.mean()),
                ratio=float(moved.mean()/max(.001, held.mean())))


def thread_check():
    before = list(sys.path)
    seq = (1351, 1384, 1385, 1429, 1471, 1500, 1615)
    expected = [hashlib.sha256(frames(g)[1]).hexdigest() for g in seq]
    with ThreadPoolExecutor(4) as pool:
        entries = list(pool.map(lambda g: hashlib.sha256(frames(g)[1]).hexdigest(), seq*3))
    assert entries == expected*3 and before == sys.path
    img = np.zeros((720, 1280, 3), 'u1')
    for s, f in ((3, 193), (4, 245), (5, 1)):
        assert apply(img, s, f) is img
    return len(entries)


def ocean_check():
    water = b.read(b.V4/'scene03/motion01/water.json')
    wave, _ = b.ocean()
    checks = {}
    for item in water['rows']:
        g = 1084+item['frame']
        if g < 1278 or g in checks:
            continue
        outputs = wave.solve(b.view(g)[3]['sea']['time_s'])
        checks[g] = {key: hashlib.sha256(x).hexdigest() == item[key]
                     for key, x in zip(('position', 'velocity', 'foam', 'jacobian'), outputs)}
        assert all(checks[g].values()), g
    return checks


def run():
    STILLS.mkdir(exist_ok=True)
    submitted = thread_check()
    verified = ocean_check()
    ff = ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24',
          '-s', '1280x720', '-r', '30', '-i', '-', '-an', '-c:v', 'libx264',
          '-pix_fmt', 'yuv420p', '-crf', '15', '-preset', 'fast', '-threads', '2',
          '-movflags', '+faststart', str(ROOT/'.compare.writing.mp4')]
    records = []
    water, room, strip = [], [], []
    prev = None
    with subprocess.Popen(ff, stdin=subprocess.PIPE) as video:
        for g in range(1278, 1629):
            a, z = frames(g)
            _, horizon, fg, x, row = b.camera(g)
            h = horizon[int(round(x))]
            record, changed = photo_checks(g, a, z, fg, horizon, x, h)
            cur = a[:, :, 1].copy(), z[:, :, 1].astype('f')-a[:, :, 1], changed
            if 1291 <= g <= 1605:
                record['motion'] = flow(prev, cur, x, h)
            records.append(record)
            prev = cur
            video.stdin.write(reel(a, z, g, x, h).tobytes())
            if g in WATER:
                water.append(np.hstack([label(crop(img, x, h+126, 640, 288), f'G{g}  {name}')
                                         for name, img in [('Base', a), ('V7', z)]]))
            if g in WINDOW:
                room.append(np.hstack([label(crop(img, x, h+15, 640, 196), f'G{g}  {name}')
                                        for name, img in [('Base', a), ('V7', z)]]))
            if any(start-1 <= g <= start+2 for start in MOTION):
                strip.append(label(crop(z, x, h+65, 340, 174), f'G{g}'))
            if g % 50 == 0:
                print('検査', g, flush=True)
        video.stdin.close()
        assert video.wait() == 0
    (ROOT/'.compare.writing.mp4').replace(ROOT/'compare.mp4')
    for name, img in [('comparison', np.vstack(water)), ('window', np.vstack(room)),
                      ('motion', np.vstack([np.hstack(strip[i:i+4]) for i in range(0,len(strip),4)]))]:
        assert cv2.imwrite(str(ROOT/f'{name}.png'), img)
    values = [r for r in records if 'motion' in r]
    axes = [r for r in records if 'axis' in r]
    ratio = np.array([r['motion']['ratio'] for r in values])
    gain = np.array([r['axis']['gain'] for r in axes])
    offset = np.array([r['axis']['offset'] for r in axes])
    active = [r['g'] for r in records if r['changed']]
    visible = [r for r in records if r.get('moon_clearance') is not None]
    summary = dict(first=active[0], last=active[-1], active=len(active),
                   analyzed=len(records), protected_changed=0, new_clip=0, threaded=submitted,
                   flow_median=float(np.median(ratio)), flow_p95=float(np.quantile(ratio, .95)),
                   flow_max=float(ratio.max()), flow_worst=values[int(ratio.argmax())]['g'],
                   gain_step_max=float(abs(np.diff(gain)).max()),
                   gain_step_at=axes[int(abs(np.diff(gain)).argmax())+1]['g'],
                   gain_step_p95=float(np.quantile(abs(np.diff(gain)), .95)),
                   center_offset_median=float(np.median(abs(offset))),
                   center_offset_max=float(np.max(abs(offset))),
                   moon_foreground_min_px=min(r['moon_clearance'] for r in visible),
                   moon_foreground_min_g=min(visible, key=lambda r: r['moon_clearance'])['g'],
                   moon_last_visible=visible[-1]['g'],
                   rim_drop_max=max(r['rim_drop'] for r in axes),
                   rim_drop_g=max(axes, key=lambda r: r['rim_drop'])['g'],
                   clip_frames=[r['g'] for r in records if r['max_delta'] >= 127])
    print(json.dumps(summary, ensure_ascii=False))
    report = dict(summary=summary, waves=verified, frames=records)
    tmp = ROOT/'.review.writing.json'
    tmp.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)+'\n')
    tmp.replace(ROOT/'review.json')


if __name__ == '__main__':
    run()
