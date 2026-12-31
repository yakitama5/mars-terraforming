"""上映で使う入力を目的別にまとめる。成果物と本人用の一覧は Git の対象外。"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import re

from kit import BLOCK, FOLDERS, locate, make, require, safe, checked_path, sha

ROOT = Path(__file__).resolve().parents[3]
PC = ROOT / "tools/previs_onecut"
ASSETS = PC / "assets"
DEFAULT = ASSETS / "current"
DOCS = ROOT / "docs/opening-previs"
sys.path.insert(0, str(ROOT / "tools"))


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def register(data, path, digest=None):
    require(path.resolve() == path and path.is_file(), f"入力なし、またはリンク {path}")
    name = path.relative_to(ROOT).as_posix()
    if name in data:
        older = data[name][1]
        require(not digest or not older or older == digest, name)
        digest = digest or older
    data[name] = path, digest


def models():
    from existing_assets import parse_models_yaml
    from model_catalog import apollo_path
    data = {}
    count = 0
    for item in parse_models_yaml():
        if "path" not in item or "image" in item:
            continue
        path = item["path"]
        if item["storage"] == "drive_source":
            prefix = "/content/assets/"
            require(path.startswith(prefix), path)
            target = ASSETS / path[len(prefix):]
        else:
            target = ROOT / path
        require(ASSETS in target.parents, path)
        register(data, target, item["sha256"])
        count += 1
    with (DOCS / "s05-tripo/sources.tsv").open(encoding="utf-8") as source:
        for row in csv.DictReader(source, delimiter="\t"):
            target = ASSETS / "apollo" / apollo_path(Path(row["path"]))
            register(data, target, row["sha256"])
    for line in (DOCS / "tripo_blender.sha256").read_text().splitlines():
        digest, path = line.split(maxsplit=1)
        register(data, ROOT / path, digest)
    print(f"モデル {count} 点、付属品を含めて {len(data)} 点", flush=True)
    return data


def divide(dest, name, size):
    """大きなBlenderセット等を連番で扱う。展開には catalog.json と kit.py を使用する。"""
    require(re.fullmatch(r"[a-z]+(?:_[a-z0-9]+)*",name),name)
    dest = dest.resolve()
    info = read(dest/"logs"/(name+".json"))
    target = dest/info["folder"]/info["file"]
    require(target.resolve()==target and info["folder"] in FOLDERS
            and target.name == f"Dear_Mars_{name}.zip" and target.stat().st_size == info["bytes"]
            and sha(target) == info["sha256"],target)
    require(size>=BLOCK and size% BLOCK == 0 and info["bytes"] <= 999*size, "分割する容量")
    if info["bytes"] <= size:
        return
    parts = []
    with target.open("rb") as src:
        while src.tell() < info["bytes"]:
            number = len(parts)+1
            path = target.with_name(f"{target.name}.{number:03}")
            data = src.read(size)
            digest = hashlib.sha256(data).hexdigest()
            require(data and path.resolve()==path,path)
            if path.exists():
                require(sha(path)==digest, f"既存の異なる連番書庫 {path}")
            else:
                with path.open("xb") as out:
                    out.write(data)
            parts.append(dict(file=path.name,bytes=len(data),sha256=digest))
    info.update(parts=parts)
    locate(dest,info).close()
    book = dest/"logs"/f"{name}.parts.json"
    if book.exists():
        require(read(book)==info,book)
    else:
        with book.open("x",encoding="utf-8") as out:
            json.dump(info,out,ensure_ascii=False,indent=2)
    print(name,len(parts),"分割、元の書庫と一致")


def publish(dest, group, name, data):
    folder = dest / FOLDERS[group-1]
    target = folder / f"Dear_Mars_{name}.zip"
    keys = dest / "logs"
    keys.mkdir(exist_ok=True, parents=True)
    item = make(target, data)
    item["folder"] = folder.name
    (keys / (name + ".json")).write_text(json.dumps(item, ensure_ascii=False, indent=2) + "\n")
    print(item, flush=True)


def selections(path, wanted=None):
    result = {}
    seen = {}
    for item in read(path)["bundles"]:
        key, group = item["key"], item["group"]
        require(re.fullmatch(r"[a-z]+(?:_[a-z0-9]+)*", key) and key not in result, key)
        require(group in (1, 2, 3, 4, 5), group)
        if wanted is not None and key not in wanted:
            continue
        data = {}
        for source in item["entries"]:
            name = source["file"]
            # 原本の別名はリンクではなく通常ファイルとして展開
            actual = source.get("from", name)
            path = checked_path(ROOT, actual)
            digest = source.get("sha256")
            safe(name)
            require(name not in seen and path.is_file(), name)
            require(not digest or re.fullmatch(r"[0-9a-f]{64}", digest), name)
            if "bytes" in source:
                require(source["bytes"] == path.stat().st_size, name)
            if name != actual:
                require(digest and name.startswith("tools/previs_onecut/assets/") and
                        actual.startswith("tools/previs_onecut/assets/"), name)
            data[name] = path, digest
            seen[name] = key
        require(data, key)
        result[key] = group, data
    return result


def report(selection):
    for key, (group, data) in selection.items():
        print(group, key, len(data), sum(x.stat().st_size for x, _ in data.values()), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("group", nargs="+", help="models、list または入力一覧に記した書庫名")
    p.add_argument("--dest", type=Path, default=DEFAULT)
    p.add_argument("--list", type=Path, help="入力一覧。展開先からの再作成は inventory.json を指定")
    p.add_argument("--divide",type=int,metavar="MiB",help="指定した作成済みの書庫を連番にする。元の書庫は残す")
    args = p.parse_args()
    if args.divide is not None:
        for key in args.group:
            divide(args.dest,key,args.divide*BLOCK)
        return
    if args.group == ["models"] and args.list is None:
        publish(args.dest, 4, "models", models())
        return
    selection = selections(args.list or DEFAULT/"inputs.json", None if args.group == ["list"] else args.group)
    if args.group == ["list"]:
        report(selection)
        return
    for key in args.group:
        group, data = selection[key]
        publish(args.dest, group, key, data)


if __name__ == "__main__":
    main()
