"""本番の奇数原画に対応する復号画と試写を比較し、局所的な崩れを探す。"""
import json
import subprocess
import sys
from contextlib import ExitStack
import numpy as np
from run import OUT
from encode import command


def compare(preview,final):
    folder = OUT/final
    report = json.loads((folder/'motion_metrics.json').read_text())
    n = (report['frames']+1)//2
    rows = []
    with ExitStack() as stack:
        def reader(name, filters):
            return stack.enter_context(subprocess.Popen(command('-i',OUT/(name+'.mp4'),'-vf',filters,
                '-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','-'), stdout=subprocess.PIPE))
        a = reader(preview,'scale=854:480')
        b = reader(final,"select='not(mod(n,2))',scale=854:480:flags=lanczos")
        for i in range(n):
            x,y = [np.frombuffer(p.stdout.read(854*480),dtype=np.uint8).reshape(480,854).astype('f') for p in (a,b)]
            delta = np.abs(x-y)
            rows.append(dict(frame=i*2+1,mae=float(delta.mean()),p99=float(np.percentile(delta,99)),
                             brightness=float(y.mean()-x.mean()),large_fraction=float((delta>40).mean())))
        for p in (a,b):
            assert not p.stdout.read(1)
    assert a.returncode==b.returncode==0
    result = dict(samples=n,average=float(np.mean([x['mae'] for x in rows])),
                  peak=max(rows,key=lambda x:x['mae']),large=max(rows,key=lambda x:x['large_fraction']))
    print(result)
    (folder/'comparison.json').write_text(json.dumps(dict(**result,rows=rows)))


if __name__=='__main__':
    compare(*sys.argv[1:])
