"""Web 試遊で使う Rive をビルド時に同梱し、実行時の CDN 参照をなくす。"""

import base64
import hashlib
import io
import json
import shutil
import tarfile
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
VENDORED = ROOT / "third_party/rive"
# rive_native の lib/src/wasm_version.dart と npm の dist.integrity を対で更新する。
VERSION = "44.0.0"
INTEGRITY = "hi8FaCl08+Qix2TxqyeUnzJOaE4ER9//itoQN4S0EsrxIaCNX58a7SPLqICmBXdOhfLQx5FQPNWUGmHjKo30rQ=="


def check_runtime_version():
    config = ROOT / ".dart_tool/package_config.json"
    packages = json.loads(config.read_text())["packages"]
    uri = next(p["rootUri"] for p in packages if p["name"] == "rive_native")
    native = Path(unquote(urlsplit(urljoin(config.as_uri(), uri)).path))
    if f"'{VERSION}'" not in (native / "lib/src/wasm_version.dart").read_text():
        raise SystemExit("rive_native に合わせて WASM の版と検証値を更新してください。")


def prepare():
    check_runtime_version()
    bundle = VENDORED / f"flutter-native-wasm-{VERSION}.tgz"
    data = bundle.read_bytes()
    if hashlib.sha512(data).digest() != base64.b64decode(INTEGRITY):
        raise SystemExit(f"WASM の検証に失敗しました。{bundle} を確認してください。")
    output = ROOT / "build/web/rive_native"
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for mode in ("wasm", "wasm_compatibility"):
            directory = output / mode
            directory.mkdir(exist_ok=True, parents=True)
            for filename in ("rive_native.js", "rive_native.wasm"):
                member = archive.getmember(f"package/{mode}/{filename}")
                if not member.isfile():
                    raise SystemExit(f"形式が異なります {member.name}")
                with archive.extractfile(member) as stream:
                    (directory / filename).write_bytes(stream.read())
    shutil.copyfile(VENDORED / "LICENSE", output / "LICENSE")
    print(f"Rive WASM {VERSION} を同梱しました。")


if __name__ == "__main__":
    prepare()
