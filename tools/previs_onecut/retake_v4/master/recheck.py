"""閲覧02と承認記録を読み取り専用で再照合する。再復号の手順は final02.md。"""
from functools import cache
import hashlib
import json
import math
from pathlib import Path
import sys
import time
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
A = ROOT / 'assets/v4_retake_assets'
OLD, NEW, QA = (A / 'master' / s for s in ('01', '02', 'screening02'))
REVIEW = 'd4b7f74ba82de1b2945127be361c16fb8801a097e6cbe126848ba0bf2a31991b'
PROOF = 'cea7d90422901314cb185b3a352b89af50a33070c5333fa8c368d71480a991af'
COUNTS = (360, 756, 300, 636, 263, 360, 560)
CUTS = (4, 6, 3, 5, 4, 3, 6)


def check(condition, label):
    if not condition:
        raise ValueError(label)


@cache
def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify(path, expected):
    check(digest(path) == expected, f'SHA-256 不一致 {path}')


def read(path):
    return json.loads(path.read_bytes())


def gates(r):
    check(r['count'] == r['passed'] == len(r['cuts']) == 31, 'カット数')
    check([x['cut'] for x in r['cuts']] == list(range(1, 32)), 'カット順')
    check([x['scene'] for x in r['focus']] == [2, 4, 6], '重点')
    check(set(r['boundaries']) == {'12','23','34','45','56','67'}, '境界')
    for x in [r, r['movie'], r['screening'], r['capture'], *r['cuts'],
              *r['focus'], *r['boundaries'].values()]:
        check(x['verdict'] == 'PASS', '未承認の項目')


def timing(frames, shown):
    check(len(frames) == len(shown) == 3235, '枚数')
    for k, (f, p) in enumerate(zip(frames, shown)):
        check(f['k'] == k and p['g'] == f['G'] == k+1 and f['global_pts'] == f'{k}/30'
              and abs(p['pts'] - k/30) < 1e-5, f'時刻 G{k+1}')


def scenes(r, frames):
    approvals = read(OLD/'approvals.json')
    costs = read(OLD/'cost.json')
    totals = []
    fixed = 0
    for i, (n, cuts, approved, scene, stats) in enumerate(zip(
            COUNTS, CUTS, approvals, costs['scenes'], r['capture']['scenes'], strict=True), 1):
        name = f'scene{i:02}'
        review = HERE.parent/name/'review.json'
        verify(review, approved['review'])
        doc = read(review)
        final = doc['final'] if i == 1 else doc['finals'][-1]
        check(final == approved['record'], name)
        for gate in (doc['stills'][-1], (doc.get('motion') or doc['previews'])[-1], final):
            check(gate['verdict'] == 'PASS' and gate['cuts'] == ['PASS']*cuts, name)
        for path, sha in approved['files'].items():
            verify(ROOT.parents[1]/path, sha)
        folder = A/name/final['take']
        hand = read(folder/'handoff.json')
        check(hand['count'] == n and hand['global_last_index'] == sum(COUNTS[:i])-1
              and hand['fps'] == 30 and hand['shutter_frames'] == .5
              and hand['shutter_position'] == 'CENTER', name)
        manifest = read(OLD/f'inputs{i}.json')
        verify(folder/('manifest.json' if i == 1 else 'qa/validation.json'), manifest['manifest'])
        for path, sha in manifest['checked'].items():
            if Path(path).suffix in ('.py','.sh','.cpp','.json'):
                verify(ROOT/path, sha)
                fixed += 1
        for path, sha in scene['logs'].items():
            verify(A/path, sha)
        shots = lights = 0
        check(len(scene['frames']) == n, name)
        for f, row in enumerate(scene['frames'], 1):
            g = sum(COUNTS[:i-1])+f
            master = frames[g-1]
            check(row['G'] == g and row['F'] == master['frame'] == f
                  and master['scene'] == i and master['source'] == row['steps'][0]['sha256'], g)
            check(row['seconds'] == math.fsum(x['seconds'] for x in row['steps']) > 0, g)
            shots += len(row['steps'])
            lights += sum(x['lights'] for x in row['steps'])
        seconds = math.fsum(x['seconds'] for x in scene['frames'])
        check(stats == [n, shots, lights, seconds, seconds/n], name)
        totals.append(seconds)
    total = math.fsum(totals)
    check(total == costs['total'] == r['capture']['seconds']
          and total/3235 == costs['mean'] == r['capture']['mean'], '撮影時間')
    print(f'7章・固定記録{fixed}件、{total:.3f}秒、平均{total/3235:.6f}秒/枚')


def package(r):
    assets = read(QA/'package.json')['assets']
    check(len(assets) == r['screening']['count'] == 164, '試写の件数')
    for path, sha in assets.items():
        verify(NEW/path, sha)
    check(assets['Dear_Mars_720p30_mb_v4.mp4'] == r['movie']['master'], '本編')
    archive = A/'Dear_Mars_review_v4.zip'
    verify(archive, r['screening']['zip'])
    with zipfile.ZipFile(archive) as z:
        check(z.namelist() == ['Dear_Mars_review_v4/'+p for p in assets], 'ZIPの構成')
    for edge, result in r['boundaries'].items():
        verify(OLD/edge/'boundary.mp4', result['sha'])
        check(result['frames'] == 30, edge)


def main():
    start = time.monotonic()
    verify(HERE/'review.json', REVIEW)
    verify(QA/'proof.json', PROOF)
    r = read(HERE/'review.json')
    gates(r)
    proof = read(QA/'proof.json')
    for p, sha in proof['files'].items():
        verify(A/p.split('/v4_retake_assets/', 1)[1], sha)
    for folder, table in [(A, r['sha256']), (QA, proof['results']),
                          (HERE, proof['sources']), (OLD, read(OLD/'verification.json')['results'])]:
        for p, sha in table.items():
            verify(folder/p, sha)
    frames = read(OLD/'frames.json')
    timing(frames, read(QA/'presentation.json'))
    scenes(r, frames)
    package(r)
    print(f'PASS 31カット、6境界、重点3件、試写164件、3,235枚、SHA照合{digest.cache_info().misses}件、'
          f'{time.monotonic()-start:.2f}秒。再復号は final02.md を参照。')


if __name__ == '__main__':
    try:
        main()
    except (OSError, KeyError, IndexError, TypeError, ValueError, zipfile.BadZipFile) as err:
        sys.exit(f'FAIL {err}')
