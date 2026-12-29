#!/usr/bin/env python3
"""Tripo の原本を本人用 Drive に保管し、ゲームの制作記録と台帳を更新する。再実行しても重複しない。

.game-models/<asset_id>/tripo_meta.json に tripo_task_id と tripo_model_id が必要。
--generating は Drive に接続せず、発行済みのタスク ID だけを「生成中」として記録する。
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT / "tools")]
from check_budget import load_plan  # noqa: E402
from game_models import MANIFEST, PRIVATE, RUNTIME, unique_fields, validate  # noqa: E402

GDRIVE = "/opt/homebrew/bin/gdrive"
PARENT = "1FxukidQEuiYqq_ui-pk4vMdNL68pY5sk"
DRIVE_ID = re.compile(r"[a-zA-Z0-9_-]{15,}")


def gdrive(*args):
    result = subprocess.run([GDRIVE, *args], capture_output=True, text=True, timeout=600)
    text = result.stdout + result.stderr
    if "not signed in" in text or "needs authentication" in text or "No accounts found" in text:
        raise RuntimeError("gdrive が未ログインです。本人が gdrive にログインしてから再実行してください")
    if result.returncode:
        raise RuntimeError(f"gdrive {' '.join(args[:2])} が失敗しました: {text.strip()[:300]}")
    return result.stdout


def children(folder, name):
    """直下の同名項目を [(id, type)] で返す。"""
    out = gdrive("files", "list", "--parent", folder, "--max", "1000", "--full-name",
                 "--skip-header", "--field-separator", "|")
    rows = [line.split("|") for line in out.splitlines() if line.strip()]
    if any(len(row) < 3 or not DRIVE_ID.fullmatch(row[0].strip()) for row in rows):
        raise RuntimeError("gdrive files list の出力形式が想定と異なります")
    return [(row[0].strip(), row[2].strip()) for row in rows if row[1].strip() == name]


def single(folder, name, folder_type):
    found = children(folder, name)
    if len(found) > 1 or any((kind == "folder") != folder_type for _, kind in found):
        raise RuntimeError(f"Drive に同名の項目が重複しています: {name}")
    return found[0][0] if found else None


def created_id(output):
    value = output.strip()
    if not DRIVE_ID.fullmatch(value):
        raise RuntimeError("gdrive が作成した項目の ID を確認できません")
    return value


def assert_private(identifier):
    """所有者以外の権限があれば止める。共有設定はこのスクリプトから変更しない。"""
    out = gdrive("permissions", "list", "--skip-header", "--field-separator", "|", identifier)
    rows = [[cell.strip().lower() for cell in line.split("|")] for line in out.splitlines() if line.strip()]
    if not rows:
        raise RuntimeError(f"権限を確認できません: {identifier}")
    if any("anyone" in row or "domain" in row or "owner" not in row for row in rows):
        raise RuntimeError(f"本人以外に共有されています。Drive で確認してください: {identifier}")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def store(key, source):
    """原本を保管し、取得し直したファイルの SHA-256 が一致した ID だけを返す。"""
    folder = single(PARENT, key, True) or created_id(
        gdrive("files", "mkdir", "--parent", PARENT, "--print-only-id", key))
    assert_private(folder)
    file_id = single(folder, source.name, False) or created_id(
        gdrive("files", "upload", "--parent", folder, "--print-only-id", str(source)))
    assert_private(file_id)
    with tempfile.TemporaryDirectory() as temp:
        gdrive("files", "download", "--destination", temp, file_id)
        copy = Path(temp) / source.name
        if not copy.is_file() or digest(copy) != digest(source):
            raise RuntimeError(f"{key}: Drive の {source.name} が手元の原本と一致しません。上書きせず停止します")
    return folder, file_id


def entry_for(spec, generating):
    key = spec["asset_id"]
    work = ROOT / PRIVATE / key
    meta = json.loads((work / "tripo_meta.json").read_text(encoding="utf-8"))
    entry = {"asset_id": key, "category": spec["category"],
             "status": "generating", "tripo_task_id": meta["tripo_task_id"]}
    if generating:
        return entry
    source, runtime = work / "source.glb", ROOT / RUNTIME / f"{key}.glb"
    if not source.is_file():
        raise RuntimeError(f"{key}: 原本がありません")
    if runtime.is_file() and digest(runtime) == digest(source):
        raise RuntimeError(f"{key}: 公開用 GLB が原本と同じです")
    folder, file_id = store(key, source)
    entry.update(status="ready", tripo_model_id=meta["tripo_model_id"], drive_folder_id=folder, source={
        "file": source.name, "drive_id": file_id, "bytes": source.stat().st_size, "sha256": digest(source)})
    if runtime.is_file():
        entry.update(status="adopted", runtime=(RUNTIME / runtime.name).as_posix())
    return entry


def save(entry):
    """1件ごとに書き込み、途中で止まっても完了分を失わない。"""
    path = ROOT / MANIFEST
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    old = next((m for m in data["models"] if m["asset_id"] == entry["asset_id"]), {})
    if entry["status"] == "generating" and old.get("status") in {"ready", "adopted"}:
        raise RuntimeError(f"{entry['asset_id']}: 保管済みの記録を生成中へ戻しません")
    entry = {**{k: old[k] for k in ("references", "edit") if k in old}, **entry}
    validate(entry, set())
    data["models"] = sorted([m for m in data["models"] if m["asset_id"] != entry["asset_id"]] + [entry],
                            key=lambda m: m["asset_id"])
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def update_catalog():
    models = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))["models"]
    runtimes = [m["runtime"] for m in models if "runtime" in m]
    if runtimes:
        # 台帳は Git に登録されたファイルを数えるため、採用した GLB だけを追加する。
        subprocess.run(["git", "add", "--", *runtimes], cwd=ROOT, check=True)
    for extra in ([], ["--check"]):
        subprocess.run([sys.executable, "-B", "tools/model_catalog.py", "--scope", "game", *extra],
                       cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--asset", action="append", help="制作 ID。複数回指定できる")
    target.add_argument("--all-ready", action="store_true", help="tripo_meta.json がある全モデル")
    parser.add_argument("--generating", action="store_true", help="タスク ID だけを記録し、Drive に接続しない")
    parser.add_argument("--update-catalog", action="store_true", help="台帳を再生成して照合")
    args = parser.parse_args()
    plan = load_plan()
    keys = args.asset or [k for k in plan if (ROOT / PRIVATE / k / "tripo_meta.json").is_file()]
    if not keys:
        parser.error("対象の tripo_meta.json がありません")
    try:
        for key in keys:
            if key not in plan:
                raise RuntimeError(f"{key}: catalog_plan.json にありません")
            entry = entry_for(plan[key], args.generating)
            save(entry)
            print(json.dumps(entry, ensure_ascii=False))
        if args.update_catalog:
            update_catalog()
    except (RuntimeError, ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"登録を中止しました。{error}\n")


if __name__ == "__main__":
    main()
