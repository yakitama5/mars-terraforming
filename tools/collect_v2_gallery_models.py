#!/usr/bin/env python3
"""ギャラリー全80件（done 70 + reuse 10）の3Dモデルを1フォルダにシンボリックリンクで集約する。

出力先 tools/previs_onecut/assets/v2_gallery_models/ は Git 管理外。実行の度に作り直す。
元ファイルの移動・削除、Drive・Tripo へのアクセスは行わない。標準ライブラリのみ。
"""
from __future__ import annotations

import csv
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "tools/previs_onecut/assets"
MASTER = ASSETS / "manifests/dearmars_assets_master.csv"
V2 = ASSETS / "tripo_v2"
OUT = ASSETS / "v2_gallery_models"
BLENDER = ASSETS / "tripo_blender"

# reuse ID -> (既存実体の相対パス, 選定理由)
REUSE = {
    "p1_24_bankers_lamp": ("tripo_blender/prop_bankers_lamp.glb", "唯一の候補"),
    "p1_26_set_square": ("tripo_blender/prop_set_squares_4k.glb", "三角定規。4K版を優先"),
    "p1_27_brass_compass": ("tripo_blender/prop_drafting_compass_4k.glb", "4K版を優先（s04_drafting_compassは56KBの簡易形状）"),
    "p1_30_vintage_bookshelf": ("tripo_blender/prop_shelf_books_row_4k.glb", "書棚に最も近い4K版（本棚単体の実体は無く近似）"),
    "p1_31_stacked_books": ("tripo_blender/prop_workshop_books.glb", "積まれた書籍に最も近い"),
    "p2_16_chest_camera_tools": ("tripo_blender/s05_space_camera.glb", "カメラのみ近似（採取ツールは無し）。FBX原本はColab側でローカル無し"),
    "p4_01_woolly_mammoth": ("s02_mammoth/char_mammoth_s02_anatomical.glb", "Scene2の高解像度版を優先（char_mammoth.glbは13MBの旧版）"),
    "p4_02_hunter_a": ("tripo_blender/char_hunter_a.glb", "唯一の候補"),
    "p4_03_hunter_b": ("tripo_blender/char_hunter_b.glb", "本体（run_inplaceはアニメのみ）"),
    "p4_04_hunter_c": ("tripo_blender/char_hunter_c.glb", "唯一の候補"),
}


def fmt(n: int) -> str:
    return f"{n / 1e6:.1f}MB"


def main() -> int:
    rows = list(csv.DictReader(MASTER.open(encoding="utf-8", newline="")))
    if OUT.exists():
        for child in OUT.iterdir():  # リンクのみ。実体と `_` 始まりの作業フォルダには触れない
            if child.name.startswith('_'):
                continue
            if child.is_dir() and not child.is_symlink():
                shutil.rmtree(child)
            else:
                child.unlink()
    OUT.mkdir(parents=True, exist_ok=True)
    v2 = {p.stem: p for p in V2.rglob("*.fbx")}
    lines, missing, broken = [], [], []
    n = {"done": 0, "reuse": 0}
    for r in rows:
        rid, st = r["id"].strip(), r["status"].strip()
        note = ""
        if st == "done":
            src, name = v2.get(rid), f"{rid}.fbx"
        elif st == "reuse":
            rel, note = REUSE.get(rid, (None, ""))
            src = (ASSETS / rel) if rel else None
            name = f"{rid}__reuse__{src.name}" if src else ""
        else:
            src, name = None, ""
        if src is None or not src.exists():
            missing.append(f"{rid}({st})")
            lines.append(f"| {rid} | {st} | - | **未解決** | - | {note} |")
            continue
        link = OUT / name
        link.symlink_to(src.resolve())
        if not link.exists():
            broken.append(name)
        n[st] += 1
        lines.append(f"| {rid} | {st} | {name} | {src.resolve()} | {fmt(src.stat().st_size)} | {note} |")
    head = ["# v2 ギャラリー モデル一覧", "", "| ID | status | リンク名 | リンク先 | サイズ | 備考 |", "|---|---|---|---|---|---|"]
    (OUT / "README_INDEX.md").write_text("\n".join(head + lines) + "\n", encoding="utf-8")
    print(f"出力先: {OUT}\ndone {n['done']}件 / reuse {n['reuse']}件 / 未解決 {len(missing)}件 / リンク切れ {len(broken)}件")
    for m in missing:
        print("未解決:", m)
    return 1 if missing or broken else 0


if __name__ == "__main__":
    sys.exit(main())
