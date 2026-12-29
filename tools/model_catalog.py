#!/usr/bin/env python3
"""3Dモデル台帳・画像対応・制作素材の索引を生成する。Python標準ライブラリのみを使用。"""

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
    from .existing_assets import INVENTORY_JSON, gallery_sources, parse_models_yaml
else:
    from existing_assets import INVENTORY_JSON, gallery_sources, parse_models_yaml

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/opening-previs"
CATALOG = ROOT / "docs/assets/models.yaml"
INDEX = CATALOG.with_suffix(".md")
MATERIALS = CATALOG.with_name("materials.tsv")
LABELS = {
    "opening": "OP", "title": "ゲームのタイトル", "characters": "人物",
    "cockpit": "船内", "environments": "地形・植生", "launch": "発射場",
    "prehistoric": "狩猟・古代", "spacecraft": "宇宙機・ロケット",
    "workshop": "工房", "celestial_bodies": "天体", "other": "その他", "models": "モデル",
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
    if path.parts[0] == "assets":
        return "title", "celestial_bodies" if name == "nasa_bennu" else "spacecraft"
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
    return "other", "models"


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
    with REFERENCES.open(encoding="utf-8", newline="") as tsv:
        for row in csv.DictReader(tsv, delimiter="\t"):
            image = row["image"]
            if image not in tracked:
                raise ValueError(f"参照画像が Git に未登録: {image}")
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
    prefix = REFERENCES.parent.relative_to(ROOT).as_posix() + "/"
    inputs = {p for p in tracked if p.startswith(prefix)
              and Path(p).suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
              and Path(p).name != "_contact_sheet.jpg"}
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


def catalog(drive_ids):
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
    git_files = {
        Path(name) for name in subprocess.check_output(
            ["git", "ls-files", "-z"], cwd=ROOT
        ).decode().split("\0") if name
    }
    tracked = {path for path in git_files if path.suffix.lower() in MODEL_EXTENSIONS}
    sources = provenance()
    converted = json.loads(
        (DOCS / "s05-tripo/models.json").read_text(encoding="utf-8")
    )
    for path in sorted(tracked | hashes.keys() | archived.keys()):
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
            if path.parent in DRIVE_FOLDERS:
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
        if path.parts[0] == "assets" and path.name in NASA_ASSETS:
            record["source_revision"] = "11ebb4ee043715aefbba6aeec8a61746fad67fa7"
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

    lines = [
        "# 3Dモデル台帳。再生成は python3 tools/model_catalog.py",
        "# Drive直下のID更新は --drive-ids にファイル名 → ID の JSON を指定する。",
        "# drive_id: null は Git または ZIP から取得する素材。",
        "# path はリポジトリ相対。Scene 5 の FBX 原本は Colab の同期先を記載。",
        "# 出典は docs/opening-previs/render-inputs.md と docs/game/title/title-spacecraft-assets.md。",
        "# トップレベルは用途、その下はカテゴリ、各リスト項目は個体ファイル。",
        "# reference_images は生成用・比較用の画像。models は生成先、reuse_path は既存品の流用先。",
        "# 対応表は docs/opening-previs/tripo-refs/ の references.tsv、v2/reuse.tsv。storyboard_v5 は制作表のコマ番号。",
    ]
    index = ["# 3Dモデル一覧", "", "[素材トップ](README.md) ／ [再利用ガイド](reuse.md) ／ [YAML 台帳](models.yaml) ／ [参照画像](#参照画像)", "",
             "ファイル名から Git・Drive の素材または ZIP の復元手順を参照できる。各分類の原本からは加工後のファイル名も確認できる。", "",
             "<!-- tools/model_catalog.py から生成 -->", ""]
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
                url = f"../../{path}"
            elif record["storage"] == "archive":
                url = "../opening-previs/render-inputs.md#動画とモデルの保管先"
            elif record["drive_id"]:
                url = f"https://drive.google.com/file/d/{record['drive_id']}/view"
            else:
                raise ValueError(f"Drive ID が未登録: {name}。--drive-ids で指定してください")
            urls[record["path"]] = url
            target = Path(derived).name if derived else "—"
            index.append(f"| [{name}]({url}) | {location} | {target} |")
            for key, value in record.items():
                prefix = "    - " if key == "path" else "      "
                lines.append(f"{prefix}{key}: {json.dumps(value, ensure_ascii=False)}")
        index.append("")
    lines.append("reference_images:")
    url_by_name = {Path(path).name: url for path, url in urls.items() if names[Path(path).name] == 1}
    index.extend(["## 参照画像", "",
                  f"生成・比較用の画像は{len(images)}パス、SHA-256 で区別すると{len({i['sha256'] for i in images})}種類。"
                  "[画像の使い分け](../opening-previs/tripo-refs/README.md)を参照。"
                  "コマは絵コンテ v5 の制作計画。流用は画像から新規生成していない。", "",
                  "| 画像 | コマ | 内容 | 生成先・流用先 |", "| --- | --- | --- | --- |"])
    for item in images:
        models = "、".join(f"[{n}]({url_by_name[n]})" for n in item["models"]) or "—"
        if "reuse_path" in item:
            p = item["reuse_path"]
            models = f"流用 [{Path(p).name}]({urls[p]})。{item['reuse_note']}"
        frames = "・".join(item.get("storyboard_v5", [])) or "—"
        index.append(f"| [{Path(item['image']).name}](../../{item['image']}) | {frames} | {item['note']} | {models} |")
        for key, value in item.items():
            prefix = "  - " if key == "image" else "    "
            lines.append(f"{prefix}{key}: {json.dumps(value, ensure_ascii=False)}")
    index.append("")
    return {CATALOG: "\n".join(lines) + "\n", INDEX: "\n".join(index),
            MATERIALS: material_index(git_files, inventory)}, len(paths)


def check_local():
    """制作機で全実体を照合。未復元ファイルと異なる版を区別して返す。"""
    rows = parse_models_yaml()
    with MATERIALS.open(encoding="utf-8", newline="") as file:
        rows.extend(csv.DictReader(file, delimiter="\t"))
    seen = set()
    errors = []
    for item in rows:
        path = Path(item.get("image") or item["path"])
        if item.get("storage") == "drive_source":
            path = TRIPO.parent / "apollo" / apollo_path(Path(item.get("drive_path") or path))
        if path.is_absolute() or ".." in path.parts or path in seen:
            raise ValueError(f"配置先が不正または重複しています: {path}")
        seen.add(path)
        src = ROOT / path
        if not src.is_file():
            errors.append(f"未復元: {path}")
        elif src.stat().st_size != int(item["bytes"]) or file_digest(src) != item["sha256"]:
            errors.append(f"容量または SHA-256 不一致: {path}")
    print(f"制作機 {len(seen)}件のうち {len(seen) - len(errors)}件一致")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="生成結果と既存の台帳を照合")
    parser.add_argument("--check-local", action="store_true", help="台帳と復元済みの原本、参照画像、制作素材を照合")
    parser.add_argument("--drive-ids", type=Path, help="Drive直下のファイル名 → ID のJSON")
    args = parser.parse_args()
    drive_ids = saved_drive_ids()
    if args.drive_ids:
        drive_ids.update(json.loads(args.drive_ids.read_text(encoding="utf-8")))
    outputs, count = catalog(drive_ids)
    for path, output in outputs.items():
        if args.check or args.check_local:
            if not path.exists() or path.read_text(encoding="utf-8") != output:
                parser.exit(1, f"{path.name} が入力と一致しません。再生成してください。\n")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(output, encoding="utf-8")
    print(f"3Dモデル {count}件、制作素材 {len(outputs[MATERIALS].splitlines()) - 1}件")
    if args.check_local:
        errors = check_local()
        if errors:
            parser.exit(1, "\n".join(errors) + "\n")


if __name__ == "__main__":
    main()
