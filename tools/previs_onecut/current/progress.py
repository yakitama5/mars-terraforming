"""長い撮影の中断に備える。採用元には触れず、同じ撮影指示にだけ再開を許可する。"""
from contextlib import contextmanager
import fcntl
import hashlib
import json
import platform
import re
import shutil
import subprocess
from pathlib import Path
import tempfile

from kit import require, sha

BASE = Path(__file__).resolve().parents[1]


def edition():
    """撮影中に現行の編集表が更新されても、既存のテイクを新しい版へ付け替えない。"""
    path = BASE/"assets/current/edit.json"
    require(path.resolve() == path and path.is_file(), "先に現行版の編集表を展開")
    return sha(path)


def programs(base):
    """台帳と再開判定で同じ範囲を照合する。旧章の起動スクリプトも必要。"""
    roots = [base/"current", *base.glob("retake_v[4-9]"), base/"v3", base/"v4", base/"verify"]
    paths = [p for p in base.iterdir() if p.is_file()]
    for root in roots:
        paths.extend(root.rglob("*"))
    for src in sorted(paths):
        if (src.suffix not in {".py", ".cpp", ".hpp", ".h", ".c", ".swift", ".sh", ".js", ".cjs", ".mjs"}
                or any(k.startswith(".") for k in src.relative_to(base).parts)):
            continue
        yield src


def scripts():
    """現行版の撮影コードが変わったときは、別のテイクを作る。"""
    digest = hashlib.sha256()
    for src in programs(BASE):
        digest.update(src.relative_to(BASE).as_posix().encode()+b"\0")
        digest.update(sha(src).encode())
    return digest.hexdigest()


def video_tools():
    return {name:subprocess.check_output([name, "-version"], text=True, stderr=subprocess.STDOUT)
            .splitlines()[0] for name in ("ffmpeg", "ffprobe")}


def development():
    """現像ラッパーの実際の Python と、編集側の実行環境を分けて記録。絶対パスは残さない。"""
    program = ["bash", "retake_v6/py.sh", "current/doctor.py", "--versions"]
    data = json.loads(subprocess.check_output(program, cwd=BASE, text=True))
    require(all(data.get(k) for k in ("python", "numpy", "opencv", "pillow", "video", "compiler", "graphics", "os")),
            "現像用の Python と映像ツールを確認")
    return dict(process=data, editor=video_tools(), python=platform.python_version())


def blender():
    """テイク途中で別の版を混ぜない。実行機のバージョンとビルドを計画に残す。"""
    exe = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
    info = subprocess.check_output([exe, "--version"], text=True, stderr=subprocess.PIPE)
    version = re.search(r"^Blender (\d+\.\d+\.\d+)",info,re.M)
    build = re.search(r"^\s*build hash: (\S+)",info,re.M)
    require(version and build, "Blender の実行版を確認")
    return dict(version=version[1], build=build[1])


@contextmanager
def session(dest, settings, resume):
    require(dest.resolve() == dest, dest)
    path = dest/"capture-plan.json"
    if dest.exists():
        require(resume and path.is_file() and not path.is_symlink(), f"撮影済みまたは出力先が別用途 {dest}")
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        # 初回の書込み中に止まっても、未完成の計画を本撮影先に残さない。
        with pending(dest) as work:
            work.mkdir()
            with (work/path.name).open("x", encoding="utf8") as stream:
                json.dump(settings, stream, indent=2)
                stream.write("\n")
    with path.open("r", encoding="utf8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
        require(json.load(lock) == settings, f"条件か撮影コードが異なるため再開できません {dest}")
        yield


@contextmanager
def pending(folder):
    """完了していないものは元のパスを占有しない。失敗した途中経過は確認のため残す。"""
    require(folder.resolve() == folder and not folder.exists(),folder)
    stage = Path(tempfile.mkdtemp(prefix="unfinished_"+folder.name+"_",dir=folder.parent))
    # カメラ票ではフォルダ名自体がテイクを識別する。最終要素だけは変えない。
    work = stage/folder.name
    try:
        yield work
        require(not folder.exists() and not folder.is_symlink(),folder)
        work.rename(folder)
        stage.rmdir()
    except BaseException:
        print(f"中断した工程を保持 {stage}",flush=True)
        raise


def seal(home):
    """検証済みの出力、カメラ票と、被覆率・深度などの受け渡しを照合対象にする。"""
    records = {}
    for path in sorted(home.rglob("*")):
        if path.is_file() and path.suffix in (".json", ".npz", ".npy", ".png", ".exr", ".log"):
            require(path.resolve() == path,path)
            records[path.relative_to(home).as_posix()] = sha(path)
    require("check.json" in records and "capture.log" in records,home)
    with (home/"sealed.txt").open("x", encoding="utf8") as stream:
        json.dump(records,stream,sort_keys=True)


def intact(home, g, width, samples, blend, reference, software):
    require(home.resolve() == home,home)
    record = home/"sealed.txt"
    require(record.is_file() and not record.is_symlink(),record)
    hashes = json.loads(record.read_text())
    require("check.json" in hashes and "capture.log" in hashes,record)
    for name, digest in hashes.items():
        target = home/name
        require(target.resolve() == target and home in target.parents and sha(target) == digest, target)
    row = json.loads((home/"check.json").read_text())
    require(row["G"] == g and row["samples"] == samples and row["fps"] == 30
            and row["resolution"] == [width,width*9//16] and row["sha256"] == blend
            and row["reference"] == reference and row["software"] == software
            and row["metal"] and row["oidn"] and row["frames"],home)
    for note in row["frames"]:
        require(hashes.get(note["file"]) == note["sha256"],home)
    return True
