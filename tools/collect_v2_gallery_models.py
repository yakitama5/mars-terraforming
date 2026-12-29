#!/usr/bin/env python3
"""v2 制作表の生成品と流用品を、確認用リンクで一覧化する。

v2_gallery_models/ の既存の原本、検証記録、手動配置は残す。
Drive・Tripo へのアクセスは行わない。標準ライブラリのみ。
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from existing_assets import ASSETS, REPO_ROOT, gallery_sources, parse_models_yaml
from model_catalog import file_digest

OUT = REPO_ROOT / ASSETS / "v2_gallery_models"


def collect(sources: dict, entries: dict, root: Path, out: Path, check: bool) -> int:
    plan = []
    errors = []
    for rid, row in sources.items():
        src = root / row["path"]
        record = entries.get(row["path"])
        if not record or not src.is_file() or file_digest(src) != record["sha256"]:
            errors.append(f"原本の不足または SHA-256 不一致: {rid} / {src}")
            continue
        name = src.name if row["status"] == "done" else f"{rid}__reuse__{src.name}"
        link = out / name
        if link.is_symlink():
            if link.resolve() != src.resolve():
                errors.append(f"異なる参照先のリンクを保持: {link}")
        elif link.exists():
            errors.append(f"同名の実体を保持: {link}")
        elif check:
            errors.append(f"未作成のリンク: {link}")
        plan.append((link, src, rid, row))

    # 旧素材が混ざると Blender の件数や比較対象が変わる。自動削除はせず報告する。
    names = {link.name for link, *_ in plan}
    if out.is_dir():
        for path in out.iterdir():
            if path.suffix.lower() in {".glb", ".fbx"} and path.name not in names:
                errors.append(f"制作表にないモデルを保持: {path}")
    index = out / "README_INDEX.md"
    if index.is_symlink() or (index.exists() and not index.is_file()):
        errors.append(f"既存の索引を保持: {index}")
    if errors:
        print("\n".join(errors))
        return 1
    if not check:
        out.mkdir(parents=True, exist_ok=True)
        lines = ["# v2 ギャラリーのモデル一覧", "",
                 "| ID | 状態 | リンク名 | リポジトリ内のパス | サイズ | 備考 |",
                 "| --- | --- | --- | --- | --- | --- |"]
        for link, src, rid, row in plan:
            if not link.is_symlink():
                link.symlink_to(os.path.relpath(src, out))
            lines.append(f"| {rid} | {row['status']} | {link.name} | {row['path']} | "
                         f"{src.stat().st_size:,} B | {row['reuse_note']} |")
        index.write_text("\n".join(lines) + "\n", encoding="utf-8")
    count = sum(row["status"] == "done" for row in sources.values())
    print(f"制作表と SHA-256 が一致。生成 {count}件、流用 {len(plan) - count}件、リンク {len(plan)}件")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="リンクと原本を検証し、変更しない")
    args = parser.parse_args()
    entries = {x["path"]: x for x in parse_models_yaml() if "path" in x}
    return collect(gallery_sources(), entries, REPO_ROOT, OUT, args.check)


if __name__ == "__main__":
    raise SystemExit(main())
