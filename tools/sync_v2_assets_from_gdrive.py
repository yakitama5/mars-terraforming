#!/usr/bin/env python3
"""v2 の制作モデル・共通素材・Scene 5 原本の未取得分を本人用 Drive から復元する。

--dry-run はローカル照合のみ。異なる手元のファイルやリンクは保持し、失敗として報告する。
取得するファイルの ID と SHA-256 は docs/assets/op/models.yaml で管理する。
"""
from __future__ import annotations

import argparse
import csv
import os
import subprocess
import tempfile
from pathlib import Path

from existing_assets import ASSETS, REPO_ROOT, gallery_sources, parse_models_yaml
from model_catalog import DOCS, MATERIALS, apollo_path, file_digest


def restore(dest: Path, record: dict, dry: bool) -> str:
    if not record.get("sha256"):
        raise ValueError("照合値が未登録")
    if dest.exists() or dest.is_symlink():
        if dest.is_file() and file_digest(dest) == record["sha256"]:
            return "照合済み"
        raise ValueError("手元の内容が異なるため保持")
    if record.get("storage") == "archive":
        if dry:
            return "未取得"
        raise ValueError("現行版の04にある Dear_Mars_models.zip を current/kit.py で展開してください")
    if record.get("storage") not in {"drive", "drive_source"} or not record.get("drive_id"):
        raise ValueError("Drive の取得情報がないため、Git の配置先を確認してください")
    if dry:
        return "未取得"
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as folder:
        subprocess.run(["gdrive", "files", "download", record["drive_id"], "--destination", folder],
                       check=True, capture_output=True)
        source = Path(folder) / dest.name
        if source.is_symlink() or not source.is_file() or file_digest(source) != record["sha256"]:
            raise ValueError("取得名または SHA-256 不一致")
        # ダウンロード中に同名ファイルが置かれた場合も既存の実体を上書きしない。
        os.link(source, dest)
    return "取得済み"


def targets(common=False, scene5=False) -> dict:
    entries = {x["path"]: x for x in parse_models_yaml() if "path" in x}
    if scene5:
        # Drive はモデル別の直下、制作機・Colab の入力はその上に用途の階層がある。
        selected = {}
        with (DOCS / "s05-tripo/sources.tsv").open(encoding="utf-8", newline="") as source:
            for row in csv.DictReader(source, delimiter="\t"):
                rel = Path(row["path"])
                path = (ASSETS / "apollo" / apollo_path(rel)).as_posix()
                if path in selected:
                    raise ValueError(f"Scene 5 原本の配置が不正: {rel}")
                selected[path] = {**row, "storage": "drive_source"}
    elif common:
        with MATERIALS.open(encoding="utf-8", newline="") as file:
            for row in csv.DictReader(file, delimiter="\t"):
                if row["storage"] != "drive_source":
                    entries[row["path"]] = row
        selected = {}
        for line in (DOCS / "tripo_blender.sha256").read_text(encoding="utf-8").splitlines():
            digest, path = line.split(maxsplit=1)
            if path in selected or entries.get(path, {}).get("sha256") != digest:
                raise ValueError(f"共通素材と台帳の不一致: {path}")
            selected[path] = entries[path]
    else:
        selected = {row["path"]: entries[row["path"]] for row in gallery_sources().values()}
    for path in selected:
        dest = REPO_ROOT / path
        if ASSETS not in Path(path).parents or ".." in Path(path).parts or dest.resolve() != dest:
            raise ValueError(f"想定外の配置先: {path}")
    return selected


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="通信せず、未取得・不一致の一覧を表示")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--common", action="store_true", help="tripo_blender.sha256 の共通素材を照合・復元する")
    group.add_argument("--scene5", action="store_true", help="Scene 5 原本を assets/apollo 配下に照合・復元する")
    args = parser.parse_args()
    sources = targets(args.common, args.scene5)
    counts = {"照合済み": 0, "取得済み": 0, "未取得": 0, "失敗": 0}
    for path, row in sources.items():
        try:
            result = restore(REPO_ROOT / path, row, args.dry_run)
            if result != "照合済み":
                print(result, path, flush=True)
        except (ValueError, OSError, subprocess.CalledProcessError) as exc:
            result = "失敗"
            print(path, exc)
        counts[result] += 1
    print(f"対象 {len(sources)}件", " / ".join(f"{k} {n}件" for k, n in counts.items()))
    return int(counts["失敗"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
