"""現行版の書庫と展開済みの撮影原本を突き合わせ、用途別の一覧を作成する。"""
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata

from capture import SCENES
from progress import programs
from sky_sources import AIR_CODE, AIR_FILES, needs_air
from kit import FOLDERS, checked_path, choose, manifest, packages, require, sha

ASSETS = "tools/previs_onecut/assets"
ROOT = Path(__file__).resolve().parents[3]
SETTINGS = ASSETS+"/current/edit.json"
sys.path.insert(0, str(ROOT/"tools/previs_onecut/retake_v9"))
from clock9 import FILM, MUTE, LIGHT
from editor import CLIP


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def contents(base, key, remote):
    """転送用の一時ZIPを既に外した場合は保管してある照合表と転送確認票を使う。"""
    require(re.fullmatch("[a-z]+(?:_[a-z0-9]+)*", key), key)
    logs = base/"logs"
    info = read(logs/f"{key}.json")
    group, name = info["folder"], info["file"]
    require(group in FOLDERS and name == f"Dear_Mars_{key}.zip", key)
    item = {k: info[k] for k in ("folder", "file", "bytes", "sha256", "entries")}
    archive = base/group/name
    volumes = logs/f"{key}.parts.json"
    if volumes.exists():
        listing = read(volumes)
        require(all(listing[k]==item[k] for k in ("file","bytes","sha256")),volumes)
        item["parts"] = listing["parts"]
    if remote or not archive.is_file():
        for part in packages(item):
            receipt = read(logs/(part["file"]+".drive.json"))
            require(receipt["shared"] is False and receipt["id"] and receipt["name"] == part["file"]
                    and receipt["folder"] == group and all(receipt[k] == part[k] for k in ("bytes", "sha256")),
                    f"転送先 {part['file']}")
    if archive.is_file():
        require(archive.resolve() == archive and archive.stat().st_size == info["bytes"]
                and sha(archive) == info["sha256"], f"書庫 {name}")
        entries = manifest(archive)
    else:
        entries = read(logs/"contents"/f"{key}.json")
    require(len(entries) == item["entries"] > 0, name)
    return item, entries


def check_installed(root, entries, seen, name):
    total = 0
    for path, digest in entries.items():
        key = unicodedata.normalize("NFC", path).casefold()
        require(key not in seen, f"書庫間の重複 {path} {seen.get(key)} {name}")
        seen[key] = name
        target = checked_path(root, path)
        require(target.is_file() and sha(target) == digest, f"展開済み原本 {path} {name}")
        total += target.stat().st_size
    return total


def check_scope(edit, reshoot, info):
    """編集だけの展開で全コマを再出力できること。セットと原撮も現行の採用先を参照すること。"""
    v9 = ASSETS+"/v9_retake_assets/"
    v8 = ASSETS+"/v8_retake_assets/prints/RunE/"
    require(len(info["order"]) == 4504 and len({r["sha256"] for r in info["order"]}) == 4504, "採用原画")
    for path in ("current/edit.py", "retake_v9/clock9.py", "retake_v9/editor.py", "retake_v9/codec.py"):
        require("tools/previs_onecut/"+path in edit, path)
    for path in ("current/capture.py", "current/voyage.py", "current/lineage.py", "current/mixdown.py",
                 "current/reshoot.py", "current/call_sheet.py", "current/conform.py", "current/progress.py",
                 "current/hardware.py", "current/sky_sources.py", "retake_v9/spool.py", "retake_v9/shoot.py", "retake_v9/develop.py"):
        require("tools/previs_onecut/"+path in reshoot, path)
    require(SETTINGS in edit and v8+"order.json" in edit, "上映表")
    require(set(info["originals"]) == set(SCENES), "再撮影する章の原板")
    for name, digest in info["originals"].items():
        require(reshoot.get(ASSETS+"/"+name) == digest, f"撮影原板の不足または変更 {name}")
    require(edit[v9+info["foley"]+"/master.wav"] == info["pcm"], "通しPCM")
    take = v9+info["exposure"]
    for i, row in enumerate(info["order"], 1):
        old = i if i <= 1230 else i-1320 if i >= 2551 else None
        require((row["G"], row["pts"], row["v8"], row["sample"]) == (i, 512*(i-1), old, 1600*(i-1)),
                f"上映順 G{i}")
        if old:
            plate = v8+f"plates/{old:04}.png"
        else:
            plate = v9+info["edition"]+f"/plates/{i}.png"
            require(f"{take}/camera/{i}.json" in reshoot and f"{take}/raw/{i}.png" in reshoot,
                    f"原撮 G{i}")
        require(edit.get(plate) == row["sha256"], f"原画 G{i}")
    for g in range(2000, 2011):
        require(f"{take}/objective/raw/{g}.png" in reshoot and f"{take}/objective/camera/{g}.json" in reshoot,
                f"接眼内 G{g}")
    for cut in range(1, 8):
        require(v9+info["sets"]+f"/cut{cut:02}.blend" in reshoot, f"セット {cut:02}")


def check_inputs(root, reshoot, info):
    """採用したカメラの設定から必要なソース・原板・素材を辿り、書庫内の同名データと照合する。"""
    code = "tools/previs_onecut/retake_v9/"
    v9 = ASSETS+"/v9_retake_assets/"
    src = v9+"sourceR1/"

    def lookup(key):
        require(key in reshoot, f"撮影入力の不足 {key}")
        return read(checked_path(root, key))

    def match(key, digest):
        require(digest and reshoot.get(key) == digest, f"撮影入力の不一致 {key}")

    def sources(recipe):
        require(recipe, "空の撮影コード")
        for name, digest in recipe.items():
            if name in {"../"+p for p in (*AIR_CODE, "retake_v7/skies/troposphere.cpp")}:
                match("tools/previs_onecut/"+name[3:], digest)
            else:
                require(re.fullmatch(r"[A-Za-z0-9_]+\.(?:py|cpp)", name), name)
                match(code+name, digest)

    # 01 の全撮影キーと 01・08 の背景補間が使う V8 の月。個別テイクの先頭以外も必要。
    for g in range(1213, 1343):
        record = lookup(ASSETS+f"/v8_retake_assets/landscape/shore/{g}.json")
        require(record["G"] == g and len(record["disk"]) == 3 and record["disk"][2] > 0
                and record["recipe"], f"背景カメラ 旧G{g}")
        for name, digest in record["recipe"].items():
            match("tools/previs_onecut/"+name, digest)

    for name in ("flax", "sailing", "lunar_sketch"):
        match(src+name+".png", lookup(src+name+".json")["sha256"])
    moon = lookup(src+"moon.json")
    match(ASSETS+"/planets/moon.jpg", moon["moon"])
    for name, key in (("ldem_64_uint.tif", "heights"), ("lroc_color_16bit_srgb_16k.tif", "lroc"),
                      ("selenography.npy", "geometry"), ("lunar.png", "albedo")):
        match(src+name, moon[key])

    take = v9+info["exposure"]+"/"
    material = {}
    for g in range(1231, 2551):
        for part in ("", "objective/") if 2000 <= g <= 2010 else ("",):
            path = take+part
            record = lookup(path+f"camera/{g}.json")
            match(path+f"raw/{g}.png", record["raw"])
            stamp = record["stamp"]
            require(record["G"] == g and stamp["width"] == 1280 and not stamp["draft"]
                    and not stamp.get("control"), f"採用カメラ G{g}")
            sources(stamp["recipe"])
            for name, digest in stamp["inputs"].items():
                match(src+name+".json", digest)
            models = record["camera"].get("verified_assets", {})
            if isinstance(models, list):
                models = {m["name"]:m["sha256"] for m in models}
            for name, digest in models.items():
                match(ASSETS+"/tripo_blender/"+name, digest)
                if src+name in reshoot:
                    match(src+name, digest)
                material[name] = digest
    require({"voyage_carrack_hull_8k.fbx", "voyage_occhiale_sleeve_8k.fbx"} <= material.keys(),
            "船体・望遠鏡の8Kモデル")
    prefix = v9+info["edition"]+"/"
    done = set()
    for name in reshoot:
        if not name.startswith(prefix) or not re.fullmatch(r"\d{4}_\d{4}\.json", name[len(prefix):]):
            continue
        report = lookup(name)
        sources(report["recipe"])
        if needs_air(r["G"] for r in report["frames"]):
            require(all("../"+p in report["recipe"] for p in AIR_CODE), "08の空の現像コード")
            for rel in AIR_FILES:
                require(ASSETS+"/"+rel in reshoot, f"08の空の撮影入力 {rel}")
        require(report["input"] == info["exposure"] and report["count"] == len(report["frames"]), name)
        for row in report["frames"]:
            g = row["G"]
            require(g not in done and 1231 <= g <= 2550, f"現像票 G{g}")
            match(take+f"raw/{g}.png", row["rgb"])
            match(prefix+f"plates/{g}.png", row["sha256"])
            done.add(g)
    require(len(done) == 1320, "航海の現像票")


def check_worksets(root, reshoot):
    """別機で直接編集する4セットの画像と、照合用に保管した原板とを対応させる。"""
    group = ASSETS+"/current/"
    report = group+"worksets.json"
    require(report in reshoot, report)
    book = read(checked_path(root, report))
    found = set()
    for row in book["files"]:
        original = row["file"]
        require(reshoot.get(original) == row["sha256"], original)
        item = row["packed_copy"]
        name = item["name"]
        require(Path(original).name == name and name not in found, name)
        require(reshoot.get(group+"worksets/"+name) == item["sha256"], name)
        expected = 1 if name in ("land.blend","stage.blend") else 4
        require(len(item["images"]) == expected, name)
        for key, photo in item["images"].items():
            require(any(p.endswith("/"+key) and digest == photo["sha256"]
                        for p, digest in reshoot.items()), f"編集用セットの画像 {key}")
        found.add(name)
    require(found == {"land.blend","stage.blend","animated.blend","original.blend"}, "編集用セット")


def check_scripts(reshoot, source=ROOT):
    """制作機にある現行版の撮影・検品用プログラムと、別の機材に渡すものを照合する。"""
    base = source/"tools/previs_onecut"
    paths = set(programs(base))
    for part in ("current", "retake_v9"):
        directory = base/part
        require((directory/"README.md").is_file(), directory)
        paths.update(p for p in directory.iterdir() if p.suffix in {".html", ".txt", ".md"})
    for path in sorted(paths):
        key = path.relative_to(source).as_posix()
        require(path.resolve() == path and reshoot.get(key) == sha(path), f"制作コードの不足または差分 {key}")


def check_review(review, info):
    require(set(info["movies"]) == {FILM, MUTE, LIGHT} and info["movies"][FILM] == info["movie"],
            "通し3本の登録")
    require(len(review) == 4 and {Path(k).name for k in review} == {FILM, MUTE, LIGHT, CLIP}
            and all(k.startswith(ASSETS+"/v9_retake_assets/") for k in review),
            "試写用書庫は通し3本と追加映像")
    for name, digest in info["movies"].items():
        matches = [value for key, value in review.items() if Path(key).name == name]
        require(matches == [digest], f"試写と編集の映像が異なります {name}")


def check_guide(guide, root, info, reshoot, review, bundles):
    """公開直前に、索引の中身と再撮影用の実ファイル、試写映像の部分ごとの照合値を結び付ける。"""
    import timeline
    prefix = "tools/previs_onecut/"
    require(guide.is_file() and guide.resolve() == guide, guide)
    template = Path(__file__).with_name("timeline.html").read_text(encoding="utf8")
    before, after = template.split("<!-- DATA -->")
    content = guide.read_text(encoding="utf8")
    require(content.startswith(before) and content.endswith(after), "索引のひな形が異なります")
    data = json.loads(content[len(before):-len(after)])
    require(data["video"] == info["movie"] and data["pcm"] == info["pcm"], "編集索引の画と音")
    require(len(data["frames"]) == len(info["order"]) == 4504, "編集索引のコマ数")
    for row, frame in zip(info["order"],data["frames"]):
        require(all(row[k] == frame[k] for k in ("G","sample","sha256")) and
                frame["time"] == timeline.clk.timecode(row["G"]) and
                reshoot.get(prefix+frame["image"]) == row["sha256"], f"編集索引 G{row['G']}")
    if any(b['key']=='pattern_13' for b in bundles) or 'board' in data:
        require(data.get('board') == timeline.proposal.read(root, info['movie'], bundles),
                'パターン13の時間、絵コンテまたは参照図が不一致')
    files = timeline.references(data["frames"], data["audio"])
    placed = timeline.shelves(data,bundles)
    require(placed["library"] and all(data.get(k)==v for k,v in placed.items()), "索引の収録書庫かモデルが異なる")
    require(len(files) == data["references"] and data["audio"], "編集索引の参照数")
    for p in files:
        require(prefix+p in reshoot, f"撮影用書庫にない参照 {p}")
    films = [checked_path(root,p) for p in review if Path(p).name == FILM]
    require(len(films) == 1 and data["movies"] == timeline.movies(films[0].parent,info),
            "編集索引の通し3本の照合情報")
    return sha(guide)


def create(base, root, keys, remote=False, bundles=None, guide=None):
    rows, seen, edit, reshoot, review = [], {}, {}, {}, {}
    for key in keys:
        item, entries = contents(base, key, remote)
        item["raw"] = check_installed(root, entries, seen, item["file"])
        if bundles is not None:
            bundles.append(dict(key=key, group=FOLDERS.index(item["folder"])+1,
                                entries=[dict(file=k, sha256=v) for k,v in sorted(entries.items())]))
        item["edit"] = item["folder"] == FOLDERS[1]
        if item["edit"]:
            edit.update(entries)
        if item["folder"] == FOLDERS[0]:
            review.update(entries)
        if item["folder"] in FOLDERS[1:4]:
            reshoot.update(entries)
        rows.append(item)
        print(item["folder"], key, len(entries), item["raw"], flush=True)
    require({r["folder"] for r in rows} >= set(FOLDERS if remote else FOLDERS[1:]), "用途の不足")
    info = read(checked_path(root, SETTINGS))
    check_scope(edit, reshoot, info)
    check_inputs(root, reshoot, info)
    check_scripts(reshoot)
    check_worksets(root, reshoot)
    if review:
        check_review(review, info)
    require(not remote or guide is not None, "転送版には通し映像を照合した編集索引が必要")
    aids = {}
    if guide is not None:
        require(bundles is not None, "編集索引には --inventory が必要")
        aids["timeline.html"] = check_guide(guide.absolute(), root, info, reshoot, review, bundles)
        for name in ("README.md", "kit.py"):
            aids[name] = reshoot["tools/previs_onecut/current/"+name]
    rows.sort(key=lambda row: (row["folder"], row["file"]))
    version = 2 if any("parts" in row for row in rows) else 1
    return dict(format=version, fps=30, size=[1280, 720], frames=len(info["order"]), rate=48000,
                samples=1600*len(info["order"]), film=info["movie"], pcm=info["pcm"],
                files=len(seen), archives=rows, guides=aids)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", type=Path, default=ROOT/ASSETS/"current")
    p.add_argument("--installed", type=Path, required=True, help="別の場所で展開したリポジトリのルート")
    p.add_argument("--list", type=Path, nargs="+", required=True, help="assemble.py と同じ用途別の入力一覧")
    p.add_argument("--remote", action="store_true", help="全書庫について本人用Driveの照合記録を要求")
    p.add_argument("--out", type=Path, required=True, help="新規の catalog.json")
    p.add_argument("--timeline", type=Path, help="通し映像3本を登録した編集索引。--remote では必須")
    p.add_argument("--inventory", type=Path, help="展開後の相対パスから元の書庫を引ける入力一覧")
    args = p.parse_args()
    keys = [item["key"] for src in args.list for item in read(src)["bundles"]]
    if "models" not in keys:
        keys.insert(0, "models")
    require(len(keys) == len(set(keys)), "一覧間の重複")
    bundles = [] if args.inventory else None
    data = create(args.base.resolve(strict=True), args.installed.resolve(strict=True), keys, args.remote, bundles, args.timeline)
    if args.inventory:
        require(not args.out.exists() and args.out.resolve() != args.inventory.resolve(), args.out)
        with args.inventory.open("x", encoding="utf-8") as f:
            json.dump(dict(film=data["film"], bundles=bundles), f, ensure_ascii=False, separators=(",", ":"))
            f.write("\n")
        data["inventory"] = sha(args.inventory)
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    if any(r["folder"] == FOLDERS[0] for r in data["archives"]):
        choose(args.out, "review", plan=True)
    for purpose in ("edit", "reshoot", "all"):
        choose(args.out, purpose, plan=True)


if __name__ == "__main__":
    main()
