"""上映Gまたは分:秒:コマから、採用原画・原撮・セット・合成・音を特定する。"""
import argparse
from hashlib import sha256
from pathlib import Path
import json
import re

import adoption
import capture
import call_sheet
import conform
import cues
import lineage
import proposal
import sound_map
import sky_sources
from lineage import BASE, clk

POST = {"Ship":"retake_v9/develop.py", "Space":"current/spaceprint.py", "Room":"current/roomprint.py",
        "Field":"current/fieldprint.py", "Sky":"current/skies.py", "Pad":"current/padprint.py",
        "Steam":"current/mist.py"}
CHAPTERS = ("火星へ", "草原", "月と海", "書斎", "発射", "旗", "新たな航路")


def at(value):
    if re.fullmatch(r"\d+:[0-5]\d:[0-2]\d", value):
        m, s, f = map(int, value.split(":"))
        g = (m*60+s)*clk.FPS+f+1
    else:
        clk.check(re.fullmatch(r"[Gg]?\d+", value), "例 G2138 または 01:11:07")
        g = int(value.lstrip("Gg"))
    clk.check(1 <= g <= clk.N, "G1〜4504で指定")
    return g


def voyage_files(sheet):
    """接眼部の内と外では別々のモデル・原図を使う。各撮影票から特定する。"""
    assets = sheet["camera"].get("verified_assets", {})
    names = assets if isinstance(assets, dict) else [r["name"] for r in assets]
    models = ["assets/tripo_blender/"+name for name in names]
    extras = []
    for key in sheet["stamp"]["inputs"]:
        images = ("lunar.png", "selenography.npy", "ldem_64_uint.tif", "lroc_color_16bit_srgb_16k.tif"
                  ) if key == "moon" else (key+".png",)
        extras.extend("assets/v9_retake_assets/sourceR1/"+x for x in (key+".json", *images))
    return models, extras


def secondary(g):
    """1コマを指定しても一緒に撮る原板の G と役割。空は旧Gで演算し現行Gで撮る。"""
    for start in range(cues.leaf_start(g), g+1):
        if start != g:
            yield start, None, "草の露光合わせ"
        for layer in cues.additional(start):
            yield start, layer, "副露光"
    if cues.bed_required(g):
        yield g, "Bed01", "接地影"
    sky = call_sheet.skies(g)
    if sky or 1181 <= g <= 1212:
        yield 1208, "ClearMoon", "雲のない月"
    for old in sky:
        if old >= 1262 and clk.from_v8(old) != g:
            yield clk.from_v8(old), None, f"海の背景 旧G{old}"


def wave_camera(old):
    """bake.view が読む海の原板。書斎の前景を再投影する際は roomprint.water の差替を含む。"""
    clk.check(1278 <= old <= 1628, old)
    if old <= 1384:
        return f"assets/v4_retake_assets/scene03/final01/frames/{old-1084:04}.json"
    f = old-1384
    root = ("v4_retake_assets/scene04/final01" if f <= 16 else
            "v7_retake_assets/workshop/Cloth02" if 45 <= f <= 177 else
            "v6_retake_assets/scene04/still86B")
    return f"assets/{root}/frames/{f:04}.json"


def reflection_paths(g, raw=None):
    """海面の計算と照合に使う投影・原画。前景がある窓ではマスクも示す。"""
    old_frames = [n for n in call_sheet.skies(g) if 1278 <= n <= 1384]
    if 2705 <= g <= 2948:
        old_frames.append(clk.prior(g))
    for old in old_frames:
        files = ["current/tidal.py", "retake_v7/ocean/bake.py", "retake_v7/ocean/rays.cpp",
                 "retake_v7/ocean/glints.py", "v3/swell.py",
                 "assets/v4_retake_assets/scene03/motion01/water.json",
                 f"assets/v7_retake_assets/ocean/silver03/{old:04}.png"]
        # 中心時刻と前後で速度を求める。前景の遮蔽は中心時刻だけ。
        positions = [old,max(1278,old-1),min(1628,old+1)]
        if old < 1359:
            positions.append(1359)
        files.extend(wave_camera(n) for n in dict.fromkeys(positions))
        if old <= 1384:
            files.append(f"assets/v6_retake_assets/C/01/show/plates/{old:04}.png")
        elif old >= 1401:
            f = old-1384
            mask = Path(wave_camera(old)).parent.parent/f"mattes/{f:04}.npz"
            files.append(mask.as_posix())
            if raw is not None and f >= 58:
                front = Path(raw).parent.parent/f"mattes/{f:04}.npz"
                if front != mask:
                    files.append(front.as_posix())
        yield dict(label=f"海面の反射・撮影と照合 旧G{old}", files=files)


def exposure_paths(row):
    """追加露光を指示だけで終わらせず、採用した原撮、撮影票と操作するセットをひも付ける。"""
    g = row["G"]
    groups = []
    for number, layer, label in secondary(g):
        c, f, take = capture.request(number, layer)
        file = adoption.reference(number, layer)["file"]
        image = Path(file)
        name = Path(capture.SCENES[c-1]).name
        work = "assets/current/worksets/"+name if 2 <= c <= 5 else "assets/"+capture.SCENES[c-1]
        paths = [file, image.with_suffix(".json").as_posix(), capture.driver(c, f, layer), work]
        if layer == "Bed01":
            paths.append(image.with_suffix(".npz").as_posix())
        groups.append(dict(label=f"{label}　{take} G{number} / 撮影{f}", files=paths))
    if sky := call_sheet.skies(g):
        groups.append(dict(label="空の配置と月の投影", files=[
            f"assets/v8_retake_assets/landscape/shore/{old}.json" for old in sky]))
    groups.extend(reflection_paths(g, row.get("raw")))
    if 2000 <= g <= 2026:
        lunar = g <= 2010
        image = Path(row["second"])
        receipt = (image.parent.parent/"camera"/image.with_suffix(".json").name).as_posix()
        sheet = clk.load(BASE/receipt)
        clk.check(sheet["G"] == (g if lunar else 2010), receipt)
        share = Path(row["set"]).parent
        files = [image.as_posix(), receipt, (share/("cut07.blend" if lunar else "cut06.blend")).as_posix(),
                 "retake_v9/summit.py" if lunar else "retake_v9/tube.py"]
        models, extras = voyage_files(sheet)
        groups.append(dict(label="接眼内の月" if lunar else "接眼部の縁　G2010", files=files+models+extras))
    return groups


def mapping(row):
    """承認済みの撮影票へ戻る経路と、変更する工程とを区別する。"""
    g, scene = row["G"], row["scene"]
    production = conform.place(g)[0]
    raw = Path(row["raw"])
    scripts = [POST[production]]
    if production == "Steam":
        if g <= 3581:
            scripts.insert(0, POST["Pad"])
        elif g >= 3590:
            scripts.insert(0, POST["Space"])
    if production == "Field" and 578 <= g <= 1187:
        scripts.insert(0, "current/terrain.py")
    if row["sky_v8"] and production == "Ship":
        scripts.insert(0, POST["Sky"])
    if production in ("Sky", "Ship") and any(g0 >= 1278 for g0 in call_sheet.skies(g)):
        scripts.insert(scripts.index(POST["Sky"])+1, "current/tidal.py")
    if production == "Room" and g <= 2948:
        scripts.insert(0, "current/tidal.py")
    if row.get("bed_stage") is not None and 902 <= g <= 1166:
        scripts.insert(0, "current/bed.py")
    extras, models, card, adapter, accessible = [], [], "", [], []
    if production == "Ship":
        card = (raw.parent.parent/"camera"/raw.with_suffix(".json").name).as_posix()
        sheet = clk.load(BASE/card)
        clk.check(sheet["G"] == g and sheet["raw"] == row["raw_sha256"], card)
        models, extras = voyage_files(sheet)
        if sky_sources.needs_air([g]):
            extras.extend(["current/sky_sources.py", *sky_sources.AIR_CODE])
            extras.extend("assets/"+path for path in sky_sources.AIR_FILES)
        adapter = ["retake_v9/shoot.py"]
        accessible.append(row["set"])
    elif not 3582 <= g <= 3589:
        card = raw.with_suffix(".json").as_posix()
        for part in (None, *cues.additional(g)):
            chapter, frame, _ = capture.request(g, part)
            driver = capture.driver(chapter, frame, part)
            if driver not in adapter:
                adapter.append(driver)
        if scene in (2,3,4,5):
            accessible.append("assets/current/worksets/"+Path(row["set"]).name)
        else:
            accessible.append(row["set"])
        if scene == 4:
            accessible.extend("assets/current/worksets/"+name for name in ("animated.blend", "original.blend"))
    else:
        card = "assets/v8_retake_assets/steam/Break06/summary.json"
    chosen = dict(raw=row["raw"], image=row["image"], camera=card, adapter=adapter,
                  post=scripts, models=models, extra=extras, worksets=accessible,
                  exposures=exposure_paths(row))
    for key in ("G", "time", "scene", "chapter_F", "take", "take_F", "source_F", "v8", "physical", "set",
                "start", "recipe", "reshoot", "inputs", "layers", "also", "sky_v8", "additional",
                "sample", "linear", "sha256", "raw_sha256"):
        if row.get(key) not in (None, ""):
            chosen[key] = row[key]
    return chosen


def paths(rec):
    for group in rec.get("exposures", ()):
        yield from group["files"]
    for key in ("raw", "image", "camera", "adapter", "set", "start", "recipe", "reshoot",
                "inputs", "layers", "also", "linear", "post", "models", "extra", "worksets"):
        data = rec.get(key, "")
        for part in data if isinstance(data, list) else data.split(" + "):
            if part:
                yield part


def references(records, sounds):
    names = {p for record in records for p in paths(record)}
    names.update(p for note in sounds for p in (*note["files"], note["code"], note["entry"].split(" → ")[0]))
    return names


def check_files(records, sounds):
    names = references(records,sounds)
    for name in sorted(names):
        f = BASE/name
        clk.check(f.resolve() == f and f.is_file() and BASE in f.parents, f"参照先の欠落 {name}")
    return names


def edition(settings, only=None, verify=False):
    rows = [mapping(r) for r in lineage.ledger(settings, audit=verify, only=only)]
    clk.check(rows and (only is not None or len(rows) == clk.N), "上映コマ")
    notes = sound_map.locate(sound_map.current(settings), verify)
    if only is not None:
        notes = sound_map.active(notes, only)
    count = len(check_files(rows, notes))
    return dict(frames=rows, audio=notes, chapters=list(zip(clk.CHAPTERS, CHAPTERS)),
                video=settings["movie"], pcm=settings["pcm"], references=count)


def movie_key(file, block=8*1024**2):
    """約1GBの本編をブラウザが一括読込せず照合できるよう、固定長の区間も記録する。"""
    parts, total = [], sha256()
    with file.open("rb") as stream:
        for buf in iter(lambda: stream.read(block), b""):
            total.update(buf)
            parts.append(sha256(buf).hexdigest())
    clk.check(parts and file.resolve() == file, file)
    return dict(name=file.name, bytes=file.stat().st_size, sha256=total.hexdigest(), block=block, parts=parts)


def movies(folder, settings):
    records = [movie_key(folder/name) for name in (clk.FILM, clk.MUTE, clk.LIGHT)]
    clk.check(records[0]["sha256"] == settings["movie"], "索引と通し本編の不一致")
    for row in records:
        clk.check(settings["movies"].get(row["name"]) == row["sha256"], f"現行の通し映像との不一致 {row['name']}")
    return records


def shelves(data, bundles):
    """画と音に出す相対パスから、本人用の用途別書庫を引けるようにする。"""
    names = references(data["frames"],data["audio"])
    prefix = "tools/previs_onecut/"
    archive, models = {}, []
    for group in bundles:
        if group["group"] not in (2,3,4):
            continue
        key = group["key"]
        clk.check(re.fullmatch("[a-z][a-z0-9_]*",key),key)
        for item in group["entries"]:
            path = item["file"]
            if not path.startswith(prefix):
                continue
            file = path[len(prefix):]
            model = key=="models" and Path(file).suffix.lower() in {".blend", ".glb", ".fbx"}
            if model:
                models.append(file)
            if file in names or model:
                clk.check(file not in archive, f"書庫が重複 {file}")
                archive[file] = [group["group"],key]
    missing = sorted(names-archive.keys())
    clk.check(not missing, f"書庫の未登録 {missing[:3]}")
    return dict(archive=archive, library=sorted(models))


def web(data, dest):
    clk.check(dest.suffix == ".html" and not dest.is_symlink(), "出力先は新しいhtmlファイル")
    html = Path(__file__).with_name("timeline.html").read_text(encoding="utf-8")
    marker = "<!-- DATA -->"
    clk.check(html.count(marker) == 1 and len(data["frames"]) == clk.N, "全編の編集索引")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    with dest.open("x", encoding="utf-8") as stream:
        stream.write(html.replace(marker, payload))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--at", type=at, help="G2138 または 01:11:07")
    group.add_argument("--html", type=Path, help="全編を検索するオフラインの索引")
    p.add_argument("--verify", action="store_true", help="原画・撮影入力・音源も照合")
    p.add_argument("--inventory", type=Path, help="inventory.json の収録書庫とモデル一覧を表示")
    p.add_argument("--compare", action="store_true", help="パターン13の仮割りと参照図を現行版と一緒に検索")
    p.add_argument("--movies", type=Path, help="通し3本の照合値を索引に埋め込む。MP4のあるフォルダを指定")
    args = p.parse_args()
    settings = clk.load(lineage.SETTINGS)
    data = edition(settings, args.at, args.verify)
    if args.inventory:
        book = clk.load(args.inventory)
        clk.check(book["film"] == data["video"], "入力一覧と現行版の不一致")
        data.update(shelves(data,book["bundles"]))
    if args.compare:
        data["board"] = proposal.read(BASE.parents[1],data["video"],book["bundles"] if args.inventory else None,
                                      include_images=args.at is None)
    if args.at is not None:
        result = dict(frame=data["frames"][0], audio=data["audio"])
        if args.compare:
            board = data["board"]
            current = next((s for s in board["cuts"] if s["first"]<=args.at<=s["last"]),None)
            result["pattern13"] = ({**current,"refs":[board["assets"][i] for i in current["refs"]]}
                                   if current else None)
        if args.inventory:
            result["archive"] = {key:data["archive"][key] for key in sorted(references(data["frames"],data["audio"]))}
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if args.movies:
            data["movies"] = movies(args.movies.resolve(strict=True), settings)
        web(data, args.html)
        print(len(data["frames"]), "コマ", len(data["audio"]), "音区間", data["references"], "参照先")


if __name__ == "__main__":
    main()
