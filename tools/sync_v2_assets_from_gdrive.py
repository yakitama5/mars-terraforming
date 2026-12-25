#!/usr/bin/env python3
"""ギャラリー全80件（done 70 FBX + reuse 10 GLB）のみを Google Drive から読み取り専用で復元する。

- 対象: dearmars_assets_master.csv の done/reuse。reuse の実体は collect_v2_gallery_models.REUSE。
- Drive File ID: docs/assets/models.yaml の path → drive_id（storage: drive）。
- 保存先は models.yaml の path（リポジトリ相対）。既存で SHA-256 一致ならスキップ（冪等）。
- gdrive CLI の `files download` のみ使用。書き込み・削除は行わない。
使い方: python3 tools/sync_v2_assets_from_gdrive.py [--dry-run]
"""
from __future__ import annotations

import csv
import hashlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collect_v2_gallery_models import ASSETS, MASTER, REUSE, ROOT  # noqa: E402

YAML = ROOT / "docs/assets/models.yaml"


def parse_yaml_entries() -> dict[str, dict[str, str]]:
    """models.yaml の `- path:` 項目を path をキーに簡易パースする（PyYAML 非依存）。"""
    out: dict[str, dict[str, str]] = {}
    cur = None
    for line in YAML.read_text(encoding="utf-8").splitlines():
        m = re.match(r'\s+- path: "(.*)"', line)
        if m:
            cur = out.setdefault(m.group(1), {})
            continue
        m = re.match(r'\s+(\w+): "?([^"]*)"?\s*$', line)
        if m and cur is not None:
            cur.setdefault(m.group(1), m.group(2))
    return out


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main() -> int:
    dry = "--dry-run" in sys.argv
    entries = parse_yaml_entries()
    targets: list[tuple[str, str]] = []  # (id, repo-relative path)
    for r in csv.DictReader(MASTER.open(encoding="utf-8", newline="")):
        rid, st = r["id"].strip(), r["status"].strip()
        if st == "done":
            cand = [p for p in entries if p.endswith(f"/{rid}.fbx") and "tripo_v2/" in p]
            targets.append((rid, cand[0] if cand else f"?{rid}.fbx"))
        elif st == "reuse":
            rel = REUSE.get(rid, (None,))[0]
            targets.append((rid, f"tools/previs_onecut/assets/{rel}" if rel else f"?{rid}"))
    ok = skip = 0
    unresolved: list[str] = []
    failed: list[str] = []
    for rid, rel in targets:
        e = entries.get(rel)
        if not e or e.get("storage") != "drive" or not e.get("drive_id") or e.get("drive_id") == "null":
            unresolved.append(f"{rid} -> {rel} (Drive ID なし)")
            continue
        dest = ROOT / rel
        if dest.exists() and (not e.get("sha256") or sha256(dest) == e["sha256"]):
            skip += 1
            continue
        if dry:
            print("要DL:", rid, rel, e["drive_id"])
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as td:
            r = subprocess.run(["gdrive", "files", "download", e["drive_id"], "--destination", td],
                               capture_output=True, text=True)
            got = list(Path(td).iterdir())
            if r.returncode or len(got) != 1:
                failed.append(f"{rid}: {r.stderr.strip()[:120]}")
                continue
            if e.get("sha256") and sha256(got[0]) != e["sha256"]:
                failed.append(f"{rid}: SHA-256 不一致")
                continue
            got[0].replace(dest)
        ok += 1
        print("DL:", rid, dest.name)
    print(f"対象{len(targets)}件 / ダウンロード{ok} / スキップ{skip} / 未解決{len(unresolved)} / 失敗{len(failed)}")
    for x in unresolved + failed:
        print("  ", x)
    return 1 if unresolved or failed else 0


if __name__ == "__main__":
    sys.exit(main())
