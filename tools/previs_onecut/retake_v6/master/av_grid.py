import hashlib
import re
import unittest
from collections.abc import Iterable

FRAME_BYTES = 1280 * 720 * 3 // 2      # yuv420p = 1382400
TICKS = 48000 // 30                    # 映像1コマ = 1600標本
SAMPLE_BYTES = 2 * 4                   # 2ch f32le
ROW = re.compile(r"\s*,\s*".join([r"([01])"] + [r"([0-9]+)"] * 4 + [r"([0-9a-fA-F]{64})"]))


def av_grid(lines: Iterable[str], video_hashes: Iterable[str], pcm: bytes) -> tuple[int, int, int]:
    """framehashを全行照合し (映像コマ数, 標本数, 音声パケット数) を返す。

    時間基準は映像1/30秒、音声1/48000秒を前提とする。
    コメントは検査しないので、画素形式や寸法はsizeとハッシュで間接的に確かめる。
    """
    expected = [h.lower() for h in video_hashes]
    view = memoryview(pcm)
    frames = samples = packets = last = 0
    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = ROW.fullmatch(line)
        if match is None:
            raise ValueError(f"{number}行目: 書式不正")
        stream, dts, pts, duration, size = map(int, match.groups()[:5])
        digest = match[6].lower()
        if dts != pts:
            raise ValueError(f"{number}行目: dtsとptsが不一致")
        if pts != (samples if stream else frames):
            raise ValueError(f"{number}行目: 欠落、重複または順序不正")
        clock = pts if stream else pts * TICKS
        if clock < last:
            raise ValueError(f"{number}行目: 時刻が逆行")
        last = clock
        if stream == 0:
            if duration != 1 or size != FRAME_BYTES:
                raise ValueError(f"{number}行目: 映像のdurationまたはsizeが不正")
            if frames >= len(expected) or digest != expected[frames]:
                raise ValueError(f"{number}行目: 映像ハッシュ不一致")
            frames += 1
        else:
            start, end = samples * SAMPLE_BYTES, (samples + duration) * SAMPLE_BYTES
            if duration == 0 or size != end - start or end > len(pcm):
                raise ValueError(f"{number}行目: 音声のdurationまたはsizeが不正")
            if digest != hashlib.sha256(view[start:end]).hexdigest():
                raise ValueError(f"{number}行目: 音声ハッシュ不一致")
            samples += duration
            packets += 1
    if not frames or not packets:
        raise ValueError("映像または音声が空")
    if frames != len(expected) or samples * SAMPLE_BYTES != len(pcm):
        raise ValueError("未照合の映像ハッシュまたはPCMが残っている")
    if frames * TICKS != samples:
        raise ValueError("映像と音声の終端が不一致")
    return frames, samples, packets


class AvGridTest(unittest.TestCase):
    def setUp(self):
        # 架空の2コマ = 3200標本。映像は実画素の代わりに短いバイト列のハッシュを使う。
        self.pcm = bytes(i * 7 % 251 for i in range(3200 * SAMPLE_BYTES))
        self.hashes = [hashlib.sha256(b"frame%d" % i).hexdigest() for i in range(2)]
        self.rows = [
            self.video(0), self.audio(0, 1024), self.audio(1024, 1024),
            self.video(1), self.audio(2048, 1024), self.audio(3072, 128),
        ]

    def video(self, n):
        return f"0, {n:10d}, {n:10d}, {1:8d}, {FRAME_BYTES:8d}, {self.hashes[n]}\n"

    def audio(self, pts, count):
        size = count * SAMPLE_BYTES
        data = self.pcm[pts * SAMPLE_BYTES:][:size]
        digest = hashlib.sha256(data).hexdigest()
        return f"1, {pts:10d}, {pts:10d}, {count:8d}, {size:8d}, {digest}\n"

    def bad(self, rows=None, hashes=None, pcm=None):
        with self.assertRaises(ValueError):
            av_grid(self.rows if rows is None else rows,
                    self.hashes if hashes is None else hashes,
                    self.pcm if pcm is None else pcm)

    def test_normal(self):
        lines = ["#format: frame checksums\n", "\n", *self.rows]
        self.assertEqual(av_grid(iter(lines), self.hashes, self.pcm), (2, 3200, 4))

    def test_missing(self):
        for i in range(len(self.rows)):
            with self.subTest(row=i):
                self.bad(self.rows[:i] + self.rows[i + 1:])
        self.bad(rows=[])
        self.bad(rows=[], hashes=[], pcm=b"")

    def test_end_mismatch(self):
        # 映像側は1コマで完結しているが、音声は2コマ分ある。
        self.bad(self.rows[:3] + self.rows[4:], hashes=self.hashes[:1])

    def test_reordered(self):
        r = self.rows
        self.bad([r[0], r[1], r[3], r[2], r[4], r[5]])  # ストリーム間の逆行
        self.bad([r[0], r[2], r[1], r[3], r[4], r[5]])  # 音声内の入れ替え

    def test_corrupted(self):
        pcm = bytearray(self.pcm)
        pcm[-1] ^= 1
        self.bad(pcm=bytes(pcm))
        self.bad(pcm=self.pcm + bytes(SAMPLE_BYTES))
        self.bad(hashes=[self.hashes[0], "0" * 64])
        self.bad(hashes=self.hashes + ["0" * 64])
        first, h = self.rows[0], self.hashes[0]
        for broken in (
            "broken\n",
            first.replace(str(FRAME_BYTES), str(FRAME_BYTES - 1)),
            f"0,0,1,1,{FRAME_BYTES},{h}\n",   # dts != pts
            f"0,0,0,2,{FRAME_BYTES},{h}\n",   # duration不正
            f"2,0,0,1,{FRAME_BYTES},{h}\n",   # 未知のストリーム
        ):
            with self.subTest(line=broken):
                self.bad([broken, *self.rows[1:]])


if __name__ == "__main__":
    unittest.main()
