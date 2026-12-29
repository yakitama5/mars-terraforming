"""各審査の全項目と証拠台帳を照合する。差し戻しや原画の改変があれば先へ進めない。"""
from pathlib import Path
import json
import hashlib
import re
import sys

SRC=Path(__file__).resolve().parents[1]
BASE=SRC.parent
OUT=BASE/'assets/v6_retake_assets'
REPORTS=SRC/'reviews'
ORDER='ABCDE'
TESTS={
    'A':[
        '各反復の変更前後と独立評価。10件以上の実質改善と差し戻しの反映',
        '星野、火星、消失点、草原の入口、薄暮の月と雲',
        '穂と風、三脚、足と草、皮膚、毛皮と革',
        '右手の親指と内向きの手のひら、投擲の肘と離手',
        '机の木取り・木口、書籍、模型、紙、道具、陶器',
        '窓と緑のランプの光の分離、ガラスと月光',
        '顎・手首・袖・鉛筆・定規の接触、視線',
        'サターンV、塔、支持腕、散水、白熱と噴煙',
        '粒・踏圧・足跡、旗と手、布、着陸船',
        '金面からAURORA・火星、7章の色と露出の連続性'],
    'B':[
        '480p全長、30fpsとモーションブラー、星野から草原へ',
        '引き、風、固定、六つの鉛直振動、接触前の倒れ',
        '実リグの推進、追走、肩越しの秒数',
        '手のひらと握り、肘からの加速、離手と飛翔、月への受け渡し',
        '雲と月、思案の指・手首、視線の転換',
        '筆記、前腕、肘、袖、定規と左手、俯瞰と発射台への移行',
        '点火、支持腕、離床の重さ、上昇と塔の通過秒数',
        'カメラのチルト、散水・煙幕の密度と月面への受け渡し',
        '月面の固定、圧入、両手、飛砂、周回、記録調',
        'バイザー、船、火星、全体の境界とリズム'],
    'C':[
        '1280×720、30fps、中央露光0.5、MetalとOIDN、原画と復号、重複・停止の検査',
        '境界1→2の接線と視覚連続性',
        '草原と狩人の動き、投擲',
        '境界2→3の接線と視覚連続性',
        '境界3→4の接線と視覚連続性',
        '書斎の照明、筆記と顎の指',
        '境界4→5の接線と視覚連続性',
        '散水、塔、速度、煙と上昇',
        '境界5→6の接線と視覚連続性',
        '接触・砂・旗と周回、バイザー',
        '境界6→7の接線、機内と火星の終端'],
    'D':[
        '音源と処理の出所、ライセンスとsfx_cli.py audit',
        '最終ファイルの音声と映像のPTS、PCM標本、映像不変',
        '接近する足音と振動、重さ、土と草の圧壊',
        '追走、投げ、雲、工房内の細かい音の同期',
        '散水、点火、支持腕、塔の通過、低音と破裂音',
        '煙幕の低域通過・フェードと月面の呼吸',
        '真空、圧入、機内への移行から終端',
        'クリップ、ピーク、音圧、左右、重複・ループ・接合ノイズ',
        '全編を通した試聴とバランス'],
    'E':[
        '無音版の全長、視覚的な重さ、演技とリズム',
        '音入り版の全長、足音・打上げ・呼吸の映像との調和',
        'v5と比べた長所の維持と指摘の反映、7章の連続性',
        '納品2本の実体、再生と映像同一性、ライセンス・ゲート記録',
        '試写室での比較、音、該当箇所への移動、各反復への導線'],
}

def digest(file):
    with Path(file).open('rb')as src:return hashlib.file_digest(src,'sha256').hexdigest()

def book(stage,index):
    assert stage in TESTS and 1<=int(index)<=50
    return OUT/stage/f'{int(index):02}'

def verify_ledger():
    path=OUT/'iterations/ledger.json'
    ledger=json.loads(path.read_text())
    assert ledger['design']==digest(SRC/'master/rounds.json')
    rows=ledger['iterations']
    assert rows and len(ledger['last'])>=10
    latest={r['id'][:3]:r['id']for r in rows}
    assert latest==ledger['last']and all(f'I{i:02}'in latest for i in range(1,11))
    assert len({r['agent']for r in rows})==len(rows)
    for row in rows:
        assert row['review_hash']==digest(BASE/row['review'])
        if row['id']in latest.values():assert row['status']=='PASS'
        assert row['analysis']['pairs']and row['kit']and row['change']and row['next']
        for p in row['analysis']['pairs']:
            assert [digest(BASE/p[k])for k in ['before','after','pair']]==p['sha']
    return digest(path)

def parse(letter,p):
    lines=p.read_text()
    votes=re.findall(r'^CUT\s+(\S+):\s+(PASS|FAIL|BLOCKED)\s*\|\s*([^\n]+)$',lines,flags=re.M)
    decisions=re.findall(r'^VERDICT: PASS\s+(\d+)\s*/\s*(\d+)\s*$',lines,flags=re.M)
    n=len(TESTS[letter])
    expected={f'{i:02}'for i in range(1,n+1)}
    assert len(votes)==n and {k for k,v,w in votes}==expected,p
    assert len(decisions)==1 and tuple(map(int,decisions[0]))==(sum(v=='PASS'for k,v,w in votes),n),p
    passed=all(v=='PASS'for k,v,w in votes)
    assert f'Gate {letter} '+('PASS'if passed else 'FAIL')in lines,p
    return passed,votes

def history(letter):
    reports=sorted(REPORTS.glob(f'{letter}[0-9][0-9].md'))
    results=[]
    for i,p in enumerate(reports,1):
        assert int(p.stem[1:])==i<=50,p
        passed,votes=parse(letter,p)
        results.append(dict(gate=letter,id=p.stem,passed=passed,votes=votes,file=str(p.relative_to(BASE)),sha=digest(p)))
    return results

def approvals(before='Z'):
    assert before in [*ORDER,'Z']
    results={'iterations':verify_ledger()}
    for letter in ORDER:
        if letter==before:break
        records=history(letter)
        if not records or not records[-1]['passed']:raise RuntimeError('承認前の工程 '+letter)
        evidence=book(letter,len(records))/'screening.json'
        data=json.loads(evidence.read_text())
        assert data['approvals']==results and data['review']==records[-1]['id']
        for path,h in data['exhibits'].items():assert digest(BASE/path)==h,path
        results[records[-1]['id']]=dict(report=records[-1]['sha'],evidence=digest(evidence))
    return results

def present(letter,index,paths):
    root=book(letter,index)
    assert len(history(letter))+1==int(index)
    root.mkdir(parents=True,exist_ok=True)
    paths=[Path(p).resolve()for p in paths]
    assert paths and all(p.is_file() and p.is_relative_to(BASE)for p in paths)
    request=dict(review=letter+root.name,approvals=approvals(letter),criteria=TESTS[letter],
                 exhibits={str(p.relative_to(BASE)):digest(p)for p in paths})
    record=root/'screening.json'
    if record.exists():assert json.loads(record.read_text())==request,record
    else:record.write_text(json.dumps(request,ensure_ascii=False,indent=2)+'\n')
    return record

if __name__=='__main__':
    if len(sys.argv)>2:print(present(sys.argv[1],sys.argv[2],sys.argv[3:]))
    else:print(approvals(*sys.argv[1:]))
