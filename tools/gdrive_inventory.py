#!/usr/bin/env python3
"""gdrive CLI v3 で DearMarsPrevis と 3Dモデル のメタデータを読み取る。

files list と files info を使い、build_ref_gallery.py 用に照合時点の一覧を保存する。
作業機のキャッシュや Drive のファイルは変更しない。新規の項目は公開前に確認する。
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = REPO_ROOT / "tools/previs_onecut/assets/manifests/gdrive_dearmars_inventory.json"
FOLDER_MIME = "application/vnd.google-apps.folder"

# 本人用の書庫と現行版の04に置く追加原本。公開台帳に個別の格納先を取り込まない。
OP_ARCHIVE = {
    "voyage_carrack_hull_8k.fbx": 19_240_092,
    "voyage_occhiale_sleeve_8k.fbx": 14_976_396,
    "voyage_p13_astronomer_8k.fbx": 16_080_444,
    "voyage_p13_astronomer_8k_rigged.fbx": 3_967_868,
    "voyage_p13_navigator_8k.fbx": 15_590_076,
    "voyage_p13_navigator_8k_rigged.fbx": 3_951_548,
}

DEFAULT_ROOTS = {
    "DearMarsPrevis": "1s2ocPM3m1q9NbyztIRWlIBo_p6dIHdpV",
    "3Dモデル": "1vBDg0GYUITXYmk4-QuDY7UjTYCHV5YG6",
}
ROOT_PATHS = {
    "DearMarsPrevis": "DearMarsPrevis",
    "3Dモデル": "21.App/Dear Mars/Assets/3Dモデル",
}


def run(args: list[str]) -> str:
    res = subprocess.run(["gdrive", *args], capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"gdrive {' '.join(args)}: {res.stderr.strip()}")
    return res.stdout


def list_children(folder_id: str) -> list[dict[str, str]]:
    out = run(["files", "list", "--parent", folder_id, "--max", "1000",
               "--full-name", "--skip-header", "--field-separator", "|"])
    items = []
    for line in out.splitlines():
        parts = line.split("|")
        if len(parts) != 5:
            raise ValueError("Drive 一覧の列が不正です。既存の棚卸し結果を保持します")
        items.append({"id": parts[0].strip(), "name": parts[1], "type": parts[2].strip()})
    if len(items) >= 1000:
        raise ValueError("Drive 一覧が上限に達しました。全件確認できるまで更新しません")
    return items


def file_info(file_id: str) -> dict[str, str]:
    out = run(["files", "info", "--size-in-bytes", file_id])
    info: dict[str, str] = {}
    for line in out.splitlines():
        if ": " in line:
            k, v = line.split(": ", 1)
            info[k.strip()] = v.strip()
    return info


def walk(folder_id: str, rel: str, acc: list[dict]) -> None:
    for it in list_children(folder_id):
        if it["name"] in OP_ARCHIVE:
            continue
        path = f"{rel}/{it['name']}" if rel else it["name"]
        is_folder = it["type"] == "folder"
        acc.append({"id": it["id"], "name": it["name"], "rel_path": path,
                    "is_folder": is_folder, "parent_id": folder_id})
        if is_folder:
            walk(it["id"], path, acc)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    roots_out = {}
    for name, rid in DEFAULT_ROOTS.items():
        acc: list[dict] = []
        walk(rid, "", acc)
        roots_out[name] = {"root_id": rid, "root_path": ROOT_PATHS[name], "entries": acc}
        print(f"{name}: {len(acc)} entries", file=sys.stderr)

    # fill in bytes/mtime/url for every entry
    all_entries = [e for r in roots_out.values() for e in r["entries"]]
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        infos = list(ex.map(lambda e: file_info(e["id"]), all_entries))
    for e, info in zip(all_entries, infos):
        mime = info.get("Mime", "")
        e["mime"] = mime
        e["ext"] = "" if e["is_folder"] or "." not in e["name"] else e["name"].rsplit(".", 1)[-1].lower()
        size = info.get("Size", "")
        e["size_bytes"] = int(size) if size.isdigit() else None
        e["created"] = info.get("Created", "")
        e["modified"] = info.get("Modified", "")
        e["web_url"] = info.get("ViewUrl", "")

    snapshot = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "gdrive CLI v3 (read-only: files list / files info)",
        "roots": roots_out,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {args.output} ({len(all_entries)} entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
