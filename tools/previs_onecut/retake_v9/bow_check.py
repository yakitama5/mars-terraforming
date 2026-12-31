"""01の索と帆を分け、02で画面下を過ぎる反射を原撮・現像原画・上映画で比較する。"""
import argparse
from pathlib import Path

import cv2 as cv
import numpy as np

from clock9 import OUT, check, load, save, sha
from dailies import sail
from screen import label
from voyage_optics import decode_709


def raw(take, g):
    record = load(take/f"camera/{g}.json")
    path = take/f"raw/{g}.png"
    check(record["G"] == g and record["raw"] == sha(path), g)
    image = cv.imread(str(path), cv.IMREAD_UNCHANGED)
    check(image.shape == (720,1280,4) and image.dtype == np.uint8, g)
    return record["camera"], image


def distance(camera, alpha):
    """投影された索の中心線から、円盤を覆う全ての画素までの距離。"""
    x,y,r = camera["disk"]
    (a,b,_),(c,d,_) = camera["rope"]
    h,w = alpha.shape
    j,i = np.ogrid[:h,:w]
    mask = ((i+.5-x)**2+(j+.5-y)**2 < r*r) & (alpha>0)
    v,u = np.nonzero(mask)
    if not len(v):
        return None
    values = np.abs((u+.5-a)*(d-b)-(v+.5-b)*(c-a))/np.hypot(c-a,d-b)
    return [round(float(n),2) for n in (values.min(),values.max())]


def reflect(bgr):
    """画面下の中央を通る反射。明部の位置は面積上位2個を記録する。"""
    y = cv.cvtColor(bgr[:,:,:3],cv.COLOR_BGR2GRAY)
    crop = y[600:720,480:1024]
    _,_,boxes,_ = cv.connectedComponentsWithStats((crop>144).astype("u1"))
    regions = [[480+int(x),600+int(v),int(w),int(h),int(n)]
               for x,v,w,h,n in sorted(boxes[1:],key=lambda row:-row[4])[:2]]
    return dict(whole=round(float(y.mean()),3),edge=round(float(y[680:720,717:775].mean()),3),
                xywha=regions)


def sheet(path, items):
    cells = []
    for g, view in items:
        tile = cv.copyMakeBorder(view,18,0,0,0,cv.BORDER_CONSTANT,value=(10,12,17))
        cells.append(label(tile,f"G{g}"))
    board = cv.vconcat([cv.hconcat(cells[k:k+3]) for k in range(0,len(cells),3)])
    check(not path.exists() and cv.imwrite(str(path),board),path)
    return sha(path)


def inspect(movie, first, take, edition, dest):
    check(movie.is_file() and first in (1,1231) and not dest.exists(), dest)
    dest.mkdir()
    note = dict(sha256=sha(movie),first=first,sail=sail(take),distance_px={},wave={},
                luma="OpenCV BGR2GRAY、原撮は空の合成前。明部は144超。座標は左上起点で終端を含まない",
                edge_xyxy=[717,680,775,720],search_xyxy=[480,600,1024,720],
                xywha="左、上、幅、高さ、連結した画素数。毎コマで独立に抽出。対応点の追跡ではない")
    masking, water = [], []
    # 手渡す測定票だけでも、対象を撮影票と現像原画の照合値から特定できるようにする。
    sources = {}
    targets = set(range(1231,1321)) | set(range(1340,1349))
    for file in sorted(edition.glob("[0-9][0-9][0-9][0-9]_[0-9][0-9][0-9][0-9].json")):
        batch = load(file)
        for record in batch["frames"]:
            g = record["G"]
            if g not in targets:
                continue
            ticket = take/f"camera/{g}.json"
            check(batch["input"] == take.name and g not in sources, f"現像票のテイクと重複 G{g}")
            check(load(ticket)["raw"] == record["rgb"] == sha(take/f"raw/{g}.png"), f"原撮 G{g}")
            check(record["sha256"] == sha(edition/f"plates/{g}.png"), f"現像原画 G{g}")
            sources[g] = dict(camera=sha(ticket),raw=record["rgb"],plate=record["sha256"])
    check(set(sources)==targets, "対象99コマの現像票")
    note["source"] = dict(movie=movie.name,take=take.name,edition=edition.name,sha256=sources)
    for g,image in decode_709(movie,first,1267,1278):
        camera, plate = raw(take,g)
        note["distance_px"][g] = distance(camera,plate[:,:,3])
        masking.append((g,image[36:456,498:954]))
    for g,image in decode_709(movie,first,1340,1348):
        _,source = raw(take,g)
        picture = edition/f"plates/{g}.png"
        before = cv.imread(str(picture))
        note["wave"][g] = dict(raw=reflect(source),print=reflect(before),movie=reflect(image))
        water.append((g,image[450:720,470:1046]))
    note["occlusion"] = sheet(dest/"occlusion.png",masking)
    note["water"] = sheet(dest/"water.png",water)
    save(dest/"measures.json",note)
    return note


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("movie", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--first", type=int, required=True, choices=[1,1231])
    p.add_argument("--take", default="PlateR3")
    p.add_argument("--print", dest="edition", default="PrintR3")
    args = p.parse_args()
    inspect(OUT/args.movie,args.first,OUT/args.take,OUT/args.edition,OUT/args.output)
