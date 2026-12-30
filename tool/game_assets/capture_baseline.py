#!/usr/bin/env python3
"""現行の軽量 GLB の計測値を保存する。モデルを作り直す前に1回だけ実行し、前後比較の基準にする。"""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_budget import RUNTIME, inspect_glb, load_plan, split_glb  # noqa: E402

OUTPUT = Path(__file__).resolve().parent / "baseline_metrics.json"


def scene_sizes(checkout):
    """変換結果のうち、変換元が現行 GLB と同じバイト列のものだけを採る。"""
    generated = checkout / "flutter_scene_generated"
    entries = json.loads((generated / "manifest.json").read_text(encoding="utf-8"))["entries"]
    sizes = {}
    for entry in entries:
        source = Path(entry.get("source", ""))
        local, remote = ROOT / source, checkout / source
        if source.parent == RUNTIME.relative_to(ROOT) and local.is_file() and remote.is_file() \
                and local.read_bytes() == remote.read_bytes():
            sizes[source.stem] = (generated / entry["file"]).stat().st_size
    return sizes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene-checkout", type=Path, default=ROOT, help="変換済みの作業ツリー（読み取りのみ）")
    parser.add_argument("--force", action="store_true", help="保存済みの基準を置き換える")
    args = parser.parse_args()
    if OUTPUT.exists() and not args.force:
        parser.error("基準は保存済みです。作り直した後の値で上書きしないため停止します")
    scenes, plan, models = scene_sizes(args.scene_checkout), load_plan(), []
    for key, spec in plan.items():
        data = (RUNTIME / f"{key}.glb").read_bytes()
        info, document = inspect_glb(data), split_glb(data)[0]
        materials = document.get("materials", [])
        normal = any("normalTexture" in m for m in materials)
        orm = any("metallicRoughnessTexture" in m.get("pbrMetallicRoughness", {}) for m in materials)
        models.append({
            "asset_id": key, "category": spec["category"], "tier": spec["tier"],
            "tris": info["tris"], "verts": info["verts"], "images": info["images"],
            "tex_size": info["images"][0][0] if info["images"] else 0, "glb_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(), "has_normal": normal, "has_orm": orm,
            "pbr": normal and orm, "fsceneb_bytes": scenes.get(key)})
    totals = {k: sum(m[k] or 0 for m in models) for k in ("tris", "verts", "glb_bytes", "fsceneb_bytes")}
    totals.update(models=len(models), pbr=sum(m["pbr"] for m in models),
                  fsceneb_measured=sum(m["fsceneb_bytes"] is not None for m in models))
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, check=True, capture_output=True,
                            text=True).stdout.strip()
    OUTPUT.write_text(json.dumps({"version": 1, "commit": commit, "totals": totals, "models": models},
                                 ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(totals))


if __name__ == "__main__":
    main()
