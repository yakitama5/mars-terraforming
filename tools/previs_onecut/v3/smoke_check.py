"""同じシャッターで背景を残した撮影と消した撮影を比較する。"""
import json
import sys
import subprocess
import numpy as np
from compare_entry import frame,summarize
from encode import OUT,digest,command
from release import read


def compare(main,control):
    a,b=[read(p/'settings.json') for p in (main,control)]
    if (a['mode']!='keys' or b['mode']!='inspect' or
            any(a[k]!=b[k] for k in ('source','scripts','size','dependencies','shutter','fps'))):
        raise ValueError('撮影版が異なる')
    pairs=[]
    for i in (358,360):
        raw=[p/f'{i:04}.png' for p in (main,control)]
        meta=[read(p.with_suffix('.json')) for p in raw]
        fx=[m['hidden']['fx'] for m in meta]
        if ([o['daylight']['occluded'] for o in fx]!=[True,False] or fx[0]['veil']!=fx[1]['veil']
                or any(m['sha256']!=digest(p) for m,p in zip(meta,raw))
                or any(o['daylight']['external']!=0. for o in fx)):
            raise ValueError('背景比較用の時刻、陰影または撮影設定')
        x,y=map(frame,raw)
        z=np.abs(x.astype('f')-y.astype('f'))
        test=summarize(x,y)
        test.update(rgb_mad=z.mean(axis=(0,1)).tolist(),peak=int(z.max()),
                    frame=i,sha256=[m['sha256'] for m in meta])
        pairs.append(test)
        subprocess.run(command('-i',raw[0],'-i',raw[1],'-filter_complex',
          '[0:v]split[a][b];[1:v]split[c][d];[b][d]blend=all_mode=difference,lutrgb=r=val*8:g=val*8:b=val*8[e];'
          '[a][c][e]hstack=inputs=3,scale=1920:360[f]','-map','[f]','-frames:v','1',main/f'background_{i}.png'),check=True)
    good=all(t['mad']<1. and abs(t['max_patch'][0])<6. for t in pairs)
    verdict=dict(verdict='PASS' if good else 'FAIL',pairs=pairs,control=control.name)
    (main/'background.json').write_text(json.dumps(verdict,indent=2))
    print([(t['frame'],t['mad'],t['max_patch'],t['peak']) for t in pairs])
    if not good:
        raise ValueError('発射台の輪郭の漏れ')


if __name__=='__main__':
    compare(OUT/sys.argv[1],OUT/sys.argv[2])
