#!/usr/bin/env python3
"""Git 管理の Markdown の相対リンク・見出し・資料室からの到達性を検査する。"""
from __future__ import annotations

import argparse
import html
import os
import re
import subprocess
import unicodedata
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path("tools/previs_onecut/assets")
# 試写・検品メディアは制作機の復元物。公開 CI に音声・動画や Drive の認証を求めない。
LOCAL_DIRECTORIES = {
    "v2_gallery_models", "v4_retake_assets", "v5_retake_assets",
    "v6_retake_assets", "v7_retake_assets", "v8_retake_assets", "v9_retake_assets",
    "tripo_blender", "tripo_v2",
}
LINK = re.compile(r'(?:\]\(|^ {0,3}\[[^]]+\]:\s+)(?:<([^>]+)>|((?:[^\s()<>]|\([^()]*\))+))')
LINE_RANGE = re.compile(r"L(\d+)(?:-L(\d+))?")


def text_lines(content: str):
    """コード例の中身を見出しやリンクとして数えない。"""
    fence = ""
    list_indents = [0]
    for number, line in enumerate(content.splitlines(), 1):
        line = line.expandtabs(4)
        if fence:
            if re.fullmatch(r" {0,3}" + fence + r"+\s*", line[list_indents[-1]:]):
                fence = ""
            continue
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        while indent < list_indents[-1]:
            list_indents.pop()
        line = line[list_indents[-1]:]
        if marker := re.match(r" {0,3}(?:[-*+]|\d+[.)]) +", line):
            list_indents.append(list_indents[-1] + marker.end())
            line = line[marker.end():]
        if match := re.match(r" {0,3}(`{3,}|~{3,})", line):
            fence = match[1]
        elif not line.startswith("    "):
            yield number, line


def slug(heading: str) -> str:
    text = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", heading)
    text = html.unescape(re.sub(r"<[^>]+>", "", text)).strip().lower()
    return "".join(c for c in text if c in "_- " or unicodedata.category(c)[0] in "LNM").replace(" ", "-")


@lru_cache(None)
def anchors(path: Path) -> set[str]:
    found = set()
    for _, line in text_lines(path.read_text(encoding="utf-8")):
        found.update(re.findall(r'<(?:a|h\d)\s+[^>]*?(?:name|id)="([^"]+)"', line))
        if heading := re.match(r" {0,3}#{1,6}\s+(.+)", line):
            base = slug(heading[1])
            name = base
            index = 0
            while name in found:
                index += 1
                name = f"{base}-{index}"
            found.add(name)
    return found


def valid_fragment(target: Path, fragment: str) -> bool:
    if lines := LINE_RANGE.fullmatch(fragment):
        start, end = int(lines[1]), int(lines[2] or lines[1])
        with target.open("rb") as source:
            return 0 < start <= end <= sum(1 for _ in source)
    return target.suffix != ".md" or fragment in anchors(target)


def private_output(target: Path) -> bool:
    if ASSETS not in target.parents:
        return False
    return target.relative_to(ASSETS).parts[0] in LOCAL_DIRECTORIES


def check(root: Path, files: set[Path], local: bool) -> list[str]:
    directories = {d for p in files for d in p.parents}
    docs = {p for p in files if p.suffix == ".md"}
    edges = defaultdict(set)
    errors = []
    total = media = 0
    for path in sorted(docs):
        if not (root / path).is_file():
            errors.append(f"{path} が作業場所にありません")
            continue
        for line_no, line in text_lines((root / path).read_text(encoding="utf-8")):
            for match in LINK.finditer(line):
                ref = match[1] or match[2]
                if re.match(r"^(?:[\w+.-]+:|//)", ref):
                    continue
                total += 1
                url, _, fragment = ref.partition("#")
                name = unquote(url.split("?", 1)[0])
                target = Path(os.path.normpath(path.parent / name)) if name else path
                if target not in files and target not in directories:
                    if private_output(target):
                        media += 1
                        if not local or (root / target).exists():
                            continue
                    errors.append(f"{path}:{line_no} 参照先なし {ref}")
                elif target in files:
                    if target in docs:
                        edges[path].add(target)
                    if fragment and (root / target).is_file() and not valid_fragment(root / target, unquote(fragment)):
                        errors.append(f"{path}:{line_no} 見出し・行番号なし {ref}")
    todo = [Path("docs/README.md")]
    reached = set()
    while todo:
        item = todo.pop()
        if item not in reached:
            reached.add(item)
            todo.extend(edges[item])
    for path in sorted(docs - reached):
        if path.parts[0] == "docs":
            errors.append(f"資料トップから到達できません {path}")
    status = "制作機で確認" if local else "制作機で別途確認"
    print(f"Markdown {len(docs)}件、相対参照 {total}件（うち {status} {media}件）")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true", help="復元済みの制作機用メディアも検査する")
    args = parser.parse_args()
    names = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    errors = check(ROOT, {Path(x) for x in names if x}, args.local)
    if errors:
        print("\n".join(errors))
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
