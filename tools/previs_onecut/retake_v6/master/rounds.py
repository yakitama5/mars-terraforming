"""再撮影も失敗も同じ台帳に残す。比較画像・参照したキット・別担当の記録を結び付ける。"""
from timeline import *
import nanokit
import re
import os

nanokit.enable()
import lensfilm

REPORT=SRC/'reviews'
LIBRARY=OUT/'iterations'
SOURCE=HERE/'rounds.json'

def frame(s,take,f,group):
    if take=='v5':
        p=prior()[OLD[s-1]+f-1]
        target=BASE/p['input']
        assert sha(target)==p['input_hash']
        return target
    if take=='v5p':
        assert s in (2,5)
        src=PREV/'scene02'/('windPreview01' if 602<=f<=626 else 'preview01')if s==2 else BASE/'assets/v4_retake_assets/scene05/preview02'
    else:src=OUT/f'scene{s:02}'/take
    path=src/group/f'{f:04}.png'
    meta=read(path.with_suffix('.json'))
    assert sha(path)==meta['sha256'],path
    return path

def data(row,sample):
    if isinstance(sample,int):sample=[sample,sample]
    if isinstance(sample[0],str):
        a,b,t=sample
        return OUT/a,OUT/b,t
    l,r=sample[:2]
    group=sample[2]if len(sample)>2 else 'frames'
    a,b=sample[3:5] if len(sample)==5 else row['takes']
    s=row['scene']
    title=(f'F{l}' if l==r else f'F{l} → F{r}')+(''if group=='frames'else '　'+group)
    return frame(s,a,l,group),frame(s,b,r,group),title

def pairs_for(row):
    folder=LIBRARY/row['id']
    folder.mkdir(parents=True,exist_ok=True)
    comparisons=[]
    cache=folder/'metrics.json'
    saved=read(cache)if cache.is_file()else {}
    signature=sha(Path(lensfilm.__file__))
    if saved and saved['kit']==nanokit.PIN and saved['compare']==signature:
        assert len(saved['pairs'])==len(row['frames'])
        for i,(sample,m)in enumerate(zip(row['frames'],saved['pairs'],strict=True),1):
            a,b,title=data(row,sample)
            f=folder/f'{i:02}.png'
            assert (BASE/m['before'],BASE/m['after'],BASE/m['pair'],m['title'])==(a,b,f,title)
            assert [sha(a),sha(b),sha(f)]==m['sha'],f
        return saved
    for i,sample in enumerate(row['frames'],1):
        a,b,title=data(row,sample)
        f=folder/f'{i:02}.png'
        A,B=get(a),get(b)
        assert A.shape==B.shape,(a,b)
        pair=cv2.hconcat((A,B))
        if f.exists():
            assert (cv2.imread(str(f))==pair).all(),f
        else:
            assert cv2.imwrite(str(f),pair)
        comparisons.append(dict(before=a,after=b,title=title,pair=f,sha=[sha(a),sha(b),sha(f)],
            dimensions=list(A.shape[1::-1]),compare=lensfilm.compare(A[:,:,::-1],B[:,:,::-1])))
    dump(folder/'metrics.json',dict(kit=nanokit.PIN,compare=signature,pairs=comparisons))
    return read(folder/'metrics.json')

def relative(file):
    return os.path.relpath(file,REPORT)

def accepted(row,doc):
    expected=row['status']
    lines=doc.read_text()
    if expected=='FAIL':
        assert 'FAIL' in lines and not re.search('^VERDICT: PASS 1 / 1',lines,re.M),doc
    else:
        assert expected=='PASS',row
        assert re.search('^VERDICT: PASS 1 / 1',lines,re.M)or 'PASS（1/1）' in lines,doc

def assemble(final=False):
    records=read(SOURCE)
    seen=set()
    current={}
    result=[]
    lines=['# 改善と差し戻しの記録','',
        '[撮影記録](../README.md) ／ [参照した実写](../design/README.md) ／ [nanolizeの原典とカード](../design/nanolize.md) ／ [SFX試聴](IFX.md) ／ [再調整](IFX2.md) ／ [再試聴](IFX3.md)','',
        '各組は左が変更前、右が変更後。Fは章内1始まり。第5章の離床以降は同じ出来事が写る時刻を明記する。画角を変えた組の数値は画面の変化量であり、品質点としては使わない。全組で nanolize の lensfilm.compare を実行し、比較元・変更後・結合画像の SHA-256 とともに保存。判定者は毎回別の Astra 6.3 High。','']
    for row in records:
        k=row['id']
        assert k not in seen and re.fullmatch('I[0-9]{2}[a-z]?',k)
        seen.add(k)
        report=REPORT/f'{k}.md'
        accepted(row,report)
        tests=pairs_for(row)
        current[k[:3]]=row
        agent='review_'+k.lower()
        assert tests['pairs']
        result.append(dict(**row,analysis=tests,review=report,review_hash=sha(report),agent=agent))
        links=' ／ '.join(f'[{p["title"]}]({relative(BASE/p["pair"])})' for p in tests['pairs'])
        lines.extend([f'## {k}　{row["title"]}　{row["status"]}','',
                      row['change'],'',f'nanolize での処理・手順は {row["kit"]}。','',
                      links+f' ／ [測定記録]({relative(LIBRARY/k/"metrics.json")})','',
                      f'[{agent} の独立審査]({report.name})　{row["next"]}',''])
        print(k,len(tests['pairs']),row['status'],flush=True)
    if final:
        assert all(f'I{i:02}' in current for i in range(1,11))
        assert all(row['status']=='PASS'for row in current.values()),{k:v['status']for k,v in current.items()}
    dump(LIBRARY/'ledger.json',dict(design=sha(SOURCE),kit=nanokit.PIN,
        last={k:r['id']for k,r in current.items()},iterations=result))
    (REPORT/'README.md').write_text('\n'.join(lines))

if __name__=='__main__':assemble('final'in sys.argv)
