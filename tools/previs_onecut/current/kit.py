"""現行の撮影環境を用途単位で持ち運ぶ。展開先はリポジトリのルート。"""
import argparse
from bisect import bisect_right
import io
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
import unicodedata
import zipfile

BLOCK = 2 ** 20
INDEX = "SHA256SUMS.txt"
FOLDERS = ("01 試写", "02 編集原画と音", "03 撮影コードとセット", "04 モデルと共通素材", "05 検品と手順")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fingerprint(stream, target=None):
    digest = hashlib.sha256()
    for block in iter(lambda: stream.read(BLOCK), b""):
        digest.update(block)
        if target is not None:
            target.write(block)
    return digest.hexdigest()


def sha(path):
    with Path(path).open("rb") as source:
        return fingerprint(source)


def safe(name):
    p = PurePosixPath(name)
    require(p.parts and p.as_posix() == name and not p.is_absolute() and
            not any(c in name for c in "\0\r\n\\:") and
            not any(part.startswith(".") for part in p.parts), f"配置先 {name}")
    require(p.parts[:2] in (("tools", "previs_onecut"), ("docs", "opening-previs"), ("docs", "assets"))
            or name in ("tools/existing_assets.py", "tools/model_catalog.py", "tools/gdrive_inventory.py"),
            f"撮影範囲外 {name}")
    return p


def checked_path(root, name):
    target = root / safe(name)
    require(not target.is_symlink() and target.resolve() == target, f"リンクを経由する配置 {name}")
    return target


def metadata(name):
    z = zipfile.ZipInfo(name, date_time=(2026, 12, 31, 0, 0, 0))
    z.external_attr = 0o100644 << 16
    if Path(name).suffix.lower() not in (".png", ".jpeg", ".jpg", ".mp4", ".m4a", ".webp", ".zip"):
        z.compress_type = zipfile.ZIP_DEFLATED
    return z


def make(dest, sources):
    """個々の入力は (ファイルのパス, 期待する照合値)。現在の Git 外素材には None を許容。"""
    dest = Path(dest)
    require(sources and not dest.exists() and not dest.is_symlink(), f"新規書庫が必要 {dest}")
    dest.parent.mkdir(exist_ok=True, parents=True)
    keys = {}
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        part = Path(tmp) / dest.name
        with zipfile.ZipFile(part, "x", allowZip64=True, compresslevel=2) as z:
            for key, (source, expected) in sorted(sources.items()):
                safe(key)
                require(source.is_file() and not source.is_symlink(), source)
                info = metadata(key)
                info.file_size = source.stat().st_size
                with source.open("rb") as src, z.open(info, "w") as out:
                    digest = fingerprint(src, out)
                require(expected is None or digest == expected, f"入力の不一致 {key}")
                keys[key] = digest
            content = "".join(f"{digest}  {name}\n" for name, digest in keys.items())
            z.writestr(metadata(INDEX), content.encode())
        manifest(part)
        os.link(part, dest)
    return {"file": dest.name, "entries": len(keys), "bytes": dest.stat().st_size, "sha256": sha(dest)}


def manifest(path):
    with zipfile.ZipFile(path) as z:
        names = set()
        normalized = set()
        for item in z.infolist():
            key = item.filename
            if key != INDEX:
                safe(key)
            folded = unicodedata.normalize("NFC", key).casefold()
            require(folded not in normalized and item.orig_filename == key and
                    stat.S_ISREG(item.external_attr >> 16) and not item.flag_bits & 1, key)
            normalized.add(folded)
            names.add(key)
        require(INDEX in names and z.getinfo(INDEX).file_size < 64 * BLOCK, INDEX)
        lines = z.read(INDEX).decode().splitlines()
        keys = {}
        for line in lines:
            digest, name = line.split("  ", 1)
            require(re.fullmatch("[a-f0-9]{64}", digest) and name not in keys and name != INDEX, name)
            keys[name] = digest
        require(keys and set(keys) == names - {INDEX}, f"書庫の構成 {path}")
    return keys


def install(archives, root=None):
    """既存の原本、修正中のコード、異なる書庫間の同名異版を上書きしない。"""
    if root is not None:
        root = Path(root).resolve()
    plan, existing, seen = [], set(), {}
    for path in archives:
        keys = manifest(path)
        for name, digest in keys.items():
            folded = unicodedata.normalize("NFC", name).casefold()
            require(seen.setdefault(folded, (name, digest)) == (name, digest), f"書庫間の相違 {name}")
            if root:
                dest = checked_path(root, name)
                if dest.exists():
                    require(dest.is_file() and sha(dest) == digest, f"変更中のファイルを保持 {dest}")
                    existing.add(name)
        plan.append((path, keys))
    added = set()
    for path, keys in plan:
        with zipfile.ZipFile(path) as z:
            for name, digest in keys.items():
                with z.open(name) as src:
                    if root is None or name in existing or name in added:
                        require(fingerprint(src) == digest, name)
                        continue
                    dest = checked_path(root, name)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
                        part = Path(tmp) / "content"
                        with part.open("xb") as target:
                            require(fingerprint(src, target) == digest, name)
                        require(checked_path(root, name) == dest, name)
                        os.link(part, dest)
                    added.add(name)
    return dict(checked=len(seen), added=len(added), unchanged=len(existing))


class Volumes(io.RawIOBase):
    """連番の書庫を1本と同様に読む。結合した同容量のコピーは不要。"""
    def __init__(self, paths):
        super().__init__()
        self.parts = tuple(paths)
        self.offsets = [0]
        self.position = 0
        for path in self.parts:
            n = path.stat().st_size
            require(n>0 and path.resolve()==path, path)
            self.offsets.append(self.offsets[-1]+n)
        require(len(paths)>=2, "書庫の分割数")

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=os.SEEK_SET):
        if whence not in (os.SEEK_SET, os.SEEK_CUR, os.SEEK_END):
            raise ValueError("書庫の読み取り位置")
        start = (0, self.position, self.offsets[-1])[whence]
        if start+offset < 0:
            raise OSError("書庫の先頭より前の位置")
        self.position = start+offset
        return self.position

    def readinto(self, buffer):
        dest = memoryview(buffer).cast("B")
        used = 0
        while used < len(dest) and self.position < self.offsets[-1]:
            i = bisect_right(self.offsets, self.position)-1
            length = min(len(dest)-used, self.offsets[i+1]-self.position)
            with self.parts[i].open("rb") as stream:
                stream.seek(self.position-self.offsets[i])
                n = stream.readinto(dest[used:used+length])
            require(n == length, self.parts[i])
            self.position += n
            used += n
        return used


def packages(item):
    if "parts" not in item:
        return [item]
    parts = item["parts"]
    require(2 <= len(parts) <= 999, item["file"])
    for n, part in enumerate(parts, 1):
        require(part["file"] == f"{item['file']}.{n:03}" and part["bytes"] > 0
                and re.fullmatch("[a-f0-9]{64}",part["sha256"]),item["file"])
    require(sum(p["bytes"] for p in parts) == item["bytes"], item["file"])
    return parts


def locate(root, item):
    files = []
    for part in packages(item):
        name = part["file"]
        options = [path for path in (root/item["folder"]/name, root/name) if path.is_file()]
        require(len(options) == 1, f"{name} の不足または重複　{root}")
        path, = options
        require(path.resolve() == path and path.stat().st_size == part["bytes"], path)
        require(sha(path) == part["sha256"],f"書庫が一致しません {path}")
        files.append(path)
    if len(files)==1:
        return files[0]
    stream = Volumes(files)
    require(fingerprint(stream) == item["sha256"],f"結合後の不一致 {item['file']}")
    stream.seek(0)
    return stream


def selection(index, purpose):
    catalog = json.loads(index.read_text(encoding="utf-8"))
    require(catalog["format"] in (1,2) and catalog["fps"] == 30, "現行版の一覧を指定")
    require(purpose in ("review", "edit", "reshoot", "all"), purpose)
    rows = catalog["archives"]
    require(0 < len(rows) == len({p["file"] for p in rows}), "書庫一覧の重複")
    selected = []
    for row in rows:
        group = row["folder"]
        title = row["file"]
        require(group in FOLDERS and re.fullmatch(r"Dear_Mars_[a-z][a-z0-9_]*\.zip", title), title)
        require(row["bytes"] > 0 and re.fullmatch("[a-f0-9]{64}", row["sha256"]), title)
        require(row["edit"] is (group == FOLDERS[1]), f"編集原画の分類 {title}")
        if (purpose == "all" or (purpose == "reshoot" and group in FOLDERS[1:4])
                or (purpose == "review" and group == FOLDERS[0])
                or (purpose == "edit" and row["edit"])):
            selected.append(row)
    require(selected and (purpose == "review" or any(p["edit"] for p in selected)), "必要な書庫が未指定")
    return selected


def choose(index, purpose, home=None, plan=False):
    """Driveの5フォルダをまとめて置いた場所、または同名のZIPを集めた作業先。"""
    selected = selection(index, purpose)
    count = sum(len(packages(item)) for item in selected)
    print(f"{purpose}　{len(selected)}本（{count}ファイル）　書庫 {sum(p['bytes'] for p in selected)/1e9:.2f} GB"
          f"　展開後 {sum(p['raw'] for p in selected)/1e9:.2f} GB", flush=True)
    if plan:
        for row in selected:
            for part in packages(row):
                print(row["folder"],part["file"])
        return []
    root = Path(home).resolve() if home else index.resolve().parent
    if not home and unicodedata.normalize("NFC", root.name) == FOLDERS[4]:
        root = root.parent
    return [locate(root, item) for item in selected]


def inventory(index, directory, purpose):
    """転送前に作った同じ一覧の原本だけを返す。ファイル本体や書庫は不要。"""
    require(sha(directory) == json.loads(index.read_text(encoding="utf-8"))["inventory"], "入力一覧の不一致")
    book = json.loads(directory.read_text(encoding="utf-8"))
    records = selection(index, purpose)
    included = {row["file"]: row for row in records}
    seen, groups = set(), set()
    for item in book["bundles"]:
        name = "Dear_Mars_"+item["key"]+".zip"
        if name not in included:
            continue
        row = included[name]
        require(name not in groups and item["group"] == FOLDERS.index(row["folder"])+1
                and len(item["entries"]) == row["entries"], name)
        groups.add(name)
        for source in item["entries"]:
            path, digest = source["file"], source["sha256"]
            norm = unicodedata.normalize("NFC", safe(path).as_posix()).casefold()
            require(norm not in seen and re.fullmatch("[0-9a-f]{64}", digest) and "from" not in source, path)
            seen.add(norm)
            yield row, path, digest
    require(groups == included.keys(), "入力一覧に不足の書庫")


def lookup(index, directory, purpose, target=None, pattern=None):
    """展開後に別の機材で原本照合。意図して直したファイルも差分として報告し、上書きしない。"""
    require(bool(target) != bool(pattern), "展開先の照合かファイル名の検索を指定")
    if target:
        target = target.resolve(strict=True)
        require(target.is_dir(), target)
    count, changed = 0, 0
    for row, name, digest in inventory(index, directory, purpose):
        if pattern and pattern.casefold() not in name.casefold():
            continue
        count += 1
        if target:
            file = target/safe(name)
            if file.is_symlink() or file.resolve() != file or not file.is_file():
                state = "未展開またはリンク"
            elif sha(file) != digest:
                state = "変更あり"
            else:
                continue
            changed += 1
            print(state, end="　")
        files = " ".join(p["file"] for p in packages(row))
        print(row["folder"], files, name, digest, sep="\t", flush=True)
    require(count > 0, "該当なし")
    print(f"{count:,} 件" + (f"　差分 {changed:,} 件" if target else ""))
    require(not changed, "原本との差分を保持しました")
    return count


def check_guides(index):
    data = json.loads(index.read_text(encoding="utf-8"))
    files = dict(data["guides"], **{"inventory.json":data["inventory"]})
    require(set(files) == {"timeline.html", "inventory.json", "README.md", "kit.py"}, "手順と索引の構成")
    for name, expected in files.items():
        item = index.parent/name
        require(item.is_file() and not item.is_symlink() and sha(item) == expected, f"版の異なる手順か索引 {name}")
    require(sha(__file__) == files["kit.py"], "一覧と同じ版の kit.py で実行")
    print("手順・索引・展開コードの4点が一覧と一致", data["film"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archives", nargs="*", type=Path)
    p.add_argument("--index", type=Path, help="現行版の書庫一覧")
    p.add_argument("--source", type=Path, help="用途別フォルダまたはZIPを集めた場所")
    p.add_argument("--inventory", type=Path, help="05 の inventory.json。省略時は一覧と同じ場所")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--check-guides", action="store_true", help="05の手順、索引、入力一覧、展開コードの版を確認")
    mode.add_argument("--find", help="絶対パスを使わずファイル名または相対パスの一部で書庫を検索")
    mode.add_argument("--check-installed", type=Path, help="展開先を指定し、書庫の再取得なしで原本と照合")
    p.add_argument("--purpose", choices=["review", "edit", "reshoot", "all"])
    p.add_argument("--plan", action="store_true", help="必要な書庫と空き容量の表示のみ")
    p.add_argument("--into", type=Path, help="指定しない場合は照合のみ。既存の別内容は保持して中断")
    args = p.parse_args()
    if args.check_guides:
        require(args.index and not (args.archives or args.inventory or args.into or args.plan or args.source or args.purpose),
                "--index のみを指定")
        check_guides(args.index)
        return
    if args.find is not None or args.check_installed:
        require(args.index and not (args.archives or args.into or args.plan or args.source), "索引のみを指定")
        lookup(args.index, args.inventory or args.index.with_name("inventory.json"),
               args.purpose or ("all" if args.find else "reshoot"), args.check_installed, args.find)
        return
    require(not args.inventory, "検索か展開先の照合に入力一覧を指定")
    if args.index:
        require(not args.archives and not (args.plan and args.into), "一覧と個別指定、表示と展開は併用不可")
        files = choose(args.index, args.purpose or "reshoot", args.source, args.plan)
        if args.plan:
            return
    else:
        require(args.archives and not (args.plan or args.source or args.purpose), "書庫名または --index が必要")
        files = args.archives
    print(json.dumps(install(files, args.into)))


if __name__ == "__main__":
    main()
