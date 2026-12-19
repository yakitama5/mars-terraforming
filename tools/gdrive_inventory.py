#!/usr/bin/env python3
"""Read-only recursive Google Drive inventory using the `gdrive` CLI (v3).

Writes a JSON snapshot so tools/build_ref_gallery.py can run offline.
Only `gdrive files list` and `gdrive files info` are used (no writes/downloads).

Roots (folder IDs) default to:
  - DearMarsPrevis (the folder named in the task; currently only empty out_v4/cache)
  - 3Dモデル (21.App/Dear Mars/Assets/3Dモデル): where models.yaml's drive_folder_id live.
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
        if len(parts) < 5:
            continue
        items.append({"id": parts[0].strip(), "name": parts[1], "type": parts[2].strip()})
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
