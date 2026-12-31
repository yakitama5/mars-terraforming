"""別の制作機で必要な実行環境を確認する。インストールやレンダリングはしない。"""
from importlib import metadata
from pathlib import Path
import ctypes
import json
import platform
import re
import shutil
import subprocess
import sys

from kit import require
import progress

HERE = Path(__file__).resolve().parent
LIBRARIES = (
    "v6_retake_assets/atmosphere/clouds.dylib",
    "v6_retake_assets/atmosphere/room.dylib",
    "v6_retake_assets/rest81/surface.dylib",
    "v4_retake_assets/scene04/hand02/cover.dylib",
    "v4_retake_assets/scene04/hand02/surfaces.dylib",
)


def graphics():
    """機材の識別にはGPUの型名とコア数だけを使う。画面や製造番号は記録しない。"""
    raw = subprocess.check_output(["system_profiler", "SPDisplaysDataType", "-json", "-detailLevel", "mini"])
    cards = json.loads(raw)["SPDisplaysDataType"]
    names = sorted((str(c.get("sppci_model") or c.get("_name") or ""),str(c.get("sppci_cores", "")))
                   for c in cards)
    require(names and all(name for name, cores in names), "GPU の機種を判定できません")
    return [dict(name=name,cores=cores) for name,cores in names]


def versions():
    import cv2
    import numpy
    import PIL
    clang = subprocess.check_output(["clang++", "--version"], text=True).splitlines()[0]
    return dict(python=platform.python_version(), platform=platform.system()+" "+platform.machine(), os=platform.mac_ver()[0],
                numpy=numpy.__version__, opencv=cv2.__version__, pillow=PIL.__version__,
                compiler=clang, video=progress.video_tools(), graphics=graphics())


def environment():
    errors, warnings = [], []
    host = platform.system()+" "+platform.machine()
    info = dict(platform=host, python=platform.python_version(), errors=errors, warnings=warnings)
    info["macOS"] = platform.mac_ver()[0]
    if host != "Darwin arm64":
        errors.append("収録した旧章のライブラリと撮影器には Apple シリコンと Metal が必要です")
    elif not info["macOS"] or int(info["macOS"].split(".")[0]) < 26:
        errors.append("旧章のライブラリ5件は macOS 26.0 以上向けです")
    if host == "Darwin arm64":
        try:
            info["graphics"] = graphics()
        except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as e:
            errors.append("GPU の確認に失敗 "+str(e))
    if info["python"] != "3.14.10":
        warnings.append("現像用Pythonの検証版は 3.14.10")
    for line in (HERE/"requirements.txt").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        name, expected = line.split("==")
        try:
            info[name] = metadata.version(name)
            if info[name] != expected:
                warnings.append(f"{name} の検証版は {expected}")
        except metadata.PackageNotFoundError:
            errors.append("現像用ライブラリの不足 "+name)
    try:
        import cv2
        import numpy as np
        from PIL import Image
        frame = np.zeros((2,2,3), dtype="uint8")
        ok, code = cv2.imencode(".png", frame)
        require(ok and Image.fromarray(frame).size == (2,2) and
                np.array_equal(cv2.imdecode(code, cv2.IMREAD_COLOR), frame), "RGB原画の入出力")
    except (ImportError, OSError, ValueError, RuntimeError) as e:
        errors.append(str(e))
    try:
        info["blender"] = progress.blender()
        if info["blender"]["version"] != "5.3.1":
            errors.append("撮影には Blender 5.3.1 を使用")
        elif info["blender"]["build"] != "6dba84d904e6":
            warnings.append("撮影時と異なるBlenderビルド。別テイクで比較する")
    except (FileNotFoundError, subprocess.CalledProcessError, ValueError) as e:
        errors.append(str(e))
    def output(*args):
        return subprocess.check_output(args, stderr=subprocess.STDOUT, text=True)
    for name in ("ffmpeg", "ffprobe", "clang++"):
        try:
            first = output(name, "--version" if name == "clang++" else "-version").splitlines()[0]
            info[name] = first
            if name.startswith("ff") and "version 9.0.2 " not in first:
                warnings.append(name+" の検証版は 9.0.2。再圧縮結果と音の一致を確認する")
            if name == "ffmpeg":
                encoders = output(name,"-hide_banner","-encoders")
                for codec in ("libx264","aac","pcm_f32le"):
                    require(re.search(r"\b"+codec+r"\b", encoders), "エンコーダの不足 "+codec)
        except (FileNotFoundError, subprocess.CalledProcessError, ValueError) as e:
            errors.append(str(e))
    for name in LIBRARIES:
        path = HERE.parent/"assets"/name
        if not path.is_file() or path.resolve() != path:
            errors.append("撮影原本の不足 "+name)
        elif shutil.which("file") and "arm64" not in output("file","-b",str(path)):
            errors.append("旧章のライブラリの機種が一致しません "+name)
        elif host == "Darwin arm64":
            try:
                ctypes.CDLL(str(path))
            except OSError as e:
                errors.append(f"旧章のライブラリを開けません {name} {e}")
    for pattern in ("Supplemental/Georgia Italic.ttf", "*明朝*.ttc", "*角*W4.ttc", "Menlo.ttc"):
        if not next(Path("/System/Library/Fonts").glob(pattern), None):
            warnings.append("試写用の一覧画像を再作成する場合に必要なフォント "+pattern)
    return info


if __name__ == "__main__":
    if sys.argv[1:] == ["--versions"]:
        print(json.dumps(versions()))
        sys.exit(0)
    status = environment()
    print(json.dumps(status, ensure_ascii=False, indent=2))
    sys.exit(1 if status["errors"] else 0)
