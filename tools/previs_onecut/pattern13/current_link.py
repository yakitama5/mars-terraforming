"""改訂1のHTMLと時計処理を共有しつつ、改訂2専用の注記と再撮影コマンドを作る。"""
import json
from schedule import ROOT, START, NEXT, scene_number
from clock9 import check, N


def short(data):
    rec,=data['frames']
    keys={'frame':rec,'audio':data['audio'],'show':data['show'],
          'video':data['video'],'pcm':data['pcm']}
    if 'archive' in data:
        keys['archive']=data['archive']
    g=rec['G']
    if START[0]<=g<NEXT:
        row=data['board']['cuts'][scene_number(g)[0]-1]
        keys['pattern13']={**row,'refs':[data['board']['assets'][i] for i in row['refs']]}
    return keys


def template(board):
    src=(ROOT/'current/timeline.html').read_text(encoding='utf8')
    def change(key,value):
        nonlocal src
        check(src.count(key)==1,'編集索引のテンプレート変更 '+key)
        src=src.replace(key,value)
    def replace(start,stop,body):
        first=src.index(start)
        after=src.index(stop,first)
        change(src[first:after],body)
    change('Dear Mars　編集索引','Dear Mars　改訂2　編集索引')
    change('Dear Mars<span>編集索引','Dear Mars<span>改訂2　編集索引')
    change('次の改稿　<b>パターン13</b>　絵コンテと現行を見比べる','第3章　<b>パターン13</b>　絵コンテと改訂2を見比べる')
    change('Dear_Mars_pattern_13.zip','Dear_Mars_r2_pattern_13.zip')
    change('仮割りの範囲外です。','パターン13の範囲外です。')
    change('制作前の12カット。00:43:00から36秒間の仮割り。映像と撮影票は現行のA案です。',
           '00:43:00から36秒。番号は連続する演出の区分で、撮影票は改訂2に対応します。')
    change('出口は要検討。01:18:00（G2341）では現行画は引きの途中です。12の末尾は接続位置の候補です。',
           'G2266〜2313では月面と鏡筒が重なります。月面からの引きはG2371で改訂1の原画に戻ります。')
    change('G1231〜2550 は絵コンテ再検討中。','G1231〜2550 のうちG1291〜2370を再撮影しました。')
    change('05 の kit.py と catalog.json','改訂2の手順に同梱した kit.py と catalog.json')
    change('16 は手順確認用の標本数です。','パターン13以外の16標本は手順確認用です。')
    change('同時刻の現行画　','改訂1の同時刻　')
    change('パターン13（仮） 新','パターン13　新')
    change('絵コンテの仮割りは現行の撮影情報と分け、入力した上映Gだけを共有する。',
           '絵コンテと再撮影した36秒を同じ上映Gで照合する。')
    labels=[[1230,'満月と帆の境'],[1231,'帆の前半']]
    labels+=[[c['first'],c['n']+'　'+c['title']] for c in board['cuts']]
    labels+=[[1488,'星を捉える二孔'],[1544,'針を先に見る'],[1546,'指針と左の人差し指'],[1563,'灯に向き始める'],[1710,'船尾灯から工房へ'],
             [1729,'レンズの縁'],[1764,'風防の反射と拡大像'],[1819,'レンズに残った摺り目'],[1836,'ガラスを透かす左眼'],
             [1896,'研磨皿に着く瞬間'],[1961,'砂床から離れるレンズ'],[1985,'下受けに置く音'],[2010,'柱をくぐる'],
             [2196,'調節環を戻し始める'],[2208,'合焦と右眼の変化'],[2214,'送り環から離れる示指'],[2266,'接眼の奥の月'],[2313,'対物を抜ける'],
             [2332,'月面に最接近'],[2371,'改訂1の引き']]
    check(tuple(q['first'] for q in board['cuts'])==START,'絵コンテ番号と上映G')
    prefix=json.dumps(sorted(labels),ensure_ascii=False).replace('<',r'\u003c')
    replace('const marks=[[1230','[2551,','const marks='+prefix[:-1]+',')
    replace('  if(!r.v8)notes.push','  if(g>=3582',"""  if(!r.v8)notes.push("第3章の通し確認用。監督承認は別に記録します。");
  if(g>=1291&&g<=2370)notes.push("パターン13の撮影番号は上映Gと同じです。");
  if(g>=1291&&g<=2313)notes.push("人物はTripoで8Kの色を生成。_8k.fbxの形状と画像に、_rigged.fbxから骨と重みを移植。下の「別撮りの原板・生成記録・照合値」で生成工程を確認できます。");
  if(g>=1534&&g<=1567)notes.push("左手で刻みをなぞり、目が先にG1544で針へ、G1546〜1567に示指の腹で針を押さえます。");
  if(g>=1758&&g<=1770)notes.push("蝋燭は1本。左は風防の反射像、右は凸レンズを通る拡大像です。");
  if(g>=1794&&g<=1856)notes.push("左眼でガラスの擦り傷を調べます。レンズを持つのも左手です。");
  if(g>=1951&&g<=1977)notes.push("示指側を残し、親指側から縁を起こします。G1961で砂床から離れます。");
  if(g>=1978&&g<=2010)notes.push("G1985に仮組みの下受けへ。押さえ環の固定を柱の陰で省きます。");
  if(g>=2135&&g<=2220)notes.push("右眼を接眼部に合わせます。G2196で調節環を戻し始め、G2208で指標が揃い、G2214で示指が離れます。");
  if(g>=2256&&g<=2280)notes.push("接眼部の軸が合い、奥の光点が月の像に変わります。");
  if(g>=2266&&g<=2313)notes.push("鏡筒と月面の両方を撮影。下の追加の層にも原撮があります。");
  if(g>=2371&&g<=2550)notes.push("月面からの引きは改訂1の原画を使用。");
""")
    replace('  const args="python3 -B current/";','  details(g);',"""  const args="bash retake_v6/py.sh pattern13/";
  $("query").textContent=args+"index13.py "+data.show+" --at "+g+" --verify";
  $("plan").textContent=proposedAt(g)?args+"produce.py Fix"+g+" "+g:
    "python3 -B current/reshoot.py Fix"+g+" "+g+" --width 1280 --samples 16";
""")
    change('    for(const p of event.files)asset(el,p);',"""    for(const p of event.files)asset(el,p);
    if(event.pan)add(el,"small","定位　"+event.pan.join(" → "));
    for(const cue of event.duck||[])add(el,"small",cue.label+"　G"+cue.start+"〜"+(cue.stop-1)+"　"+cue.db+" dB");
""")
    change('別撮りの原板・追加の層と照合値','別撮りの原板・生成記録・照合値')
    change('["追加原本",r.extra]', '["追加原本",r.extra?.filter(p=>!p.includes("/Tripo/"))],'
           '["人物の生成記録",r.extra?.filter(p=>p.includes("/Tripo/"))]')
    change('const tokens={','const tokens={"航海士":"navigator","天文学者":"astronomer",')
    return src


def html(data,dest):
    marker='<!-- DATA -->'
    check(dest.suffix=='.html' and not dest.is_symlink() and not dest.exists(),dest)
    src=template(data['board'])
    check(src.count(marker)==1 and len(data['frames'])==N and len(data['movies'])==3,'全編の索引')
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    with dest.open('x',encoding='utf8') as stream:
        stream.write(src.replace(marker,payload))
