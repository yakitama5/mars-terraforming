"""通常のレンダーと、依存物をすべて残した撮影や別プロセスの原画を照合する。"""
import json
import sys
import re
from pathlib import Path
import numpy as np
from release import read,digest
from pickup import logs
from compare_entry import frame,luma,summarize
from run import OUT


def order(folder,targets):
    paths=[folder/f'{n:04d}.png' for n in targets]
    logs(folder,paths)
    with folder.with_suffix('.log').open() as f:
        recorded=[int(m[1]) for row in f if row.startswith('FRAME_DONE')
                  for m in [re.search(r"'frame': (\d+)",row)] if m and int(m[1]) in targets]
    if set(recorded)!=set(targets):
        raise ValueError('撮影ログ不明')
    return recorded


def measure(src,check):
    a,b=frame(src),frame(check)
    r=summarize(a,b)
    diff=luma(b)-luma(a)
    s=diff.reshape(9,80,16,80).mean((1,3))
    r.update(frame=int(src.stem),sha256=[digest(src),digest(check)],max80=float(np.abs(s).max()))
    return r


def compare(source,other,kind='original'):
    c,d=[read(k/'settings.json') for k in (source,other)]
    if (source==other or c['size']!=[1280,720] or c['mode']!='keys' or d['mode']!='inspect'
            or any(c[k]!=d[k] for k in ('fps','shutter','size','source','scripts','dependencies','profile'))):
        raise ValueError('別条件の撮影または同一ファイル')
    paths=sorted(other.glob('[0-9][0-9][0-9][0-9].png'))
    which=[int(p.stem) for p in paths]
    a=order(source,which)
    b=order(other,which)
    if len(paths)<3 or a==b:
        raise ValueError('撮影順の対照不足')
    if kind=='original' and not all(read(p.with_suffix('.json'))['hidden']['excluded']==0 for p in paths):
        raise ValueError('カリングを外していない')
    pairs=[measure(source/p.name,p) for p in paths]
    good=all(abs(r['mean'])<.55 and r['max80']<4. and r['mad']<1.85 and abs(r['max_patch'][0])<10.
             for r in pairs)
    report=dict(source=source.name,control=other.name,order=a,other_order=b,kind=kind,pairs=pairs,
                verdict='PASS' if good else 'FAIL')
    (source/(kind+'.json')).write_text(json.dumps(report,indent=2,allow_nan=False))
    print(a,b,[(r['frame'],round(r['mad'],4),round(r['max80'],3),round(r['max_patch'][0],3)) for r in pairs])
    if not good:
        raise ValueError('露光またはカリングの差')


if __name__=='__main__':
    compare(OUT/sys.argv[1],OUT/sys.argv[2],*sys.argv[3:])
