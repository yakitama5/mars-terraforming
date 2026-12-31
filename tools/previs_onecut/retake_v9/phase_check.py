"""無音仮撮影と採用原撮の条件、満ちる月の縁を、現像原画と復号映像でもう一度照合。"""
import argparse
import math
from pathlib import Path

from clock9 import OUT, check, load, save, sha


def same_camera(draft, take, g):
    """試写の横幅と標本数だけが異なる。光源・地形・カメラ・撮影コードは同一。"""
    for field in ("G", "F", "camera"):
        check(draft[field] == take[field], f"撮影票 G{g} {field}")
    check(take["G"] == g, f"上映番号 G{g}")
    for card, width in ((draft,640),(take,1280)):
        item = card["stamp"]
        check(item["width"] == width and not item["cpu"] and not item["draft"] and "control" not in item,
              f"試写条件 G{g}")
    def fixed(card):
        return {k:v for k,v in card["stamp"].items() if k not in ("width","samples")}
    check(fixed(draft) == fixed(take), f"入力、露光または撮影コード G{g}")


def reconcile(proof, take):
    groups = {}
    spots = {}
    for sub, first, end in (("",1741,2550),("objective",2000,2010)):
        for g in range(first,end+1):
            clip = Path(sub)/"camera"/f"{g}.json"
            a,b = load(proof/clip), load(take/clip)
            same_camera(a,b,g)
            check(b["raw"] == sha(take/sub/f"raw/{g}.png"), f"現行原撮 G{g}")
            samples = f'{a["stamp"]["samples"]} → {b["stamp"]["samples"]}'
            key = ("接眼内 " if sub else "主露光 ")+samples
            groups[key] = groups.get(key,0)+1
            landmark = {1741:"tip",1890:"peak",1891:"peak",2010:"pupil",2011:"peak"}.get(g)
            if not sub and landmark:
                spots[g] = dict(key=landmark, xy=b["camera"][landmark][:2])
    return dict(first=1741, last=2550, objective=[2000,2010], samples=groups, focus1280=spots,
                fields="G、セット内F、カメラ票全体、画幅とサンプル数を除く撮影条件。原撮は現行のみSHA-256照合",
                units="G1741は針先、1890/1891は紙上の白点、2010は接眼部、2011は山頂。座標は幅1280換算")


def normals(camera, theta):
    """昼夜境界を太陽の方位で回し、投影した楕円の法線を各点で求める。"""
    import numpy as np
    cx, cy, radius = camera["disk"]
    fraction = math.sin(math.radians(min(90., camera["sun"])))
    tilt = math.radians(camera["bearing"])
    x, y = -fraction*np.cos(theta), np.sin(theta)
    m, n = np.cos(theta), -fraction*np.sin(theta)
    d = np.hypot(m,n)
    step = np.arange(-30.,31.,dtype="f")[None,:]
    u,v = x*radius+step*m/d, y*radius+step*n/d
    a = cx+math.cos(tilt)*u-math.sin(tilt)*v
    b = cy-math.sin(tilt)*u-math.cos(tilt)*v
    return a,b


def measure(difference, valid):
    import cv2 as cv
    import numpy as np
    confidence = cv.GaussianBlur(valid.astype("f"), (5,5), .94)
    low = cv.GaussianBlur(np.where(valid,difference,0.), (5,5), .94)/np.maximum(confidence,1.e-8)
    run = longest = np.zeros(len(low), dtype=int)
    for column in ((low < -3.) & valid).T:
        run = np.where(column,run+1,0)
        longest = np.maximum(longest,run)
    values = low[valid]
    check(len(values)>0, "測定範囲")
    return dict(points=len(values), negative_3=round(float(100.*np.mean(values < -3.)),4),
                minimum=round(float(np.min(values)),3), p01=round(float(np.percentile(values,1)),3),
                width_max=int(longest.max()), width_p95=round(float(np.percentile(longest,95)),2))


def profiles(movie, first, take, edition):
    import cv2 as cv
    import numpy as np
    from develop import lens, open_air, smooth
    air = open_air(1280)[:,:,1].astype("f")
    u,v,k = lens(1213)
    def sample(field, x, y):
        return cv.remap(field,(x-.5).astype("f"),(y-.5).astype("f"),cv.INTER_LINEAR,
                        borderMode=cv.BORDER_REFLECT_101)
    from voyage_optics import decode_709
    result = []
    for g, frame in decode_709(movie,first,2400,2445):
        image = cv.imread(str(edition/f"plates/{g}.png"))
        check(image is not None and frame.shape == image.shape, f"原画 G{g}")
        camera = load(take/f"camera/{g}.json")["camera"]
        cx,cy,r = camera["disk"]
        row = dict(G=g, sun=camera["sun"], bearing=camera["bearing"])
        for key, limit, count in (("center",.65,361),("full",math.pi/2,871)):
            a,b = normals(camera,np.linspace(-limit,limit,count)[:,None])
            valid = (a>=.5)&(a<=1279.5)&(b>=.5)&(b<=719.5)
            if key=="center":
                check(valid.all(), f"月の中央弧が画面外 G{g}")
            # 上下のフレーム外にはみ出す部分は測定母数に加えない。
            base = sample(air,u+(a-cx)*k/r,v+(b-cy)*k/r)*smooth(2352.,2450.,g)
            row[key] = {name:measure(sample(img[:,:,1].astype("f"),a,b)-base,valid)
                        for name,img in (("plate",image),("decode",frame))}
        result.append(row)
    check(len(result)==46,"G2400〜2445の全コマ")
    summary = {}
    for arc in ("center","full"):
        for mode in ("plate","decode"):
            rows = [item[arc][mode] for item in result]
            summary[arc+"_"+mode] = dict(
                negative_3_mean=round(sum(m["negative_3"] for m in rows)/len(rows),4),
                minimum=min(m["minimum"] for m in rows), width_max=max(m["width_max"] for m in rows))
    return dict(movie=movie.name, sha256=sha(movie), first=first, summary=summary, frames=result,
                method="旧G1213の雲を同じ投影・光量で計算。緑の差をσ0.94で平滑化。3階調を超えて暗い割合（%）、最低差、連続幅。"
                       "境界法線±30px。centerは±0.65radを361方向、fullは±π/2を871方向で画面内のみ。"
                       "BT.709復号には符号化に伴う差も含む。この数値だけで映像の採否を決めない。")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("movie", type=Path, help="v9_retake_assets を基準にした試写映像")
    p.add_argument("--first", type=int, choices=(1,1231), required=True)
    p.add_argument("--take", default="PlateR3")
    p.add_argument("--edition", default="PrintR3")
    p.add_argument("--proof", default="ProofR8")
    args = p.parse_args()
    film = OUT/args.movie
    report = film.parent/"review"/"phase.json"
    check(not report.exists() and not report.is_symlink(), report)
    matched = reconcile(OUT/args.proof,OUT/args.take)
    record = profiles(film,args.first,OUT/args.take,OUT/args.edition)
    save(report,dict(comparison=matched,**record))
    print(matched["samples"],record["summary"])
