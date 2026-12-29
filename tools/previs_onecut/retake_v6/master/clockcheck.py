"""Claude Code (Opus 5.6) のPTS診断を厳密な等間隔検査と照合。ffprobe が復号した時刻を使う。"""
import json
import subprocess
import sys

from fractions import Fraction as F

def check_pts(video, audio, fps=30, rate=48000):
    try:
        fps, rate = F(str(fps)), F(str(rate))
    except (ValueError, ZeroDivisionError) as e:
        raise ValueError(f"fps/rateが不正: {e}") from e
    if fps <= 0 or rate <= 0:
        raise ValueError("fps/rateは正の値が必要")
    data, keys = {}, ("pts", "pkt_pts", "best_effort_timestamp")
    for kind, doc, need in (("video", video, 2), ("audio", audio, 3)):
        try:
            st = next(s for s in doc["streams"] if s.get("codec_type") == kind)
            tb = F(st["time_base"])
            fr = [f for f in doc["frames"] if f.get("media_type", kind) == kind]
            pts = [int(next(f[k] for k in keys if k in f)) * tb for f in fr]
            ns = [int(f["nb_samples"]) for f in fr] if kind == "audio" else []
            sr = int(st["sample_rate"]) if kind == "audio" else 1
        except StopIteration as e:
            raise ValueError(f"{kind}: ストリームまたはフレームPTSがない") from e
        except (KeyError, TypeError, ValueError, AttributeError, ZeroDivisionError) as e:
            raise ValueError(f"{kind}: ffprobe情報が不正: {e!r}") from e
        if tb <= 0 or sr <= 0 or len(pts) < need or any(n <= 0 for n in ns):
            raise ValueError(f"{kind}: 値が非正、またはフレーム不足({len(pts)}<{need})")
        data[kind] = st, tb, pts, ns, sr
    _, vtb, vp, _, _ = data["video"]
    ast, atb, ap, ns, sr = data["audio"]
    # 映像: 直前までの最大PTSとの差を、フレーム間隔の整数倍と比較
    stalls, gaps, irregular, hi, resid = [], [], [], vp[0], F(0)
    for i, t in enumerate(vp[1:], 1):
        d = t - hi
        if d <= 0:
            stalls.append({"frame": i, "pts_sec": t, "back_sec": -d})
            continue
        step = round(d * fps)
        err = d - step / fps
        resid, hi = resid + err, t
        if step > 1:
            gaps.append({"frame": i, "pts_sec": t, "missing": step - 1})
        if step == 0 or abs(err) > vtb:
            irregular.append({"frame": i, "error_sec": err})
    # 音声: PTS差と実サンプル数を比較。末尾フレーム長はクロック判定に使わない
    q, aac = atb * sr, ast.get("codec_name") == "aac"
    errs = [(b - a) * sr - n for a, b, n in zip(ap, ap[1:], ns)]
    first, head = int(aac), errs[0] if aac else F(0)
    jumps = [{"frame": i + 1, "samples": e} for i, e in enumerate(errs)
             if i >= first and abs(e) > 16 + q]
    drift = sum((e for e in errs[first:] if abs(e) <= 16 + q), F(0))
    ppm = float(drift / sum(ns[first:-1]) * 1000000)
    tail = ap[-1] + F(ns[-1], sr) - (hi + 1 / fps)
    pad = F(max(1024, *ns), sr) if aac else F(0)
    checks = {"video_stall": stalls, "video_gap": gaps, "video_irregular": irregular,
              "video_rate": abs(resid) > vtb, "audio_rate": sr != rate,
              "audio_head": abs(head) > 2112 + q, "audio_jump": jumps,
              "audio_clock_drift": abs(drift) > q * (len(jumps) + 1),
              "av_tail": not -1 / fps <= tail <= pad + 1 / fps}
    issues = [k for k, v in checks.items() if v]
    return {"ok": not issues, "issues": issues,
            "video": {"frames": len(vp), "stalls": stalls, "gaps": gaps,
                      "irregular": irregular, "residual_sec": resid},
            "audio": {"frames": len(ap), "sample_rate": sr, "head_samples": head,
                      "jumps": jumps, "drift_samples": drift, "drift_ppm": ppm},
            "av": {"start_sec": ap[0] - vp[0], "tail_sec": tail}}

def probe(path, kind):
    args = ['ffprobe', '-v', 'error', '-select_streams', kind + ':0', '-of', 'json',
            '-show_entries', 'stream=codec_name,codec_type,time_base,sample_rate,duration_ts,start_pts:'
            'frame=media_type,pts,nb_samples', str(path)]
    return json.loads(subprocess.check_output(args))

def strict(video, audio, expected):
    report = check_pts(video, audio)
    results = {}
    for kind, stream in [('video', video), ('audio', audio)]:
        spec = stream['streams'][0]
        clock = F(spec['time_base'])
        scale = 30 if kind=='video' else 48000
        walked = 0
        errors = []
        for idx, frame in enumerate(stream['frames']):
            t = int(frame['pts'])*clock*scale
            if t != walked:
                errors.append((idx+1, str(t-walked)))
            walked += 1 if kind=='video' else int(frame['nb_samples'])
        required = expected if kind=='video' else expected*1600
        surplus = walked-required
        duration = int(spec['duration_ts'])*clock*scale
        ok = (not errors and int(spec['start_pts']) == 0 and duration == required and
              0 <= surplus <= (1023 if spec['codec_name']=='aac' else 0))
        results[kind] = dict(ok=ok, clock=str(clock), first_errors=errors[:8],
            error_count=len(errors), required=required, decoded=walked, padding=surplus,
            duration=str(duration))
    return dict(ok=report['ok'] and all(d['ok'] for d in results.values()), checks=results, diagnosis=report)

def run(path, expected, out):
    from pathlib import Path
    import hashlib
    data=strict(probe(path, 'v'),probe(path, 'a'),expected)
    with open(path, 'rb') as src:
        data['sha256']=hashlib.file_digest(src, 'sha256').hexdigest()
    Path(out).write_text(json.dumps(data,ensure_ascii=False,default=str,indent=2)+'\n')
    print(data['ok'], data['checks'], data['diagnosis']['issues'])
    if not data['ok']:raise RuntimeError('PTS検査に不合格')

if __name__ == '__main__':run(sys.argv[1],int(sys.argv[2]),sys.argv[3])
