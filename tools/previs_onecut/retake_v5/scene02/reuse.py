"""旧原画を参照し、本番のみゲートで確認した720p原画も再使用する。"""
from pathlib import Path
import json
import hashlib
import shutil
import subprocess
import sys

from timing import END, source, reuse

HERE=Path(__file__).resolve().parent
ASSETS=HERE.parents[1]/'assets'
ARCHIVE=ASSETS/'v4_retake_assets/scene02/final02'
ROOT=ASSETS/'v5_retake_assets/scene02'


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def prepare(gate,name,quality):
    assert gate!=name and gate.isidentifier() and name.isidentifier()
    src=ROOT/gate
    target=ROOT/name/'frames'
    preview=quality=='preview'
    assert preview or quality=='final'
    settings=json.loads((src/'settings.json').read_text())
    assert settings['preview'] is False and settings['samples']==32
    for key,h in settings['scripts'].items():
        assert digest(HERE/key)==h
    assert digest(ARCHIVE.parent/'motion01/stage.blend')==settings['source']
    target.mkdir(exist_ok=True,parents=True)
    count=0
    for n in range(1,END+1):
        old=source(n)
        if reuse(n):
            orig=ARCHIVE/f'frames/{old:04}.png'
        else:
            if preview:
                # 近景の穂と砂に、異なる標本密度の画像が交互に来ないようにする。
                continue
            orig=src/f'frames/{n:04}.png'
            if not orig.is_file():continue
        record=json.loads(orig.with_suffix('.json').read_text())
        assert digest(orig)==record['sha256']
        if not reuse(n):
            assert record['settings']==digest(src/'settings.json') and record['source']==old
        dst=target/f'{n:04}.png'
        meta=dst.with_suffix('.json')
        if meta.exists():
            assert digest(dst)==json.loads(meta.read_text())['sha256']
            continue
        if dst.exists():raise FileExistsError(dst)
        if preview:
            subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(orig),
                            '-vf','scale=854:480:flags=lanczos,setsar=1',
                            '-frames:v','1',str(dst)],check=True)
        else:
            shutil.copyfile(orig,dst)
            assert digest(dst)==record['sha256']
        meta.write_text(json.dumps(dict(frame=n,source=old,origin=str(orig),seconds=0,
                                        origin_sha256=record['sha256'],sha256=digest(dst))))
        count+=1
    print('REUSED',count)


if __name__=='__main__':prepare(*sys.argv[1:])
