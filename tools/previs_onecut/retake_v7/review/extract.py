#!/usr/bin/env python3
"""V6/V7の前後比較ボード(PNG)と対応記録(JSON)を作る。Pillow 10.1以上、ffmpeg 5.1以上が必要。"""
import argparse
import json
import subprocess
from fractions import Fraction
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FPS, W, H = 30, 1280, 720
BATCH = 32  # 一度にメモリへ読む最大フレーム数
GAP, BAR = 12, 30  # 余白とラベル帯の高さ


def timecode(n):
    """1始まりの通し番号をMM:SS:FFへ変換する。"""
    sec, frame = divmod(n - 1, FPS)
    return f"{sec // 60:02d}:{sec % 60:02d}:{frame:02d}"


def probe(src):
    """入力が30fps・1280x720であることを確認する。"""
    cmd = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
           "stream=width,height,r_frame_rate", "-of", "json", str(src)]
    streams = json.loads(subprocess.run(cmd, check=True, stdout=subprocess.PIPE).stdout)["streams"]
    if not streams:
        raise ValueError(f"映像がありません: {src}")
    s = streams[0]
    if (s["width"], s["height"], Fraction(s["r_frame_rate"])) != (W, H, FPS):
        raise ValueError(f"30fps 1280x720ではありません: {src}: {s}")


def selected(src, numbers):
    """全コマ検査と同じ709の式で、上映コピーから選択コマの非圧縮BGRを得る。"""
    numbers = list(numbers)
    if any(type(n) is not int or n < 1 for n in numbers):
        raise ValueError("コマ番号は1始まりの正整数で指定してください")
    if not numbers:
        return  # 空列ならffprobeもffmpegも起動しない
    probe(src)
    wanted = sorted(set(numbers))
    keep = set(wanted)
    vf = "scale=in_color_matrix=bt709:in_range=tv:out_range=pc"
    if len(wanted) <= 80:
        # 少数なら短いselect式で必要なコマだけを受け取る
        expr = "+".join(f"eq(n,{n - 1})" for n in wanted)  # ffmpegのnは0始まり
        vf = f"select='{expr}',{vf}"
        incoming = wanted
    else:
        # 多数なら式を使わず、最終コマまで全コマを順に受けてPython側で選ぶ
        incoming = range(1, wanted[-1] + 1)
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-i", str(src), "-map", "0:v:0",
           "-vf", vf, "-fps_mode", "passthrough", "-frames:v", str(len(incoming)),
           "-f", "rawvideo", "-pix_fmt", "bgr24", "pipe:1"]
    unit = W * H * 3
    # stderrは画面へそのまま流し、エラーを隠さない
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        try:
            for i in range(0, len(incoming), BATCH):
                part = incoming[i:i + BATCH]
                data = proc.stdout.read(unit * len(part))
                if len(data) != unit * len(part):
                    raise RuntimeError(f"フレーム欠落または短い出力: {src}: G{part[0]}-G{part[-1]} "
                                       f"({len(data)}/{unit * len(part)} bytes)")
                for k, n in enumerate(part):
                    if n in keep:
                        yield n, data[k * unit:(k + 1) * unit]
                del data  # 次の読み込み前に解放し、2回分を同時に保持しない
            if proc.stdout.read(1):
                raise RuntimeError(f"想定より多い出力: {src}")
        except BaseException:
            # 呼び出し側が途中でやめた場合もffmpegを残さない
            proc.kill()
            raise
    if proc.returncode:
        raise RuntimeError(f"ffmpeg失敗 (終了コード {proc.returncode}): {src}")


def bitmap(buf):
    return Image.frombytes("RGB", (W, H), buf, "raw", "BGR")


def decode(src, numbers, box, size):
    """指定コマの一部または全部を復号し、通し番号をキーとする画像辞書を返す。"""
    return {n: bitmap(buf).crop(box).resize(size, Image.Resampling.LANCZOS)
            for n, buf in selected(src, numbers)}


def board(old, new, pairs, dst, crop=None, width=640, cache=None):
    """左V6・右V7の比較ボードをdstへ保存し、対応記録を返す。"""
    old, new, dst, pairs = Path(old), Path(new), Path(dst), [tuple(p) for p in pairs]
    if not pairs or any(len(p) != 2 or any(type(n) is not int or n < 1 for n in p) for p in pairs):
        raise ValueError("pairsは1始まりの正整数2個の組を1件以上指定してください")
    if dst.suffix.lower() != ".png":
        raise ValueError("出力先は.pngにしてください")
    if type(width) is not int or not 1 <= width <= 640:
        raise ValueError("widthは1から640の整数にしてください")
    x, y, w, h = crop = tuple(crop) if crop is not None else (0, 0, W, H)
    if any(type(v) is not int for v in crop) or min(x, y) < 0 or min(w, h) < 1 or x + w > W or y + h > H:
        raise ValueError(f"cropが画面外または不正です: {crop}")
    scale = min(1, width / w)  # 縮小のみ、拡大はしない
    size = max(1, round(w * scale)), max(1, round(h * scale))
    sides = [("V6", old, [p[0] for p in pairs]), ("V7", new, [p[1] for p in pairs])]
    font = ImageFont.load_default(size=18)
    labels = [[f"{name}  {timecode(n)}  G{n}" for n in nums] for name, _, nums in sides]
    # 狭いcropでもラベルが隣の列へはみ出さない列幅にする
    col = max([size[0]] + [int(font.getlength(t)) + 1 for side in labels for t in side])
    row = BAR + size[1] + GAP
    sheet = Image.new("RGB", (GAP * 3 + col * 2, GAP + row * len(pairs)), "#181818")
    draw = ImageDraw.Draw(sheet)
    for c, (_, src, nums) in enumerate(sides):
        left = GAP + c * (col + GAP)
        box = (x, y, x + w, y + h)
        if cache is None:
            images = decode(src, nums, box, size)
        else:
            images = {n: cache(c, n).crop(box).resize(size, Image.Resampling.LANCZOS) for n in nums}
        for r, n in enumerate(nums):  # 指定順へ戻す(重複指定も可)
            top = GAP + r * row
            draw.text((left, top + 3), labels[c][r], font=font, fill="white")
            sheet.paste(images[n], (left, top + BAR))
    record = {"v6": old.name, "v7": new.name, "fps": FPS, "crop": crop, "pairs": [
        {"v6": {"G": a, "time": timecode(a)}, "v7": {"G": b, "time": timecode(b)}} for a, b in pairs]}
    dst.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dst, "PNG")
    dst.with_name(dst.stem + "_record.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return record


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="V6/V7比較ボードを作成")
    ap.add_argument("old", type=Path, help="V6のMP4")
    ap.add_argument("new", type=Path, help="V7のMP4")
    ap.add_argument("pairs", type=Path, help="フレーム対のJSON 例: [[1,1],[31,45]]")
    ap.add_argument("dst", type=Path, help="出力PNG")
    ap.add_argument("--crop", type=int, nargs=4, metavar=("X", "Y", "W", "H"))
    ap.add_argument("--width", type=int, default=640)
    a = ap.parse_args()
    board(a.old, a.new, json.loads(a.pairs.read_text(encoding="utf-8")), a.dst, a.crop, a.width)
