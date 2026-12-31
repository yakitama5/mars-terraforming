"""30fpsの上映番号で原画と音を差し替え、新しい出力先に全7章を再編集する。"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"retake_v9"))
from clock9 import (ASSETS, OUT, BASE, FPS, RATE, SPF, N, FILM, MUTE, check, load, save, sha, source,
                    prior, sample, timecode)
from editor import index, encode, mux, preview
from codec import probe

SETTINGS = ASSETS/"current/edit.json"


def dimensions(path):
    with path.open("rb") as f:
        header = f.read(26)
    check(len(header) == 26 and header[:8] == b'\x89PNG\r\n\x1a\n' and header[12:16] == b'IHDR'
          and header[24:26] == b'\x08\x02', f"8ビットのRGB PNGが必要 {path.name}")
    return int.from_bytes(header[16:20], "big"), int.from_bytes(header[20:24], "big")


def replacements(path, count=N):
    if path is None:
        return {}
    check(path.is_dir() and not path.is_symlink(), path)
    rows = {}
    for file in sorted(path.iterdir()):
        if file.name == ".DS_Store":
            continue
        check(file.is_file() and not file.is_symlink() and re.fullmatch(r"[0-9]{4}\.png", file.name),
              f"修正原画フォルダには上映順の 0001.png 〜 {count:04}.png のみ {file.name}")
        g = int(file.stem)
        check(1 <= g <= count, file)
        rows[g] = file
    check(rows, "差し替え用の原画が空です")
    return rows


def registered(index, edition=None, expected=None):
    """現行の時計と画寸を再検査する。撮影素材の外、リンク、改変された原画には進まない。"""
    check(index.is_file() and not index.is_symlink(), index)
    table = load(index)
    check(table.get("edition") == (edition or sha(SETTINGS)), f"元の編集表が異なります {index}")
    w,h = table["width"],table["height"]
    check(table["fps"] == FPS and w >= 1280 and not w%32 and h == w*9//16,"再撮影の画寸・時計")
    result = {}
    last = 0
    for row in table["frames"]:
        g = row["G"]
        rel = Path(row["source"])
        check(rel.parts and rel.parts[0] in ("current","v9_retake_assets")
              and not rel.is_absolute() and ".." not in rel.parts and rel.suffix == ".png", rel)
        path = ASSETS / rel
        check(last < g <= N and row["pts"] == (g-1)*512 and row["sample"] == sample(g)
              and row["time"] == timecode(g), f"時計の不整合 G{g}")
        check(path.resolve() == path and dimensions(path) == (w,h) and sha(path) == row["sha256"], path)
        if expected is not None:
            expected[g] = row['sha256']
        result[g] = path
        last = g
    check(result, "空の上映表")
    return result


def combine(indices, corrections, edition=None, expected=None):
    """複数の章を同じ編集表・画寸で合流。各差し替えは基準のGだけを一度ずつ指定。"""
    edition = edition or sha(SETTINGS)
    patches, changed, provenance = {}, set(), []
    size = None
    check(indices, "差し替える前の上映表を --index で指定")
    for replacing, files in [(False, indices), (True, corrections)]:
        for path in files:
            digest = sha(path)
            rows = registered(path, edition, expected)
            check(sha(path) == digest, f"読込中に上映表が変わりました {path}")
            dims = dimensions(next(iter(rows.values())))
            size = size or dims
            check(size == dims, f"上映表の画寸が異なります {path}")
            for g in rows:
                if replacing:
                    check(g in patches, f"差し替え先のない G{g}")
                    check(g not in changed, f"差し替えが重複 G{g}")
                    changed.add(g)
                else:
                    check(g not in patches, f"上映表の重複 G{g}。差し替えには --replace-index を指定")
            patches.update(rows)
            provenance.append(dict(file=path.name, sha256=digest, replace=replacing, frames=sorted(rows)))
    check(size == (1280,720) or len(patches) == N,
          f"画寸変更には全{N}コマが必要。未登録 {N-len(patches)}コマ")
    return patches, provenance


def audio(path):
    streams = probe(path, "-show_streams")["streams"]
    check(len(streams) == 1, "音声は1ストリーム")
    data = streams[0]
    check(data["codec_name"] in ("pcm_s16le", "pcm_s24le", "pcm_s32le", "pcm_f32le")
          and int(data["sample_rate"]) == RATE and data["channels"] == 2
          and data["time_base"] == f"1/{RATE}" and data["duration_ts"] == SPF*N,
          f"音声は{RATE}Hz ステレオ PCM {SPF*N}標本")
    return sha(path)


def select(order, plates, patches, expected=None):
    originals = {}
    size = None
    duplicate = {}
    check(len(order) == N, "上映原画の数")
    for g, row in enumerate(order, 1):
        check((row["G"], row["v8"], row["pts"], row["sample"]) == (g, prior(g), (g-1)*512, sample(g)),
              f"上映順 G{g}")
        path = patches[g] if g in patches else source(g, plates, BASE)
        resolution = dimensions(path)
        size = size or resolution
        check(size == resolution, f"G{g} の解像度が異なります {resolution} 他の原画 {size}")
        digest = sha(path)
        if g in patches:
            if expected is not None:
                check(expected.get(g) == digest, f"上映表の読込後に原画が変更されています G{g}")
            originals[g] = row["sha256"]
            row["sha256"] = digest
        else:
            check(digest == row["sha256"], f"入力が変更されています G{g}")
        check(duplicate.setdefault(digest, g) == g, f"重複原画 G{g} / G{duplicate[digest]}")
    check(size[0]*9 == size[1]*16 and size[0] % 2 == size[1] % 2 == 0, "16:9の偶数解像度")
    check(size == (1280, 720) or len(patches) == N, "画寸の変更には全コマの再撮影が必要")
    return originals, size


def check_movie(film, size):
    streams = probe(film, "-show_streams")["streams"]
    check(len(streams)==2, "本編は映像と音声を各1本")
    video, sound = streams
    check(video["codec_type"]=="video" and (video["width"],video["height"])==size
          and video["time_base"]=="1/15360" and video["avg_frame_rate"]==f"{FPS}/1"
          and video["start_pts"]==0 and video["duration_ts"]==512*N and int(video["nb_frames"])==N,
          "本編の画寸・時計")
    check(sound["codec_type"]=="audio" and sound["codec_name"]=="aac" and sound["channels"]==2
          and sound["time_base"]==f"1/{RATE}" and int(sound["sample_rate"])==RATE
          and sound["start_pts"]==0 and sound["duration_ts"]==SPF*N, "本編の音声時計")


def check_edition(identity):
    check(SETTINGS.resolve() == SETTINGS and sha(SETTINGS) == identity, "編集の途中で現行の編集表が変わりました")


def open_cut(settings=None):
    if settings is None:
        settings = load(SETTINGS)
    for name in ("edition", "foley"):
        check(re.fullmatch("[A-Za-z0-9_-]+", settings[name]), name)
    roll = OUT/settings["edition"]
    foley = OUT/settings["foley"]
    check(sha(foley/"master.wav") == settings["pcm"], "現行音声")
    order = index(roll, BASE.parent/"order.json")
    check(order == settings["order"], "現行上映順の一致")
    return roll/"plates", foley/"master.wav", order, settings["movie"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--into", type=Path, help="新しい出力先。省略時は確認だけ")
    pictures = p.add_mutually_exclusive_group()
    pictures.add_argument("--frames", type=Path, help="差し替える上映番号のRGB PNG。画寸変更時は全コマ")
    pictures.add_argument("--index", action="append", type=Path, help="再撮影の上映表。章別などで複数指定可")
    p.add_argument("--replace-index", action="append", type=Path, default=[],
                   help="--indexに含むGをこの上映表で差し替える。重ならない範囲で複数指定可")
    p.add_argument("--wav", type=Path, help="差し替える音声トラック全体")
    p.add_argument("--lookup", type=int, help="指定した上映番号の時刻と現行の原画を表示")
    p.add_argument("--preview", action="store_true", help="720pのときに章付き軽量版も作成")
    args = p.parse_args()
    document = SETTINGS.read_bytes()
    identity = hashlib.sha256(document).hexdigest()
    settings = json.loads(document)
    plates, wav, order, master = open_cut(settings)
    check_edition(identity)
    if args.lookup is not None:
        g = args.lookup
        check(1 <= g <= N, f"上映番号 G{g}")
        path = source(g, plates, BASE)
        print(timecode(g), path.relative_to(HERE.parent), order[g-1])
        return
    check(not args.replace_index or args.index, "--replace-index には --index が必要")
    expected = {} if args.index else None
    if args.index:
        patches, records = combine(args.index, args.replace_index, identity, expected)
    else:
        patches, records = replacements(args.frames), []
    wav = args.wav or wav
    pcm = audio(wav)
    check(args.wav or pcm == settings["pcm"], "編集表の読込後に音声が変わっています")
    replaced, size = select(order, plates, patches, expected)
    check_edition(identity)
    check(not args.preview or size == (1280, 720), "軽量版の画寸は1280×720")
    report = dict(order=order, size=size, fps=FPS, pcm=pcm, frames=N, old=replaced, reference=master,
                  indices=records, edition=identity)
    if args.wav:
        report["waveform"] = args.wav.name
    if args.frames:
        report["manual"] = {g: file.name for g,file in patches.items()}
    print(f"{N}コマ {size[0]}×{size[1]} {FPS}fps　原画差替 {len(replaced)}　音 {pcm}", flush=True)
    if args.into is None:
        return
    dest = args.into
    dest.mkdir(parents=True, exist_ok=False)
    silent = dest/(MUTE if size == (1280, 720) else f"Dear_Mars_{size[1]}p30.mp4")
    encode(silent, order, plates, BASE, patches=patches, size=size)
    check_edition(identity)
    check(sha(wav) == pcm, "編集開始後に音声が変わっています")
    film = dest/(FILM if size == (1280, 720) else f"Dear_Mars_{size[1]}p30_sfx.mp4")
    mux(silent, wav, film)
    check(sha(wav) == pcm, "結合中に音声が変わっています")
    check_movie(film, size)
    digest = sha(film)
    report.update(movie=digest, identical=digest == master)
    if args.preview:
        preview(film)
    check_edition(identity)
    save(dest/"edit.json", report)
    print("現行本編と同一" if report["identical"] else "現行本編と異なる出力。新しい試写で照合")


if __name__ == "__main__":
    main()
