#!/usr/bin/env -S python3 -I
"""Dear Mars OP V7 試写ZIP展開物の独立検品(読み取り専用・標準ライブラリのみ)。"""
import hashlib
import json
import os
import re
import stat
import sys
from fractions import Fraction
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

LEDGER = "SHA256SUMS.txt"
HEAD = [0, 360, 1084, 1384, 1933, 2280, 2640, 3200]
LEGACY = [0, 360, 1084, 1384, 1933, 2536, 2896, 3456]
# 新G番号: 旧G番号(先頭、点火、離床、月面、末尾)
MILESTONES = {1: 1, 2053: 2008, 2179: 2134, 2281: 2537, 3200: 3456}
NOTE_KEYS = {"key", "name", "heading", "detail", "old", "new", "start", "stop"}
EXTERNAL = re.compile(r"(?:https?|wss?|ftp)://(?!www\.w3\.org/)|url\(\s*[\"']?//", re.I)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def scan(root):
    """リンクを辿らず全ファイルを列挙し、相対パスとサイズを返す。"""
    require(stat.S_ISDIR(root.lstat().st_mode), "ルートが実ディレクトリではありません")
    sizes, pending = {}, [root]
    while pending:
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                path = Path(entry.path)
                rel, info = path.relative_to(root).as_posix(), path.lstat()
                if stat.S_ISDIR(info.st_mode):
                    pending.append(path)
                else:
                    require(stat.S_ISREG(info.st_mode), f"通常ファイル以外を検出: {rel!r}")
                    sizes[rel] = info.st_size
    return sizes


def local(name, sizes, label):
    """ルート内の収録済み相対パスであることを確かめ、正規形を返す。"""
    require(isinstance(name, str) and name, f"{label}: 参照名が空か文字列以外です")
    path = PurePosixPath(name)
    safe = not path.is_absolute() and ".." not in path.parts and "\\" not in name
    require(safe and not urlsplit(name).scheme, f"{label}: 不正な参照 {name!r}")
    require(str(path) in sizes, f"{label}: 参照先なし {name!r}")
    require(sizes[str(path)] > 0, f"{label}: 0バイト {name!r}")
    return str(path)


def check_ledger(root, sizes):
    require(LEDGER in sizes, "照合台帳がありません")
    raw, listed = (root / LEDGER).read_bytes(), {}
    for number, line in enumerate(raw.decode("utf-8").removesuffix("\n").split("\n"), 1):
        match = re.fullmatch(r"([0-9a-f]{64})  (\S|\S.*\S)", line)
        require(match, f"台帳{number}行目: 書式不正")
        digest, name = match.groups()
        require(name != LEDGER, "台帳に台帳自身が記載されています")
        require(name not in listed, f"台帳{number}行目: 重複 {name!r}")
        require(name in sizes, f"台帳{number}行目: 参照先なし {name!r}")
        listed[name] = digest
    extra = sorted(set(sizes) - set(listed) - {LEDGER})
    require(not extra, f"台帳にない余計なファイル: {extra}")
    for name, digest in listed.items():
        with (root / name).open("rb") as stream:
            value = hashlib.sha256()
            for block in iter(lambda: stream.read(2**20), b""):
                value.update(block)
            actual = value.hexdigest()
        require(actual == digest, f"SHA-256不一致: {name!r}")
    return len(listed), hashlib.sha256(raw).hexdigest()


class PageParser(HTMLParser):
    """直書きの参照とscript本文を集めるだけで、JSは評価しない。"""

    def __init__(self):
        super().__init__()
        self.refs, self.scripts, self.in_script = [], [], False

    def handle_starttag(self, tag, attrs):
        require(tag != "base", "baseタグは参照先を変えるため不可です")
        self.refs += [(tag, v) for k, v in attrs if k in ("src", "href", "xlink:href", "poster")]
        if tag == "script":
            self.in_script = dict(attrs).get("id") == "data"
            if self.in_script:
                self.scripts.append("")

    def handle_endtag(self, tag):
        self.in_script = self.in_script and tag != "script"

    def handle_data(self, data):
        if self.in_script:
            self.scripts[-1] += data


def check_page(root, sizes):
    """HTMLの参照を照合し、埋め込みJSONを返す。"""
    require("index.html" in sizes, "index.html がありません")
    text = (root / "index.html").read_text(encoding="utf-8")
    found = EXTERNAL.search(text)
    require(not found, f"外部参照を検出: {text[found.start():found.start() + 80]!r}" if found else "")
    page = PageParser()
    page.feed(text)
    page.close()
    count = 0
    for tag, value in page.refs:
        value = (value or "").strip()
        if value.startswith("#") or (tag != "a" and value.lower().startswith("data:")):
            continue
        parts = urlsplit(value)
        require(not parts.scheme and not parts.netloc, f"{tag}: 外部参照 {value!r}")
        local(unquote(parts.path), sizes, f"HTML {tag}")
        count += 1
    require(len(page.scripts) == 1, "上映データを一つに特定できません")
    cfg = json.loads(page.scripts[0])
    require(isinstance(cfg, dict), "上映データがオブジェクトではありません")
    return cfg, count


def check_moments(cfg, keys):
    """追加10組を固定値と照合し、キーをkeysへ直接加える(静止画の照合は呼び出し元の列挙で行う)。"""
    # 親キー: (第一表示のラベル, [(ラベル, キー, 新G番号, 旧G番号), ...])
    expected = {
        "hand": ("支える", [("離す", "loosen", 1533, 1533), ("下ろす", "palm", 1544, 1544)]),
        "rime": ("同じ時刻", [("同じ画角", "flakes", 2221, 2176)]),
        "cloud": ("煙の中", [("離床後", "rise", 2254, 2209), ("晴れ際", "clear", 2309, 2565)]),
        "impact": ("接地直後", [("飛砂", "dust", 2384, 2640), ("人影", "shadow", 2429, 2685)]),
        "badge": ("通信", [("全景", "cloth", 2602, 2858), ("バイザー", "visor", 2695, 2951)]),
        "dusk": ("月の出", [("日没前", "sunset", 1051, 1051)]),
    }
    moments, before = cfg.get("moments"), cfg["before"]
    notes = {note["key"]: note for note in cfg["notes"]}
    require(isinstance(moments, dict) and set(moments) == set(expected), "moments の親キーが不正です")
    for parent, (first_label, extras) in expected.items():
        require(parent in notes, f"moments {parent!r}: 対応する notes がありません")
        note, items = notes[parent], moments[parent]
        require(isinstance(items, list) and len(items) == len(extras) + 1, f"moments {parent!r}: 件数が違います")
        rows = [(first_label, parent, note["new"], note["old"])] + extras
        for index, (item, row) in enumerate(zip(items, rows)):
            label, key, new, old = row
            where = f"moments {parent!r}/{key!r}"
            require(isinstance(item, dict) and set(item) == {"label", "key", "new", "old", "detail"},
                    f"{where}: 項目が不正です")
            require(type(item["new"]) is int and type(item["old"]) is int, f"{where}: 番号が整数ではありません")
            actual = tuple(item[k] for k in ("label", "key", "new", "old"))
            require(actual == row, f"{where}: 期待 {row}、実際 {actual}")
            detail = item["detail"]
            require(isinstance(detail, str) and detail.strip(), f"{where}: 説明が空か文字列以外です")
            if index == 0:
                require(detail == note["detail"], f"{where}: 第一表示の説明が notes と異なります")
                continue
            require(note["start"] <= new <= note["stop"], f"{where}: 親の区間外です")
            require(before[new - 1] == old, f"{where}: before の対応と異なります(実際 {before[new - 1]})")
            require(key not in keys, f"{where}: キーが重複しています")
            keys.add(key)


def check_clock(before):
    """章境界のほかに、左右比較の参照番号を全コマ有理数で検算する。"""
    require(isinstance(before, list) and len(before) == 3200, "比較時計の長さが違います")
    for g, old in enumerate(before, 1):
        if g <= 1933:
            reference = g
        elif g < 2053:
            reference = 1933 + max(1, round(Fraction((g - 1933) * 5, 8)))
        elif g <= 2280:
            reference = g - 45
        else:
            reference = g + 256
        require(type(old) is int and old == reference, f"比較時計 G{g} に相違 {old} / {reference}")


def check_config(cfg, sizes):
    files, downloads, chapters, before, notes = (
        cfg.get(k) for k in ("files", "downloads", "chapters", "before", "notes"))
    require(isinstance(files, dict) and set(files) == {"new", "old", "pair"}, "files の項目が不正です")
    movies = {local(name, sizes, f"files.{key}") for key, name in files.items()}
    require(len(movies) == 3, "files のMP4が重複しています")
    require(all(name.lower().endswith(".mp4") for name in movies), "files にMP4以外があります")
    for label, items, total in (("downloads", downloads, 12), ("chapters", chapters, 7), ("notes", notes, 14)):
        require(isinstance(items, list) and len(items) == total, f"{label} が{total}件ではありません")
    size_checked = 0
    for item in downloads:
        require(isinstance(item, dict) and set(item) == {"name", "file", "size"}, "downloads の項目が不正です")
        require(isinstance(item["name"], str) and item["name"].strip(), "downloads の name が空です")
        name, size = local(item["file"], sizes, "downloads"), item["size"]
        n = sizes[name]
        expected = f"{n / 1e6:.1f} MB" if n >= 1e6 else f"{max(1, round(n / 1000))} KB"
        require(size == expected, f"ダウンロードサイズが異なります {name}")
        size_checked += 1
    leaves = {item["file"] for item in downloads}
    require("Dear_Mars_v7_changes.jpg" in leaves, "改訂5点の比較シートがありません")
    require(len(leaves) == len(downloads) and movies <= leaves, "上映ファイルの重複または不足")
    expected_clips = {f"clips/Dear_Mars_v7_{name}.mp4" for name in ("Window", "Launch", "Ice", "Moon")}
    require({p for p in leaves if p.startswith("clips/")} == expected_clips, "音声付き抜粋の構成が違います")
    require(cfg.get("head") == HEAD, "head が規定値と異なります")
    require(cfg.get("legacy") == LEGACY, "legacy が規定値と異なります")
    check_clock(before)
    require(all(a <= b for a, b in zip(before, before[1:])), "before が非減少ではありません")
    for new, old in MILESTONES.items():
        require(before[new - 1] == old, f"before G{new}: 期待 {old}、実際 {before[new - 1]}")
    keys = set()
    for note in notes:
        require(isinstance(note, dict) and set(note) == NOTE_KEYS, "notes の項目が不正です")
        require(all(isinstance(note[k], str) and note[k].strip() for k in ("key", "name", "heading", "detail")),
                "notes に空か文字列以外の文言があります")
        key, old, new, start, stop = (note[k] for k in ("key", "old", "new", "start", "stop"))
        require("/" not in key and key not in keys, f"notes のキーが不正か重複: {key!r}")
        keys.add(key)
        require(all(type(v) is int for v in (old, new, start, stop)), f"notes {key!r}: 番号が整数ではありません")
        require(1 <= old <= 3456 and 1 <= start <= new <= stop <= 3200, f"notes {key!r}: 番号が範囲外です")
    check_moments(cfg, keys)
    require(len(keys) == 24, "新旧24組の比較画像を特定できません")
    stills = [f"{key}-{side}.jpg" for key in sorted(keys) for side in ("old", "new")]
    stills += [f"ch{n}.jpg" for n in range(1, 8)] + ["cover.jpg", "timeline.png"]
    for name in stills:
        local(f"stills/{name}", sizes, "静止画")
    return len(chapters), len(notes), len(stills), size_checked


def main():
    require(len(sys.argv) in (2, 3), "使い方: verify_room.py 展開ルート [元の台帳のSHA-256]")
    root = Path(sys.argv[1])
    sizes = scan(root)
    listed, ledger_sha = check_ledger(root, sizes)
    if len(sys.argv) == 3:
        require(ledger_sha == sys.argv[2], "配布元と台帳の照合値が違います")
    cfg, references = check_page(root, sizes)
    chapters, comparisons, stills, size_checked = check_config(cfg, sizes)
    print(json.dumps({
        "result": "合格",
        "files": len(sizes),  # 台帳自身を含む
        "listed_files": listed,
        "bytes": sum(sizes.values()),  # 台帳自身を含む
        "ledger_sha256": ledger_sha,
        "checked_against_source": len(sys.argv) == 3,
        "ledger_excludes_itself": len(sizes) == listed + 1,
        "clock_verified_frames": len(cfg["before"]),
        "clock_pairs_v7_to_v6": MILESTONES,
        "first_frames_v7": [h + 1 for h in HEAD[:-1]],
        "chapters": chapters,
        "comparisons": comparisons,
        "stills": stills,
        "pairs": (stills - 9) // 2,
        "html_references": references,
        "download_sizes_checked": size_checked,  # 実バイト数と照合できた件数
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
