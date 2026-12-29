"""各コマに使った処理装置と露光時刻を、実行ログと保存済みの撮影記録の両方から確認。"""
from timeline import *
from roll import class_name,select,TOOLS
from gates import book
from device_log import collect
import math


def inspect(folder,s,expected):
    log=folder/(TOOLS[s]+'.log')
    def lines():
        with log.open(errors='replace')as stream:
            for line in stream:
                if s==2 and line.startswith('SHOT '):
                    # 2章だけは末尾に装置が評価した原板時刻が付く。
                    a,f,t,n=line.split()
                    assert f.isdigit() and math.isfinite(float(n))
                    meta=read(folder/f'frames/{int(f):04}.json')
                    assert abs(meta['actual_frame']-float(n))<.0001
                    yield f'SHOT {f} {t}\n'
                else:
                    yield line
    table=collect(lines(),list(expected),'Apple M5 Pro')
    for row in table:
        k=row['frame']
        file=folder/f'frames/{k:04}.json'
        frame=read(file)
        assert abs(float(row['seconds'])-frame['seconds'])<.00051,(file,row)
        assert sha(file.with_suffix('.png'))==frame['sha256']
        row.update(receipt=sha(file),hash=frame['sha256'])
    return dict(scene=s,folder=folder,log=sha(log),measured=table,seconds=sum(x['seconds']for x in table))


def run(stage,index):
    dest=book(stage,index)
    data=[]
    for s,num,a,b in select(stage,index):
        d=OUT/f'scene{s:02}'/class_name(s,stage,num)
        r=inspect(d,s,range(a,b+1))
        replaced=[]
        if (dest/'order.json').exists():
            order=read(dest/'order.json')
            for i,row in enumerate(r['measured']):
                approved=order[number(s,row['frame'])-1]
                if row['hash']!=approved['input_hash']:
                    first=approved['first_negative']
                    assert first['input_hash']==row['hash'] and first['receipt']==row['receipt']
                    folder=(BASE/approved['input']).parent.parent
                    extra=inspect(folder,s,sorted(int(p.stem) for p in (folder/'frames').glob('*.json')))
                    selected=next(m for m in extra['measured'] if m['frame']==row['frame'])
                    replaced.append(dict(original=row,folder=folder,log=extra['log'],chosen=selected))
                    r['measured'][i]=row=selected
                assert row['hash']==approved['input_hash'] and row['receipt']==approved['receipt']
            assert [row['frame'] for row in r['measured']]==list(range(a,b+1))
            r['retakes']=replaced
            r['seconds']=sum(r0['seconds']for r0 in r['measured'])
        print('METAL',s,len(r['measured']),round(r['seconds'],2),flush=True)
        data.append(r)
    dump(dest/'devices.json',data)


if __name__=='__main__':
    run(*sys.argv[1:])
