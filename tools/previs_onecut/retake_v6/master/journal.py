"""Gate A の証拠を保持し、試写時の追加試行も同じ目次から照合できるようにする。"""
from timeline import *
from supplement import supplements,rolls
import os
import re

REPORT=SRC/'reviews'

def rel(path):
    assert path.is_file(),path
    return os.path.relpath(path,REPORT)

def all_tests():
    prior=read(OUT/'iterations/ledger.json')
    for r in prior['iterations']:
        pair=r['analysis']['pairs']
        note=BASE/r['review']
        assert sha(note)==r['review_hash']
        assert all(sha(BASE/t['pair'])==t['sha'][2] for t in pair)
        yield dict(r,latest=r['id'] in prior['last'].values(),
              metrics=rel(OUT/'iterations'/r['id']/'metrics.json'),report=rel(note),
              pairs=[(t['title'],rel(BASE/t['pair'])) for t in pair])
    for r in supplements(rel):
        count=0
        extra=[]
        for run,label in rolls(r):
            p=OUT/run['directory']/run['version']
            rows=read(p/'compare.json')['observations']
            count+=len(rows)
            tests=read(p/'light.json').get('rows',rows)
            assert [q['frame']for q in tests]==[q['frame']for q in rows]
            for entry in tests:
                key=f"{number(run.get('scene',r['scene']),entry['frame']):04}.png"
                assert sha(p/'before'/key)==entry['original']
                assert sha(p/'after'/key)==entry['source']
            vote=run.get('vote',run['version'])
            extra.append((label,rel(p/'compare.json'),rel(REPORT/(vote+'.md'))))
        assert count==len(r['pairs'])
        yield dict(r,metrics=extra[0][1],report=extra[0][2],extra=extra[1:],
             pairs=[(t['text'],t['url']) for t in r['pairs']])

def generate():
    items=list(all_tests())
    labels={x[:3]:x[4:] for x in re.findall(r'^\| (I[0-9]{2} [^|]+?) \|', (REPORT/'summary.md').read_text(),re.M)}
    labels.update(I18='草原に入る光と風に動く葉',I19='発射塔の面取りと横斑',I20='塔頂の灯火と鉄骨の遮蔽',I21='散水扇の先端と着水')
    labels.update(I22='穂の風とカメラ全体の揺れ',I23='逆手と投擲後の回内',I24='月を星に固定し雲を分離',I25='設計図と鉛筆の運動',
                  I26='旋回中の点火、配管と機体の離昇',I27='排気、屈折、左右の蒸気と飛沫',I28='煙幕の光学厚と上昇中の噴流',I29='肌・袖・ランプのガラス',
                  I30='AURORAの噴射と反射',I31='背嚢とホース',I32='銀の断熱材と折り返し',I33='斜面の足跡と細砂',
                  I34='遠くの草と群落の反射',I35='夕暮れの斜面と草の色')
    current={r['id'][:3]:r for r in items if r['latest']}
    total=sum(len(r['pairs'])for r in items)
    failed=sum(r['status']=='FAIL' for r in items)
    assert len(items)==len({r['id']for r in items})
    assert len(items)==len(current)+failed and all(r['status']=='PASS' for r in current.values())
    lines=['# Dear Mars v6　改善と差し戻しの記録','',
        '[制作の概要](../README.md) ／ [監督指摘の検証](verification.md) ／ [実写資料](../design/README.md) ／ [nanolize](../design/nanolize.md) ／ [分担](../design/team.md)','',
        f'映像は{len(current)}テーマ、独立審査{len(items)}回。{failed}回の差し戻しを含む。変更前後の比較は{total:,}組。同じ原画で別の部位や不具合を調べた場合は各審査で数えた。各審査は別の Astra 6.3 High が担当。','',
        '効果音の審査は映像と分けて行った。[初回](IFX.md) ／ [足音の再検討](IFX2.md) ／ [再試聴](IFX3.md)。','',
        '散水の[初回指摘](spray01.md)は変更前の原板66コマを調べたもの。改修の比較数には含めず、初回の実装はI21bから数える。','',
        '発射台のFは撮影時の時計。点火を繰り上げた比較ではFから144を引くと、短縮後の章内フレームになる。比較室から動画に移動するときはこの差を補正する。','',
        '比較は左が変更前、右が変更後。Fは章内で1から数える。画角が違う組の数値は画面の変化量を表す。全組で nanolize の lensfilm.compare を実行し、画像のハッシュと判定を保存した。','',
        '| テーマ | 審査 | 差し戻し | 比較 | 最終審査 |','|---|---:|---:|---:|---|']
    for k,last in sorted(current.items()):
        subset=[t for t in items if t['id'].startswith(k)]
        assert last==subset[-1]
        n=sum(len(t['pairs'])for t in subset)
        lines.append(f"| {k} {labels[k]} | {len(subset)} | {len(subset)-1} | {n} | [{last['id']} PASS]({last['report']}) |")
    lines+=['','第14項目は検出と補間の検証。最終映像には第15項目で移植し直した草の原画を使う。第18項目からは静止画審査後に通しで判明した問題を扱う。','']
    for r in items:
        links=' ／ '.join(f'[{title}]({path})' for title,path in r['pairs'])
        desc=r['kit'].rstrip('。')
        if not desc.startswith('nanolize'):desc='nanolize　'+desc
        lines += [f"## {r['id']}　{r['title']}　{r['status']}",'',r['change'],'',desc+'。','',
              links+f" ／ [測定記録]({r['metrics']})",'',
              f"[独立審査]({r['report']})　{r['next']}",'']
        for label,metric,review in r.get('extra',[]):
            lines.extend([f"{label}　[測定記録]({metric}) ／ [独立確認]({review})",''])
    output=REPORT/'README.md'
    output.write_text('\n'.join(lines))
    print(output,len(current),len(items),failed,total)

if __name__=='__main__':generate()
