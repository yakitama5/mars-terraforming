#!/usr/bin/env python3
"""OP とゲームのモデル台帳を独立して生成・照合する。Python標準ライブラリのみを使用。"""

import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

if __package__:
    from .gdrive_inventory import OP_ARCHIVE
    from .existing_assets import GAME_MODELS_YAML, INVENTORY_JSON, MODELS_YAML, gallery_sources, parse_models_yaml
else:
    from gdrive_inventory import OP_ARCHIVE
    from existing_assets import GAME_MODELS_YAML, INVENTORY_JSON, MODELS_YAML, gallery_sources, parse_models_yaml

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/opening-previs"
CATALOG = MODELS_YAML
MATERIALS = ROOT / "docs/assets/materials.tsv"
LABELS = {
    "opening": "OP", "title": "ゲームのタイトル", "game": "ゲーム", "characters": "人物",
    "buildings": "建築・施設", "vehicles": "車両", "props": "小物",
    "cockpit": "船内", "environments": "地形・植生", "launch": "発射場",
    "prehistoric": "狩猟・古代", "spacecraft": "宇宙機・ロケット",
    "workshop": "工房", "voyage": "航海と天体観測", "celestial_bodies": "天体", "other": "その他", "models": "モデル",
}
TRIPO = Path("tools/previs_onecut/assets/tripo_blender")
TRIPO_V2_STATE = ROOT / "tools/previs_onecut/assets/manifests/tripo_state.json"
MODEL_EXTENSIONS = {".glb", ".gltf", ".fbx", ".obj", ".blend", ".stl", ".usd",
                    ".usda", ".usdc", ".usdz", ".ply", ".dae", ".abc", ".3ds"}
INTERIOR = {
    "astronaut_female", "astronaut_male", "seat", "control_stick", "console_main",
    "panel_breaker", "wall_pipes", "window_frame", "ceiling_hatch", "storage_locker",
    "oxygen_tanks", "checklist", "space_camera",
}
NASA_ASSETS = {
    "nasa_bennu.glb": "1999-rq36-asteroid",
    "nasa_mro.glb": "mars-reconnaissance-orbiter-mro-a",
    "nasa_saturn_v.glb": "saturn-v",
}
DRIVE_FOLDERS = {
    TRIPO: "12Mm3NQE0_ubIbOD3INj_l_15t8KwwpC7",
    TRIPO.parent / "s02_mammoth": "1Qc_biysD12PB_bX_kcRP1cnK3OuQwwiQ",
}
S05_SOURCE_GROUP = "1QwgO4eC8scMuy2W-7K_Vi0v8d6uuo5Yt"
REFERENCES = DOCS / "tripo-refs/references.tsv"


def group(path):
    name = path.stem
    if path.parent == TRIPO and name.startswith("voyage_"):
        return "opening", "voyage"
    if "tripo_v2" in path.parts:
        subdir = "/".join(path.parts[path.parts.index("tripo_v2") + 1:-1])
        if subdir == "apollo/launch_v2":
            return "opening", "launch"
        if subdir == "apollo/workshop":
            return "opening", "workshop"
        if subdir == "lunar":
            if "astronaut" in name or "helmet" in name:
                return "opening", "characters"
            if "boulder" in name or "rocks" in name:
                return "opening", "environments"
            return "opening", "spacecraft"
        if subdir == "aurora":
            if "pilot" in name:
                return "opening", "characters"
            if "seat" in name or "console" in name:
                return "opening", "cockpit"
            return "opening", "spacecraft"
        if subdir == "prehistoric":
            return "opening", "prehistoric"
        return "opening", "models"
    is_s05 = name.startswith("s05_") or "forma_s05" in path.parts
    if name.startswith(("anim_", "char_hunter", "char_mammoth", "prop_prehistoric")):
        return "opening", "prehistoric"
    if name.startswith(("char_", "tripo_convert")) and not is_s05:
        return "opening", "characters"
    if is_s05:
        return "opening", scene5_category(name.removeprefix("s05_"))
    if name.startswith("prop_apollo_cockpit"):
        return "opening", "cockpit"
    if name.startswith("env_"):
        return "opening", "environments"
    if name.startswith(("ship_", "nasa_", "apollo_", "prop_sivb")):
        return "opening", "spacecraft"
    if name.startswith(("prop_f1", "prop_holddown", "prop_saturn_v", "prop_vab")):
        return "opening", "launch"
    if name.startswith(("s04_", "prop_")):
        return "opening", "workshop"
    return "opening", "other"


def scene5_category(name):
    if name.startswith("astronaut_"):
        return "characters"
    if name in INTERIOR or name.startswith("cockpit_window"):
        return "cockpit"
    if name.startswith(("saturn_v_", "sps_")) or name in {
        "command_module_les", "rocket_engines_f1",
    }:
        return "spacecraft"
    return "launch"


def provenance():
    """既存資料からファイル名に直接対応する出典を取り込む。"""
    sources = {}
    lines = (DOCS / "render-inputs.md").read_text(encoding="utf-8").splitlines()
    for line in lines:
        if not line.startswith("|"):
            continue
        names = re.findall(r"`(?:[\w/]+/)?([\w.-]+\.(?:glb|fbx))`", line)
        if len(names) != 1:
            continue
        source = {}
        for label in ("model", "task"):
            identifier = re.search(rf"\b{label}(?:_id:)? `?([0-9a-f-]{{36}})`?", line)
            if identifier:
                source[f"tripo_{label}_id"] = identifier[1]
        origin = re.search(r"https://polyhaven\.com/a/[\w_]+", line)
        if origin:
            source["source_url"] = origin[0]
        if source:
            sources[names[0]] = source

    if "prop_saturn_v_lut_v2_4k.glb" in sources:
        sources["prop_saturn_v_lut_v2_open_4k.glb"] = sources["prop_saturn_v_lut_v2_4k.glb"]
    return sources


def saved_drive_ids(catalog_path=CATALOG):
    """同じパス・内容の原本に限り、以前に照合した取得 ID を引き継ぐ。"""
    if not catalog_path.exists():
        return {}
    current = checksums("tripo_blender.sha256")
    ids = {}
    for item in parse_models_yaml(catalog_path):
        if item.get("storage") != "drive" or not item.get("drive_id"):
            continue
        path = Path(item["path"])
        if path in current and current[path] == item["sha256"]:
            ids[path.name] = item["drive_id"]
    return ids


def checksums(filename):
    records = {}
    for line in (DOCS / filename).read_text(encoding="utf-8").splitlines():
        digest, name = line.split(maxsplit=1)
        path = Path(name)
        if path.suffix.lower() in MODEL_EXTENSIONS:
            if path in records or not re.fullmatch("[0-9a-f]{64}", digest):
                raise ValueError(f"SHA-256 台帳の重複または不正値: {path}")
            records[path] = digest
    return records


def file_digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as model:
        for chunk in iter(lambda: model.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def references(tracked_names):
    """生成入力と比較資料を読む。流用先は生成元の欄に混ぜない。"""
    images = []
    by_model = defaultdict(list)
    tracked = set(subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=ROOT
    ).decode().split("\0"))
    # 現行の制作表と、保管場所を維持した v4 の機体・ヘルメット原画を照合する。
    folders = (REFERENCES.parent, DOCS / "storyboard-pattern13/assets",
               DOCS / "v4-qa/s06_step_a/tripo_ref_v01",
               DOCS / "v4-qa/s07_step_a/tripo_ref_v01")
    prefixes = tuple(p.relative_to(ROOT).as_posix() + "/" for p in folders)
    inputs = {p for p in tracked if p.startswith(prefixes)
              and Path(p).suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
              and Path(p).name != "_contact_sheet.jpg"}
    with REFERENCES.open(encoding="utf-8", newline="") as tsv:
        for row in csv.DictReader(tsv, delimiter="\t"):
            image = row["image"]
            if image not in inputs or (ROOT / image).resolve() != ROOT / image:
                raise ValueError(f"OP の参照画像に登録できないパス: {image}")
            models = [name for name in row["models"].split(",") if name]
            for name in models:
                if tracked_names.get(name) != 1:
                    raise ValueError(f"参照画像の対応モデルが未登録または同名複数: {name}")
                by_model[name].append(image)
            images.append({
                "image": image, "sha256": file_digest(ROOT / image),
                "bytes": (ROOT / image).stat().st_size, "models": models,
                "note": row["note"],
            })
    if len({item["image"] for item in images}) != len(images):
        raise ValueError("参照画像が重複しています")
    missing = inputs.difference(item["image"] for item in images)
    if missing:
        raise ValueError(f"未登録の参照画像: {sorted(missing)}")
    return images, by_model


def bind_gallery(images, records, state, sources):
    """制作表とモデルを照合し、v2 の代表画像から絵コンテと流用先へ結ぶ。"""
    by_image = {item["image"]: item for item in images}
    generated = {rid for rid, row in sources.items() if row["status"] == "done"}
    finished = {rid for rid, row in state.items() if row["status"] == "done"}
    if finished != generated:
        raise ValueError(f"制作表と Tripo の完了状態が異なります: {sorted(finished ^ generated)}")
    for rid, row in sources.items():
        name = f"docs/opening-previs/tripo-refs/v2/{rid}_ref.jpg"
        image = by_image.get(name)
        path = row["path"]
        if not image or path not in records:
            raise ValueError(f"代表画像またはモデルが未登録: {rid} / {path}")
        image["storyboard_v5"] = row["storyboard_refs"].split(",")
        if row["status"] == "reuse":
            if image["models"]:
                raise ValueError(f"流用と生成が重複しています: {rid}")
            image.update(reuse_path=path, reuse_note=row["reuse_note"])
            continue
        entry = state[rid]
        model = Path(path).name
        if (entry["output_path"] != path or entry["reference_image"] != name
                or image["models"] != [model]):
            raise ValueError(f"Tripo の出力・代表画像と対応表が異なります: {rid}")
        if entry["steps"]["mesh"]["tool"] == "tripo_multiview_to_model":
            prefix = name.removesuffix("_ref.jpg")
            for view in ("01_front", "02_right", "03_back", "04_left"):
                src = f"{prefix}_views/{view}.jpg"
                if by_image.get(src, {}).get("models") != [model]:
                    raise ValueError(f"マルチビューの対応が不正です: {src}")


def apollo_path(relative):
    """Scene 5 の原本フォルダ内の相対パスを、撮影用の配置に変換する。"""
    if not relative.parts or relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"Scene 5 原本の配置が不正: {relative}")
    area = "interior" if relative.parts[0] in INTERIOR else "launch"
    return Path(area) / relative


def drive_size(inventory, identifier, path, expected=None, parent=None):
    item = inventory.get(identifier)
    if not item or item["name"] != path.name or (parent and item["parent_id"] != parent):
        raise ValueError(f"Drive の ID・名前・配置を確認し、棚卸しを更新してください: {path}")
    size = item["size_bytes"]
    if not size or (expected is not None and size != expected):
        raise ValueError(f"Drive のサイズが記録と異なります: {path}")
    return size


def material_index(tracked, inventory):
    """モデルに含まれない原画・材質・付属ファイルの検索用索引を作る。"""
    output = io.StringIO()
    writer = csv.writer(output, delimiter="\t", lineterminator="\n")
    writer.writerow(["kind", "storage", "path", "drive_id", "bytes", "sha256"])
    root = TRIPO.parent
    groups = {root / folder: folder for folder in ("cosmos", "planets", "s05_earth_sat", "textures_v4")}
    groups[Path("docs/opening-previs/storyboard-v5/frames")] = "storyboard_v5"
    local = {}
    for path in sorted(tracked):
        kind = groups.get(path.parent)
        if path.suffix == ".forma" and root in path.parents:
            kind = "forma"
        if kind and path.suffix in {".forma", ".png", ".jpg", ".vdb"}:
            local[path] = file_digest(ROOT / path)
            writer.writerow([kind, "git", path, "", (ROOT / path).stat().st_size, local[path]])
    by_path = defaultdict(list)
    for identifier, item in inventory.items():
        by_path[item["rel_path"]].append(identifier)
    for line in (DOCS / "tripo_blender.sha256").read_text(encoding="utf-8").splitlines():
        digest, name = line.split(maxsplit=1)
        path = Path(name)
        if path.suffix.lower() in MODEL_EXTENSIONS:
            continue
        if path in local:
            if local[path] != digest:
                raise ValueError(f"共通素材の SHA-256 不一致: {path}")
            continue
        matches = by_path[path.relative_to(root).as_posix()]
        if len(matches) != 1:
            raise ValueError(f"共通素材の ID が一意に定まりません: {path}")
        size = drive_size(inventory, matches[0], path)
        writer.writerow(["tripo_blender", "drive", path, matches[0], size, digest])
    with (DOCS / "s05-tripo/sources.tsv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file, delimiter="\t"):
            path, identifier = Path(row["path"]), row["drive_id"]
            if path.suffix.lower() == ".fbx":
                continue
            size = drive_size(inventory, identifier, path, int(row["bytes"]))
            if not inventory[identifier]["rel_path"].endswith("/" + row["path"]):
                raise ValueError(f"Scene 5 付属画像の配置が異なります: {path}")
            writer.writerow(["s05_source", "drive_source", path, identifier, size, row["sha256"]])
    return output.getvalue()


def op_models(git_files, drive_ids):
    groups = defaultdict(list)
    items = json.loads(INVENTORY_JSON.read_text(encoding="utf-8"))["roots"]["3Dモデル"]["entries"]
    inventory = {item["id"]: item for item in items if not item["is_folder"]}
    hashes = checksums("tripo_blender.sha256")
    archived = checksums("render-inputs-v4.sha256")
    for path in hashes.keys() & archived.keys():
        if hashes[path] != archived[path]:
            raise ValueError(f"現行版と ZIP 版の SHA-256 が異なります: {path}")
    if len({path.name for path in hashes}) != len(hashes):
        raise ValueError("Drive の同名モデルをファイル名だけで識別できません")
    tracked = {p for p in git_files if TRIPO.parent in p.parents and p.suffix.lower() in MODEL_EXTENSIONS}
    sources = provenance()
    converted = json.loads(
        (DOCS / "s05-tripo/models.json").read_text(encoding="utf-8")
    )
    for path in sorted(tracked | hashes.keys() | archived.keys()):
        if TRIPO.parent not in path.parents or ".." in path.parts:
            raise ValueError(f"OP 用の配置先ではありません: {path}")
        record = {
            "path": path.as_posix(), "storage": "git" if path in tracked else "drive",
            "sha256": hashes.get(path, archived.get(path)), "drive_id": None,
        }
        if path in tracked:
            actual = file_digest(ROOT / path)
            if record["sha256"] and record["sha256"] != actual:
                raise ValueError(f"SHA-256 不一致: {path}")
            record.update(sha256=actual, bytes=(ROOT / path).stat().st_size)
        elif path not in hashes:
            record["storage"] = "archive"
        if path in hashes:
            if path.parent == TRIPO and path.name in OP_ARCHIVE:
                if path in tracked or ((ROOT / path).exists() and (ROOT / path).stat().st_size != OP_ARCHIVE[path.name]):
                    raise ValueError(f"本人用のモデル書庫の内容を確認してください: {path}")
                record.update(storage="archive", bytes=OP_ARCHIVE[path.name])
            elif path.parent in DRIVE_FOLDERS:
                record["drive_folder_id"] = DRIVE_FOLDERS[path.parent]
                record["drive_id"] = drive_ids.get(path.name)
                if path.name in converted:
                    conversion = converted[path.name]
                    if conversion["sha256"] != record["sha256"]:
                        raise ValueError(f"Scene 5 の変換記録と SHA-256 不一致: {path}")
                    record["bytes"] = conversion["bytes"]
            elif path.parent.name == "char_von_braun_v40":
                record["drive_id"] = drive_ids.get(path.name)
                record["drive_folder_id"] = "1q2PsVSxWisSZViW_cwdj0mYJtBRG3DrZ"
                record["source_folder_id"] = "1ZUwUcHhsfcce2ugRGmSERkrG45wSk8lp"
        record.update(sources.get(path.name, {}))
        if path.name in NASA_ASSETS:
            record["source_url"] = f"https://science.nasa.gov/3d-resources/{NASA_ASSETS[path.name]}/"
        groups[group(path)].append(record)

    with (DOCS / "s05-tripo/sources.tsv").open(encoding="utf-8", newline="") as tsv:
        for row in csv.DictReader(tsv, delimiter="\t"):
            relative = Path(row["path"])
            if relative.suffix.lower() != ".fbx":
                continue
            if not re.fullmatch("[0-9a-f]{64}", row["sha256"]):
                raise ValueError(f"原本の SHA-256 が不正です: {relative}")
            name = relative.parts[0]
            drive_path = apollo_path(relative).as_posix()
            groups["opening", scene5_category(name)].append({
                "path": f"/content/assets/apollo/{drive_path}",
                "storage": "drive_source",
                "drive_path": relative.as_posix(),
                "drive_folder_id": S05_SOURCE_GROUP,
                "drive_id": row["drive_id"] or None,
                "sha256": row["sha256"],
                "bytes": int(row["bytes"]),
                "derived_path": (TRIPO / f"s05_{name}.glb").as_posix(),
            })

    v2_state = json.loads(TRIPO_V2_STATE.read_text(encoding="utf-8"))
    for asset_id, entry in sorted(v2_state["assets"].items()):
        if entry.get("status") != "done":
            continue
        rel_path = Path(entry["output_path"])
        if TRIPO.parent / "tripo_v2" not in rel_path.parents or ".." in rel_path.parts:
            raise ValueError(f"OP 用 Tripo v2 の配置先が不正: {rel_path}")
        sha = entry.get("sha256", "")
        if not re.fullmatch("[0-9a-f]{64}", sha):
            raise ValueError(f"tripo_v2 の SHA-256 が不正です: {asset_id}")
        rec = {
            "path": rel_path.as_posix(),
            "storage": "drive",
            "sha256": sha,
            "drive_id": entry.get("drive_id") or None,
            "drive_folder_id": entry.get("drive_folder_id") or v2_state.get("drive_folder_id"),
            "bytes": int(entry["bytes"]),
        }
        steps = entry.get("steps", {})
        final_model_id = (
            steps.get("rig", {}).get("model_id")
            or steps.get("pbr", {}).get("model_id")
            or steps.get("texture", {}).get("model_id")
            or steps.get("mesh", {}).get("model_id")
        )
        if final_model_id:
            rec["tripo_model_id"] = final_model_id
        if steps.get("export", {}).get("task_id"):
            rec["tripo_task_id"] = steps["export"]["task_id"]
        groups[group(rel_path)].append(rec)

    names = defaultdict(int)
    for records in groups.values():
        for record in records:
            path = Path(record["path"])
            if record["storage"] in {"drive", "drive_source"}:
                if not record.get("drive_id"):
                    raise ValueError(f"Drive ID が未登録: {path}。差し替え時も --drive-ids で指定してください")
                parent = record["drive_folder_id"] if record["storage"] == "drive" else None
                record["bytes"] = drive_size(inventory, record["drive_id"], path, record.get("bytes"), parent)
            names[path.name] += 1
    images, by_model = references(names)
    paths = {item["path"] for records in groups.values() for item in records}
    bind_gallery(images, paths, v2_state["assets"], gallery_sources())
    for records in groups.values():
        for record in records:
            if Path(record["path"]).name in by_model:
                record["reference_images"] = by_model[Path(record["path"]).name]

    return groups, images, material_index(git_files, inventory)


def render(scope, groups, images, pending=()):
    """台帳は完全パス、OP の既存画像対応表だけは一意なファイル名を使う。"""
    op = scope == "op"
    target = CATALOG if op else GAME_MODELS_YAML
    paths = {entry["path"] for records in groups.values() for entry in records}
    name_counts = defaultdict(int)
    for path in paths:
        name_counts[Path(path).name] += 1
    label = "OP" if op else "ゲーム"
    lines = [f"# {label}の3Dモデル台帳。再生成は python3 tools/model_catalog.py --scope {scope}"]
    if op:
        lines.extend([
            "# Drive直下のID更新は --drive-ids にファイル名 → ID の JSON を指定する。",
            "# drive_id: null は Git または ZIP から取得する素材。",
            "# path はリポジトリ相対。Scene 5 の FBX 原本は Colab の同期先を記載。",
            "# 出典は docs/opening-previs/render-inputs.md。",
            "# トップレベルは用途、その下はカテゴリ、各リスト項目は個体ファイル。",
            "# reference_images は生成用・比較用の画像。models は生成先、reuse_path は既存品の流用先。",
            "# 対応表は docs/opening-previs/tripo-refs/ の references.tsv、v2/reuse.tsv。storyboard_v5 は制作表のコマ番号。",
        ])
        help_links = "[再利用ガイド](../reuse.md) ／ [参照画像](#参照画像)"
    else:
        lines.extend(["# title は既存のタイトル素材、game は Tripo の原本・編集版・採用 GLB。",
                      "# 生成中の記録は tripo.json を参照。参照画像とモデルの対応には完全な相対パスを使う。"])
        help_links = "[登録と復元](README.md) ／ [Tripo の制作状況](#tripo-の制作状況)"
    index = [f"# {label}の3Dモデル一覧", "",
             f"[用途別の入口](../models.md) ／ [YAML 台帳](models.yaml) ／ {help_links}", "",
             "<!-- tools/model_catalog.py から生成 -->", ""]
    if not op:
        index.extend(["## Tripo の制作状況", ""])
        if pending:
            index.extend(["| 制作 ID | 分類 | 状態 | タスク ID |", "| --- | --- | --- | --- |"])
            for item in pending:
                index.append(f"| `{item['asset_id']}` | {LABELS[item['category']]} | {item['status']} | "
                             f"{item.get('tripo_task_id', '—')} |")
        else:
            index.append("ゲーム用 Tripo モデルは未登録。タイトル用の素材は下記に収録。")
        index.append("")
    if len(paths) != sum(map(len, groups.values())):
        raise ValueError("モデルのパスが重複しています")
    previous = None
    urls = {}
    for (use, category), records in sorted(groups.items()):
        if use != previous:
            lines.append(f"{use}:")
            previous = use
            index.extend([f"## {LABELS[use]}", ""])
        lines.append(f"  {category}:")
        index.extend([f"### {LABELS[category]}（{len(records)}件）", "",
                      "| ファイル | 保管先 | 加工後 |", "| --- | --- | --- |"])
        for record in sorted(records, key=lambda item: item["path"]):
            path = Path(record["path"])
            derived = record.get("derived_path")
            if derived and derived not in paths:
                raise ValueError(f"加工後のモデルが未登録: {derived}")
            location = {"git": "Git", "drive": "Drive", "drive_source": "Drive 原本",
                        "archive": "ZIP（復元手順）"}[record["storage"]]
            name = record.get("drive_path", path.name)
            if record["storage"] == "git":
                url = f"../../../{path}"
            elif record["storage"] == "archive":
                if path.name in OP_ARCHIVE and path.name.startswith("voyage_p13_"):
                    location = "本人用の原本（復元手順）"
                anchor = "現行版からの編集と再撮影" if path.name in OP_ARCHIVE else "動画とモデルの保管先"
                url = f"../../opening-previs/render-inputs.md#{anchor}"
            elif record["drive_id"]:
                url = f"https://drive.google.com/file/d/{record['drive_id']}/view"
            else:
                raise ValueError(f"Drive ID が未登録: {name}。--drive-ids で指定してください")
            urls[record["path"]] = url
            derivative = Path(derived).name if derived else "—"
            if "asset_id" in record:
                name = f"{record['asset_id']} / {name}"
                location += " " + {"source": "原本", "edit": "編集版", "runtime": "実装版"}[record["role"]]
            index.append(f"| [{name}]({url}) | {location} | {derivative} |")
            for key, value in record.items():
                prefix = "    - " if key == "path" else "      "
                lines.append(f"{prefix}{key}: {json.dumps(value, ensure_ascii=False)}")
        index.append("")
    if images:
        lines.append("reference_images:")
    index.extend(["## 参照画像", ""])
    if op:
        index.extend([f"生成・比較用の画像は{len(images)}パス、SHA-256 で区別すると{len({i['sha256'] for i in images})}種類。"
                      "[画像の使い分け](../../opening-previs/tripo-refs/README.md)を参照。"
                      "コマは絵コンテ v5 の制作計画。流用は画像から新規生成していない。", ""])
    elif not images:
        index.extend(["参照画像は未登録。", ""])
    if images:
        index.extend([f"| 画像 | {'コマ' if op else '制作 ID'} | 内容 | 生成先・流用先 |",
                      "| --- | --- | --- | --- |"])
    image_targets = ({Path(p).name: url for p, url in urls.items() if name_counts[Path(p).name] == 1}
                     if op else urls)
    for item in images:
        models = "、".join(f"[{Path(n).name}]({image_targets[n]})" for n in item["models"]) or "—"
        if "reuse_path" in item:
            p = item["reuse_path"]
            models = f"流用 [{Path(p).name}]({urls[p]})。{item['reuse_note']}"
        key_column = "・".join(item.get("storyboard_v5", [])) or item.get("asset_id", "—")
        link = (f"../../../{item['image']}" if op
                else f"https://drive.google.com/file/d/{item['drive_id']}/view")
        index.append(f"| [{Path(item['image']).name}]({link}) | {key_column} | {item['note']} | {models} |")
        for key, value in item.items():
            prefix = "  - " if key == "image" else "    "
            lines.append(f"{prefix}{key}: {json.dumps(value, ensure_ascii=False)}")
    return {target: "\n".join(lines) + "\n", target.with_suffix(".md"): "\n".join(index).rstrip() + "\n"}


def outputs_for(scope, drive_ids=None):
    """指定した領域の入力だけを読み、書込み前に出力を確定する。"""
    if scope not in {"op", "game", "all"}:
        raise ValueError(f"不明な用途: {scope}")
    if drive_ids is not None and scope != "op":
        raise ValueError("--drive-ids は --scope op で指定してください")
    tracked = {Path(name) for name in subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=ROOT
    ).decode().split("\0") if name}
    model_files = {p for p in tracked if p.suffix.lower() in MODEL_EXTENSIONS}
    if any(p.parts[0] == ".game-models" for p in tracked):
        raise ValueError("ゲーム用の非公開原本を Git に登録しないでください")
    if scope == "all":
        unknown = [p for p in model_files if p.parts[0] != "assets" and TRIPO.parent not in p.parents]
        if unknown:
            raise ValueError(f"用途が不明なモデル: {sorted(unknown)}")
    outputs = {}
    if scope in {"op", "all"}:
        ids = saved_drive_ids()
        if drive_ids is not None:
            ids.update(drive_ids)
        groups, images, materials = op_models(tracked, ids)
        outputs.update(render("op", groups, images))
        outputs[MATERIALS] = materials
    if scope in {"game", "all"}:
        if __package__:
            from .game_models import collect
        else:
            from game_models import collect
        files = {p for p in model_files if p.parts[0] == "assets"}
        outputs.update(render("game", *collect(ROOT, files, file_digest, NASA_ASSETS)))
    return outputs


def check_local(scope="op"):
    """制作機で全実体を照合。未復元ファイルと異なる版を区別して返す。"""
    rows = []
    if scope in {"op", "all"}:
        rows.extend(parse_models_yaml())
        with MATERIALS.open(encoding="utf-8", newline="") as file:
            rows.extend(csv.DictReader(file, delimiter="\t"))
    if scope in {"game", "all"}:
        rows.extend(parse_models_yaml(GAME_MODELS_YAML))
    seen = set()
    errors = []
    for item in rows:
        path = Path(item.get("image") or item["path"])
        if item.get("storage") == "drive_source":
            path = TRIPO.parent / "apollo" / apollo_path(Path(item.get("drive_path") or path))
        if path.is_absolute() or ".." in path.parts or path in seen:
            raise ValueError(f"配置先が不正または重複しています: {path}")
        seen.add(path)
        src = ROOT.resolve() / path
        if src.resolve() != src:
            errors.append(f"配置先にリンクが含まれます: {path}")
        elif not src.is_file():
            errors.append(f"未復元: {path}")
        elif (("bytes" in item and src.stat().st_size != int(item["bytes"]))
              or file_digest(src) != item["sha256"]):
            errors.append(f"容量または SHA-256 不一致: {path}")
    print(f"制作機 {len(seen)}件のうち {len(seen) - len(errors)}件一致")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", choices=["op", "game"], help="生成対象。検査で省略すると両方を照合")
    parser.add_argument("--check", action="store_true", help="生成結果と既存の台帳を照合")
    parser.add_argument("--check-local", action="store_true", help="台帳と復元済みの原本、参照画像、制作素材を照合")
    parser.add_argument("--drive-ids", type=Path, help="OP 用のファイル名 → Drive ID の JSON")
    args = parser.parse_args()
    verify = args.check or args.check_local
    if not verify and not args.scope:
        parser.error("生成する台帳を --scope game または --scope op で指定してください")
    scope = args.scope or "all"
    try:
        overrides = json.loads(args.drive_ids.read_text(encoding="utf-8")) if args.drive_ids else None
        outputs = outputs_for(scope, overrides)
        for path, output in outputs.items():
            if path.is_file() and path.read_bytes() == output.encode("utf-8"):
                continue
            if verify:
                parser.exit(1, f"{path.relative_to(ROOT)} が入力と一致しません。対象の台帳を再生成してください。\n")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(output, encoding="utf-8")
        for path, label in [(CATALOG, "OP"), (GAME_MODELS_YAML, "ゲーム")]:
            if path in outputs:
                rows = parse_models_yaml(path)
                models = sum("path" in row for row in rows)
                print(f"{label}の3Dモデル {models}件、参照画像 {len(rows)-models}件")
        if MATERIALS in outputs:
            print(f"OP の制作素材 {len(outputs[MATERIALS].splitlines()) - 1}件")
        if args.check_local:
            errors = check_local(scope)
            if errors:
                parser.exit(1, "\n".join(errors) + "\n")
    except (ValueError, OSError) as error:
        parser.exit(1, f"台帳を確認してください。{error}\n")


if __name__ == "__main__":
    main()
