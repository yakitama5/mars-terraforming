"""nanolizeが挙げた候補と前後4枚を照合。音は復号波形の前後0.3秒と発音中のキュー。"""
from pathlib import Path
from hashlib import sha256
import subprocess
import sys

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "master"))
from timeline import OUT, SOUND, SR, read, dump, sha
from gates import book


def nearby(frames, records, center, region):
    result, strip = [], []
    x1, y1, x2, y2 = region or (0, 0, 1, 1)
    for g in range(max(1, center - 2), min(len(records), center + 2) + 1):
        a = cv2.imread(str(frames / f"{g:04}.png"))
        assert sha256(a.tobytes()).hexdigest() == records[g - 1]["rgb"]
        h, w = a.shape[:2]
        box = a[round(h*y1):round(h*y2), round(w*x1):round(w*x2)]
        lum = cv2.transform(box, np.array([[.0722, .7152, .2126]], "f"))
        result.append(dict(frame=g, mean=round(float(lum.mean()), 3),
                           std=round(float(lum.std()), 3)))
        full = cv2.resize(a, (320,180), interpolation=cv2.INTER_AREA)
        if (x1, y1, x2, y2) != (0,0,1,1):
            cv2.rectangle(full, (int(320*x1), int(180*y1)), (int(320*x2), int(180*y2)),
                          (11, 160, 249), 1)
        # 中心の位置を固定して連続するコマの画素を原寸で並べる。
        x = int(np.clip(w*(x1+x2)/2-160, 0, w-320))
        y = int(np.clip(h*(y1+y2)/2-90, 0, h-180))
        header = np.zeros((24,320,3), np.uint8)
        cv2.putText(header, f"G{g}     Y {lum.mean():.1f}", (6,17),
                    cv2.FONT_HERSHEY_SIMPLEX, .52, (36,190,255) if g==center else (207,207,207), 1, cv2.LINE_AA)
        strip.append(np.vstack([header, full, a[y:y+180,x:x+320]]))
    return result, np.hstack(strip)


def listen(pcm, cues, times):
    t0, t1 = times
    i0, i1 = max(0, round((t0-.3)*SR)), min(len(pcm), round((t1+.3)*SR))
    width = SR//100
    points = []
    for i in range(i0, i1-width+1, width):
        segment = pcm[i:i+width].astype("f8")
        rms = np.sqrt(np.mean(segment**2))
        points.append([round(i/SR,5), round(float(20*np.log10(max(rms,1e-9))),3),
                       float(np.max(np.abs(segment))), int(np.count_nonzero(segment))])
    active = []
    for cue in cues:
        a = cue["start_sample"] / SR
        event = cue["event"]
        b = a + event["duration_sec"]
        if a < i1/SR and b > i0/SR:
            active.append(dict(label=event["label"], start=a, end=b,
                               fade_in=event.get("fade_in"), fade_out=event.get("fade_out")))
    return dict(columns=["time","rms_dbfs","peak","nonzero"], levels=points, cues=active)


def collect(d, c):
    job = book("D",d)
    probe = job / "qc/qc.json"
    qc = read(probe)
    av = read(job/"mux.json")
    stage = book("C",c) / "show"
    frames = read(stage / "frames.json")
    cues = read(OUT / "rescore/placements.json")
    assert sha(SOUND)==av["sha256"] and sha(SOUND)!=av["video"]
    assert read(book("C",c)/"encoded.json")["sha256"]==av["video"]
    assert len(frames)==av["frames"]==qc["frames"]
    audio = subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(SOUND),"-map",
                                     "0:a:0","-c:a","pcm_f32le","-f","f32le","-"])
    assert sha256(audio).hexdigest()==av["decoded_pcm"]
    pcm = np.frombuffer(audio, dtype="<f4").reshape((-1,2))
    assert len(pcm)==av["samples"]
    folder=probe.parent/"neighbors"
    folder.mkdir(exist_ok=True)
    results = {}
    for f in qc["findings"]:
        if f["severity"]!="review":
            continue
        choice=results[f["id"]]=dict(kind=f["kind"])
        if "time" in f:
            choice.update(listen(pcm,cues,f["time"]))
        if "frames" in f:
            pictures=[]
            for g in sorted(set(f.get("at") or f["frames"])):
                data, sheet = nearby(stage/"decoded",frames,g,f.get("where"))
                path = folder / f"{f['id']}_{g:04}.png"
                assert cv2.imwrite(str(path),sheet)
                pictures.append(dict(G=g, name=path.name, sha=sha(path), readings=data))
            choice.update(views=pictures)
    assert len(results)==qc["review"]
    dump(folder/"exam.json",dict(qc=sha(probe), film=av["sha256"], code=sha(Path(__file__)),
                                findings=results))
    print(len(results), "件の候補を復号と照合")


if __name__=="__main__":
    collect(*sys.argv[1:])
