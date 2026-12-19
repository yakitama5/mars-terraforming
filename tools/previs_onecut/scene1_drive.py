"""Scene 1 の入力を専用の RenderWork 以下に限定して配置する。"""
import json
from pathlib import Path
import subprocess
import tempfile

from scene1_colab import ARCHIVE, ARCHIVE_SHA, digest

PROJECT = "1wcVBO7zpYbBBph6-r3XJEdSvDTaFn-Sm"
OUT = Path(__file__).resolve().parent / "assets/v2_gallery_models/_pipeline_runs/scene01"
BUNDLE = OUT / "colab_bundle"


def drive(*args):
    return subprocess.check_output(["gdrive", "files", *args], text=True).strip()


def lookup(parent, name):
    query = f"'{parent}' in parents and name = '{name}' and trashed = false"
    rows = drive("list", "--query", query, "--skip-header", "--full-name").splitlines()
    if len(rows) > 1:
        raise RuntimeError(f"同名が複数あります {name}")
    return rows[0].split()[0] if rows else None


def folder(parent, name):
    fid = lookup(parent, name) or drive("mkdir", "--parent", parent, "--print-only-id", name)
    info = drive("info", fid)
    if "Mime: application/vnd.google-apps.folder" not in info or f"Parents: {parent}" not in info:
        raise RuntimeError(info)
    print(info, flush=True)
    return fid


def stage(parent, path, expected):
    if digest(path) != expected:
        raise ValueError(path)
    fid = lookup(parent, path.name)
    if not fid:
        fid = drive("upload", "--parent", parent, "--print-only-id", path)
    info = drive("info", fid, "--size-in-bytes")
    if f"Parents: {parent}" not in info or "shortcut" in info:
        raise RuntimeError(info)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        drive("download", "--destination", tmp, fid)
        if digest(Path(tmp)/path.name) != expected:
            raise RuntimeError(f"同名ファイルのSHA不一致。上書き中止 {path.name}")
    print(path.name, fid, expected, flush=True)
    return fid


def main():
    work = folder(PROJECT, "RenderWork")
    scene = folder(work, "scene01")
    frames = folder(scene, "frames")
    tar = stage(work, OUT/"colab_work"/ARCHIVE, ARCHIVE_SHA)
    blend = BUNDLE/"scene01.blend"
    sha = digest(blend)
    source = stage(scene, blend, sha)
    script = BUNDLE/"scene1_colab.py"
    stage(scene, script, digest(script))
    (OUT/"drive.json").write_text(json.dumps(dict(work=work, scene=scene, frames=frames,
        archive=tar, blend=source, sha256=sha), indent=2))


if __name__ == "__main__":
    main()
