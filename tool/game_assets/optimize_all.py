#!/usr/bin/env python3
"""計画の全モデルを、複数の Blender に分けて加工する。1点でも失敗すれば終了コード1で、失敗した ID を示す。

python3 -B tool/game_assets/optimize_all.py --fallback-source-dir <原本の置き場>
"""

import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_budget import load_plan  # noqa: E402

BLENDER = os.environ.get("BLENDER", "/opt/homebrew/bin/blender")


def run(keys, threads, options):
    command = [BLENDER, "--background", "--factory-startup", "--threads", str(threads), "--python",
               str(ROOT / "tool/game_assets/optimize_glb.py"), "--"]
    for key in keys:
        command += ["--asset", key]
    process = subprocess.run(command + options, cwd=ROOT, capture_output=True, text=True)
    results = [json.loads(line[7:]) for line in process.stdout.splitlines() if line.startswith("RESULT ")]
    # 途中で異常終了した場合に、結果のない ID を成功と取り違えない。
    missing = set(keys) - {r["asset_id"] for r in results}
    tail = (process.stderr or process.stdout)[-300:]
    return results + [{"asset_id": k, "ok": False, "error": f"結果がありません: {tail}"} for k in sorted(missing)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset", action="append", help="制作 ID。省略時は計画の全モデル")
    parser.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 4) // 2), help="同時に動かす Blender の数")
    parser.add_argument("--report", type=Path, help="1点ごとの結果を JSON で保存")
    args, options = parser.parse_known_args()
    keys = args.asset or list(load_plan())
    threads = max(1, (os.cpu_count() or 4) // args.jobs)
    batches = [keys[i:i + 4] for i in range(0, len(keys), 4)]
    results = []
    with ThreadPoolExecutor(args.jobs) as pool:
        for batch in pool.map(lambda b: run(b, threads, options), batches):
            results += batch
            print(f"{len(results)}/{len(keys)}", flush=True)
    if args.report:
        args.report.write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    failed = [r for r in results if not r["ok"]]
    for r in failed:
        print(f"NG {r['asset_id']}: {r['error']}")
    print(f"完了 {len(results) - len(failed)} / {len(keys)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
