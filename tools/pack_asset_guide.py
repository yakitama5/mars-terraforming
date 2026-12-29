#!/usr/bin/env python3
"""Git で管理する制作資料を、ネット接続なしでも検索できる ZIP にまとめる。"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

from existing_assets import REPO_ROOT, parse_models_yaml
from model_catalog import LABELS, MATERIALS, apollo_path, catalog, saved_drive_ids

OP = Path("docs/opening-previs")
TRIPO = OP / "tripo-refs"
ONECUT = Path("tools/previs_onecut")
GALLERY = TRIPO / "v2/review_gallery.html"
TEMPLATE = Path(__file__).with_name("asset_guide.html")
TOP = "Dear_Mars_assets"
CATEGORIES = {
    "storyboard_v5": "絵コンテ v5", "forma": "Forma 原設計", "cosmos": "星空",
    "planets": "天体", "s05_earth_sat": "発射場・地球",
    "textures_v4": "材質・雲", "s05_source": "FBX 付属画像", "tripo_blender": "加工用付属資料",
}


def entries():
    records = parse_models_yaml()
    origins = defaultdict(list)
    previews = {}
    by_name = {}
    for item in records:
        if "path" in item:
            by_name[Path(item["path"]).name] = item["path"]
    for item in records:
        if "image" not in item:
            continue
        info = [item["note"].replace("パイロット", "パイロット（操縦士）"), item.get("reuse_note", "")]
        if item.get("storyboard_v5"):
            info.append("絵コンテ v5　" + "・".join(item["storyboard_v5"]))
        origins[item["image"]].extend(info)
        for name in item["models"]:
            if name not in previews:
                origins[by_name[name]].extend(info)
                previews[name] = item["image"]
        if item.get("reuse_path"):
            origins[item["reuse_path"]].extend(info)
    with MATERIALS.open(encoding="utf-8", newline="") as handle:
        records += list(csv.DictReader(handle, delimiter="\t"))
    for item in records:
        if "image" in item:
            kind, label = "ref", "参照画像"
        elif "kind" in item:
            kind, label = "material", CATEGORIES[item["kind"]]
        else:
            kind = "model"
            label = LABELS[item["_top"]] + " / " + LABELS[item["_sub"]]
        path = item.get("image") or item["path"]
        origin = item.get("drive_id")
        if "derived_path" in item:
            origins[path].append("加工後　" + Path(item["derived_path"]).name)
        if item.get("storage") == "drive_source":
            local = ONECUT / "assets/apollo" / apollo_path(Path(item.get("drive_path") or path))
            origins[path].append("制作機　" + local.as_posix())
        if Path(path).name == "s05_hydraulic_manifold_8k_v6.fbx":
            origins[path].append("発射台の油圧配管・マニホールド")
        label += " 原本" if item.get("storage") == "drive_source" and kind == "model" else ""
        yield {"kind": kind, "label": label, "path": path, "bytes": int(item["bytes"]),
               "sha": item["sha256"], "drive": origin or "",
               "preview": previews.get(Path(path).name, "") if kind == "model" else "",
               "info": "　".join(dict.fromkeys(t for t in origins[path] if t))}


def contents():
    tracked = set(subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=REPO_ROOT).decode().split("\0"))
    for file, expected in catalog(saved_drive_ids())[0].items():
        if file.read_text(encoding="utf-8") != expected:
            raise ValueError(f"最新の台帳を生成してください: {file.name}")
    subprocess.run([sys.executable, "-B", "tools/build_ref_gallery.py", "--check"],
                   cwd=REPO_ROOT, check=True)
    rows = list(entries())
    rows.sort(key=lambda r: not r["preview"])
    local = {r["path"]: r["sha"] for r in rows if not r["drive"]}
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    html = TEMPLATE.read_text(encoding="utf-8").replace("<!-- CONTENTS -->", payload)
    yield "index.html", html.encode()
    # 個人用の撮影フォルダは走査しない。インデックスの原本と特定の出典記録だけを入れる。
    support = [
        Path("LICENSE"), Path("assets/title/spacecraft/NOTICE.md"),
        Path("docs/game/title/title-spacecraft-assets.md"),
        ONECUT / "assets/licenses/SPACECRAFT-NOTICE.md", GALLERY, TRIPO / "references.tsv",
        TRIPO / "v2/reuse.tsv", OP / "storyboard-v5/contact_sheet_31frames.jpg",
        OP / "tripo_blender.sha256", OP / "render-outputs-v7.sha256",
        OP / "s05-tripo/sources.tsv", OP / "s05-tripo/models.json",
        ONECUT / "assets/manifests/dearmars_assets_master.csv",
        ONECUT / "assets/manifests/tripo_state.json",
        ONECUT / "assets/manifests/v2_blender_metrics.json",
        ONECUT / "retake_v5/audio/sfx_cache/sfx_manifest.json",
        ONECUT / "retake_v6/rescore/audio_cues_v6.json",
        ONECUT / "retake_v7/sound/take.json",
        Path("docs/assets/models.yaml"), Path("docs/assets/materials.tsv"),
    ]
    for name in sorted(local.keys() | {p.as_posix() for p in support}):
        source = REPO_ROOT / name
        if name not in tracked or source.is_symlink():
            raise ValueError(f"対象外のファイル: {name}")
        data = source.read_bytes()
        if name == GALLERY.as_posix() and str(REPO_ROOT).encode() in data:
            raise ValueError("ギャラリーに制作機固有のパスが含まれます")
        if name in local and hashlib.sha256(data).hexdigest() != local[name]:
            raise ValueError(f"原本の SHA-256 が不一致: {name}")
        yield name, data


def pack(output: Path):
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"既存の資料を保全します。新しい出力先を指定してください: {output}")
    hashes = {}
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        path = Path(work) / "assets.zip"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, data in contents():
                member = zipfile.ZipInfo(f"{TOP}/{name}")
                archive.writestr(member, data, compress_type=zipfile.ZIP_DEFLATED)
                hashes[name] = hashlib.sha256(data).hexdigest()
            manifest = "".join(f"{sha}  {name}\n" for name, sha in hashes.items())
            archive.writestr(zipfile.ZipInfo(f"{TOP}/SHA256SUMS.txt"), manifest,
                             compress_type=zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(path) as archive:
            for name, expected in hashes.items():
                if hashlib.sha256(archive.read(f"{TOP}/{name}")).hexdigest() != expected:
                    raise ValueError(f"ZIP 内の不一致: {name}")
        # 同じファイルシステム内で、既存ファイルを保全して検証済み ZIP を配置する。
        os.link(path, output)
    print(f"{output}  {len(hashes)}件と照合表を収録")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=REPO_ROOT / "build" / f"{TOP}.zip")
    pack(parser.parse_args().output)
