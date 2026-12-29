"""水蒸気の比較露光の実測から工程別に推定する。採否と測定値は分ける。"""
import datetime
from forecast import generate,sample,TASKS,BOUNDS
import numpy as np
import sys

def model(name,s,full):
    original=generate(s,full)
    if s!=5 or not name:return original
    a,b=sample(5,'stockJet01'),sample(5,name)
    # F135以前、煙幕、月面の直前は同じ積分条件。画素数に比例しない費用は分ける。
    def marginal(f,t):return max(.5,t-3.8)
    ratio={135:1.,686:1.}
    for f in sorted(a.keys()&b.keys()):
        ratio[f]=marginal(f,b[f])/marginal(f,a[f])
    if 345 in ratio:ratio[231]=ratio[345]
    if 478 in ratio:ratio[508]=ratio[478]
    points=sorted(ratio)
    def cost(f,prior):
        if f in b and full:return b[f]
        if f<=135 or f>=686:return prior
        return 3.8+marginal(f,prior)*np.interp(f,points,[ratio[k] for k in points])
    return {f:cost(f,t)for f,t in original.items()}

def totals(name):
    now=datetime.datetime.now(datetime.timezone.utc)
    elapsed=0.
    for stage in ('B','C'):
        duration=0.
        for s in TASKS:
            take=BOUNDS[str(s)][stage]
            title=('master'if stage=='C'else 'preview')+f'V6_{take:02}'
            planned=model(name,s,stage=='C')
            done=sample(s,title)
            ratio=[v/planned[f]for f,v in done.items() if f in planned]
            if len(ratio)>=24:
                # 部分的な負荷に引きずられすぎないように全時点と直近の両方を使う。
                factor=.67*np.median(ratio)+.33*np.median(ratio[-65:])
            else:factor=1.
            left=sum(v for f,v in planned.items()if f not in done)*factor
            if not done:left+={2:95.,4:110.,5:138.,6:20.,7:31.}[s]+55.
            print(stage,s,f'{len(done)}/{len(planned)} x{factor:.2f} {sum(done.values())/60:.1f}m + {left/60:.1f}m')
            duration+=left
        elapsed+=duration
        print(stage,round(duration/3600.,3),'hours')
    finish=now+datetime.timedelta(seconds=elapsed)
    print('gpu',round(elapsed/3600.,3),'hours',finish.isoformat())

if __name__=='__main__':totals(sys.argv[1] if len(sys.argv)>1 else None)
