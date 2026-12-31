#!/usr/bin/env python3
"""OP とゲームの資料を用途別に選び、オフラインで検索できる ZIP を作成する。"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path
from urllib.parse import urljoin, urlsplit

if __package__:
    from .existing_assets import GAME_MODELS_YAML, MODELS_YAML, REPO_ROOT, parse_models_yaml
    from .model_catalog import LABELS, MATERIALS, OP_ARCHIVE, apollo_path, outputs_for
else:
    from existing_assets import GAME_MODELS_YAML, MODELS_YAML, REPO_ROOT, parse_models_yaml
    from model_catalog import LABELS, MATERIALS, OP_ARCHIVE, apollo_path, outputs_for

OP = Path("docs/opening-previs")
TRIPO = OP / "tripo-refs"
ONECUT = Path("tools/previs_onecut")
GALLERY = TRIPO / "v2/review_gallery.html"
TEMPLATE = Path(__file__).with_name("asset_guide.html")
TOP = "Dear_Mars_assets"
ROOTS = {"op": TOP, "game": "Dear_Mars_game_assets"}
CATALOGS = {"op": MODELS_YAML, "game": GAME_MODELS_YAML}
GITHUB = "https://github.com/yakitama5/mars-terraforming/blob/main/"
CURRENT_GUIDE = ("https://github.com/yakitama5/mars-terraforming/blob/develop-op/"
                 "docs/opening-previs/render-inputs.md#現行版からの編集と再撮影")
ARCHIVE_GUIDE = GITHUB + "docs/opening-previs/render-inputs.md#動画とモデルの保管先"
CATEGORIES = {
    "storyboard_v5": "絵コンテ v5", "forma": "Forma 原設計", "cosmos": "星空",
    "planets": "天体", "s05_earth_sat": "発射場・地球",
    "textures_v4": "材質・雲", "s05_source": "FBX 付属画像", "tripo_blender": "加工用付属資料",
}
ROLES = {"source": "Tripo 原本", "edit": "Blender 作業版", "runtime": "軽量 GLB"}
NASA = {"nasa_bennu.glb": "小惑星 ベンヌ（Bennu）", "nasa_mro.glb": "火星探査機 MRO",
        "nasa_saturn_v.glb": "ロケット サターン V（Saturn V）"}


def entries(scope="op"):
    records = parse_models_yaml(CATALOGS[scope])
    if scope == "op":
        with MATERIALS.open(encoding="utf-8", newline="") as handle:
            records.extend(csv.DictReader(handle, delimiter="\t"))
    return index_rows(scope, records)


def index_rows(scope, records):
    """画像とモデルは完全なパスで対応させる。OP の旧画像表だけがファイル名指定。"""
    rows = {}
    names = defaultdict(list)
    notes = defaultdict(list)
    for item in records:
        path = item.get("image") or item["path"]
        filename = Path(path).name
        drive = item.get("drive_id") or ""
        storage = item.get("storage", "git")
        if storage == "archive":
            if scope != "op" or drive or "image" in item or "kind" in item:
                raise ValueError(f"旧 ZIP の保管先は OP のモデル専用です: {path}")
        elif (storage == "git" and drive) or (storage != "git" and not re.fullmatch(r"[A-Za-z0-9_-]+", drive)):
            raise ValueError(f"保管先と Drive ID が一致しません: {path}")
        if ".." in Path(path).parts or "\\" in path:
            raise ValueError(f"素材のパスが不正です: {path}")
        if path in rows:
            raise ValueError(f"重複したパス: {path}")
        if "image" in item:
            kind, label = "ref", "参照画像"
            notes[path].extend([item["note"].replace("パイロット", "パイロット（操縦士）"),
                                item.get("reuse_note", "")])
            if item.get("storyboard_v5"):
                notes[path].append("絵コンテ v5　" + "・".join(item["storyboard_v5"]))
        elif "kind" in item:
            kind, label = "material", CATEGORIES[item["kind"]]
        else:
            kind = "model"
            names[filename].append(path)
            label = LABELS[item["_top"]] + " / " + LABELS[item["_sub"]]
            if item.get("role"):
                label += " / " + ROLES[item["role"]]
            if storage == "drive_source":
                label += " 原本"
            if item.get("source_url") and filename in NASA:
                notes[path].append(NASA[filename])
        if scope == "game":
            # 非公開原本・画像は Drive のリンクだけ。実装済み GLB だけを Git から同梱する。
            local = path.startswith(("assets/title/spacecraft/", "assets/game/models/"))
            if not ((local and path.endswith(".glb") and kind == "model" and not drive)
                    or (path.startswith(".game-models/") and storage == "drive" and kind != "material")):
                raise ValueError(f"ゲーム用素材の保管先が不正です: {path}")
        elif storage != "drive_source" and not path.startswith(("tools/previs_onecut/", "docs/opening-previs/")):
            raise ValueError(f"OP 用素材の保管先が不正です: {path}")
        if storage == "drive_source":
            local_path = ONECUT / "assets/apollo" / apollo_path(Path(item.get("drive_path") or path))
            notes[path].append("制作機　" + local_path.as_posix())
        if filename == "s05_hydraulic_manifold_8k_v6.fbx":
            notes[path].append("発射台の油圧配管・マニホールド")
        source = item.get("source_url", "")
        if source and urlsplit(source).scheme != "https":
            raise ValueError(f"出典 URL が不正です: {path}")
        size = None if storage == "archive" and item.get("bytes") is None else int(item["bytes"])
        rows[path] = {"kind": kind, "label": label, "path": path, "bytes": size,
                      "sha": item["sha256"], "drive": drive, "preview": "", "source": source,
                      "asset_id": item.get("asset_id", ""), "role": item.get("role", ""), "links": {}}
        if storage == "archive":
            current = filename in OP_ARCHIVE
            rows[path]["archive"] = CURRENT_GUIDE if current else ARCHIVE_GUIDE
            rows[path]["label"] += " / 現行版のモデル書庫" if current else " / 旧ZIP（要復元）"

    def bind(image, model, reuse=False):
        picture, target = rows[image], rows[model]
        if image in target["links"]:
            return
        picture["links"][model] = "流用先" if reuse else ROLES.get(target["role"], "生成先")
        target["links"][image] = "比較画像" if reuse else "参照画像"
        notes[model].extend(notes[image])
        if not reuse and not picture["drive"] and not target["preview"]:
            target["preview"] = image

    for item in records:
        if "image" in item:
            for model in item["models"]:
                if scope == "op":
                    if len(names[model]) != 1:
                        raise ValueError(f"参照先を特定できません: {model}")
                    model = names[model][0]
                bind(item["image"], model)
            if item.get("reuse_path"):
                bind(item["image"], item["reuse_path"], reuse=True)
            continue
        path = item["path"]
        for image in item.get("reference_images", []):
            bind(image, path)
        for key in ("derived_path", "source_path"):
            if item.get(key):
                src, dest = (path, item[key]) if key == "derived_path" else (item[key], path)
                rows[src]["links"][dest] = ROLES.get(rows[dest]["role"], "加工後")
                rows[dest]["links"][src] = ROLES.get(rows[src]["role"], "加工元")
    for path, row in rows.items():
        row["info"] = "　".join(dict.fromkeys(t for t in notes[path] if t))
        yield row


def page(scope, rows):
    template = re.sub(r"<!-- (op|game) -->(.*?)<!-- end -->",
                      lambda m: m[2] if m[1] == scope else "",
                      TEMPLATE.read_text(encoding="utf-8"), flags=re.S)
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return template.replace("<!-- CONTENTS -->", payload)


def support_files(scope):
    yield Path("LICENSE")
    yield CATALOGS[scope].relative_to(REPO_ROOT)
    if scope == "game":
        yield Path("assets/title/spacecraft/NOTICE.md")
        yield Path("docs/game/title/title-spacecraft-assets.md")
        return
    yield from [
        ONECUT / "assets/licenses/SPACECRAFT-NOTICE.md", GALLERY, TRIPO / "references.tsv",
        TRIPO / "v2/reuse.tsv", OP / "storyboard-v5/contact_sheet_31frames.jpg",
        OP / "tripo_blender.sha256", OP / "render-outputs-v7.sha256",
        OP / "s05-tripo/sources.tsv", OP / "s05-tripo/models.json",
        ONECUT / "assets/manifests/dearmars_assets_master.csv",
        ONECUT / "assets/manifests/tripo_state.json",
        ONECUT / "assets/manifests/v2_blender_metrics.json",
        ONECUT / "retake_v5/audio/sfx_cache/sfx_manifest.json",
        ONECUT / "retake_v6/rescore/audio_cues_v6.json",
        ONECUT / "retake_v7/sound/take.json", MATERIALS.relative_to(REPO_ROOT),
    ]


def notice_links(name, source, members):
    """出典記録にある別用途の資料だけは GitHub の原文へ案内する。"""
    def resolve(match):
        href = match[1]
        if urlsplit(href).scheme or href.startswith("#"):
            return match[0]
        target = urljoin(GITHUB + name, href)
        if target.removeprefix(GITHUB).split("#")[0] in members:
            return match[0]
        return f"]({target})"
    return re.sub(r"\]\(([^)\s]+)\)", resolve, source)


def contents(scope="op"):
    tracked = set(subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=REPO_ROOT).decode().split("\0"))
    for file, expected in outputs_for(scope).items():
        if file.read_text(encoding="utf-8") != expected:
            raise ValueError(f"最新の台帳を生成してください: python3 tools/model_catalog.py --scope {scope}")
    if scope == "op":
        subprocess.run([sys.executable, "-B", "tools/build_ref_gallery.py", "--check"],
                       cwd=REPO_ROOT, check=True)
    rows = sorted(entries(scope), key=lambda r: not r["preview"])
    local = {r["path"]: r["sha"] for r in rows if not r["drive"] and not r.get("archive")}
    index = page(scope, rows).encode()
    if scope == "game":
        if __package__:
            from .game_models import check_game_data
        else:
            from game_models import check_game_data
        check_game_data("index.html", index)
    yield "index.html", index
    members = local.keys() | {p.as_posix() for p in support_files(scope)}
    for name in sorted(members):
        source = REPO_ROOT / name
        if name not in tracked or source.resolve() != source:
            raise ValueError(f"対象外のファイル: {name}")
        data = source.read_bytes()
        if name == GALLERY.as_posix() and str(REPO_ROOT).encode() in data:
            raise ValueError("ギャラリーに制作機固有のパスが含まれます")
        if name in local:
            if hashlib.sha256(data).hexdigest() != local[name]:
                raise ValueError(f"原本の SHA-256 が不一致: {name}")
        elif name.endswith(".md"):
            data = notice_links(name, data.decode(), members).encode()
        if scope == "game":
            check_game_data(name, data)
        yield name, data


def pack(output: Path, scope="op"):
    top = ROOTS[scope]
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"既存の資料を保全します。新しい出力先を指定してください: {output}")
    hashes = {}
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        path = Path(work) / "assets.zip"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, data in contents(scope):
                member = zipfile.ZipInfo(f"{top}/{name}")
                archive.writestr(member, data, compress_type=zipfile.ZIP_DEFLATED)
                hashes[name] = hashlib.sha256(data).hexdigest()
            manifest = "".join(f"{sha}  {name}\n" for name, sha in hashes.items())
            archive.writestr(zipfile.ZipInfo(f"{top}/SHA256SUMS.txt"), manifest,
                             compress_type=zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(path) as archive:
            for name, expected in hashes.items():
                if hashlib.sha256(archive.read(f"{top}/{name}")).hexdigest() != expected:
                    raise ValueError(f"ZIP 内の不一致: {name}")
        # 同じファイルシステム内で、既存ファイルを保全して検証済み ZIP を配置する。
        os.link(path, output)
    print(f"{output}  {len(hashes)}件と照合表を収録")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", choices=ROOTS, default="op", help="検索する用途（省略時は op）")
    parser.add_argument("--output", type=Path, help="新規 ZIP の出力先（既定は build 以下）")
    args = parser.parse_args()
    pack(args.output or REPO_ROOT / "build" / f"{ROOTS[args.scope]}.zip", args.scope)
