"""本番の再現手順。リポジトリ直下、Python 3.14 と NumPy 2.5.5、Pillow 13.0.0。
審査済み静止02、試写01と同じ入力を用意し、再撮影では未使用の本番番号を使う。

    shot=tools/previs_onecut/retake_v4/scene01
    source=tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/scene01/colab_bundle/scene01.blend
    python3 -B "$shot/run.py" final01
    blender --factory-startup -b "$source" --python-exit-code 1 -P "$shot/transfer.py" -- final01
    python3.14 -B "$shot/finish.py" final01

transfer.py は撮影終了後に Blender で同じカメラ式とパック済み原本を再評価する。
finish.py は MP4 を再圧縮せずに検査だけを再実行できる。
"""
import fcntl
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CODE = HERE.parent
sys.path.insert(0,str(CODE))
from capture import ROOT
from movie import audit, digest, encode, save


def finish(take):
    if not re.fullmatch('final(0[1-9]|[1-4][0-9]|50)',take):
        raise ValueError(take)
    folder = ROOT/'scene01'/take
    qa = folder/'qa'
    if not (qa/'transfer.json').is_file():
        raise FileNotFoundError('撮影後に transfer.py で露光区間を評価してください')
    snapshot = folder/'code'
    snapshot.mkdir(exist_ok=True)
    for src in (*CODE.glob('*.py'),*HERE.glob('*.py')):
        dst = snapshot/src.name
        if not dst.exists():
            shutil.copyfile(src,dst)
    if not (folder/'movie.json').exists():
        encode(folder,360)
    else:
        audit(folder,360)
        report = json.loads((folder/'movie.json').read_text())
        if digest(folder/report['mp4'])!=report['sha256']:
            raise ValueError('本番動画が検査時から変化')
    for script,args in [
        (HERE/'screen.py',[take]),(HERE/'playback.py',[take]),(HERE/'final_check.py',[take]),
        (CODE/'edge.py',['scene01',take,'ship_center_px']),
        (CODE/'deliver.py',['scene01',take,'scene02','0','match_cut'])]:
        print('CHECK',script.name,flush=True)
        subprocess.run([sys.executable,'-B',script,*args],check=True)
    files = [folder/n for n in ['settings.json','movie.json','camera.json','handoff.json','cycles.log']]
    files += sorted(path for path in qa.iterdir() if path.suffix in ('.json','.png','.jpg','.mp4','.framemd5'))
    save(folder/'manifest.json',dict(files={str(p.relative_to(folder)):digest(p) for p in files},
                                    sources={p.name:digest(p) for p in snapshot.glob('*.py')}))


if __name__=='__main__':
    with (ROOT/'render.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        finish(sys.argv[1])
