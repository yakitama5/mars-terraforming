"""Claude Code (Opus 5.6) 作。映像1 tickと音声1標本を別々に動かす回帰試験。"""
import unittest
from clockcheck import strict

N = 30  # 映像30コマ=1秒。音声は正味48000サンプル=47フレーム(padding 128)

def probe(kind, pts, net, start=0):
    video = kind == "video"
    rate, dur = (15360, 512) if video else (48000, 1024)
    extra = {} if video else {"nb_samples": 1024, "channels": 2}
    frames = [{"media_type": kind, "stream_index": 0, "pts": p, "pts_time": f"{p / rate:.6f}",
               "best_effort_timestamp": p, "duration": dur,
               "duration_time": f"{dur / rate:.6f}", **extra} for p in pts]
    stream = {"index": 0, "codec_type": kind, "codec_name": "h264" if video else "aac",
              "time_base": f"1/{rate}", "start_pts": start, "start_time": f"{start / rate:.6f}",
              "duration_ts": net, "duration": f"{net / rate:.6f}", "nb_frames": str(len(pts))}
    stream.update({"r_frame_rate": "30/1", "avg_frame_rate": "30/1"} if video
                  else {"sample_rate": "48000", "channels": 2})
    return {"frames": frames, "streams": [stream]}

def vpts(n=N): return [i * 512 for i in range(n)]
def apts(n=N): return [i * 1024 for i in range(-(-n * 1600 // 1024))]
def shift(pts, d, lo=0, hi=None):
    return [p + d if lo <= i < (hi or len(pts)) else p for i, p in enumerate(pts)]

class ClockCheckTest(unittest.TestCase):
    def check(self, ok, v=None, a=None, n=N, vnet=None, anet=None, start=0, expected=None):
        video = probe("video", vpts(n) if v is None else v, n * 512 if vnet is None else vnet)
        audio = probe("audio", apts(n) if a is None else a, n * 1600 if anet is None else anet, start)
        self.assertIs(strict(video, audio, n if expected is None else expected)["ok"], ok)
    def test_normal(self): self.check(True)
    def test_padding_zero(self): self.check(True, n=16)
    def test_padding_960(self): self.check(True, n=9)
    def test_video_duplicate(self): self.check(False, v=vpts()[:11] + vpts()[10:])
    def test_video_duplicate_same_count(self): self.check(False, v=shift(vpts(), -512, 10, 11))
    def test_video_extra_retimed(self): self.check(False, v=vpts(N + 1), vnet=(N + 1) * 512)
    def test_video_missing(self): self.check(False, v=vpts()[:10] + vpts()[11:])
    def test_video_missing_tail(self): self.check(False, v=vpts()[:-1], vnet=(N - 1) * 512)
    def test_video_one_tick(self):
        for d in (-1, 1):
            with self.subTest(d=d): self.check(False, v=shift(vpts(), d, 10, 11))
    def test_audio_one_sample_midway(self):
        for d, hi in ((-1, 21), (1, 21), (-1, None), (1, None)):
            with self.subTest(d=d, hi=hi): self.check(False, a=shift(apts(), d, 20, hi))
    def test_audio_start_offset(self):
        for d, start in ((1, 1), (1, 0), (1024, 1024), (-1, -1)):
            with self.subTest(d=d, start=start): self.check(False, a=shift(apts(), d), start=start)
    def test_audio_missing_middle(self): self.check(False, a=apts()[:20] + apts()[21:])
    def test_audio_missing_tail(self): self.check(False, a=apts()[:-1])
    def test_audio_extra_tail(self): self.check(False, a=apts() + [len(apts()) * 1024])
    def test_duration_mismatch(self):
        for kw in ({"anet": 47999}, {"anet": 48001}, {"vnet": 15359}, {"vnet": 15361}):
            with self.subTest(**kw): self.check(False, **kw)
    def test_expected_mismatch(self): self.check(False, expected=N + 1)

if __name__ == "__main__":
    unittest.main()
