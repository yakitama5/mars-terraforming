"""配布3本と挿入部の時計・色・音・画像内容。映像の時刻は復号順で測る。"""
import argparse
from contextlib import ExitStack
from fractions import Fraction
from hashlib import sha256
import math
import subprocess

import cv2 as cv
import numpy as np

from clock9 import (N, V8_N, EXTRA, LAST, CUT, CHAPTERS, SPF, FPS, FILM, MUTE, LIGHT, OUT,
                    BASE, PRIOR, check, prior, sha, save, load)
from editor import CLIP, SILENT, CHAPTER_NAMES, PRIOR_KEY, index
from codec import probe, FF
from detail import caption, grid

FRAME = 1280*720*3//2
COLOR = dict(color_range="tv", color_primaries="bt709", color_space="bt709",
             color_transfer="iec61966-2-1", pix_fmt="yuv420p", width=1280, height=720)
cv.setNumThreads(1)


def stream_key(path, stream):
    return subprocess.check_output([*FF, "-i", str(path), "-map", "0:"+stream+":0",
                                    "-c", "copy", "-f", "hash", "-hash", "sha256", "-"],
                                   text=True).strip().split("=")[1]


def inspect(path, count, audio, chapters=False):
    info = probe(path,"-show_streams","-show_chapters")
    vid, = [s for s in info["streams"] if s["codec_type"]=="video"]
    snd = [s for s in info["streams"] if s["codec_type"]=="audio"]
    check(len(snd)==int(audio) and vid["codec_name"]=="h264" and
          vid["avg_frame_rate"]==vid["r_frame_rate"]=="30/1" and
          vid["time_base"]=="1/15360" and vid["start_pts"]==0 and
          vid["duration_ts"]==count*512 and int(vid["nb_frames"])==count,"映像形式または長さ")
    result = dict(file=path.name,size=path.stat().st_size,sha256=sha(path),
                  samples=0,video=stream_key(path,"v"),count=count,colors=COLOR)
    if audio:
        check(snd[0]["codec_name"]=="aac" and snd[0]["start_pts"]==0 and
              snd[0]["sample_rate"]=="48000" and snd[0]["channel_layout"]=="stereo" and
              snd[0]["time_base"]=="1/48000" and snd[0]["duration_ts"]==count*SPF,"音声形式")
        result.update(samples=count*SPF,audio=stream_key(path,"a"))
    cols = "frame=pts,duration,key_frame,"+",".join(COLOR)
    refs = probe(path,"-select_streams","v:0","-show_entries",cols)["frames"]
    check(len(refs)==count and all(row["pts"]==i*512 and row["duration"]==512 and
          all(row[k]==v for k,v in COLOR.items()) for i,row in enumerate(refs)),"PTS、色または解像度")
    if chapters:
        for data,title,g,end in zip(info["chapters"],CHAPTER_NAMES,CHAPTERS,(*CHAPTERS[1:],N+1),strict=True):
            tick = Fraction(data["time_base"])
            check(data["tags"]["title"]==title and refs[g-1]["key_frame"]==1 and
                  abs(tick*data["start"]-Fraction(g-1,FPS))<=Fraction(1,1000) and
                  abs(tick*data["end"]-Fraction(end-1,FPS))<=Fraction(1,1000),f"チャプター {title}")
        result["chapters"] = list(CHAPTERS)
    else:
        check(not info["chapters"],"意図しない章情報")
    return result


def decode(stack,path):
    cmd = [*FF, "-threads", "4", "-i", str(path), "-map","0:v:0","-pix_fmt","yuv420p",
           "-fps_mode","passthrough","-f","rawvideo","pipe:1"]
    return stack.enter_context(subprocess.Popen(cmd,stdout=subprocess.PIPE))


def next_frame(process):
    raw = process.stdout.read(FRAME)
    check(len(raw)==FRAME,"不足した画像")
    return np.frombuffer(raw,"uint8")


def psnr(a,b):
    error = cv.norm(a,b,cv.NORM_L2SQR)/FRAME
    return 100. if error==0 else round(10*math.log10(255**2/error),4)


def compare_crops(home,clip,summary):
    # PSNRが最小のコマを別経路で再度開く。画面内の最も差の大きい領域を等倍で並べる。
    def read(movie,index):
        cmd = [*FF,"-ss",f"{(index-1)/FPS:.9f}","-i",str(movie),"-map","0:v:0",
               "-frames:v","1","-vf","scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=bgr24",
               "-filter_threads","2","-f","rawvideo","pipe:1"]
        return np.frombuffer(subprocess.check_output(cmd),np.uint8).reshape(720,1280,3)
    sheet,details = [],[]
    for label,other in [("v8",PRIOR),("voyage",clip/CLIP),("light",home/LIGHT)]:
        record = summary[label]
        g,value = record["G"],record["min_db"]
        index = {"v8":prior(g),"voyage":g-CUT,"light":g}[label]
        a,b = read(home/FILM,g),read(other,index)
        diff = cv.absdiff(a,b)
        integral = cv.integral(diff.mean(axis=2))
        w,h = 610,340
        scores = integral[h:,w:] - integral[h:,:-w] - integral[:-h,w:] + integral[:-h,:-w]
        y,x = map(int,np.unravel_index(scores.argmax(),scores.shape))
        details.append(dict(G=g,reference=other.name,ref_G=index,PSNR=value,
                            rgb_mae=float(diff.mean()),box=[x,y,x+w,y+h]))
        sheet.append([caption(a[y:y+h,x:x+w],g,"V9"),
                      caption(b[y:y+h,x:x+w],g,f"{label}   {value:.2f} dB")])
    grid(home/"review/worst.png",sheet)
    save(home/"review/worst.json",details)


def compare(folder,clip):
    # 再エンコードでは圧縮の残差が変化する。元のPNGのSHAとは別に、
    # 全画素（Y、Cb、Cr）をV8または44秒単体の同じ原画の復号結果と比べる。
    check(sha(PRIOR)==PRIOR_KEY,"V8の比較元")
    rows = []
    with ExitStack() as stack:
        v8 = decode(stack,PRIOR)
        voyage = decode(stack,clip/CLIP)
        master = decode(stack,folder/FILM)
        light = decode(stack,folder/LIGHT)
        for g in range(1,N+1):
            old = prior(g)
            y = next_frame(master)
            z = next_frame(light)
            prev = next_frame(v8 if old else voyage)
            rows.append(dict(G=g,v8=old,yuv=sha256(y).hexdigest(),light=sha256(z).hexdigest(),
                             source_psnr=psnr(y,prev),light_psnr=psnr(y,z)))
        for process in [master,light,v8,voyage]:
            check(not process.stdout.read(1) and process.wait()==0,"余剰コマ・復号失敗")
    save(folder/"review/frames.json",rows)
    check(len({v["yuv"] for v in rows})==len({v["light"] for v in rows})==N,"YUVの重複")
    def summary(items,k):
        worst = min(items,key=lambda row:row[k])
        return dict(G=worst["G"],min_db=worst[k],median_db=float(np.median([v[k] for v in items])),
                    count=len(items))
    report = dict(v8=summary([v for v in rows if v["v8"]],"source_psnr"),
                  voyage=summary(rows[CUT:LAST],"source_psnr"),light=summary(rows,"light_psnr"))
    compare_crops(folder,clip,report)
    print(report,flush=True)
    return report


def realtime(path, expected, browser=True):
    root = path.parent/"view"/path.stem
    data = load(root/"decode.json")
    check(data["sha256"]==expected["sha256"] and data["frames"]==data["unique"]==expected["count"]
          and data["live"] and abs(data["seconds"]-data["frames"]/FPS)<1.1,"等速復号")
    expected["elapsed"] = data["seconds"]
    if browser:
        proof = load(root/"player.json")
        replay = proof["playback"]
        check(proof["sha256"]==data["sha256"] and replay["total"]==data["frames"] and
              replay["rate"]==1 and replay["dropped"]==0 and not replay["error"] and not proof["errors"]
              and replay["audioBytes"]>0 and abs(replay["elapsed"]-data["frames"]/FPS)<.5,"上映")
        expected["player"] = dict(version=proof["browser"],elapsed=replay["elapsed"],
                                  dropped=replay["dropped"],callback_gaps=len(replay["holes"]))


def confirm_optics(folder, first, expected):
    review = folder/"review"
    phase, optics, limb = load(review/"phase.json"), load(review/"optics.json"), load(folder/"limb.json")
    for info in (phase,optics,limb):
        check(info["sha256"]==expected and info["first"]==first,"接眼部と月の測定対象")
    check([r["G"] for r in phase["frames"]]==list(range(2400,2446)), "月の昼夜境界")
    check([r["G"] for r in optics["arc"]]==list(range(2365,2446)), "月の縁")
    check([r["G"] for r in optics["sight"]]==list(range(1985,2011)), "接眼部")
    check([r["G"] for r in limb["frames"]]==list(range(2380,2506)), "月の陰影")
    check(sum(phase["comparison"]["samples"].values())==821, "試写と本編のカメラ票")
    check(set(optics["files"])=={"detail_"+key+".png" for key in
                                 ("east","west","north","south","eye","paper","peak")}, "再検査の原寸抜粋")
    for name,digest in optics["files"].items():
        check(sha(review/name)==digest,name)
    return dict(phase=phase["summary"],lens=optics["summary"],limb=limb["summary"])


def highlights(home, clip, films):
    # 旧版と挿入部の双方で、別の検品が同じ配布動画を見たことを確認。
    summary = {}
    for name,folder,label in [(FILM,home,"master"),(CLIP,clip,"voyage")]:
        review = folder/"review"
        expected = films[name]
        for key in ("detail","flicker","measured","sync"):
            check(load(review/(key+".json"))["sha256"]==expected,key)
        sync = load(review/"sync.json")
        summit = load(review/"summit.json")["thresholds"]
        water = load(review/"silver.json")
        check(all(x["first"] and not x["lost"] for x in summit),"山腹とのつながり")
        summary[label] = dict(sha256=expected,thresholds=summit,delay_samples=sync["max_delay"],
                              optical=confirm_optics(folder,1 if name==FILM else CUT+1,expected),
                              placements=len(load(review/"alignments.json")),
                              water=dict(ranges=water["ranges"],medians=water["medians"]))
    for layer,key,folder in [("original",None,clip),("master",films[FILM],home),("preview",films[LIGHT],home)]:
        record = load(folder/f"review/joins_{layer}.json")
        check(record["sha256"]==key and record["reference"]==PRIOR_KEY,layer)
        joins = record["joins"]
        check(len(joins)==2 and [j["cut"] for j in joins]==[CUT,LAST],"新旧の接続数")
        for entry in joins:
            cut = entry["cut"]
            check([v["G"] for v in entry["rows"]]==list(range(cut-11,cut+13)),cut)
        summary["joins_"+layer] = [entry["summary"] for entry in joins]
    check(load(home/"review/accents.json")["sha256"]==films[FILM],"同期点の画像照合")
    shape = load(clip/"review/needle_geometry.json")["summary"]
    check(shape["points"]==538 and shape["contact"]==1713 and shape["fixed_drift_mm"]<.001,
          "針先と紙の相対位置")
    summary["needle"] = shape
    save(home/"review/summary.json",summary)


def audit(home, clip, edition):
    order = index(edition,BASE.parent/"order.json")
    check(order==load(home/"order.json") and order[CUT:LAST]==load(clip/"order.json"),"編集順の照合")
    records = []
    for folder,name,count,audio in [(home,MUTE,N,False),(home,FILM,N,True),(home,LIGHT,N,True),
                                     (clip,CLIP,EXTRA,True)]:
        path = folder/name
        record = inspect(path,count,audio,name==LIGHT)
        realtime(path,record,audio)
        records.append(record)
        print(name,record["count"],record["sha256"],flush=True)
    mute, film, light, voyage = records
    check(mute["video"]==film["video"] and light["audio"]==film["audio"],"原版の転記")
    check(voyage["video"]==stream_key(clip/SILENT,"v"),"抜き出しの映像")
    report = compare(home,clip)
    highlights(home,clip,{item["file"]:item["sha256"] for item in records})
    save(home/"review/audit.json",dict(files=records,compared=report,order=sha(home/"order.json")))
    check(report["v8"]["count"]==V8_N and report["voyage"]["count"]==EXTRA,"写した枚数")
    check(min(report[k]["min_db"] for k in ("v8","voyage"))>39.,"比較映像の大きな差")


if __name__=="__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("tag")
    cli.add_argument("--clip",default="CutR3")
    cli.add_argument("--edition",default="PrintR3")
    args = cli.parse_args()
    audit(OUT/args.tag,OUT/args.clip,OUT/args.edition)
