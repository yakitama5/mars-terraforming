"""撮影用blendを自動実行なしで読み、別の制作機で切れる可能性がある参照を記録する。"""
import argparse
import json
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from kit import sha, checked_path, require
ROOT = HERE.parents[2]


def examine(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    sc = bpy.context.scene
    usage = []
    for group in ("images", "libraries", "fonts", "volumes", "cache_files", "movieclips", "sounds"):
        for asset in getattr(bpy.data, group):
            source = getattr(asset, "filepath", "")
            if group == "images" and asset.source in ("VIEWER", "GENERATED"):
                continue
            if not source or source == "<builtin>":
                continue
            packed = bool(getattr(asset, "packed_file", None) or getattr(asset, "packed_files", ()))
            where = Path(bpy.path.abspath(source, library=asset.library))
            local = where.resolve()
            link = "packed" if packed else "missing"
            if not packed and local.is_file():
                if ROOT in local.parents:
                    link = "local" if source.startswith("//") else "absolute"
                else:
                    link = "outside"
            usage.append(dict(type=group, name=asset.name, users=asset.users, link=link,
                              filename=where.name, destination=str(local.relative_to(ROOT))
                              if ROOT in local.parents else None))
    return dict(file=str(path.relative_to(ROOT)), sha256=sha(path), objects=len(bpy.data.objects),
                camera=sc.camera.name if sc.camera else None, frames=[sc.frame_start, sc.frame_end],
                width=sc.render.resolution_x, height=sc.render.resolution_y,
                fps=sc.render.fps / sc.render.fps_base, usage=usage)


def resources():
    """アセット名と上映で使う実ファイルの対応。選択するテクスチャも照合する。"""
    hand = ROOT / "tools/previs_onecut/assets/v4_retake_assets/scene04/hand02/original.json"
    photos = dict(json.loads(hand.read_text())["original"]["source"])
    photos["assets/cosmos/eso0932a_milky_way.jpg"] = (
        "60400c92c54b7c1bd12299c69e83b16e5b6256e7dabacc478c021758ecd28179")
    result = {}
    for relative, digest in photos.items():
        if not relative.lower().endswith(".jpg"):
            continue
        path = checked_path(ROOT, "tools/previs_onecut/" + relative)
        require(sha(path) == digest and path.name not in result, path)
        result[path.name] = path, digest
    require(len(result) == 5, "銀河1枚、工房4枚")
    return result


def bind(photos):
    report = {}
    for image in bpy.data.images:
        if image.source != "FILE" or not image.users or image.packed_file:
            continue
        key = Path(image.filepath).name
        require(key in photos, key)
        path, digest = photos[key]
        space = image.colorspace_settings.name
        image.filepath = str(path)
        image.reload()
        size = list(image.size)
        valid = size == [6000, 3000] if key == 'eso0932a_milky_way.jpg' else min(size) >= 4096
        require(valid and image.colorspace_settings.name == space, key)
        image.pack()
        image.filepath_raw = "//textures/" + key
        require(image.packed_file, key)
        report[key] = dict(size=size, space=space, sha256=digest)
    return report


def portable(folder, info, photos):
    """照合の対象となる撮影原板は残し、必要なものだけ複製してパックする。"""
    output = folder / Path(info["file"]).name
    require(not output.exists() and not output.is_symlink(), output)
    folders = {item["type"] for item in info["usage"] if item["users"] and item["link"] != "packed"}
    if not folders:
        return
    require(folders == {"images"}, folders)
    images = bind(photos)
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True, copy=True)
    after = examine(output)
    require(not any(i["users"] and i["link"] != "packed" for i in after["usage"]),
            f"セット外の参照 {output.name}")
    require(all(info[k] == after[k] for k in ("frames", "objects", "camera", "width", "height", "fps")),
            f"セットの不一致 {output.name}")
    for image in bpy.data.images:
        key = Path(image.filepath).name
        if image.users and key in images:
            expected = images[key]
            require(image.packed_file and list(image.size) == expected["size"] and
                    image.colorspace_settings.name == expected["space"], key)
    return dict(name=output.name, images=images, sha256=after["sha256"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("selection", type=Path, nargs="?", help="省略すると展開した旧章の編集用4セット")
    p.add_argument("dest", type=Path)
    p.add_argument("--portable", type=Path, help="原板を編集せず、画像を同梱した作業用の別コピーを作る")
    args = p.parse_args(sys.argv[sys.argv.index("--")+1:])
    require(not args.dest.exists(), args.dest)
    if args.selection:
        info = json.loads(args.selection.read_text())
        paths = sorted({row["file"] for b in info["bundles"] for row in b["entries"]
                        if row["file"].endswith(".blend")})
    else:
        paths = ["tools/previs_onecut/assets/v4_retake_assets/"+p for p in (
            "scene02/motion01/stage.blend", "scene03/motion01/land.blend",
            "scene04/hand02/animated.blend", "scene04/hand02/original.blend")]
    require(paths, "原板を指定")
    assets = []
    if args.portable:
        args.portable = args.portable.resolve()
        require(ROOT in args.portable.parents and not args.portable.exists(), args.portable)
        photos = resources()
    for name in paths:
        path = checked_path(ROOT, name)
        stat = examine(path)
        if args.portable:
            stat["packed_copy"] = portable(args.portable, stat, photos)
            if args.selection is None:
                require(stat["packed_copy"], name)
        assets.append(stat)
        todo = [u for u in stat["usage"] if u["users"] and u["link"] != "packed"]
        print("OPEN", name, stat["objects"], len(todo), flush=True)
    report = dict(version=bpy.app.version_string, files=assets)
    with args.dest.open("x") as out:
        json.dump(report, out, ensure_ascii=False, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
