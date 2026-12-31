"""非共有の上映用ファイルと用途別 ZIP を一つの照合表にまとめる。"""
import argparse
import os

from clock9 import OUT, FILM, MUTE, LIGHT, N, EXTRA, check, load, sha
from editor import CLIP
from restore import manifest, verify_archive

GUIDE = """Dear Mars　OP V9 改訂1　航海と天体観測
監督試写用　｜　1280 × 720　30 fps　全4,504コマ　02:30:04

まず7章を等速で見る
　Dear_Mars_v9_preview.mp4　章付き軽量版。音は本編と同じです。
　Dear_Mars_720p30_mb_v9_sfx.mp4　音付きの本編。細部はこちらで確認します。
　Dear_Mars_v9_review.zip　展開して中の index.html を開くと、軽量版で
　章とカットの頭出し、20か所の停止位置、1コマ送りを使えます。
　Dear_Mars_v9_changes.jpg は8カットの抜粋と、山腹の光・満月の接続の一覧です。

試写室で見比べる
　4本の MP4、credits.txt と、ZIPの外にある index.html を同じ場所に置きます。
　K で再生・停止。← → で1コマ、Shift と組み合わせると1秒ずつ移動します。
　G 欄に本編の番号を入れて Enter を押すとその位置で止まります。
　「追加44秒」の範囲外では、本編に切り替えてから移動してください。
　Dear_Mars_v9_voyage.mp4　追加の01〜08だけ。冒頭は本編00:41:00です。
　Dear_Mars_720p30_mb_v9.mp4　無音の本編。追加部の視線のつながりを確認できます。

本編の目印　分・秒・コマ。Gは先頭を1とする通し番号です。
　00:40:29　G1230　引く満月。直後から帆と綱が入ります。
　00:45:10　G1361　月光の筋に船首がかかります。
　00:52:05　G1566　定規の揺れが収まって二つの穴の先に星が並びます。
　00:57:02　G1713　針先と影が海図の交点に集まります。
　00:58:00　G1741　針先を同じ位置に置いたまま、影の中で海図から素描へ。
　01:01:24　G1855　紙の上を移動した針先の近く、月の暗い側に白点が見えます。
　01:03:00　G1891　紙から望遠鏡へ。接眼部の光に近づきます。
　01:07:00　G2011　月の暗い側に光が離れて見えます。
　01:11:07　G2138　右の昼の側から光が回り、白点が山頂だと分かるところです。
　01:16:00　G2281　山から引き、上弦から満月へ送ります。
　01:25:00　G2551　V8のG1231に戻ります。雲が月を横切り、夜の海から窓辺へ。
　01:45:26　G3177　管制の five。数字は1秒おきです。
　01:50:26　G3327　ignition の強勢と点火。語頭は0.12秒前からです。
　02:02:17　G3678　竿が砂に触れます。G3709で押し込みます。

今回の試写の位置づけ
　帆船以降から月明かりの設計図までの改稿用に、新しい絵コンテ「パターン13」を
　受け取りました。次の制作指示までこの試写の画・音・尺を保持しています。
　05の timeline.html で「パターン13」を開くと、同じ時刻の現行画を比べられます。
　新しい12カットの仮割りはG1291〜2370。現行画への復帰時刻は未決定です。
　通しの採用前は720pです。月の起伏と光の変化は演出用で、追加音は効果音です。

全章を直すとき
　本人用Drive「OP制作 / 現行版」の「05 検品と手順」にある timeline.html を
　ダウンロードして開きます。分・秒・コマや上映Gから原画と音の収録先が分かります。
　同じ場所の README.md、kit.py、catalog.json、inventory.json も揃えます。
　原画と音の差し替えは edit、撮影と再合成は reshoot で書庫を選んでください。
　07と08は同じ540コマの連続撮影です。
　全7章で30fps、1コマ1,600サンプル。画寸を変える際には月、海、煙などの
　合成層も新しい画寸で計算し直します。撮影の入口と時刻は lineage.py で確認できます。
　音の出典は credits.txt、試写の照合値は V9_SHA256SUMS.txt です。

本人用。原本、試写、音声の再配布・一般公開は想定していません。
"""


def verify_groups(home, entries):
    # 個々の ZIP が正常でも、別の稿の原画・音・試写ページが混ざることがある。
    wanted = {
        "review": {LIGHT:home/LIGHT, "credits.txt":home/"credits.txt",
                   "index.html":home/"portable/index.html",
                   "Dear_Mars_v9_changes.jpg":home/"Dear_Mars_v9_changes.jpg"},
        "recovery": {"records/order.json":home/"order.json", "review/audit.json":home/"review/audit.json",
                     "sound/credits.txt":home/"credits.txt", "review/room/index.html":home/"index.html",
                     "review/room/portable/index.html":home/"portable/index.html"}
    }
    for group, files in wanted.items():
        for name, source in files.items():
            check(entries[group].get(name)==sha(source),f"{group} の別稿 {name}")
    plates = {f"plates/{r['G']}.png":r["sha256"] for r in load(home/"order.json") if not r["v8"]}
    check(len(plates)==EXTRA and {k:v for k,v in entries["originals"].items()
                                   if k.startswith("plates/")}==plates,"原画の版")
    for filename in ("clock9.py", "codec.py", "editor.py", "restore.py"):
        check(filename in entries["recovery"] and
              entries["blender"].get("code/retake_v9/"+filename)==entries["recovery"][filename],
              "撮影セットと復元 ZIP の版 "+filename)


def collect(home, dest, legacy=False):
    dest.mkdir(parents=True,exist_ok=True)
    report = load(home/"review/audit.json")
    films = {item["file"]:item for item in report["files"]}
    check(set(films)=={FILM,LIGHT,MUTE,CLIP},"上映用4本")
    for name,row in films.items():
        check(row["count"]==(EXTRA if name==CLIP else N) and sha(home/name)==row["sha256"],name)
    check(sha(home/"Dear_Mars_v9_changes.jpg")==load(home/"review/folio.json")["sha256"],"一覧")
    names = [LIGHT,FILM,CLIP,MUTE,"index.html","credits.txt","Dear_Mars_v9_changes.jpg"]
    for name in names:
        target = dest/name
        if not target.exists():
            os.link(home/name,target)
        check(sha(target)==sha(home/name),name)
    guide = dest/"V9_guide.txt"
    if not guide.exists():
        guide.write_text(GUIDE,encoding="utf-8")
    check(guide.read_text(encoding="utf-8")==GUIDE,"説明")
    names.append(guide.name)
    if legacy:
        groups = {kind:f"Dear_Mars_v9_{kind}.zip" for kind in ("review","originals","recovery","blender")}
        verify_groups(home,{kind:verify_archive(dest/file) for kind,file in groups.items()})
        names.extend(groups.values())
    else:
        # 01には試写だけを置く。全章の原本は02〜05の用途別書庫を使う。
        compact = "Dear_Mars_v9_review.zip"
        index = verify_archive(dest/compact)
        for name in (LIGHT, "credits.txt", "index.html", "Dear_Mars_v9_changes.jpg"):
            src = home/"portable/index.html" if name == "index.html" else home/name
            check(index.get(name) == sha(src), f"軽量試写の別稿 {name}")
        names.append(compact)
    values = {name:sha(dest/name) for name in names}
    spec = dest/"V9_SHA256SUMS.txt"
    if not spec.exists():
        spec.write_text("".join(f"{v}  {k}\n" for k,v in values.items()),encoding="utf-8")
    check(manifest(spec.read_text(encoding="utf-8"))==values,"照合表")
    print(len(values),spec.name,sha(spec))


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--master",default="masterR1")
    p.add_argument("--dest",default="deliveryR1")
    p.add_argument("--legacy", action="store_true", help="V8原画ZIPを使う旧方式4書庫も照合")
    args = p.parse_args()
    collect(OUT/args.master,OUT/args.dest,args.legacy)
