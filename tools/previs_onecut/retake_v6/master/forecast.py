"""撮影の時間割。外挿の出所と実測を分ける。単位は秒、報告のみ分。"""
from timeline import *
import numpy as np
import re
import datetime
from timing_history import aggregate

BOUNDS=read(HERE/'shots.json')
TASKS={2:'cycles',4:'studio',5:'launch',6:'lunar',7:'approach'}

def recorded(path):
    if not path.exists():return {}
    data=path.read_text(errors='replace')
    return {int(f):float(t)for f,t in re.findall(r'^SHOT (?:frames )?(\d+) ([.\d]+)',data,re.M)}

def sample(s,series):
    log='measured'if s==5 and series.startswith(('previewV6_','masterV6_'))else TASKS[s]
    return recorded(OUT/f'scene{s:02}'/series/(log+'.log'))

def history(s,labels,first=None):
    # 最初のコンパイルが何十コマにもわたって継続する仮定を避ける。実測ログは変えない。
    takes=[{k:t for k,t in sample(s,name).items() if k>0}for name in labels]
    estimates,spikes=aggregate(([first] if first else [])+takes)
    return estimates

def generate(s,full):
    start,end=BOUNDS[str(s)]['range']
    rr=np.arange(start,end+1)
    def interp(measured):
        x=sorted(measured)
        return np.interp(rr,x,[measured[k]for k in x])
    if s==5:
        # 05での煙幕の演出変更以前は新しい露光で補う。
        a=sample(5,'previewJet05')
        ref=sample(5,'previewJet06')
        a={k:v for k,v in a.items()if k<705}
        a.update(ref)
        a.update(sample(5,'previewJet07'))
        a={k:v for k,v in a.items()if v<55}
        a=history(5,['previewJet'+t for t in ('09','11','12','14','15R','16','17','18')],a)
        a[397]=a[405]
        a[539]=.53*a[505]+.47*a[597]
        a[568]=a[597]*1.1
        # 24sppの上限。試写だけ前景の20コマが16spp、本番で遮蔽後は32spp。
        cost=interp(a)
        if full:
            rec=recorded(OUT/'scene05/chart01/probe.log')
            rate={k:t/a[k] for k,t in rec.items()if k in a and k<=689}
            rate.update({719:2.1,738:2.1,739:3.5})
            # 午前の試写で初期同期だけに50秒以上かかった。1枚目は同期を含む分を一度だけ別に数える。
            take=sample(5,'stockJet01')
            rate.update({k:t/a[k] for k,t in take.items() if k in a and (k!=next(iter(take)) or k not in rec or t<1.9*rec[k])})
            cost*=interp(rate)
    elif s==2:
        base=recorded(PREV/('scene02/final01' if full else 'scene02/preview01')/'cycles.log')
        observed={}
        for name in (['lens01','lens02','lens03']if full else ['oat13','sun09','cast05','grip06','oat14','grip07','cast06','oat15','oat16','cast07']):
            observed.update(sample(2,name))
        factor=float(np.median([v/base[f]for f,v in observed.items()if f in base]))if set(observed)&set(base) else 1.06
        cost=interp({**{f:t*factor for f,t in base.items()},**observed})
    elif s==4:
        a=history(4,['gesture'+k for k in ('01','02','05','06','07','08','09','10','11','12')])
        a[368]=a[423]*1.5
        a[16]=3.1
        cost=interp(a)*(1. if full else .64)
    elif s==6:
        a=sample(6,'sand04')
        a.update(sample(6,'sand05'))
        a.update(sample(6,'sand07'))
        a[1]=a[75]
        cost=interp(a)*(1. if full else .61)
    else:
        a=history(7,['exchange'+k for k in ('03','04','07','08','09','10','11')])
        cost=interp(a)*(1. if full else .55)
    return dict(zip(rr,cost))

def stages(stages=('B','C')):
    total=0.
    now=datetime.datetime.now(datetime.timezone.utc)
    print(now.isoformat())
    for stage in stages:
        value=0.
        for s in TASKS:
            take=BOUNDS[str(s)][stage]
            series=('master'if stage=='C'else 'preview')+f'V6_{take:02}'
            path=OUT/f'scene{s:02}'/series
            planned=generate(s,stage=='C')
            done=sample(s,series)
            ratio=[t/planned[k] for k,t in done.items() if k in planned]
            factor=float(np.median(ratio[-65:]))if len(ratio)>=9 else 1.
            left=sum(t for k,t in planned.items()if k not in done)*factor
            if not done:left+={2:95.,4:110.,5:138.,6:20.,7:31.}[s]+55.
            print(stage,s,f'{len(done)}/{len(planned)} x{factor:.2f} {sum(done.values())/60:.1f}m + {left/60:.1f}m')
            value+=left
        total+=value
        print(stage,round(value/3600.,3),'hours')
    print('gpu',round(total/3600.,3),'hours',(now+datetime.timedelta(seconds=total)).isoformat())
if __name__=='__main__':stages(sys.argv[1:] or ('B','C'))
