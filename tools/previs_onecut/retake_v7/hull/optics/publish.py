"""試写で承認した指紋を指定して、差し替え区間だけを変えた独立の原画一式を作る。"""
from pathlib import Path
import shutil
import sys
from types import SimpleNamespace

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from preview import preview, RANGES, WAV
from rim import BASE, OUT, STAGE, SELECTED, dump, read, sha, contours
from develop import clock7, OLD

PIN = '1b199b1543b7806e2144860ba82f147b904619220db5eb14c949e4b05389c36f'
FRAMES = [*range(61,255), *range(2825,3200)]
WINDOW = list(range(221,255))
TARGET = SELECTED.parent/'Refined'


def proof(take, token):
    root = OUT/take
    assert root.parent == OUT and root.is_dir()
    assert sha(SELECTED/'index.json') == PIN and list(STAGE) == FRAMES
    index = root/'print/index.json'
    qa = root/'qa'
    report, rim, clip = [read(qa/(filename+'.json')) for filename in ('report','rim','comparison')]
    assert token == sha(index) == report['index'] == rim['index']
    assert report['selected'] == clip['source'] == PIN
    assert clip['clock']['ok'] and clip['sha256'] == sha(qa/'comparison.mp4')
    assert report['program'] == sha(HERE/'proof.py') and rim['script'] == sha(HERE/'rim.py')
    settings = root/'settings.json'
    assert report['recipe'] == sha(settings)
    assert all(sha(BASE/k)==v for k,v in read(settings)['scripts'].items())
    assert len(report['logs']) == 2*len(WINDOW)
    assert [r['G'] for r in rim['records']] == WINDOW
    samples = report['findings']
    assert abs(samples['after']['ship']['jump231']) < abs(samples['before']['ship']['jump231'])
    assert samples['after']['ship']['rms_second'] < samples['before']['ship']['rms_second']
    assert rim['limits']['final']['far']['peak'] == 0
    fresh = read(index)
    assert [r['G'] for r in fresh] == WINDOW
    return root, {r['G']:r for r in fresh}


def unpack(path):
    image = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    assert image.shape == (720,1280,3) and image.dtype == np.uint8
    return image


def copy_frame(root, fresh, g):
    old = STAGE[g]
    candidate = fresh.get(g, old)
    row = {key:candidate[key] for key in old}
    assert g == row['G'] == clock7.HEAD[row['scene']-1]+row['F']
    assert row['v6'] == clock7.v6(g)
    for name in ('scene','F','v6','v6_sha256','v6_receipt','key'):
        assert row[name] == old[name]
    assert sha(OLD/f"plates/{row['v6']:04}.png") == row['v6_sha256']
    source = BASE/row['input']
    ticket = source.with_suffix('.json')
    assert sha(ticket) == row['raw']
    metadata = read(ticket)
    assert metadata['frame'] == row['F']
    assert sha(source) == row['raw_sha256'] == metadata['sha256']
    name = f'plates/{g:04}.png'
    base = SELECTED/name
    path = root/'print'/name if g in fresh else base
    assert sha(base) == old['sha256'] and sha(path) == row['sha256']
    receipt = dict(G=g, selected=old['sha256'], refined=row['sha256'])
    if g in fresh:
        assert candidate['parent'] == old['sha256'] and row['take'] == root.name
        area = root/f'area/{g:04}.json'
        assert candidate['area'] == sha(area) == metadata['area']
        assert read(area)['sha256'] == sha(area.with_suffix('.exr'))
        receipt.update(window=read(area)['xywh'], area=sha(area))
    else:
        assert row == old
    dest = TARGET/name
    if not dest.exists():
        partial = dest.with_suffix('.writing')
        shutil.copyfile(path, partial)
        assert sha(partial) == row['sha256']
        partial.replace(dest)
    assert sha(dest) == row['sha256'] and not dest.samefile(base)
    delta = cv2.absdiff(unpack(base),unpack(dest))
    if g in fresh:
        outside = contours(receipt['window'],*np.ogrid[:720,:1280]) <= -8
        assert not np.any(delta[outside])
        receipt['outside'] = int(outside.sum())
    else:
        assert not np.any(delta)
    receipt.update(peak=int(delta.max()), changed=int(np.any(delta,axis=2).sum()))
    return row, receipt


def publish(take, token):
    clock7.verify()
    root, fresh = proof(take, token)
    (TARGET/'plates').mkdir(exist_ok=True,parents=True)
    rows, checks = zip(*(copy_frame(root, fresh, g) for g in FRAMES),strict=True)
    assert len({row['sha256'] for row in rows}) == len(FRAMES) == 569
    assert sorted(int(p.stem) for p in (TARGET/'plates').glob('*.png')) == FRAMES
    assert sha(SELECTED/'index.json') == PIN and sha(root/'print/index.json') == token
    changed = [r['G'] for r in checks if r['peak']]
    assert 231 in changed and set(changed) <= set(WINDOW)
    index = TARGET/'index.json'
    if index.exists():
        assert read(index) == list(rows)
    else:
        dump(index, rows)
    tickets = [SELECTED/'receipt.json', root/'settings.json', root/'print/index.json',
               *(root/'qa'/(item+'.json') for item in ('comparison','rim','report'))]
    dump(TARGET/'receipt.json',dict(selected=PIN, index=sha(index), changed=changed,
         same=len(FRAMES)-len(changed), base=SELECTED, replacement=root,
         records={str(p.relative_to(BASE)):sha(p) for p in tickets},
         scripts={p.name:sha(p) for p in sorted(HERE.glob('*.py'))}, frames=checks))
    print('VERIFIED', len(FRAMES),'changed',len(changed),'same',len(FRAMES)-len(changed),
          'index',sha(index),flush=True)
    task = SimpleNamespace(work=TARGET/'qa',rows={r['G']:r for r in rows},dest=TARGET,control=False)
    preview(task, *RANGES[0])
    # 第7章は変更がない。既存の試写も再確認し、音が改訂された場合だけ再作成する。
    prior = SELECTED/'qa/flight-7.mp4'
    ref = read(prior.with_suffix('.json'))
    if ref['master'] != sha(WAV):
        preview(task,*RANGES[1])
        prior = task.work/'flight-7.mp4'
        ref = read(prior.with_suffix('.json'))
    assert ref['sha256'] == sha(prior) and ref['clock']['ok'] and ref['master'] == sha(WAV)
    for item in ref['frames']:
        if item['G'] in task.rows:
            assert task.rows[item['G']]['sha256'] == item['sha256']
    dump(task.work/'checks.json',dict(index=sha(index),receipt=sha(TARGET/'receipt.json'),
         previews=[dict(movie=p,sha256=sha(p),record=sha(p.with_suffix('.json'))) for p in
                   (task.work/'flight-1.mp4', prior)]))
    print('VERIFIED',TARGET)


if __name__ == '__main__':
    publish(*sys.argv[1:])
