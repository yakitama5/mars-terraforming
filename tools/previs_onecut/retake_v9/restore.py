"""V8 と V9 の原画 ZIP を順に開き、再撮影せずに本編を復元する。"""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
import zipfile

from clock9 import (N, V8_N, CUT, LAST, EXTRA, FILM, LIGHT, MUTE, sample, check, cut_frame,
                    prior, sha, save)
from editor import V8_KEY, CLIP, SILENT, encode, mux, preview

V8_ARCHIVE = "84e2f5b5905e53993d98012d9990ae0f1563eda4c721045d7ea27b6a482a5830"
SUMS = "SHA256SUMS.txt"


def member(name):
    path = PurePosixPath(name)
    check(name and not path.is_absolute() and path.parts and ".." not in path.parts and
          "\\" not in name and ":" not in name and str(path)==name, f"不正な名前 {name}")
    return name


def manifest(data):
    records = {}
    for line in data.splitlines():
        key, name = line.split("  ",1)
        check(re.fullmatch("[a-f0-9]{64}",key) and member(name) not in records, name)
        records[name] = key
    check(records and SUMS not in records, "空または自己参照")
    return records


def contents(archive,root):
    prefix = root+"/"
    seen = set()
    for item in archive.infolist():
        name = item.filename
        check(name.startswith(prefix) and not item.is_dir() and
              not stat.S_ISLNK(item.external_attr>>16),name)
        leaf = member(name[len(prefix):])
        check(leaf not in seen,leaf)
        seen.add(leaf)
    entries = manifest(archive.read(prefix+SUMS).decode("utf-8"))
    check(seen==set(entries)|{SUMS}, "収録一覧とZIPが異なる")
    return entries


def verify_archive(file,unpack=None):
    # 出力先には常に新しいディレクトリを使用。既存の資料は書き換えない。
    with zipfile.ZipFile(file) as archive:
        entries = contents(archive,file.stem)
        for name,key in entries.items():
            digest = sha256()
            with ExitStack() as handles:
                data = handles.enter_context(archive.open(file.stem+"/"+name))
                if unpack:
                    dest = unpack/file.stem/name
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    out = handles.enter_context(dest.open("xb"))
                for block in iter(lambda: data.read(2**20), b""):
                    digest.update(block)
                    if unpack:
                        out.write(block)
            check(digest.hexdigest()==key,name)
            if unpack:
                check(sha(dest)==key,name)
        if unpack:
            with (unpack/file.stem/SUMS).open("xb") as out:
                out.write(archive.read(file.stem+"/"+SUMS))
    print(file.name,len(entries),"点を展開照合",flush=True)
    return entries


def verify_order(rows,old,images):
    check(len(rows)==N and len(old)==V8_N, "コマ数")
    check(len({row["sha256"] for row in rows})==N,"原画の重複")
    check(len([name for name in images if name.startswith("plates/")])==EXTRA, "挿入枚数")
    for g,row in enumerate(rows,1):
        v = prior(g)
        cut,f = cut_frame(g) if not v else (None,None)
        check((row["G"],row["v8"],row["cut"],row["F"],row["pts"],row["sample"])==
              (g,v,cut,f,(g-1)*512,sample(g)),f"時計 G{g}")
        key = old[v-1]["source"] if v else images[f"plates/{g}.png"]
        check(row["sha256"]==key,f"原画 G{g}")


def restore(v8, originals, recovery, output, strict=False, *, voyage=False):
    if not voyage:
        check(v8 is not None and sha(v8)==V8_ARCHIVE,"V8原画のZIP")
    check(not output.exists() and not output.is_symlink(),"新しい出力先を指定")
    with ExitStack() as stack:
        base = None
        if not voyage:
            a = stack.enter_context(zipfile.ZipFile(v8))
            base = zipfile.Path(a,"Dear_Mars_v8_originals/plates/")
        b = stack.enter_context(zipfile.ZipFile(originals))
        c = stack.enter_context(zipfile.ZipFile(recovery))
        images = contents(b,originals.stem)
        records = contents(c,recovery.stem)
        def read(name):
            data = c.read(recovery.stem+"/"+name)
            check(sha256(data).hexdigest()==records[name],name)
            return data
        ref = read("records/v8.json")
        check(sha256(ref).hexdigest()==V8_KEY,"V8上映順")
        order = json.loads(read("records/order.json"))
        verify_order(order,json.loads(ref),images)
        expected = json.loads(read("review/audit.json"))["files"]
        keys = {v["file"]:v["sha256"] for v in expected}
        check(len(expected)==4 and set(keys)=={MUTE,FILM,LIGHT,CLIP},"上映用4本の記録")
        if voyage:
            order = order[CUT:LAST]
            check(len(order)==EXTRA and all(r["v8"] is None for r in order),"挿入区間")
            wav = read("sound/insert.wav")
            mute,movie = SILENT,CLIP
        else:
            wav = read("sound/master.wav")
            check(sha256(wav).hexdigest()==json.loads(read("sound/cues.json"))["pcm"],"音の原本")
            mute,movie = MUTE,FILM
        output.mkdir(parents=True,exist_ok=False)
        save(output/"order.json",order)
        encode(output/mute,order,zipfile.Path(b,originals.stem+"/plates/"),base)
        with tempfile.TemporaryDirectory(dir=output) as cache:
            path = Path(cache)/"master.wav"
            path.write_bytes(wav)
            mux(output/mute,path,output/movie)
        if not voyage:
            preview(output/FILM)
        for name in ((CLIP,) if voyage else (MUTE,FILM,LIGHT)):
            same = sha(output/name)==keys[name]
            print(name,"配布版と一致" if same else "圧縮結果に差あり。復号して再検品する")
            check(not strict or same,name)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--verify",nargs="+",type=Path)
    cli.add_argument("--unpack",type=Path)
    cli.add_argument("--prior",type=Path)
    cli.add_argument("--originals",type=Path)
    cli.add_argument("--recovery",type=Path)
    modes = cli.add_mutually_exclusive_group()
    modes.add_argument("--encode",type=Path,help="V8 原画と V9 の2書庫から本編を出す新規フォルダ")
    modes.add_argument("--voyage",type=Path,help="V9 の2書庫だけから追加44秒を出す新規フォルダ")
    cli.add_argument("--strict",action="store_true")
    args = cli.parse_args()
    if args.verify:
        if args.unpack:
            args.unpack.mkdir(parents=True,exist_ok=False)
        for file in args.verify:
            verify_archive(file,args.unpack)
    dest = args.encode or args.voyage
    if dest:
        check(args.originals and args.recovery,"V9の原画・復元ZIPを指定")
        restore(args.prior,args.originals,args.recovery,dest,args.strict,voyage=bool(args.voyage))
    check(args.verify or dest,"--verify、--encode、--voyage のいずれかを指定")


if __name__=="__main__":
    main()
