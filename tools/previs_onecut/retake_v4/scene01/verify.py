"""撮影証跡と線形中間画像を照合する。"""
import hashlib
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
base = here.parents[1]
root = base/'assets/v4_retake_assets/scene01'/sys.argv[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(folder):
    count = 0
    shots = {}
    denoise = 0
    flags = set()
    for line in (folder/'cycles.log').read_text().splitlines():
        for label in ('Path tracing on:', 'Denoising on:'):
            if label in line:
                assert '(Metal)' in line and 'Apple M5 Pro' in line
                flags.add(label)
        if 'Type: OpenImageDenoise' in line:
            denoise += 1
        if line.startswith('SHOT '):
            assert len(flags)==2
            group, frame = line.split()[1:3]
            flags.clear()
            shots[group,frame] = True
            count += 1
    assert denoise>=count, (denoise,count)
    settings = json.loads((folder/'settings.json').read_text())
    for name, digest in settings['scripts'].items():
        p = base/name
        if (folder/'code'/p.name).exists():
            p = folder/'code'/p.name
        assert sha(p)==digest, p
    rows = []
    for group, frames in [('keys',[42,56,85,100,117,132,160,*range(196,361)]),
                          ('control',range(300,361)),('inspect',range(1,10))]:
        for n in frames:
            path = folder/group/f'{n:04}.png'
            row = json.loads(path.with_suffix('.json').read_text())
            assert sha(path)==row['sha256']
            if 'source' in row:
                previous = folder.parent/row['source']
                assert row['settings']==sha(previous/'settings.json')
                assert sha(previous/group/path.name)==row['sha256']
            else:
                assert shots[group,str(n)]
            if 'area' in row:
                area = path.with_suffix('.exr')
                assert shots['area',area.name]
                assert sha(area)==row['area']['sha256']
            rows.append(row)
    return dict(images=len(rows), logged=count, oidn=denoise, reused=sum('source' in r for r in rows),
                areas=sum('area' in r for r in rows), log_sha=sha(folder/'cycles.log'),
                settings_sha=sha(folder/'settings.json'), analysis=sha(here/'check.py'))


report = audit(root)
if report['reused']:
    report['parent'] = audit(root.parent/'still01')
(root/'qa/validation.json').write_text(json.dumps(report,indent=1))
print(report)
