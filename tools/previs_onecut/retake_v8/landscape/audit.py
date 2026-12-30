"""同一の動作に対応する旧・新原画、再投影、音のサンプルを照合する。"""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import shutil
import tempfile
import time
from unittest.mock import patch

import cv2 as cv
import numpy as np

import coast
import develop
import plates as p
import powder

FIRST, LAST = develop.FIRST, develop.LAST
OUT = p.OUT/'review'
SYNC = [757, 797, 830, 858, 882, 901]
PAIRS = [479, 510, 520, 578, 667, 688, 730, 731, 748, *SYNC, 887, 892, 895, 900, 904, 910,
         916, 917, 932, 943, 969, 970, 1038, 1048, 1061, 1081, 1082, 1084, 1085, 1087,
         1103, 1121, 1136, 1162, 1188, 1194, 1210, 1278, 1312, 1378, 1384, 1385]


def pair(g):
    a, _ = p.original(g)
    if g < FIRST:
        return a,a
    if g > LAST:
        return a,coast.after(g,a)
    return a,cv.imread(str(develop.PLATES/f'{g:04}.png'))


def detail(a):
    return cv.cvtColor(a,cv.COLOR_BGR2GRAY).astype('f')


def subject(g, a, b):
    if not 578 <= g <= 1188:
        return {}
    proof = p.read(p.OUT/f'projection/{g:04}.json')
    assert proof['G']==g and proof['replay_delta']<.0002
    assert proof['camera']==p.sha(p.record(g))
    path = p.OUT/f'projection/{g:04}.npz'
    assert proof['pass_sha']==p.sha(path)
    with np.load(path,allow_pickle=False) as data:
        tags = data['tag']
        depth = data['depth'].astype('f')
    assert np.array_equal(tags>0,depth>0)
    out = {}
    measures = [(4,'oat'), (6,'wool'), (7,'lead'), (8,'thrower'), (9,'rear'), (10,'spear')]
    crisp_a = np.abs(a-p.blur(a,1.5))
    crisp_b = np.abs(b-p.blur(b,1.5))
    for tag,name in measures:
        m = tags==tag
        if not m.any():
            continue
        y,x = np.where(m)
        out[name]=dict(pixels=len(y),m=float(np.median(depth[m])),
                       center=[float(x.mean()),float(y.mean())],
                       old=float(a[m].mean()),new=float(b[m].mean()),
                       band_old=float(crisp_a[m].mean()),band_new=float(crisp_b[m].mean()))
    if 748 <= g <= 890 and 'oat' in out:
        # 優先する先端の近傍は、左右の草の帯だけを比較し空と地面を除く。
        y,x = np.where(tags==4)
        mid = int(np.median(x))
        left = slice(max(0,mid-210),max(0,mid-80))
        right = slice(min(p.W,mid+80),min(p.W,mid+210))
        border = np.zeros_like(tags,dtype=bool)
        border[230:390,left] = True
        border[230:390,right] = True
        ears = (tags==4)&(p.YY>230)&(p.YY<390)
        if ears.any():
            out['oat'].update(old_gap=float(a[ears].mean()-a[border].mean()),
                              new_gap=float(b[ears].mean()-b[border].mean()))
    return out


def read_clock(rows):
    # 統合時計が既にあれば上映位置と比較先も確認。音源はV7の同一時刻。
    path = p.V8/'clock.json'
    if path.exists():
        clock = p.read(path)['frames']
        for r in rows:
            g = r['G']
            c = clock[g-1]
            assert c['v7']==g and c['sample']==1600*(g-1) and c['PTS']==512*(g-1)
    placed = [e for e in p.read(p.V7/'sound/placements.json')
              if FIRST<=e['event']['frame']<=LAST]
    groups = Counter(e['event']['frame'] for e in placed)
    for e in placed:
        assert e['start_sample']==(e['event']['frame']-1)*1600
    assert all(groups[g]>=3 for g in SYNC)
    air = [r for r in rows if r.get('strikes')]
    assert all(r['G']>901 for r in air)
    contacts = {e['source']:e['frame'] for e in powder.impacts()}
    for r in air:
        for k in r['strikes']:
            assert contacts[k] < r['stage'] <= contacts[k]+50.
    return dict(cues=len(placed), onset=[dict(G=g,sample=(g-1)*1600,cues=groups[g]) for g in SYNC],
                cloud_start=min(r['G'] for r in air), checked_clock=path.exists())


def pixels():
    begin = time.monotonic()
    order = p.read(p.OUT/'order.json')
    production = p.read(p.OUT/'production.json')
    assert production['code']==develop.dependencies()
    assert [r['G'] for r in order]==list(range(FIRST,LAST+1))
    assert len(production['rows'])==len(order)
    stamps = set()
    stages = []
    prev_a,prev_b = (detail(a) for a in pair(FIRST-1))
    for row, receipt in zip(order, production['rows']):
        g = row['G']
        proof = p.read(develop.NOTES/f'{g:04}.json')
        assert proof==receipt and proof['recipe']==develop.signed(g)
        assert all(row[k]==proof[k] for k in ('G','source','from_sha'))
        assert row['source']==p.sha(develop.PLATES/f'{g:04}.png')
        assert row['from_sha']==p.sha(p.ORIG/f'plates/{g:04}.png')
        a,b = pair(g)
        assert a.shape==b.shape==(p.H,p.W,3)
        assert a.dtype==b.dtype==np.uint8
        assert not np.any((b==0)&(a>0)) and not np.any((b==255)&(a<255))
        assert float(cv.absdiff(a,b).mean())==proof['mean']
        key = hashlib.sha256(b.tobytes()).hexdigest()
        assert key not in stamps
        stamps.add(key)
        old,new = detail(a), detail(b)
        delta = new-old
        delta_prev = prev_b-prev_a
        step = np.abs(new-prev_b)
        base = np.abs(old-prev_a)
        change = np.abs(delta-delta_prev)
        record = dict(G=g, pixels=key, mean=float(delta.mean()), mae=float(np.abs(delta).mean()),
                      step_old=float(base.mean()),step_new=float(step.mean()),
                      gain=float(step.mean()-base.mean()),
                      shift=float(np.mean(delta-delta_prev)), residual=float(change.mean()),
                      subjects=subject(g,old,new))
        stages.append(record)
        prev_a,prev_b = old,new
        if g%100==0:
            print('照合',g,len(stamps),round(time.monotonic()-begin,1),flush=True)
    def highest(key):
        group = sorted(stages,key=lambda r:abs(r[key]),reverse=True)[:12]
        return [[r['G'],round(r[key],5)] for r in group]
    report = dict(count=len(stages),distinct=len(stamps),order=p.sha(p.OUT/'order.json'),
                  unchanged=[r['G'] for r in production['rows'] if r['peak']==0],
                  peaks={k:highest(k) for k in ('gain','shift','residual')},
                  splices=[r for r in stages if r['G'] in PAIRS],samples=read_clock(production['rows']))
    p.save(OUT/'pixels.json', stages)
    p.save(OUT/'review.json',report)
    print('原画',len(stages),'異なる画素列',len(stamps),'最大変化',report['peaks']['gain'][:3],flush=True)


def measurements():
    # 被写体の中央値・平均は各コマで求め、コマごとに同じ重みで集計する。
    import plain
    import take_shutter
    source = p.read(OUT/'pixels.json')
    rows = p.read(p.OUT/'production.json')['rows']
    assert len(rows)==len(source)
    assert [r['G'] for r in source]==[r['G'] for r in rows]
    targets = [('oat',751,884),('wool',950,1050),('thrower',944,1049),
               ('spear',957,1048),('wool',1109,1150)]
    actors = []
    for n,start,end in targets:
        values = [r['subjects'][n] for r in source if start<=r['G']<=end and n in r['subjects']]
        stats = {}
        for k in ('m','old','new','band_old','band_new','old_gap','new_gap'):
            data = [v[k] for v in values if k in v]
            if data:
                stats[k] = dict(count=len(data),mean=float(np.mean(data)))
        actors.append(dict(name=n,first=start,last=end,means=stats))
    blocks = {}
    for kind,start,end in [('projection',578,1188),('shutter',take_shutter.START,take_shutter.END),
                           ('shore',coast.START,1435)]:
        proofs = [p.read(p.OUT/kind/f'{g:04}.json') for g in range(start,end+1)]
        assert [r['G'] for r in proofs]==list(range(start,end+1))
        info = dict(count=len(proofs),total_seconds=sum(r['seconds'] for r in proofs))
        if kind=='projection':
            info['max_error'] = max(abs(r['replay_delta']) for r in proofs)
        if kind=='shutter':
            for note in proofs:
                g = note['G']
                assert note['sha']==p.sha(p.OUT/kind/f'{g:04}.npz')
                if 'sweep_sha' in rows[g-FIRST]:
                    assert note['sha']==rows[g-FIRST]['sweep_sha']
                else:
                    visible = set(source[g-FIRST]['subjects'])
                    assert not visible.intersection({'lead','thrower','rear','spear'})
                assert note['camera']==p.sha(p.record(g))
            info['center'] = max(r['center_error'] for r in proofs)
            info['exposures'] = [min(r['count'] for r in proofs),max(r['count'] for r in proofs)]
        if kind=='shore':
            for note in proofs:
                g = note['G']
                assert note['source']==p.sha(p.OUT/kind/f'{g:04}.png')
                assert note['from_sha']==p.sha(p.ORIG/f'plates/{g:04}.png')
                if g>LAST:
                    a,b = pair(g)
                    if g==1435:
                        assert np.array_equal(a,b)
        blocks[kind] = info

    # 画面中心の光線上に静止点を置く。奥行き以外の条件を揃え、被写体の動きは除外。
    eye,R,_ = p.camera(967)
    near = [dict(m=d,xy=list(map(float,plain.project(eye-R[:,2]*d,968)[:2]))) for d in (2.6,9.13,684.)]
    first = pair(1384)
    second = pair(1385)
    boundary = [float(cv.absdiff(a,b).mean()) for a,b in zip(first,second)]
    # 槍を放す瞬間の指の上、V7 で青い空が透けていた点の増光を確認する。
    window = np.s_[278:309,467:520]
    before,after = [a[window].astype('f') for a in pair(1048)]
    blue = before[...,0]>before[...,2]+24.
    shift = (detail(after)-detail(before))[blue]
    hand = dict(probed=int(blue.sum()),high=int(np.sum(shift>20.)),peak=float(np.max(shift)))
    p.save(OUT/'measurements.json',dict(subjects=actors,blocks=blocks,parallax=near,boundary=boundary,
                                       hand=hand))


def image(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    if not cv.imwrite(str(path),data):
        raise OSError(path)


def card(values,width=240):
    grid = []
    for g in values:
        pair_line = []
        for tag,data in enumerate(pair(g)):
            src = cv.resize(data,(width,width*9//16),interpolation=cv.INTER_AREA)
            pane = np.pad(src,((0,18),(0,0),(0,0)))
            cv.putText(pane,f'V{7+tag}  G{g}',(5,len(pane)-5),0,.4,(230,230,230))
            pair_line.append(pane)
        grid.append(np.hstack(pair_line))
    return np.vstack(grid)


def panels():
    # 縮小比較、等倍の前後、連続コマを分ける。表示ラベルは検品紙の余白のみ。
    frames = [514,540,586,624,664,686,712,729,748,798,858,884,892,900,904,916,
              924,934,950,967,984,1008,1023,1038,1048,1057,1078,1084,1085,1109,1121,1146,
              1162,1177,1208,1247,1295,1346,1384,1385]
    for i in range(0,len(frames),16):
        subset = frames[i:i+16]
        half = len(subset)//2
        image(OUT/f'comparison/{i:02}.png',np.hstack([card(subset[:half]),card(subset[half:])]))
    for g in (520,598,686,712,729,748,798,858,892,900,904,916,934,950,967,1008,1023,
              1038,1048,1057,1078,1084,1085,1109,1121,1146,1162,1177,1208,1295,1346,1384,1385):
        image(OUT/f'full/{g:04}.png',np.hstack(pair(g)))
    for g in (519,578,686,730,748,*SYNC,892,905,916,934,968,990,1008,1038,1048,
              1061,1081,1084,1087,1121,1146,1162,1188,1210,1278,1312,1384):
        image(OUT/f'run/{g:04}.png',card(range(g-3,g+5),320))
    runs = [(797,428,88,278,336),(901,360,285,570,434),(967,785,274,419,253),
            (1048,360,84,516,290),(1084,238,219,567,306),(1146,187,423,473,242),
            (1210,418,120,420,389),(1384,572,336,518,325)]
    for g,x,y,w,h in runs:
        slabs = []
        for n in range(g-2,g+3):
            slabs.append(np.hstack([a[y:y+h,x:x+w] for a in pair(n)]))
        image(OUT/f'crops/{g:04}.png',np.vstack(slabs))


def reorder():
    # 撮り直しや途中再開で以前の画素に依存していないか、順不同で同じ原画を作る。
    frames = [967,1384,904,1085,729,1146,1048,798,598,1208,1135,909,1142,1111,1127]
    for g in frames:
        old,sha = p.original(g)
        if g>=1188:
            image,_ = coast.grade(g,old)
        else:
            image,_ = develop.overlay(g,old,sha)
        assert np.array_equal(image,cv.imread(str(develop.PLATES/f'{g:04}.png')))
        print('再露光',g,flush=True)
    p.save(OUT/'reorder.json',frames)


def recovery():
    # 別の作業場所に複写し、不一致を検出できることと再開した結果の両方を確認。
    root = p.OUT/'tests'
    root.mkdir(parents=True,exist_ok=True)
    frames = (361,480,481,482,483,578,731,904,967,1048,1146,1188,1384)
    with tempfile.TemporaryDirectory(dir=root) as name:
        plates,notes = Path(name)/'plates', Path(name)/'receipts'
        plates.mkdir()
        notes.mkdir()
        expected = {}
        for g in frames:
            path = develop.PLATES/f'{g:04}.png'
            record = develop.NOTES/f'{g:04}.json'
            shutil.copyfile(path,plates/path.name)
            shutil.copyfile(record,notes/record.name)
            expected[g] = p.read(record)
        with patch.object(develop,'PLATES',plates), patch.object(develop,'NOTES',notes):
            def reject():
                try:
                    develop.shoot(1048)
                except AssertionError:
                    return
                raise RuntimeError('異なる条件または原画での再開を受理した')
            p.save(notes/'1048.json',dict(expected[1048],recipe='invalid'))
            reject()
            p.save(notes/'1048.json',expected[1048])
            shutil.copyfile(plates/'0967.png',plates/'1048.png')
            reject()
            shutil.copyfile(p.OUT/'plates/1048.png',plates/'1048.png')
            for g in frames:
                assert develop.shoot(g)==expected[g]
    original,_ = p.original(1385)
    wet = coast.after(1385,original)
    try:
        coast.after(1385,wet)
    except ValueError:
        pass
    else:
        raise RuntimeError('G1385の月と海への二重露光を受理した')
    p.save(OUT/'recovery.json',dict(resumed=frames,rejected=['recipe','frame','double_coast']))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('part',choices=['all','pixels','panels','reorder','measurements','recovery'],nargs='?',default='all')
    mode = parser.parse_args().part
    for step in (pixels,panels,reorder,measurements,recovery):
        if mode in ('all',step.__name__):
            step()
