"""無音の仮撮影と上映版の1倍速復号。上映中に全コマを30 fpsの順に記録する。"""
from pathlib import Path
import argparse
import hashlib
import subprocess
import time

import cv2 as cv
import numpy as np

from codec import FF, RGB, TAGS, SCALE, probe
from clock9 import BASE, OUT, FPS, LAST, CUT, START, N, check, save, sha, timecode

cv.setNumThreads(1)


def make_proof(tag):
    home = OUT/tag
    first = START[4]
    movie = home/"Discovery.mp4"
    brief = home/"Return.mp4"
    # 05〜08 のみの無音版と、旧G1231から海・窓まで付けた無音版。
    for path, count in ((movie, LAST-first+1), (brief, LAST-first+1+270)):
        width = cv.imread(str(home/"plates"/f"{first}.png")).shape[1]
        h = width*9//16
        temp = path.with_suffix(".writing.mp4")
        cmd = [*FF,"-y","-f","rawvideo","-pixel_format","bgr24","-video_size",f"{width}x{h}",
               "-framerate","30","-i","pipe:0","-an","-vf",RGB,"-c:v","libx264","-preset","fast",
               "-crf","11","-threads","5","-g","30","-movflags","+faststart",*TAGS,*SCALE,str(temp)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for g in range(first, first+count):
                name = home/f"plates/{g}.png" if g<=LAST else BASE/f"{g-(LAST-CUT)}.png"
                image = cv.imread(str(name))
                check(image is not None, str(name))
                if len(image)!=h:
                    image = cv.resize(image,(width,h),interpolation=cv.INTER_AREA)
                proc.stdin.write(image.tobytes())
        check(proc.returncode==0,"仮撮影の圧縮")
        temp.replace(path)
        print(path,sha(path),count,flush=True)


def label(frame,text):
    cv.rectangle(frame,(0,0),(8+7*len(text),16),(10,12,17),-1)
    cv.putText(frame,text,(3,12),cv.FONT_HERSHEY_SIMPLEX,.37,(218,223,252),1,cv.LINE_AA)
    return frame


def reel(path, first, count, live=False, stem="view", columns=10, step=10, size=160):
    # 一覧用には時刻を加え、MP4自体には番号を焼かない。映像を間引かず復号する。
    out = path.parent / stem / path.stem
    out.mkdir(exist_ok=True,parents=True)
    key = sha(path)
    streams = probe(path,"-show_streams")["streams"]
    video, = [s for s in streams if s["codec_type"]=="video"]
    sound = any(s["codec_type"]=="audio" for s in streams)
    w,h = video["width"],video["height"]
    check(video["avg_frame_rate"]=="30/1" and int(video["nb_frames"])==count, "上映時計")
    check(video["time_base"]=="1/15360" and video["start_pts"]==0 and video["duration_ts"]==512*count,"PTS")
    frames = probe(path,"-select_streams","v:0","-show_entries","frame=pts,duration")["frames"]
    check([q['pts'] for q in frames]==list(range(0,512*count,512)) and
          all(q['duration']==512 for q in frames),"時刻の飛び")
    cmd = [*FF,"-threads","4"]
    if live:
        cmd += ["-readrate","1","-readrate_initial_burst","0"]
    cmd += ["-i",str(path),"-map","0:v:0","-fps_mode","passthrough",
            "-vf","scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=bgr24",
            "-filter_threads","2","-f","rawvideo","pipe:1"]
    audio = out/"listen.wav"
    if sound:
        cmd += ["-map","0:a:0","-ar","48000","-c:a","pcm_f32le","-y",str(audio)]
    started = start = time.monotonic()
    digests = set()
    timing, metrics = [], []
    end = first+count-1
    sub = max(size*9//16,1)
    previous = None
    index = 0
    while_row = []
    every = columns*step
    cuts = [*START,LAST+1,2705,3177,3327,3678]
    show = set(cuts+[1855,1931,1955,2017,2035,2080,2095,2112,2119,2138,2145,2146,2151,2162,2176,
                     2201,2247,2265,2299,2320,2365,2380,2390,2400,2415,2440,2490,2492,2520,2550])
    show.update([1,106,361,801,1085,1186,1219,1229,1230,1231,1242,1254,1270,1275,1282,1292,1331,1333,1343,1361,1396,1425,1472,
                 1488,1496,1500,1501,1504,1521,1554,1560,1565,1566,1567,1570,1580,1594,1610,1621,1640,1677,
                 1691,1704,1712,1713,1714,1715,1716,1727,1736,1739,1740,2539,2562,2644,2688,2822,3138,
                 3177,3207,3237,3267,3287,3297,3303,3323,3325,3326,3327,3328,3329,3336,3396,3453,3460,
                 3551,3585,3644,3674,3677,3678,3679,3681,3690,3709,3714,3728,3796,3945,4060,4112,4504])
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        for g in range(first,end+1):
            raw = proc.stdout.read(w*h*3)
            check(len(raw)==w*h*3,f"欠落 G{g}")
            if g == first:
                start = time.monotonic()
            if live:
                # デコーダの初期バッファ・先読みと、コマを渡す上映時計を分離する。
                delay = start+(g-first)/FPS-time.monotonic()
                if delay > 0.:
                    time.sleep(delay)
            digests.add(hashlib.sha256(raw).digest())
            frame = np.frombuffer(raw,"uint8").reshape(h,w,3)
            y = cv.cvtColor(frame,cv.COLOR_BGR2GRAY)
            diff = 0. if previous is None else float(cv.absdiff(y,previous).mean())
            previous = y
            metrics.append([g,round(float(y.mean()),4),round(diff,4)])
            if (g-first)%30==0:
                timing.append([g,round(time.monotonic()-start,3)])
            if g in show or g in {1746,1766,1885,1896,1916,1936,2006,2045,2116,2126,2231,2321,2335,2426,2466,2510,2546,2556,2734,2760,2788,2820} or any(-1<=g-k<=1 for k in cuts):
                cv.imwrite(str(out/f"G{g:04}.png"),frame)
            if index==0:
                sheet = np.zeros((sub*step,size*columns,3),np.uint8)
            i,j = divmod(index,columns)
            tiny = cv.resize(frame,(size,sub),interpolation=cv.INTER_AREA)
            if j==0:
                label(tiny, str(g))
            sheet[i*sub:(i+1)*sub,j*size:(j+1)*size] = tiny
            index += 1
            if index==every or g==end:
                cv.imwrite(str(out/f"roll{g-index+1:04}-{g:04}.jpg"),sheet[:(i+1)*sub],[cv.IMWRITE_JPEG_QUALITY,91])
                index = 0
            if g==first or g==end or (g-first)%10==5 or g in cuts or g+1 in cuts:
                while_row.append(label(cv.resize(frame,(288,162),interpolation=cv.INTER_AREA),str(g)))
        check(not proc.stdout.read(1),"余剰コマ")
    seconds = time.monotonic()-start
    check(proc.returncode==0 and len(digests)==count,f"復号または重複 {len(digests)}/{count}")
    for i in range(0,len(while_row),30):
        blocks = while_row[i:i+30]
        while len(blocks)%5:
            blocks.append(np.zeros_like(blocks[0]))
        board = np.vstack([np.hstack(blocks[j:j+5]) for j in range(0,len(blocks),5)])
        cv.imwrite(str(out/f"route{i//30+1:02}.jpg"),board,[cv.IMWRITE_JPEG_QUALITY,94])
    result = dict(name=path.name,sha256=key,first=first,last=end,frames=count,unique=len(digests),
                  width=w,height=h,seek=timecode(first),fps=30,time_base=video["time_base"],
                  pts_step=512,sound=sound,live=live,setup_seconds=round(start-started,3),seconds=round(seconds,3),timing=timing,metrics=metrics)
    save(out/"decode.json",result)
    print(out, count, round(seconds,3), len(digests),flush=True)
    if live:
        check(abs(seconds-count/FPS)<1.1,"上映時間")


if __name__=="__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("file")
    cli.add_argument("--make",action="store_true")
    cli.add_argument("--live",action="store_true")
    cli.add_argument("--first",type=int,default=1)
    cli.add_argument("--count",type=int,default=N)
    cli.add_argument("--stem",default="view")
    args = cli.parse_args()
    if args.make:
        make_proof(args.file)
    else:
        reel(Path(args.file),args.first,args.count,args.live,args.stem)
