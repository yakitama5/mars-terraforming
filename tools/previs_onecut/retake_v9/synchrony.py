"""配布MP4を復号。管制の実際の語頭・強勢、全効果音の置き位置とPCMの対応を照合。"""
import argparse
import json
import subprocess

import cv2 as cv
import numpy as np

from clock9 import (N, SPF, EXTRA, CUT, LAST, SFX, OUT, FILM, LIGHT, RATE,
                    from_v8, MARKS, sample, check, load, save, sha, timecode)
from editor import CLIP
from foley import v8, raw, db, rms, tracks, peak

RADIO = "8e0e2c2049de75c2a12212504a17526c556338f52b241c567df6838a0fe61b26"
PLACEMENTS = "bb0532a41be792db233c61a350cfce45ec5991b437890e5123db24e467b55fba"
SHIFT = EXTRA * SPF
cv.setNumThreads(1)


def meter(file):
    result = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-i", str(file),
                             "-map", "0:a:0", "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                            check=True, capture_output=True, text=True)
    data = json.loads(result.stderr[result.stderr.rindex("{"):result.stderr.rindex("}")+1])
    return dict(lufs=float(data["input_i"]), true_peak=float(data["input_tp"]),
                range_lu=float(data["input_lra"]))


def alignment(reference, decoded, center, span=SPF*6):
    # 声や打音単体を推定せず、同じイベントの前後にある両chの合成波形を1標本ずつずらす。
    radius = 1024
    i = max(radius, min(center-SPF, len(reference)-span-radius))
    j = i+span
    ref = reference[i:j]
    search = decoded[i-radius:j+radius]
    check(rms(ref)>1.e-6, f"静音区間 {center}")
    values = cv.matchTemplate(search, ref, cv.TM_CCORR_NORMED)[:,0]
    lag = int(np.argmax(values))-radius
    return dict(delay_samples=lag, correlation=float(values[radius]), window=[i,j],
                reference_db=db(rms(ref)), decoded_db=db(rms(decoded[i:j])))


def splice(base, ref, part, receipt):
    a,b = CUT*SPF, LAST*SPF
    check(ref.shape==(N*SPF,2) and part.shape==(SHIFT,2), "標本数とステレオ")
    check(np.isfinite(ref).all() and peak(ref)<1., "波形の範囲")
    check(np.array_equal(ref[:a],base[:a]) and np.array_equal(ref[b:],base[a:]) and
          np.array_equal(ref[a:b],part), "旧版の前後または挿入部分のPCMが変化")
    check(tracks(ref[:a])==receipt["head"] and tracks(ref[b:])==receipt["tail"], "区間照合")
    edges = []
    for x in (a,b):
        around = np.abs(np.diff(ref[x-SPF:x+SPF],axis=0)).max(axis=1)
        edges.append(dict(sample=x,step_db=db(around[SPF-1]),local_max_db=db(np.max(around))))
    return dict(before=a,added=b-a,after=len(ref)-b,edges=edges,peak_db=db(peak(ref)))


def anchors(cues):
    check(sha(SFX/"radio.json")==RADIO and sha(SFX/"placements.json")==PLACEMENTS,"V8音声の印")
    rows = []
    for item in load(SFX/"radio.json")["events"]:
        word = item["word"]
        g = from_v8(item["G"])
        start = item["start_sample"] + SHIFT
        accent = item["accent"] + SHIFT
        check(g==MARKS[word] and (accent if word=="ignition" else start)==sample(g), word)
        rows.append(dict(type="radio",name=word,G=g,v8=item["G"],sample=start,accent=accent,
                         end=item["end_sample"]+SHIFT))
    check(len(rows)==6 and rows[-1]["sample"]==sample(MARKS["ignition"])-5760,"管制の語頭")
    for orig,row in zip(load(SFX/"placements.json"),cues["prior"],strict=True):
        g = from_v8(orig["event"]["frame"])
        check(row["frame"]==g and row["sample"]==sample(g) and
              row["cue_id"]==orig["event"]["cue_id"],row["label"])
        rows.append(dict(type="v8",name=row["label"],G=g,v8=row["old_G"],sample=sample(g)))
    for row in cues["insert"]:
        g = row["G"]
        check(CUT<g<=LAST and row["start"]==sample(g),row["label"])
        rows.append(dict(type="voyage",name=row["label"],G=g,sample=sample(g)))
    check(len(rows)==6+199+29, "配置件数")
    return rows


def verify(folder, source, clip=False):
    path = folder/(CLIP if clip else FILM)
    cues = load(source/"cues.json")
    check(sha(source/"master.wav")==cues["pcm"], "元の最終ミックス")
    full,part = raw(source/"master.wav"),raw(source/"insert.wav")
    trace = splice(v8(),full,part,cues)
    ref = part if clip else full
    decoded = raw(path)
    check(decoded.shape==ref.shape and np.isfinite(decoded).all(), "AACの復号")
    rows = anchors(cues)
    if clip:
        rows = [r for r in rows if r['type']=="voyage"]
    else:
        check(np.array_equal(decoded,raw(folder/LIGHT)), "軽量版のAAC")
    for item in rows:
        item.update(alignment(ref, decoded, item["sample"]-(CUT*SPF if clip else 0)))
        if item["type"]=="radio":
            item["word_window"] = alignment(ref, decoded, item["sample"]+SPF,
                                            item["end"]-item["sample"])
    moments = {}
    if clip:
        for name,g in {"wave":1331,"sight":1566,"needle":1713,"paper":1755,
                       "pupil":2011,"ridge":2138,"hush":2364,"wind":2520}.items():
            stamp = sample(g)-CUT*SPF
            moments[name] = dict(G=g,time=timecode(g),sample=stamp,**alignment(ref,decoded,stamp))
    else:
        for name,g in {**MARKS, "spray":3287, "water":3303, "thrust":3396, "press":3709,
                       "in":CUT+1, "out":LAST+1}.items():
            stamp = sample(g)
            entry = dict(G=g,time=timecode(g),sample=stamp,**alignment(ref,decoded,stamp))
            section = decoded[stamp-4*SPF:stamp+6*SPF].reshape(10,SPF,2)
            entry["dbfs_G_minus4_to_plus5"] = [round(db(rms(frame)),2) for frame in section]
            moments[name] = entry
    levels = meter(path)
    values = rows+[x["word_window"] for x in rows if "word_window" in x]+list(moments.values())
    result = dict(name=path.name,sha256=sha(path),sample_rate=RATE,channels=2,
                  samples=len(decoded),pcm=cues["pcm"],splice=trace,loudness=levels,
                  decoded=tracks(decoded),min_correlation=min(x["correlation"] for x in values),
                  max_delay=max(abs(x["delay_samples"]) for x in values),
                  word_windows=rows[:6] if not clip else [],moments=moments)
    print(path.name,levels,result["min_correlation"],result["max_delay"],flush=True)
    save(folder/"review/sync.json",result)
    save(folder/"review/alignments.json",rows)
    check(levels["true_peak"]<0., "ピーク")
    check(result["min_correlation"]>.98 and result["max_delay"]==0, "波形の遅れ")
    return result


if __name__=="__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("tag")
    cli.add_argument("--sound",default="FoleyR1")
    cli.add_argument("--clip",action="store_true")
    args = cli.parse_args()
    verify(OUT/args.tag,OUT/args.sound,args.clip)
