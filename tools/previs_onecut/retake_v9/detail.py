"""局所の再検査。1倍の抜きと時間順の全接続を配布用の復号から出す。"""
import argparse
import subprocess

import numpy as np
import cv2 as cv

from clock9 import (OUT, FILM, CUT, LAST, START, N, timecode, check, save, load, sha)
from codec import FF
from screen import label
from editor import CLIP

cv.setNumThreads(1)


def grid(dest, rows):
    check(cv.imwrite(str(dest),np.vstack([np.hstack(row) for row in rows]),
                     [cv.IMWRITE_PNG_COMPRESSION,2]),dest.name)


def caption(image, g, note=""):
    footer = np.zeros((20,image.shape[1],3),np.uint8)
    return np.vstack((image, label(footer,f"G{g} {timecode(g)} {note}")))


def evidence(folder, full):
    movie = folder/(FILM if full else CLIP)
    out = folder/"review"
    low, high = (1,N) if full else (CUT+1,LAST)
    events = load(out/"flicker.json")
    check(events["sha256"]==sha(movie),"検査したファイル")
    candidates = [v for v in events["top"] if START[0]<v["G"]<LAST][:8]
    needle = range(1711,1717)
    seams = [CUT, LAST] if full else []
    extra = (list(range(3324,3332))+list(range(3675,3683))) if full else []
    picks = {*needle,*extra}
    for event in candidates:
        picks.update(range(event["G"]-1,event["G"]+2))
    for cut in seams:
        picks.update(range(cut-11,cut+13))
    command = [*FF,"-threads","4","-i",str(movie),"-map","0:v:0","-vf",
               "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=bgr24",
               "-fps_mode","passthrough","-filter_threads","2","-f","rawvideo","pipe:1"]
    frames = {}
    with subprocess.Popen(command,stdout=subprocess.PIPE) as proc:
        for g in range(low,high+1):
            buf = proc.stdout.read(720*1280*3)
            check(len(buf)==720*1280*3,f"復号 G{g}")
            if g in picks:
                frames[g] = np.frombuffer(buf,"uint8").reshape(720,1280,3)
        check(not proc.stdout.read(1),"余分なコマ")
    check(proc.returncode==0 and picks==set(frames),"抜粋の欠落")
    tip = []
    light = {}
    for g in needle:
        area = frames[g][:369,475:820]
        light[g] = int(np.count_nonzero(cv.cvtColor(area,cv.COLOR_BGR2GRAY)>230))
        tip.append(caption(area,g,f">230: {light[g]}"))
    grid(out/"tip.png",[tip[:3],tip[3:]])
    if candidates:
        rows = []
        for candidate in candidates:
            x,y = candidate["xy"]
            u,v = np.clip([x-168,y-72],0,[1280-336,720-144])
            g = candidate["G"]
            rows.append([caption(frames[i][v:v+144,u:u+336],i,
                         f"x{u} y{v} {candidate['ratio']:.2f}x" if i==g else "")
                         for i in range(g-1,g+2)])
        grid(out/"contrast.png",rows)
    for cut in seams:
        grid(out/f"join{cut}.png",[[caption(cv.resize(frames[g],(360,202),interpolation=cv.INTER_AREA),g)
                             for g in range(i,i+4)] for i in range(cut-11,cut+13,4)])
    if extra:
        grid(out/"contacts.png",[[caption(cv.resize(frames[g],(416,234),interpolation=cv.INTER_AREA),g)
                                   for g in extra[j:j+4]] for j in range(0,len(extra),4)])
    summary = dict(sha256=events["sha256"],roi=[475,0,820,369],above_230=light,
                   contrast=candidates,ratio_above_9=[e for e in events["rows"]
                   if not e["edit"] and e.get("ratio",0)>9])
    save(out/"detail.json",summary)
    print(light,[(v['G'],v['ratio']) for v in candidates])
    check(light[1714]>.7*min(light[1713],light[1715]) and min(light.values())>40,"針の反射")
    return summary


if __name__=="__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("tag")
    cli.add_argument("--final",action="store_true")
    args = cli.parse_args()
    evidence(OUT/args.tag,args.final)
