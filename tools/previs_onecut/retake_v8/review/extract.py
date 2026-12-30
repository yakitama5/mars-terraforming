#!/usr/bin/env python3
"""試写用フレーム抽出・検品ログ作成: python3 extract.py FILM OUTPUT [--groups '1,2,3;10,11']"""
import argparse, hashlib, json, subprocess
from pathlib import Path
import cv2
import numpy as np

W, H, FPS, RATE = 1280, 720, 30, 48000
SIZE = W * H * 3

def require(ok, message):
    if not ok:
        raise SystemExit(f"エラー: {message}")

def ffprobe(film, *args):
    cmd = ["ffprobe", "-v", "error", *args, "-of", "json", film]
    return json.loads(subprocess.check_output(cmd))

def inspect(film):
    info = ffprobe(film, "-count_frames", "-show_streams", "-show_format")
    video = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    audio = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    require(video and audio, "映像または音声がありません")
    require("mp4" in info["format"]["format_name"], "mp4 ではありません")
    require((video["width"], video["height"]) == (W, H), "解像度が 1280x720 ではありません")
    require(video["r_frame_rate"] == video["avg_frame_rate"] == f"{FPS}/1", "30fps ではありません")
    require(int(audio["sample_rate"]) == RATE and audio["channels"] == 2, "48kHz stereo ではありません")
    frames = int(video["nb_read_frames"])
    decoded = ffprobe(film, "-select_streams", "a:0", "-show_entries", "frame=nb_samples")
    samples = sum(int(f["nb_samples"]) for f in decoded["frames"])
    duration = float(audio["duration"])
    expected = frames * RATE // FPS
    require(frames > 0, "映像フレームがありません")
    require(video['time_base'] == '1/15360' and int(video['start_pts']) == 0 and
            int(video['duration_ts']) == frames * 512, '映像の開始または長さが不正です')
    require(samples == expected, f"音声標本数が不一致: {samples} / {expected}")
    require(int(audio['start_pts']) == 0 and audio['time_base'] == '1/48000' and
            int(audio['duration_ts']) == expected and abs(duration - frames / FPS) < .000001, f"音声時間が不一致: {duration}秒")
    return {"frames": frames, "audio_duration": duration, "audio_samples": samples,
            "expected_samples": expected}

def save(path, image, params=()):
    require(cv2.imwrite(str(path), image, list(params)), f"保存失敗: {path}")

class Sheet:
    """コンタクトシート。満杯になるたびに書き出す。"""
    def __init__(self, folder, prefix, cols, rows, width, ext="jpg"):
        self.folder, self.prefix, self.cols, self.rows = folder, prefix, cols, rows
        self.width, self.height, self.ext = width, width * H // W, ext
        self.tiles, self.page = [], 1
        folder.mkdir(parents=True, exist_ok=True)

    def add(self, g, bgr):
        tile = cv2.resize(bgr, (self.width, self.height), interpolation=cv2.INTER_AREA)
        for color, thick in (((0, 0, 0), 3), ((255, 255, 255), 1)):
            cv2.putText(tile, f"G{g}", (5, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, thick, cv2.LINE_AA)
        self.tiles.append(tile)
        path = self.folder / f"{self.prefix}_{self.page:03d}.{self.ext}"
        if len(self.tiles) == self.cols * self.rows:
            self.flush()
        return path

    def flush(self):
        if not self.tiles:
            return
        board = np.zeros((self.height * self.rows, self.width * self.cols, 3), np.uint8)
        for i, tile in enumerate(self.tiles):
            y, x = i // self.cols * self.height, i % self.cols * self.width
            board[y:y + self.height, x:x + self.width] = tile
        path = self.folder / f"{self.prefix}_{self.page:03d}.{self.ext}"
        save(path, board, (cv2.IMWRITE_JPEG_QUALITY, 95) if self.ext == "jpg" else ())
        self.tiles, self.page = [], self.page + 1

def read_frame(pipe):
    """short read に備え、1フレーム分が揃うまで読む。終端なら None。"""
    buffer = bytearray(SIZE)
    view, filled = memoryview(buffer), 0
    while filled < SIZE:
        count = pipe.readinto(view[filled:])
        if not count:
            require(filled == 0, "フレームが途中で切れています")
            return None
        filled += count
    return np.frombuffer(buffer, np.uint8).reshape(H, W, 3)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("film", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--groups", default="", help="例: '101,102,103;215,216,217'")
    args = parser.parse_args()
    film, out = str(args.film), args.output
    require(args.film.is_file(), "入力ファイルがありません")
    try:
        groups = [[int(g) for g in part.split(",")] for part in args.groups.split(";") if part.strip()]
    except ValueError:
        require(False, "--groups の書式が不正です")
    meta = inspect(film)
    total = meta["frames"]
    require(all(1 <= g <= total for group in groups for g in group), f"G は 1〜{total} で指定してください")
    out.mkdir(parents=True, exist_ok=True)
    require(not any(out.iterdir()), "OUTPUT は空のフォルダを指定してください")

    overview = Sheet(out / "overview", "every30", 5, 6, 240)
    cuts = Sheet(out / "cuts", "every3", 5, 10, 240)
    picked = {g for group in groups for g in group}
    originals, records, seen, previous = {}, [], {}, None
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-noautorotate", "-i", film, "-map", "0:v:0",
           "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as process:
        try:
            while (rgb := read_frame(process.stdout)) is not None:
                g = len(records) + 1
                require(g <= total, "復号フレーム数が ffprobe より多いです")
                digest = hashlib.sha256(rgb).hexdigest()
                bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
                outputs = []
                for sheet, step in ((overview, 30), (cuts, 3)):
                    if (g - 1) % step == 0 or g == total:
                        outputs.append(str(sheet.add(g, bgr).relative_to(out)))
                if g in picked:
                    originals[g] = bgr
                records.append({
                    "G": g, "sha256": digest,
                    "mean_y": float(np.array(cv2.mean(rgb)[:3]) @ [0.2126, 0.7152, 0.0722]),  # BT.709
                    "diff_previous": None if previous is None else float(np.mean(cv2.mean(cv2.absdiff(rgb, previous))[:3])),
                    "same_as_previous": g > 1 and records[-1]["sha256"] == digest,
                    "duplicate_of": seen.get(digest),
                    "source": {"film": film, "frame_index": g - 1, "time_sec": (g - 1) / FPS},
                    "outputs": outputs,
                })
                seen.setdefault(digest, g)
                previous = rgb
        except BaseException:
            process.kill()
            raise
    require(process.returncode == 0, "ffmpeg の復号に失敗しました")
    require(len(records) == total, f"フレーム数が不一致: {len(records)} / {total}")
    overview.flush()
    cuts.flush()

    for number, group in enumerate(groups, 1):
        folder = out / "groups" / f"group{number:02d}"
        compare = Sheet(folder, "compare", 3, (len(group) + 2) // 3, 480, "png")
        for g in group:
            path = folder / f"G{g:06d}.png"
            save(path, originals[g])
            compare.add(g, originals[g])
            records[g - 1]["outputs"] += [str(path.relative_to(out)),
                                          str((folder / "compare_001.png").relative_to(out))]
        compare.flush()

    log = {"film": film, "inspection": meta, "frames": records}
    (out / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
