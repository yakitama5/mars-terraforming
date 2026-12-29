"""ゲームの Tripo 制作記録と Flutter 用 GLB を結び、撮影用の入力とは分離する。"""

import base64
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote_to_bytes

MANIFEST = Path("docs/assets/game/tripo.json")
TITLE = Path("assets/title/spacecraft")
RUNTIME = Path("assets/game/models")
PRIVATE = Path(".game-models")
CATEGORIES = {"buildings", "vehicles", "props", "characters", "environments",
              "spacecraft", "celestial_bodies", "other"}
STATUS = {"planned": "計画中", "generating": "生成中", "ready": "原本保存済み", "adopted": "実装版あり"}
ROLES = {"source": {".fbx", ".glb"}, "edit": {".blend"}, "image": {".png", ".jpg", ".jpeg", ".webp"}}
TOKEN = re.compile(r"[a-zA-Z0-9_-]+")


def unique_fields(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f"Tripo の JSON で同じ項目が重複しています: {key}")
        data[key] = value
    return data


def embedded_images(document, data, end):
    """実装版の画像を data URI または GLB のバッファから読む。"""
    def decode(uri):
        mime, separator, payload = uri.partition(",")
        if not separator:
            raise ValueError("GLB の data URI が不正です")
        return (base64.b64decode(payload, validate=True) if mime.endswith(";base64")
                else unquote_to_bytes(payload))

    for image in document.get("images", []):
        if "uri" in image:
            yield decode(image["uri"])
            continue
        try:
            view = document["bufferViews"][image["bufferView"]]
            buffer = document["buffers"][view["buffer"]]
            start, size = view.get("byteOffset", 0), view["byteLength"]
            if "uri" in buffer:
                blob = decode(buffer["uri"])
            elif view["buffer"] == 0 and data[end+4:end+8] == b"BIN\0":
                length = int.from_bytes(data[end:end+4], "little")
                blob = memoryview(data)[end+8:end+8+length]
            else:
                raise ValueError("GLB に画像のバッファがありません")
            if start < 0 or size <= 0 or start + size > len(blob):
                raise ValueError("GLB の画像範囲が不正です")
            yield blob[start:start+size]
        except (KeyError, IndexError, TypeError) as exc:
            raise ValueError("GLB の画像参照が不正です") from exc


def check_game_data(name, data):
    """配布前とゲーム台帳生成時に、GLB の JSON 部分も含めて外部依存と私的パスを検査する。"""
    images = set()
    if name.endswith(".glb"):
        size = int.from_bytes(data[12:16], "little")
        if (data[:8] != b"glTF\x02\x00\x00\x00" or int.from_bytes(data[8:12], "little") != len(data)
                or data[16:20] != b"JSON" or size == 0 or size + 20 > len(data)):
            raise ValueError(f"GLB 2.0 のヘッダ・長さが不正です: {name}")
        document = json.loads(data[20:20 + size], object_pairs_hook=unique_fields)
        if not isinstance(document, dict) or document.get("asset", {}).get("version") != "2.0":
            raise ValueError(f"GLB 2.0 のモデル情報がありません: {name}")
        for item in document.get("images", []) + document.get("buffers", []):
            if "uri" in item and not item["uri"].startswith("data:"):
                raise ValueError(f"外部ファイルを GLB に同梱してください: {name}")
        images = {hashlib.sha256(b).hexdigest() for b in embedded_images(document, data, 20 + size)}
        text = json.dumps(document, ensure_ascii=False)
    else:
        text = data.decode()
    if re.search(r"file://|/Users/|/home/|/private/|/tmp/|~/|\b[A-Za-z]:[\\/]|https?://[^\s\"<>)]*\?",
                 text, flags=re.I):
        raise ValueError(f"ゲーム資料に制作機固有のパスまたは一時 URL が含まれます: {name}")
    return images


def fields(row, required, optional=()):
    if not isinstance(row, dict) or not required <= row.keys() or row.keys() - required - set(optional):
        raise ValueError(f"ゲーム用 Tripo の項目が不正です。必須項目 {sorted(required)}")


def matches(value, pattern):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def private_file(file, role, item, seen):
    """Drive の原本を登録する。配置先は制作 ID と単一のファイル名から組み立てる。"""
    fields(file, {"file", "bytes", "sha256", "drive_id"})
    name, asset_id = file["file"], item["asset_id"]
    if (not matches(name, r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*")
            or Path(name).suffix.lower() not in ROLES[role]
            or type(file["bytes"]) is not int or file["bytes"] <= 0
            or not matches(file["sha256"], r"[0-9a-f]{64}")
            or not matches(file["drive_id"], TOKEN)
            or not matches(item.get("drive_folder_id"), TOKEN)):
        raise ValueError(f"{asset_id} の {role} の配置・取得 ID・サイズ・SHA-256 を確認してください")
    path = (PRIVATE / asset_id / name).as_posix()
    identifier = file["drive_id"]
    if path.casefold() in seen or identifier in seen:
        raise ValueError(f"{asset_id} の配置先・Drive ID が重複しています")
    seen.update((path.casefold(), identifier))
    key = "image" if role == "image" else "path"
    return {key: path, "storage": "drive", "sha256": file["sha256"], "drive_id": identifier,
            "bytes": file["bytes"], "drive_folder_id": item["drive_folder_id"], "asset_id": asset_id}


def validate(item, seen):
    fields(item, {"asset_id", "category", "status"},
           {"references", "drive_folder_id", "tripo_task_id", "tripo_model_id", "source", "edit", "runtime"})
    key, status = item["asset_id"], item["status"]
    if not matches(key, r"[a-z][a-z0-9_-]*") or key in seen:
        raise ValueError("ゲーム用の制作 ID が不正または重複しています")
    seen.add(key)
    if (not isinstance(status, str) or status not in STATUS or not isinstance(item["category"], str)
            or item["category"] not in CATEGORIES or not isinstance(item.get("references", []), list)):
        raise ValueError(f"{key} の制作状況・分類・参照画像を確認してください")
    for field in ("tripo_task_id", "tripo_model_id", "drive_folder_id"):
        if field in item and not matches(item[field], TOKEN):
            raise ValueError(f"{key} の {field} には ID だけを指定してください")
    if status == "generating" and not item.get("tripo_task_id"):
        raise ValueError(f"{key} の生成タスク ID が必要です")
    if (("source" in item) != (status in {"ready", "adopted"})
            or ("edit" in item and "source" not in item)
            or ("source" in item and "tripo_model_id" not in item)
            or ("runtime" in item) != (status == "adopted")
            or ("runtime" in item and item["runtime"] != (RUNTIME / f"{key}.glb").as_posix())):
        raise ValueError(f"{key} の状態、Tripo モデル ID、原本と実装版の対応が不正です")


def collect(root, files, digest, nasa_assets):
    """ゲーム用の Git 管理ファイルだけを受け取り、他方の台帳や棚卸しは参照しない。"""
    data = json.loads((root / MANIFEST).read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    fields(data, {"version", "models"})
    if type(data["version"]) is not int or data["version"] != 1 or not isinstance(data["models"], list):
        raise ValueError(f"{MANIFEST} の版または形式が不正です")
    groups = defaultdict(list)
    images, progress = [], []
    remaining = set(files)
    embedded = {}

    def git_model(path):
        src = root / path
        if path not in remaining or not src.is_file() or src.resolve() != src or not src.stat().st_size:
            raise ValueError(f"ゲーム用 GLB の配置・Git 登録を確認してください: {path}")
        embedded[path.as_posix()] = check_game_data(path.as_posix(), src.read_bytes())
        remaining.remove(path)
        return {"path": path.as_posix(), "storage": "git", "sha256": digest(src),
                "drive_id": None, "bytes": src.stat().st_size}

    for name, slug in sorted(nasa_assets.items()):
        record = git_model(TITLE / name)
        record.update(source_url=f"https://science.nasa.gov/3d-resources/{slug}/",
                      source_revision="11ebb4ee043715aefbba6aeec8a61746fad67fa7")
        category = "celestial_bodies" if name == "nasa_bennu.glb" else "spacecraft"
        groups["title", category].append(record)

    # 別の制作 ID のフォルダをファイル取得先として指す場合も、配列の順序によらず拒否する。
    ids, folder_ids = set(), set()
    for item in data["models"]:
        validate(item, ids)
        if "drive_folder_id" in item:
            folder_id = item["drive_folder_id"]
            if folder_id in folder_ids:
                raise ValueError("制作 ID ごとの Drive フォルダが重複しています")
            folder_ids.add(folder_id)
    seen_files = set(folder_ids)
    for item in data["models"]:
        key = item["asset_id"]
        progress.append({**item, "status": STATUS[item["status"]]})
        refs = [private_file(row, "image", item, seen_files) for row in item.get("references", [])]
        records = []
        for role in ("source", "edit"):
            if role in item:
                record = private_file(item[role], role, item, seen_files)
                record["role"] = role
                records.append(record)
        if "runtime" in item:
            records.append({**git_model(Path(item["runtime"])), "asset_id": key, "role": "runtime"})
        for index, record in enumerate(records):
            record["tripo_model_id"] = item["tripo_model_id"]
            if "tripo_task_id" in item:
                record["tripo_task_id"] = item["tripo_task_id"]
            if index:
                record["source_path"] = records[index - 1]["path"]
            if index + 1 < len(records):
                record["derived_path"] = records[index + 1]["path"]
            if refs:
                record["reference_images"] = [r["image"] for r in refs]
            groups["game", item["category"]].append(record)
        for row in refs:
            row.update(note=f"{key} の生成入力", models=[r["path"] for r in records])
            images.append(row)
    if remaining:
        raise ValueError(f"タイトル・ゲームの台帳に未登録のモデル: {sorted(remaining)}")
    # 別の制作 ID で取り違えた場合も、原本の単なる改名をゲーム向け書き出しとみなさない。
    models = [record for records in groups.values() for record in records]
    private = {r["sha256"] for r in models + images if r["storage"] == "drive"}
    for record in models:
        if record["storage"] == "git" and record["sha256"] in private:
            raise ValueError(f"非公開原本と同じファイルが Git に含まれています: {record['path']}")
    for path, hashes in embedded.items():
        if hashes & private:
            raise ValueError(f"非公開の参照画像が GLB に含まれています: {path}")
    return groups, images, progress
