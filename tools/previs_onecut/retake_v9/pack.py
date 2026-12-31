"""本人用の試写・復元・撮影セットを用途別に保管。V8全編の原画は既存のZIPを使う。"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import zipfile

from clock9 import (OUT, HERE, BASE, OLD, INPUT, CUT, LAST, EXTRA, FILM, LIGHT, MUTE, START,
                    check, load, sha, cut_frame)
from editor import CLIP, index
from restore import member, SUMS, verify_archive

DESCRIPTIONS = {
    "originals":"上映用原画　G1231〜2550\n"
                "現像済み RGB PNG 1,320枚。01〜08の追加分。GはV9全編の先頭から1始まり。\n"
                "全編には Dear_Mars_v8_originals.zip と Dear_Mars_v9_recovery.zip を併用します。",
    "recovery":"復元資料\n"
               "本編の再出力はV8とV9の原画ZIP、今回の復元ZIP、Python、FFmpegを使用します。\n"
               "復元ZIPのある階層で展開し、次のコマンドを実行してください。\n\n"
               "python3 Dear_Mars_v9_recovery/restore.py --prior Dear_Mars_v8_originals.zip "
               "--originals Dear_Mars_v9_originals.zip --recovery Dear_Mars_v9_recovery.zip "
               "--encode rebuilt\n\n"
               "records/order.json は通し順、camera 内の F は撮影セット内。07と08は540コマの連続撮影。\n"
               "sound/master.wav は48 kHz・2chの最終PCM。V8の音源単体はV8の復元ZIPにあります。\n"
               "review は上映用MP4の検査、proof は先に撮った無音の05〜08と海・窓までの接続です。",
    "blender":"撮影セット　Blender 5.3.1\n"
              "sets の7点は、編集・確認用に各撮影セットの開始位置を保存したものです。07と08は同じシーンです。\n"
              "別撮りの空や反射、合成、毎コマ更新する海面・カメラ等は制作コードと撮影票を併用します。\n"
              "source には計算済みの地形、月面の色、紙と帆の画像を入れました。\n"
              "code は撮影時点の制作コード。リポジトリ内の同じ階層で使います。\n"
              "元の標高・色データと全章の再撮影は「現行版 / 05 検品と手順」を参照。",
    "review":"監督試写室　軽量版\n"
             "フォルダごと展開して index.html を開きます。MP4は単独でも再生できます。\n"
             "先頭の G1 が 00:00:00。追加は 00:41:00〜01:25:00。左右の矢印で1コマずつ確認できます。"
}


def archive(dest,group,sources):
    check(not dest.exists(),dest.name)
    temporary = dest.with_suffix(".writing.zip")
    check(not temporary.exists(),"作りかけのZIPを確認 "+str(temporary))
    items = dict(sources)
    note = "Dear Mars　V9 改訂1　"+DESCRIPTIONS[group]+"\n\n本人試写用。外部公開・再配布はしないでください。\n"
    items["README.txt"] = note.encode("utf-8")
    keys = []
    with zipfile.ZipFile(temporary,"x",allowZip64=True) as z:
        for name,source in sorted(items.items()):
            add = isinstance(source,bytes)
            data = source if add else source.read_bytes()
            entry = zipfile.ZipInfo(dest.stem+"/"+member(name),(2026,12,30,0,0,0))
            entry.external_attr = 0o100644<<16
            if name.endswith((".json",".txt",".py",".html",".cpp",".js",".cjs",".npy",".md",".sh",".swift")):
                entry.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(entry,data,compresslevel=3)
            keys.append(sha256(data).hexdigest()+"  "+name+"\n")
        z.writestr(zipfile.ZipInfo(dest.stem+"/"+SUMS,(2026,12,30,0,0,0)),"".join(keys).encode())
    temporary.replace(dest)
    verify_archive(dest)
    print(dest.name,dest.stat().st_size,sha(dest),flush=True)


def add_files(items, path, name, patterns):
    for pattern in patterns:
        for file in sorted(path.glob(pattern)):
            key = (Path(name)/file.relative_to(path)).as_posix()
            check(key not in items and not file.is_symlink() and file.is_file(),key)
            items[key] = file


def production(sets):
    items = {}
    records = load(sets/"sets.json")
    check(len(records)==7 and all(sha(sets/r["name"])==r["sha256"] for r in records),"セット")
    add_files(items,sets,"sets",["cut??.blend","sets.json"])
    add_files(items,INPUT,"source",["*.json","*.png","selenography.npy","lroc_color_2k.jpg","*.fbx"])
    add_files(items,HERE,"code/retake_v9",["*.py","*.cpp","*.cjs","*.html","*.js","*.swift"])
    items["code/retake_v7/skies/troposphere.cpp"] = HERE.parent/"retake_v7/skies/troposphere.cpp"
    for path in ["retake_v6/serial.py","retake_v6/master/room_native.swift","retake_v6/py.sh","retake_v5/py.sh"]:
        items["code/"+path] = HERE.parent/path
    return items


def extra(folder, edition):
    order = index(edition,BASE.parent/"order.json")
    check(order[CUT:LAST]==load(folder/"order.json"),"44秒の編集票")
    items = {}
    for row in order[CUT:LAST]:
        name = f"plates/{row['G']}.png"
        check(sha(edition/name)==row["sha256"],name)
        items[name] = edition/name
    check(len(items)==EXTRA,"原画枚数")
    return items


def cross_report(directory):
    """依頼文・指摘と応答モデルだけを本人用に残す。エラーや未応答を判定と区別。"""
    rows = []
    for file in sorted(directory.glob("*.txt")):
        output = file.with_suffix(".json")
        result = load(output) if output.is_file() and output.stat().st_size else {}
        models = sorted(result.get("modelUsage", {}))
        answered = not result.get("is_error", True) and bool(result.get("result"))
        valid = answered and "claude-opus-5-6" in models
        clean = lambda s: s.replace(str(HERE.parents[2])+"/","").replace(str(Path.home()), "~")
        rows.append(dict(label=file.stem, models=models, reviewed=valid,
                         prompt=clean(file.read_text(encoding="utf-8")), result=clean(result.get("result", "")),
                         sha256=sha(output) if result else None))
    return (json.dumps(rows, ensure_ascii=False, indent=2)+"\n").encode("utf-8")


def assets(folder, clip, take, edition, sound):
    items = {}
    order = index(edition,BASE.parent/"order.json")
    check(order==load(folder/"order.json"),"通し順")
    for g in range(CUT+1,LAST+1):
        card = take/f"camera/{g}.json"
        data = load(card)
        cut,f = cut_frame(g)
        check(data["G"]==g and data["F"]==(f if cut<8 else g-START[6]+1)
              and data["raw"]==sha(take/f"raw/{g}.png"),f"撮影票 G{g}")
        stamp = data["stamp"]
        check(stamp["width"]==1280 and all(sha(HERE/file)==key for file,key in stamp["recipe"].items()),
              f"撮影コード G{g}")
        check(all(sha(INPUT/(base+".json"))==key for base,key in stamp["inputs"].items()),
              f"撮影入力 G{g}")
        items[f"camera/{g}.json"] = card
    add_files(items,take,"camera",["bench.json", "objective/camera/????.json"])
    for g in range(2000,2011):
        card = load(take/f"objective/camera/{g}.json")
        check(card["G"] == g and card["raw"] == sha(take/f"objective/raw/{g}.png"),
              f"接眼内の月面 G{g}")
    docs = HERE.parents[2]/"docs"
    add_files(items,docs/"assets/op","models",["models.md","models.yaml"])
    items["models/tripo_blender.sha256"] = docs/"opening-previs/tripo_blender.sha256"
    items["records/v8.json"] = BASE.parent/"order.json"
    items["records/order.json"] = folder/"order.json"
    for log in edition.glob("????_????.json"):
        report = load(log)
        check(report["input"]==take.name and len(report["frames"])==report["count"],log)
        check(all(sha(HERE/n)==v for n,v in report["recipe"].items()),"現像の入力 "+log.name)
    add_files(items,edition,"records/develop",["????_????.json"])
    add_files(items,OLD/"landscape/shore","records/shore",["????.json"])
    add_files(items,sound,"sound",["*.json","credits.txt","master.wav","insert.wav"])
    add_files(items,HERE,"",["clock9.py","codec.py","editor.py","restore.py"])
    add_files(items,folder/"review","review",["*.json","*.png"])
    add_files(items,clip/"review","review/voyage",["*.json","*.png"])
    for name,src in [(FILM,folder),(LIGHT,folder),(MUTE,folder),(CLIP,clip)]:
        key = Path(name).stem
        view = src/"view"/key
        add_files(items,view,"review/"+key,["decode.json","player.json","roll*.jpg"])
        if name==FILM:
            add_files(items,view,"review/"+key,["G????.png"])
    add_files(items,OUT/"evidenceR1","review/production",["*.json","**/*.jpg","**/*.png"])
    add_files(items,OUT/"DrydockR2/raw","review/drydock",["*.png"])
    add_files(items,OUT/"RushR8","proof",["Discovery.mp4","Return.mp4","view/report.json","view/compare*.png",
              "view/*/decode.json","view/*/player.json","view/*/roll*.jpg"])
    add_files(items,OUT/"ProofR8","proof/source",["receipts.json","camera/*.json","objective/camera/*.json"])
    add_files(items,folder,"review/room",["trial.json","room-*.png","index.html","portable/index.html"])
    items["review/cross.json"] = cross_report(OUT/"fine/cross")
    return items


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("group",choices=list(DESCRIPTIONS))
    cli.add_argument("--master",default="masterR1")
    cli.add_argument("--clip",default="CutR3")
    cli.add_argument("--take",default="PlateR3")
    cli.add_argument("--sets",default="SetsR3")
    cli.add_argument("--edition",default="PrintR3")
    cli.add_argument("--sound",default="FoleyR1")
    cli.add_argument("--dest",default="deliveryR1")
    a = cli.parse_args()
    master,clip = OUT/a.master,OUT/a.clip
    if a.group=="blender":
        items = production(OUT/a.sets)
    elif a.group=="originals":
        items = extra(clip,OUT/a.edition)
    elif a.group=="review":
        items = {"index.html":master/"portable/index.html",LIGHT:master/LIGHT,
                 "credits.txt":master/"credits.txt","Dear_Mars_v9_changes.jpg":master/"Dear_Mars_v9_changes.jpg"}
    else:
        items = assets(master,clip,OUT/a.take,OUT/a.edition,OUT/a.sound)
    dest = OUT/a.dest
    dest.mkdir(parents=True,exist_ok=True)
    archive(dest/f"Dear_Mars_v9_{a.group}.zip",a.group,items)


if __name__=="__main__":
    main()
