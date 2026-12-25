"""承認された各版の制作コードで1440pへ移行。720pは読み取り照合専用。"""
import argparse
from contextlib import contextmanager
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

from release import read,digest
from run import HERE,OUT,BASE,BLENDER,dimensions
from validate import verify

ARCHIVE={1:'eecfeceaebba63c71eedbde69ab92392fed5e87a',
         2:'9ea6294e18f6bde45c44260a22ff07867bab24a8'}
PYTHON=Path(BLENDER).parents[1]/'Resources/5.3/python/bin/python3.13'
# 最初の1枚と次の1枚は初期同期量が違う。測定は原画単位で報告する。
PROBE={1:[117,296],2:[565,681],3:[114,355],4:[187,555],5:[244,334],6:[105,221],7:[148,420]}


def historical(revision):
    data=subprocess.check_output(['git','archive','--format=tar',revision,'v3/*.py','v4/*.py'],cwd=HERE.parent)
    result={}
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for member in archive:
            if member.isfile() and re.fullmatch(r'v[34]/[A-Za-z0-9_]+\.py',member.name):
                result[member.name]=archive.extractfile(member).read()
    return result


def upscale(data):
    # 最初のScene 1はフレーム選択の後ろの高さ引数が導入される前の版。
    key=b"rd.resolution_x, rd.resolution_y = (854,480) if mode=='preview' else (1280,720)"
    if data.count(key)!=1:
        raise ValueError('承認時の画素指定と異なる')
    return data.replace(key,key.replace(b'1280,720',b'2560,1440'))


def plan(index):
    scene=f'scene{index:02}'
    review=read(HERE/scene/'review.json')
    verify(review)
    old=OUT/review['master']
    config=read(old/'settings.json')
    if (review['scene']!=index or review['render']['sha256']!=digest(old.with_suffix('.mp4'))
            or read(old/'handoff.json')!=review['handoff'] or index>1 and review.get('boundary')!='PASS'
            or config['size']!=[1280,720] or config['mode']!='final' or config['shutter']!=.5
            or config['fps']!=30 or config['source']!=digest(BASE/scene/'colab_bundle'/(scene+'.blend'))):
        raise ValueError(('承認記録、原本または撮影条件が不一致',scene))
    if index>1 and review['render']['settings']!=config:
        raise ValueError('承認版の撮影設定が変化')
    scripts=historical(ARCHIVE[index]) if index in ARCHIVE else {}
    for name,sha in config['scripts'].items():
        actual=hashlib.sha256(scripts['v3/'+name]).hexdigest() if scripts else digest(HERE/name)
        if actual!=sha:
            raise ValueError(('制作時のスクリプトを確認できない',scene,name))
    if 'sky' in config and digest(HERE.parent/'assets/cosmos/eso0932a_milky_way.jpg')!=config['sky']:
        raise ValueError('天の川の原本が変化')
    for path,sha in config.get('dependencies',{}).items():
        if digest(HERE.parent/path)!=sha:
            raise ValueError(('依存素材を確認できない',path))
    if index==1:
        scripts['v3/render.py']=upscale(scripts['v3/render.py'])
        config['scripts']['render.py']=hashlib.sha256(scripts['v3/render.py']).hexdigest()
    config['size']=list(dimensions('final','1440'))
    name=review['master'].replace('_720p30_','_1440p30_')
    if name!=f'{scene}_1440p30_mb_v3':
        raise ValueError(name)
    return scene,name,review['render']['frames'],config,scripts


@contextmanager
def sources(scene,scripts):
    if not scripts:
        yield HERE
        return
    with tempfile.TemporaryDirectory(prefix='dear-mars-') as path:
        parent=Path(path)
        runtime=parent/'v3'
        for file,content in scripts.items():
            code=parent/file
            code.parent.mkdir(exist_ok=True)
            code.write_bytes(content)
        # 描画処理を含まない起動・事前照合だけは最新の厳格なゲートを使う。
        for filename in ('run.py','validate.py','pickup.py','release.py'):
            shutil.copyfile(HERE/filename,runtime/filename)
        (runtime/scene).mkdir(exist_ok=True)
        for filename in ('review.json','design_plan_v3.json'):
            shutil.copyfile(HERE/scene/filename,runtime/scene/filename)
        (parent/'assets').symlink_to(HERE.parent/'assets',target_is_directory=True)
        yield runtime


def verify_frames(name,config,targets):
    from pickup import logs
    from struct import unpack
    folder=OUT/name
    if read(folder/'settings.json')!=config:
        raise ValueError(('撮影条件が解像度以外も変化',name))
    paths=[folder/f'{n:04}.png' for n in targets]
    logs(folder,paths)
    results=[]
    for n,p in zip(targets,paths):
        meta=read(p.with_suffix('.json'))
        with p.open('rb') as f:
            size=unpack('>II',f.read(24)[16:])
        if size!=(2560,1440) or digest(p)!=meta['sha256'] or meta['frame']!=n:
            raise ValueError(('原画の寸法・番号・ハッシュ不一致',p))
        results.append(dict(frame=n,seconds=meta['seconds'],sha256=meta['sha256']))
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('height',choices=['1440'])
    parser.add_argument('--scene',type=int,choices=range(1,8))
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--check',action='store_true',help='版と素材の照合のみ')
    group.add_argument('--probe',action='store_true',help='本番と同じ条件で代表2枚のみ。連番で再利用する。')
    args=parser.parse_args()
    entries=[(i,plan(i)) for i in ([args.scene] if args.scene else range(1,8))]
    previous=None
    for index,(scene,name,count,config,scripts) in entries:
        targets=PROBE[index] if args.probe else range(1,count+1)
        selection=','.join(map(str,targets)) if args.probe else 'all'
        with sources(scene,scripts) as runtime:
            if any(digest(runtime/file)!=sha for file,sha in config['scripts'].items()):
                raise ValueError(('実行前のハッシュ不一致',scene))
            print(scene,ARCHIVE.get(index,'本制作版'),config['size'],len(config['scripts']),flush=True)
            if args.check:
                continue
            subprocess.run([sys.executable,runtime/'run.py',scene,'final',name,selection,args.height],check=True)
        rows=verify_frames(name,config,targets)
        if args.probe:
            proof=dict(scene=scene,source=ARCHIVE.get(index),settings_sha256=digest(OUT/name/'settings.json'),
                       frames=rows,note='初期同期を含む各2枚。通しの平均時間の測定ではない。')
            (OUT/name/'resolution_probe.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2))
            continue
        if index==2:
            original=OUT/name.replace('_1440p30_','_720p30_')
            probe=read(original/'skin_motion.json')['probe']
            subprocess.run([PYTHON,HERE/'compare_skin.py',name,probe],check=True)
            subprocess.run([PYTHON,HERE/'grass_compare.py',name],check=True)
            from run import check_performance
            check_performance(OUT/name,'final')
        subprocess.run([PYTHON,HERE/'encode.py',name,str(count)],check=True)
        subprocess.run([PYTHON,HERE/'temporal.py',name],check=True)
        if previous:
            subprocess.run([PYTHON,HERE/'boundary.py',previous,name],check=True)
        previous=name
    if args.probe:
        subprocess.run([PYTHON,HERE/'resolution.py',*(str(n) for n,_ in entries)],check=True)
    elif not (args.check or args.scene):
        subprocess.run([PYTHON,HERE/'master.py',args.height],check=True)
        subprocess.run([PYTHON,HERE/'finish.py','--timeline',args.height],check=True)


if __name__=='__main__':
    main()
