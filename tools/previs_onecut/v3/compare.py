"""本番の奇数原画に対応する復号画と試写を比較し、局所的な崩れを探す。"""
import json
import subprocess
import sys
from contextlib import ExitStack
import numpy as np
from run import OUT
from encode import command
from encode import digest


def compare(preview,final):
    folder = OUT/final
    report = json.loads((folder/'motion_metrics.json').read_text())
    sample = json.loads((OUT/preview/'motion_metrics.json').read_text())
    for name,meta in ((preview,sample),(final,report)):
        if digest(OUT/(name+'.mp4'))!=meta['sha256']:
            raise ValueError('審査素材のハッシュが不一致 '+name)
    if report['fps']!=30 or sample['fps'] not in (15,30):
        raise ValueError('対応しない時刻設定')
    step=30//sample['fps']
    detail='source_take' in sample
    frames=[r['source'] for r in sample['luma']]
    expect=(list(range(frames[0],frames[-1]+1,step)) if detail else list(range(1,report['frames']+1,step)))
    if frames!=expect or min(frames)<1 or max(frames)>report['frames']:
        raise ValueError('比較範囲が不連続')
    n=len(frames)
    rows = []
    with ExitStack() as stack:
        def reader(name, filters):
            return stack.enter_context(subprocess.Popen(command('-i',OUT/(name+'.mp4'),'-vf',filters,
                '-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','-'), stdout=subprocess.PIPE))
        a = reader(preview,'scale=854:480')
        trim=f'trim=start_frame={frames[0]-1}:end_frame={frames[-1]}'
        b = reader(final,f"{trim},select='not(mod(n,{step}))',scale=854:480:flags=lanczos")
        for i in range(n):
            x,y = [np.frombuffer(p.stdout.read(854*480),dtype=np.uint8).reshape(480,854).astype('f') for p in (a,b)]
            delta = np.abs(x-y)
            rows.append(dict(frame=frames[i],mae=float(delta.mean()),p99=float(np.percentile(delta,99)),
                             brightness=float(y.mean()-x.mean()),large_fraction=float((delta>40).mean())))
        for p in (a,b):
            assert not p.stdout.read(1)
    assert a.returncode==b.returncode==0
    result = dict(samples=n,preview=preview,average=float(np.mean([x['mae'] for x in rows])),
                  peak=max(rows,key=lambda x:x['mae']),large=max(rows,key=lambda x:x['large_fraction']))
    print(result)
    target='comparison_'+preview+'.json' if detail else 'comparison.json'
    (folder/target).write_text(json.dumps(dict(**result,rows=rows)))


if __name__=='__main__':
    compare(*sys.argv[1:])
