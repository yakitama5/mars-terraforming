"""試写の部分リテイク。変更対象外のPNGを原画単位の出所付きで再利用する。"""
import argparse
import json
import re
import shutil
from run import OUT


def spans(spec):
    result=set()
    for part in spec.split(','):
        a,b=map(int,part.split('-'))
        if not 1<=a<=b:
            raise ValueError(part)
        result.update(range(a,b+1))
    return result


def manifest(folder):
    file=folder/'pickup.json'
    return json.loads(file.read_text())['origin'] if file.exists() else {}


def logs(folder,files):
    origin=manifest(folder)
    sources={}
    for p in files:
        take=origin.get(p.stem,folder.name)
        if not re.fullmatch(r'[a-z0-9_]+',take):
            raise ValueError(take)
        sources.setdefault(take,[]).append(p)
    for take,group in sources.items():
        finished={}
        flags=set()
        with (OUT/f'{take}.log').open() as log:
            for line in log:
                for label in ('Path tracing on:', 'Denoising on:'):
                    if label in line:
                        if '(Metal)' not in line or 'Apple M5 Pro' not in line:
                            raise RuntimeError((take,line))
                        flags.add(label)
                if line.startswith('FRAME_DONE'):
                    m=re.search(r"'frame': (\d+), 'sha256': '([0-9a-f]{64})'",line)
                    if len(flags)!=2 or not m:
                        raise RuntimeError((take,line[:130]))
                    finished[int(m[1])]=m[2]
                    flags.clear()
        for p in group:
            info=json.loads(p.with_suffix('.json').read_text())
            if finished.get(int(p.stem))!=info['sha256']:
                raise RuntimeError(f'GPUログと原画が不一致 {take} {p.name}')


def conform(src,dst,count,changes,allowed,reason):
    from encode import digest
    if (src==dst or not reason or (dst/'motion_metrics.json').exists()
        or src.parent!=OUT or dst.parent!=OUT or not changes or max(changes)>count):
        raise ValueError(dst)
    old,new=[json.loads((folder/'settings.json').read_text()) for folder in (src,dst)]
    scripts=[x.pop('scripts') for x in (old,new)]
    if old!=new or old['mode']!='preview':
        raise ValueError('入力原本、寸法または撮影設定が異なる')
    changed={k for k in scripts[0].keys()|scripts[1].keys() if scripts[0].get(k)!=scripts[1].get(k)}
    if sorted(changed)!=sorted(allowed):
        raise ValueError(changed)
    for name in ('camera.json','end_state.json','contacts.json','subframes.json'):
        if not (src/name).exists():
            continue
        a,b=[json.loads((folder/name).read_text()) for folder in (src,dst)]
        if name=='contacts.json':
            for report in (a,b):
                report.pop('source',None)
        # 最終区間も差し替える場合は、新しい蹴り土の終端状態を引き渡す。
        if name=='end_state.json' and set(range(count-2,count+1))<=changes:
            for report in (a,b):
                if 'cloud_transforms' in report:
                    report['cloud_transforms']={k:v for k,v in report['cloud_transforms'].items()
                                                if not k.startswith('Footstep ')}
        if a!=b:
            raise ValueError(f'{name}の記録が異なる。構図や演技が変わる場合は再撮影する')
    previous=manifest(src)
    origin={}
    pairs=[]
    for f in range(1,count+1,2):
        name=f'{f:04}'
        if f in changes:
            if not (dst/(name+'.png')).exists():
                raise ValueError(name)
            continue
        origin[name]=previous.get(name,src.name)
        for ext in ('.png','.json'):
            a,b=src/(name+ext),dst/(name+ext)
            if b.exists() and digest(a)!=digest(b):
                raise ValueError(b)
            pairs.append((a,b))
    data=dict(previous=src.name,previous_settings=digest(src/'settings.json'),origin=origin,
              changed=sorted(changed),reason=reason,rephotographed=sorted(f for f in changes if f%2))
    stamp=dst/'pickup.json'
    if stamp.exists() and json.loads(stamp.read_text())!=data:
        raise ValueError(stamp)
    stamp.write_text(json.dumps(data,ensure_ascii=False,indent=2))
    for a,b in pairs:
        if not b.exists():
            shutil.copyfile(a,b)
    print('再撮影',len(data['rephotographed']),'再使用',len(origin))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('base')
    p.add_argument('revision')
    p.add_argument('count',type=int)
    p.add_argument('frames',type=spans)
    p.add_argument('scripts')
    p.add_argument('reason')
    a=p.parse_args()
    conform(OUT/a.base,OUT/a.revision,a.count,a.frames,a.scripts.split(','),a.reason)
