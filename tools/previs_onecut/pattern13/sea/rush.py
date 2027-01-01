"""現行の帆から通した仮撮影。上映G、実カメラの投影、等速復号を別に残す。"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import subprocess
from pathlib import Path
import sys
import time

import cv2 as cv
import numpy as np

BASE = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(BASE/"pattern13"),str(BASE/"retake_v9")]

from clock9 import OUT, check, load, save, sha, timecode
from codec import FF, SCALE, RGB, TAGS, probe
from develop import read
from develop13 import finish, lantern
from screen import label, reel
from sea.sky import develop


def plate(take,g,width):
    old = cv.imread(str(OUT/f"PrintR3/plates/{g}.png"))
    h = width*9//16
    check(old is not None,g)
    old = cv.resize(old,(width,h),interpolation=cv.INTER_AREA)
    if g<=1290:
        return old
    path = take/f"raw/{g}.png"
    card = load(take/f"camera/{g}.json")
    check(card["G"]==g and card["raw"]==sha(path),path.name)
    image = develop(g, read(path).astype("f"), card["camera"])
    return finish(g,lantern(g,image))


def assemble(take,first,last,tag,follow=False,saved=False):
    job = take/tag
    width = load(take/"take.json")["width"]
    h = width*9//16
    frames = list(range(first,last+1))
    job.mkdir(parents=True,exist_ok=True)
    check(not (job/"report.json").exists(), "検査を完了した出力は維持")
    (job/"plates").mkdir(exist_ok=True)
    def write(g):
        path = job/f"plates/{g}.png"
        if saved:
            check(path.exists() and read(path).shape[:2]==(h,width),f"現像済コマ G{g}")
            if g>1290:
                record = load(take/f"camera/{g}.json")
                check(record["G"]==g and record["raw"]==sha(take/f"raw/{g}.png"),f"撮影票 G{g}")
            return g,sha(path)
        if follow and g>1290:
            remaining = time.monotonic()+120.
            while not (take/f"camera/{g}.json").exists():
                check(time.monotonic()<remaining, f"撮影待ち G{g}")
                time.sleep(.6)
        image = plate(take,g,width)
        check(cv.imwrite(str(path),image,[cv.IMWRITE_PNG_COMPRESSION,3]),str(path))
        return g,sha(path)
    with ThreadPoolExecutor(max_workers=3) as pool:
        prints = dict(pool.map(write,frames))
    images = []
    metrics = []
    blocked = []
    for g in frames:
        p = job/f"plates/{g}.png"
        new = read(p)
        old = cv.resize(read(OUT/f"PrintR3/plates/{g}.png"),(width,h),interpolation=cv.INTER_AREA)
        y = cv.cvtColor(new,cv.COLOR_BGR2GRAY)
        record = dict(G=g,time=timecode(g),mean=float(y.mean()),clipped=int(np.count_nonzero(y>=250)))
        if g>first:
            record["mad"] = float(cv.absdiff(y,prev).mean())
        prev = y
        if g>1290:
            cam = load(take/f"camera/{g}.json")["camera"]
            record.update(clearance_m=cam["clearance"],source_camera_m=cam.get("sail_local"),
                          mast_xy=cam["mast"],bow_xy=cam["bow"],stern_xy=cam["stern"],
                          focal_mm=cam["view"]["focal"]*36./1280.)
            if "navigator" in cam:
                actor = cam["navigator"]
                record.update(eyes=actor["frame"]["eye.L"],wheel=actor["frame"]["centre"],
                    hands={label:actor["actor_pose"][label]["scale"] for label in
                           ("RightHand","LeftHand","RightFoot","LeftFoot")},
                    sight_delta_mm=actor["sight_delta_mm"],plume=cam["plume"])
                if 1477<=g<=1498:
                    if max(actor["sight_delta_mm"])>=.2 or actor["view_block"] or actor.get("sky_obstacle"):
                        blocked.append(dict(G=g,error_mm=actor["sight_delta_mm"],inside=actor["view_block"],
                                            outside=actor.get("sky_obstacle")))
            if g<=1295:
                eye = load(OUT/f"PlateR3/camera/{g}.json")["camera"]["eye"]
                record["position_delta_m"] = float(np.linalg.norm(
                    np.array(cam["sail_local"])-[eye[0],-eye[2],eye[1]]))
                record["print_delta"] = float(cv.absdiff(new,old).mean())
        if g in {1261,1273,1283,1289,1290,1291,1292,1295,1303,1315,1320,1321,1325,1331,1342,1350,1362,1371,1380,
                 1381,1390,1405,1419,1431,1444,1455,1466,1475,1485,1497,1500,1501,1509,1514,1519,1524,1529,1537,1543,1549,1554,1559,1562,
                 1565,1573,1578,1580,1585,1595,1610,1620,1621,1632,1648,1659,1665,
                 1674,1685,1691,1700,1705,last}:
            row = np.hstack([label(old,f"R1 G{g}"),label(new,f"P13 G{g}")])
            images.append(row)
        metrics.append(record)
    for i in range(0,len(images),6):
        cv.imwrite(str(job/f"compare_{1+i//6}.jpg"),np.vstack(images[i:i+6]),[cv.IMWRITE_JPEG_QUALITY,96])
    movie = job/f"Sea_G{first}-{last}.mp4"
    temp = movie.with_suffix('.writing.mp4')
    cmd = [*FF,"-y","-framerate","30","-start_number",str(first),"-i",str(job/"plates/%04d.png"),
           "-frames:v",str(len(frames)),"-an","-vf",RGB,"-c:v","libx264","-preset","fast",
           "-crf","10","-threads","5","-g","30","-movflags","+faststart",*TAGS,*SCALE,str(temp)]
    subprocess.run(cmd,check=True)
    temp.replace(movie)
    reel(movie,first,len(frames),True,size=240,columns=5,step=7)
    stream, = probe(movie,"-select_streams","v:0","-show_streams")["streams"]
    tags = {tag:stream[tag] for tag in ('color_space','color_transfer','color_primaries','color_range')}
    check(list(tags.values())==['bt709','iec61966-2-1','bt709','tv'],str(tags))
    save(job/"report.json",dict(first=first,last=last,color=tags,prints=prints,frames=metrics,blocked=blocked,
        movie=sha(movie),finish=sha(BASE/"pattern13/develop13.py"),develop=sha(Path(__file__).with_name("sky.py")),check=sha(Path(__file__))))
    # 不合格テイクも動きと問題の位置が確認できるように試写まで残す。
    check(not blocked,f"二孔の確認を要するコマ {blocked}")
    return movie


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('take')
    parser.add_argument('--first',type=int,default=1261)
    parser.add_argument('--last',type=int,default=1392)
    parser.add_argument('--tag',default='Proof')
    parser.add_argument('--follow',action='store_true')
    parser.add_argument('--saved',action='store_true')
    args = parser.parse_args()
    base = OUT/"Pattern13"/"Sea"
    take = base/args.take
    check((take/args.tag).resolve().is_relative_to(base), "出力先")
    print(assemble(take,args.first,args.last,args.tag,args.follow,args.saved))
