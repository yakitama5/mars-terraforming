"""Scene 5 の台帳、ローカル、Colab ZIP、Blender 読込記録を突き合わせる。"""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "tools/previs_onecut/assets/tripo_blender"


def verify(bundle: Path, report: Path) -> int:
    ledger = ROOT / "docs/opening-previs/tripo_blender.sha256"
    expected = {}
    for line in ledger.read_text().splitlines():
        digest, path = line.split(maxsplit=1)
        # 共通台帳には Scene 2 のマンモスや衛星画像も含まれる。
        asset = ROOT / path
        if ASSETS in asset.parents:
            expected[asset.relative_to(ASSETS).as_posix()] = digest
    actual = json.loads(report.read_text())["sha256"]
    if not actual:
        raise ValueError("実読込ログが空です")
    with zipfile.ZipFile(bundle) as archive:
        members = archive.namelist()
        if sorted(members) != sorted("tripo_blender/" + name for name in actual):
            raise ValueError("ZIP と Blender のファイル一覧が一致しません")
        for name, digest in actual.items():
            packed = archive.read("tripo_blender/" + name)
            if not (
                expected[name] == digest
                == hashlib.sha256((ASSETS / name).read_bytes()).hexdigest()
                == hashlib.sha256(packed).hexdigest()
            ):
                raise ValueError(f"SHA-256 不一致 {name}")
    return len(actual)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--bundle", type=Path, default=ROOT / ".previs_colab_dist/tripo_s05_launch_multicut.zip")
    args = parser.parse_args()
    print(f"{verify(args.bundle, args.report)} 件一致")
