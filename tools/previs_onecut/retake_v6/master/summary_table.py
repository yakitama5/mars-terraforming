"""個々の比較と担当名はそのままに、対象別の再撮影と合否を引ける入口を作る。"""
from timeline import *
from tally import summarize
from gates import verify_ledger
from pathlib import Path
import os

LABELS=['穂と接近振動','毛皮・革・自然光','握りと指腹','投擲と振り抜き','机と小道具',
        '月光と緑のランプ','顎と作図','打ち上げと噴煙','粉体・布・着陸船','全編の現像',
        'バイザーと船、火星','空と月、雲の透過','引きの毛艶と革、月への接続','草原の青空の暗線',
        '草の移植と根の地上高','靴底の実寸と月面の足跡','機体図の全長表記']
def build(final=False):
    src=OUT/'iterations/ledger.json'
    journal=read(src)
    assert sha(HERE/'rounds.json')==journal['design']
    items={j['id']:j for j in journal['iterations']}
    assert len(items)==len(journal['iterations'])
    table=summarize([dict(topic=int(k[1:3]),attempt=k,who=i['agent'],verdict=i['status'],
                       count=len(i['analysis']['pairs'])) for k,i in items.items()])
    assert {f"I{r['topic']:02}":r['latest']for r in table}==journal['last']
    if final:
        assert len(table)==len(LABELS)and verify_ledger()==sha(src)
    where=SRC/'reviews'
    dest=where/'summary.md' if final else OUT/'master_tests/summary_trial.md'
    def link(label,p):return f"[{label}]({os.path.relpath(p,dest.parent)})"
    count=sum(k['pairs']for k in table)
    entries=sum(k['attempts']for k in table)
    failed=sum(k['failures']for k in table)
    rows=['# 改善履歴の早見表','',
          '[全試行・適用したnanolizeと比較画像](README.md) ／ [担当](../design/team.md) ／ [実写資料](../design/README.md) ／ [音の再審査](IFX3.md)','',
          f"映像{len(table)}テーマ、独立審査{entries}回、比較{count:,}組。差し戻し{failed}回を含む。"
          '同じ原画で別々の課題を調べた場合も各審査の比較に含めた。比較の組数は固有のコマ数とは異なる。合否は各テーマの最終審査を示す。','',
          '| テーマ | 審査回数 | 差し戻し | 比較組数 | 最新 | 実画 |','|---|---:|---:|---:|---|---|']
    notes=[]
    for summary in table:
        k=summary['latest'];r=items[k]
        title=LABELS[summary['topic']-1]
        pairs=r['analysis']['pairs']
        example=pairs[len(pairs)//2]
        current=link(k+' '+r['status'],BASE/r['review'])
        rows.append(f"| {k[:3]} {title} | {summary['attempts']} | {summary['failures']} | {summary['pairs']:,} | {current} | {link('左右比較',BASE/example['pair'])} |")
        history=' ／ '.join(link(key,BASE/items[key]['review'])for key in summary['history'])
        notes.extend(['',f"## {k[:3]}　{title}",'',r['change'],'',f"適用手順　{r['kit']}",'',
                      f"最終判定　{current}　{r['next']}",'',history])
    text='\n'.join(rows+notes)+'\n'
    if not final:
        for k in ('README.md','../design/team.md','../design/README.md','IFX3.md'):
            text=text.replace(f']({k})',f']({os.path.relpath(where/k,dest.parent)})')
    dest.write_text(text)
    dump(OUT/'iterations'/('tally.json'if final else 'tally_trial.json'),dict(ledger=sha(src),table=table,total=entries,failed=failed,pairs=count))
    print(len(table),entries,failed,count)
if __name__=='__main__':build(sys.argv[1:]==['final'])
