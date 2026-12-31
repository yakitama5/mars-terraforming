"""05〜08の技術再検査。原寸抜粋、接眼部での光軸、満ちる月と空の境界を照合。"""
import argparse
import math
from pathlib import Path
import subprocess

import cv2 as cv
import numpy as np

from clock9 import OUT, check, load, save, sha
from codec import FF, probe
from screen import label

cv.setNumThreads(1)


def sight(take):
    """tube.py の筒身に対し、撮影時に記録した姿勢から独立に画面座標を計算。"""
    pitch = math.radians(10.8)
    axis = np.array([0., math.cos(pitch), math.sin(pitch)])
    base = np.array([0., 0., .076])
    history = []
    for g in range(1985,2011):
        cam = load(take/f"camera/{g}.json")["camera"]
        view = cam["view"]
        rotation = np.array(view["rotation"]).reshape(3,3)
        origin = np.array(view["eye"])
        center = np.array(view["center"])*[1280,720]
        check(np.max(np.abs(rotation.T@rotation-np.eye(3)))<2e-6,g)

        def project(v):
            x,y,z = rotation.T@v
            check(z<0,g)
            return center+np.array([-x,y])*view["focal"]/z

        ray = project(axis)
        pupil = project(base+axis*.007-origin)
        front = project(base+axis*.875-origin)
        error = max(math.dist(point,reported[:2]) for point,reported in (
            (pupil,cam["pupil"]), (front,cam["objective"]), (ray, cam["moon"]["disk"])))
        history.append(dict(G=g, ray=ray.tolist(), pupil=pupil.tolist(), front=front.tolist(),
                            residual_px=error, off_axis_mm=float(1000*np.linalg.norm(np.cross(origin-base,axis))),
                            pupil_to_ray_px=math.dist(pupil,ray),front_to_ray_px=math.dist(front,ray)))
    return history


def perimeter(cam, plate, frame):
    """外周の全方向で半径±8画素を原画と比較。画面外を折り返して測定しない。"""
    cx,cy,r = cam["disk"]
    angle = np.arange(1440)*math.tau/1440.
    dist = np.arange(-8,9)[None,:]
    x = cx+np.cos(angle[:,None])*(r+dist)-.5
    y = cy+np.sin(angle[:,None])*(r+dist)-.5
    keep = ((0<=x)&(x<=1279)&(0<=y)&(y<=719)).all(axis=1)
    # 右が昼側。太陽の方位に沿って投影した月の縁を二分する。
    light = np.cos(angle+math.radians(cam["bearing"]))>0
    def samples(img):
        return cv.remap(img[:,:,1].astype("f"),x.astype("f"),y.astype("f"),cv.INTER_LINEAR)
    src, screen = samples(plate), samples(frame)
    values = {}
    for key, mask in [("day",light),("night",~light)]:
        ok = keep & mask
        if not ok.any():
            values[key] = {"angles":0}
            continue
        d = np.abs(src[ok]-screen[ok])
        values[key] = dict(angles=int(ok.sum()),mae=round(float(d.mean()),4),
            p99=round(float(np.percentile(d,99)),3), max=round(float(d.max()),3),
            inside_minus_out=round(float(np.mean(screen[ok,:4]-screen[ok,-4:])),3))
    return values


def decode_709(movie, first, start, end):
    video, = probe(movie, "-select_streams","v:0","-show_streams")["streams"]
    check(first<=start<=end and video["avg_frame_rate"]=="30/1" and video["start_pts"]==0
          and (video["width"],video["height"])==(1280,720)
          and video["color_space"]=="bt709" and video["color_range"]=="tv",movie.name)
    # 時刻の丸めを避け、先頭から復号した番号で切る。RGB変換時は上映のBT.709を明示する。
    vf=(f"trim=start_frame={start-first}:end_frame={end-first+1},setpts=PTS-STARTPTS,"
        "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=bgr24")
    cmd=[*FF,"-threads","6","-i",str(movie),"-map","0:v:0","-vf",vf,
         "-filter_threads","2","-fps_mode","passthrough","-f","rawvideo","pipe:1"]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        for g in range(start,end+1):
            data=proc.stdout.read(1280*720*3)
            check(len(data)==1280*720*3,g)
            im=np.frombuffer(data,"uint8").reshape(720,1280,3)
            yield g,im
        check(not proc.stdout.read(1),"復号の範囲")
    check(proc.returncode==0,"映像の復号")


def detail(movie, first, take, edition):
    folder = movie.parent/"review"
    folder.mkdir(parents=True, exist_ok=True)
    optics = sight(take)
    peak = max(item["residual_px"] for item in optics)
    steady = [item for item in optics if item["G"]>=2000]
    summary = dict(reprojection_px=peak, off_axis_mm=max(item["off_axis_mm"] for item in steady),
                   pupil_to_ray_px=max(item["pupil_to_ray_px"] for item in steady),
                   front_to_ray_px=max(item["front_to_ray_px"] for item in steady))
    check(all(v<.01 for v in summary.values()),f"接眼時のずれ {summary}")
    frames = []
    sheets = {}
    def cell(key, frame, n, g, cols, rows, u, v, width, height):
        """1:1で切り出す。余白は暗灰色。画面外の部分を補間しない。"""
        if key not in sheets:
            sheets[key]=np.full((rows*(height+18),width*cols,3),19,np.uint8)
        a,b = (n%cols)*width,(n//cols)*(height+18)
        box=sheets[key][b:b+height,a:a+width]
        l,t=round(u-width/2),round(v-height/2)
        left,right=max(l,0),min(l+width,1280)
        top,bottom=max(t,0),min(t+height,720)
        if left<right and top<bottom:
            box[top-t:bottom-t,left-l:right-l]=frame[top:bottom,left:right]
        label(sheets[key][b+height:b+height+18,a:a+width],f"G{g}")
    joins = [1740,1741,1751,1766,1811,1855,1890,1891]
    start,end=1740,2445
    for g,im in decode_709(movie,first,start,end):
        if g in joins:
            cell("paper",im,joins.index(g),g,2,4,512,360,536,292)
        if 1985<=g<=2011:
            cell("eye",im,g-1985,g,6,5,512,360,216,172)
        if 2116<=g<=2138:
            cell("peak",im,g-2116,g,5,5,540,360,296,210)
        if g<2365:
            continue
        record=load(take/f"camera/{g}.json")
        check(record["G"]==g,g)
        cam=record["camera"]
        u,v,r=cam["disk"]
        plate=cv.imread(str(edition/f"plates/{g}.png"))
        check(plate is not None and plate.shape==im.shape,g)
        frames.append(dict(G=g,**perimeter(cam,plate,im)))
        for key,x,y in [("east",1,0),("west",-1,0),("north",0,-1),("south",0,1)]:
            cell(key,im,g-2365,g,9,9,u+x*r,v+y*r,136,92)
    check(len(frames)==81,"全81枚")
    for side in ["day","night"]:
        rows=[item[side] for item in frames if item[side]["angles"]]
        summary[side] = dict(frames=len(rows), worst_mae=max(q["mae"] for q in rows),
                             worst_p99=max(q["p99"] for q in rows))
    files={}
    for name,tile in sheets.items():
        p=folder/("detail_"+name+".png")
        check(not p.exists() and cv.imwrite(str(p),tile,[cv.IMWRITE_PNG_COMPRESSION,3]),p.name)
        files[p.name]=sha(p)
    save(folder/"optics.json",dict(movie=movie.name,sha256=sha(movie),first=first,summary=summary,
         note="G1985〜2010で接眼・対物・月方向を撮影票から再投影。光軸に乗る判定はG2000〜2010。"
              "G2365〜2445の外周を0.25度ごとに走査。前後8px全てが画面内の方向について、"
              "原画とBT.709復号の緑成分の差（8bit）。内外差は復号の内と外の5〜8px。"
              "明暗2半周は投影上の太陽方位で二分。原寸抜粋では画面外を無地の濃灰とする。",
         files=files, sight=optics, arc=frames))
    print(summary)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("movie",type=Path)
    p.add_argument("--first",type=int,choices=(1,1231),required=True)
    p.add_argument("--take",default="PlateR3")
    p.add_argument("--edition",default="PrintR3")
    args=p.parse_args()
    detail(OUT/args.movie,args.first,OUT/args.take,OUT/args.edition)
