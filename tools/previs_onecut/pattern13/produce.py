"""パターン13を再撮影し、現像原画を改訂1の上映時計に登録する。"""
import argparse
import os
from pathlib import Path
import shlex
import subprocess
import sys
from schedule import (OUT,ROOT,UNITS,scope,name,folder,inside,once,intervals,picks,
                      baseline,scene_number)
from clock9 import check, timecode, sample, load, sha, ASSETS, FPS

PY=['bash','retake_v6/py.sh']
BLENDER='/Applications/Blender.app/Contents/MacOS/Blender'


def units(take,selected,source):
    """再現像のときは撮影を省略し、既存の露光一式を参照する。"""
    wanted={u.key:take for u in UNITS if any(u.includes(g) for g in selected)}
    seen=set()
    for pair in source:
        key,sep,value=pair.partition('=')
        check(sep and key in wanted and key not in seen,f'露光の指定 {pair}')
        wanted[key]=name(value)
        seen.add(key)
    return wanted,seen


def commands(take,selected,source=(),width=1280,samples=None,blender=None,cpu=False):
    """同じGの主露光と副露光を一緒に指定する。出力はまだ作らない。"""
    name(take)
    check(selected and selected==sorted(set(selected)),'撮影順')
    for g in selected:
        scope(g)
    check(width>=1280 and width%32==0,'画寸')
    if samples is not None:
        check(1<=samples<=4096,'標本')
    wanted,existing=units(take,selected,source)
    blender=blender or os.environ.get('PREVIS_BLENDER',BLENDER)
    jobs=[]
    develop=[*PY,'pattern13/develop13.py',take,intervals(selected)]
    for unit in UNITS:
        key=unit.key
        if key not in wanted:
            continue
        output=folder(unit.folder,wanted[key])
        develop+=['--'+key,output.relative_to(OUT).as_posix()]
        if key not in existing:
            spec=intervals([g for g in selected if unit.includes(g)])
            prefix=['python3','-B','retake_v6/serial.py']
            jobs.append([*prefix,blender,'-b','-t','6','-noaudio','--factory-startup',
                         '--python-exit-code','1','-P','pattern13/film.py','--',unit.folder,
                         take,unit.scene,spec,'--width',str(width),'--samples',
                         str(samples or unit.samples),'--blend']+(['--cpu'] if cpu else []))
    return [*jobs,develop]


def validate_set(unit,home,width,check_code):
    data=load(inside(home,'take.json'))
    check(data['scene']==unit.scene and data['width']==width and not data['draft']
          and data['engine']=='CYCLES',f'制作条件 {home.name}')
    check('pattern13/film.py' in data['recipe'] and
          'pattern13/'+unit.scene.replace('.','/')+'.py' in data['recipe'],unit.key)
    if check_code:
        for path,digest in data['recipe'].items():
            check(sha(inside(ROOT,path))==digest,f'撮影後にコードが変更されています {path}')
    meta=load(inside(home,"set.json"))
    check(meta['sha256']==sha(inside(home,'set.blend')) and meta['objects']>0
          and unit.includes(meta['G']),f'制作セット {home.name}')
    return data


def codebook():
    """現像で使うコード。最終照合では納品時の全ファイルも対象にする。"""
    files=['pattern13/'+p+'.py' for p in ('develop13','window/firmament','sea/sky','sea/latitude','schedule','optics/__init__','optics/path')]
    files+=['retake_v9/'+p+'.py' for p in ('develop','register','weather','clock9')]
    files+=['pattern13/film.py','retake_v9/cloudbanks.cpp','retake_v7/skies/troposphere.cpp']
    return {p:sha(ROOT/p) for p in files}


def record(home,g,width,memo,check_code=False):
    path=inside(home,f'plates/{g}.png')
    receipt=inside(home,f'camera/{g}.json')
    ticket=load(receipt)
    n,local=scene_number(g)
    with path.open("rb") as f:
        header=f.read(26)
    height=width*9//16
    check(header[:8]==b'\x89PNG\r\n\x1a\n' and header[12:16]==b'IHDR' and
          header[16:26]==width.to_bytes(4,'big')+height.to_bytes(4,'big')+b'\x08\x02',path)
    digest=sha(path)
    check((ticket['G'],ticket['cut'],ticket['F'],ticket['sha256'])==(g,n,local,digest),receipt)
    check(set(ticket['sources'])==set(ticket['camera'])=={u.key for u in scope(g)},receipt)
    for unit in scope(g):
        ref=ticket['sources'][unit.key]
        take=inside(OUT,ref['take'])
        check(take==folder(unit.folder,take.name),ref['take'])
        if take not in memo:
            memo[take]=validate_set(unit,take,width,check_code)
        card=inside(take,f'camera/{g}.json')
        raw=inside(take,f'raw/{g}.png')
        info=load(card)
        check(sha(card)==ref['camera'] and info['raw']==ref['raw']==sha(raw)
              and (info['G'],info['F'])==(g,g) and info['stamp']==memo[take]
              and info['camera']==ticket['camera'][unit.key],f'露光照合 G{g} {unit.key}')
    return dict(G=g,time=timecode(g),pts=(g-1)*512,sample=sample(g),cut=n,F=local,
                sha256=digest,source=path.relative_to(ASSETS).as_posix(),receipt=sha(receipt))


def register(take,selected,width=1280,check_code=False):
    home=folder('Print',take)
    edition=baseline()
    memo={}
    rows=[record(home,g,width,memo,check_code) for g in selected]
    check(len(rows)==len({row['sha256'] for row in rows}),'重複原画')
    check(edition==baseline(),'照合中に原本変更')
    output=inside(home,'index.json')
    data=dict(edition=edition,width=width,height=width*9//16,fps=FPS,frames=rows,
              development=codebook(),sets={k.relative_to(OUT).as_posix():sha(k/'set.json') for k in memo})
    once(output,data)
    print(f'{output.relative_to(ROOT)}　{len(rows)}コマ　露光{sum(len(scope(g)) for g in selected)}枚')
    return output


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('take',type=name)
    p.add_argument('frames',type=picks,help='例 2300 または 1708..1714,2010..2012 または all')
    p.add_argument('--reuse',action='append',default=[],help='既存の露光を現像する。例 moon=MoonA')
    p.add_argument('--samples',type=int)
    p.add_argument('--width',type=int,default=1280)
    p.add_argument('--cpu',action='store_true')
    p.add_argument('--run',action='store_true',help='省略時は計画表示のみ')
    p.add_argument('--check-code',action='store_true',help='撮影時のコードと一致することも確認')
    a=p.parse_args()
    jobs=commands(a.take,a.frames,a.reuse,a.width,a.samples,cpu=a.cpu)
    target=inside(folder('Print',a.take),'index.json')
    if a.run:
        sys.path.insert(0,str(ROOT/"current"))
        import capture
        capture.locks()
        capture.local_tools()
    if a.run and target.exists():
        info=load(target)
        check([r['G'] for r in info['frames']]==a.frames and info['width']==a.width,
              f'登録済みの範囲・画寸が違います {target}')
        check(info['development']==codebook(),'現像処理が変わったため別名を指定')
    print(f'{len(a.frames)}コマ　{a.width}×{a.width*9//16}　{FPS}fps　'+('実行' if a.run else '計画'))
    for cmd in jobs:
        print(shlex.join(cmd),flush=True)
        if a.run:
            subprocess.run(cmd,cwd=ROOT,check=True)
    if a.run:
        register(a.take,a.frames,a.width,a.check_code)


if __name__=='__main__':
    main()
