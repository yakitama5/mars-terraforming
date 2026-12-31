"""草原・夕暮れ・月の出を合成。上映G361〜1212。別露光の遮蔽は再計測した深度で判定。"""
import argparse
from contextlib import contextmanager, ExitStack
from pathlib import Path
import sys
import tempfile

import cv2 as cv
import numpy as np

from adoption import reference
from received import BASE, clk, read, require, save
import fieldstock as film
from skies import sizes
import cues

sys.path[:0] = [str(BASE/"retake_v8/landscape"), str(BASE/"retake_v8/finish")]
import develop as land
import fieldlight
from martian import globe

cv.setNumThreads(1)
p, plain, coast = land.p, land.plain, land.coast


@contextmanager
def measure(width, folder):
    """レンズを変えずに画寸だけ変える。投影の原点とカメラ速度をセンサーに合わせる。"""
    h, w, k = width*9//16, width, width/1280
    v, u = [a.astype("f")+.5 for a in np.ogrid[:h,:w]]
    dims = dict(W=w, H=h)
    blur, project, camera = p.blur, plain.project, p.camera
    speed = plain.speed
    def velocity(g, depth):
        return speed(g, depth)/k
    def soft(a, x, y=None):
        return blur(a, x*k, None if y is None else y*k)
    def clouds(a, x):
        # 氷晶層だけは 160×90 の密度場で測定する。
        return blur(a, x if a.shape[:2] == (90,160) else x*k)
    def point(world, g):
        x, y, z = project(world, g)
        return x+(w-1280)*.5, y+(h-720)*.5, z
    def scaled_camera(g):
        # 投影行列の丸めは記録時の画素で照合する。世界座標・レンズは変えない。
        with sizes(p, W=1280, H=720):
            eye, rot, focal = camera(g)
        return eye, rot, focal*k
    def solar(g):
        return sun(g, max(16,round(768*k/16)*16))
    lens_data = coast.lens
    def seaside(g):
        eye, rot, f, disk = lens_data(g)
        return eye, rot, f*k, [x*k for x in disk]
    sun = land.day.render
    film.clear_cache()
    # 旧カメラのキャッシュには採用時の画寸の照合値だけを入れる。
    p.camera.cache_clear()
    land.rise.state.cache_clear()
    with ExitStack() as stack:
        def use(target, **values):
            stack.enter_context(sizes(target, **values))
        use(p, **dims, XX=u, YY=v, OUT=folder, camera=scaled_camera)
        use(land.day, **dims, U=u, V=v, blur=clouds, render=solar)
        use(coast, **dims, U=u, V=v, blur=soft, lens=seaside)
        # plain と bodies では投影座標系が (640,360) 原点の箇所のみ平行移動する。
        offset = dict(U=u-(w-1280)*.5, V=v-(h-720)*.5)
        use(plain, **dims, **offset, project=point, blur=soft, speed=velocity)
        use(land.bodies, **offset, project=point, blur=soft, SAVE=folder/"shutter",
            envelope=fieldlight.envelope)
        use(land.powder, **dims, project=point, blur=soft, speed=velocity, shape=fieldlight.shape)
        try:
            yield
        finally:
            film.clear_cache()
            camera.cache_clear()
            land.rise.state.cache_clear()


def bed(g, original, name, width, notes):
    """生原板の旧散乱だけを除去する。地表の手前を横切る穂のZも次の露光へ渡す。"""
    ground = land.ground
    if not name:
        return ground.clear(g, original)
    if not cues.bed_required(g):
        return original, None, {}
    folder = clk.ASSETS/f"current/{name}_Bed01/G{g:04}"
    file = folder/f"{g:04}.png"
    row = clk.load(file.with_suffix(".json"))
    ticket = clk.load(folder/"check.json")
    require(ticket["G"] == g and ticket["take"] == "Bed01" and ticket["secondary"]
            and ticket["resolution"] == [width,width*9//16] and ticket["metal"] and ticket["oidn"]
            and ticket["reference"] == reference(g,"Bed01") and row["G"] == g
            and row["camera"] == clk.sha(p.record(g))
            and row["source"] == ticket["frames"][0]["sha256"] == clk.sha(file)
            and row["blades"] == clk.sha(file.with_suffix(".npz")), file)
    if g >= 1082:
        source = folder/"before.png"
        require(clk.sha(source) == row["before"], source)
    else:
        source = BASE/notes["Main"]["image"]
        require(notes["Main"]["source"] == row["base"], g)
    before, after = read(source, width), read(file, width)
    d = ground.distance(file.with_suffix(".npz"))
    require(d.shape == before.shape[:2], g)
    k = width/1280
    # 旧足跡の投影枠を出力画素へ直す。旧散乱以外の照明と草の影を保持する。
    bounds = [dict(item, box=[a*k for a in item["box"]]) for item in row["boxes_720"]]
    support = fieldlight.margin(g,dict(bounds=bounds))
    delta = before.astype("f")-after
    warm = p.blur(cv.cvtColor(delta,cv.COLOR_BGR2GRAY),1.17*k)
    weight = p.ease(1.7,8.9,np.maximum(warm,.85*p.blur(warm,4.2*k)))
    seed = p.ease(3.8,8.5,p.blur(warm,2.*k))
    radius = 2*round(7*k)+1
    ring = cv.dilate(seed,cv.getStructuringElement(cv.MORPH_ELLIPSE,(radius,radius)))
    weight = np.maximum(weight,p.ease(.12,.9,p.blur(ring,4.*k)))
    weight *= support*float(1.-p.ease(1157,1168,g))
    replacement = np.rint(before-weight[...,None]*delta).astype("u1")
    shift = ground.grade(g,replacement).astype("f")-ground.grade(g,before)
    return ground.restore(original,shift*support[...,None]),d,dict(
        clean=row["source"], blades=row["blades"], before=clk.sha(source))


def moonrise(g, original, width):
    """旧球の外側の空気層と暈は画角に合わせ、月面アルベドはテクスチャ画素で積分。"""
    k = width/1280
    rise = land.rise
    coordinate, kernel = rise.coordinate, p.blur
    surface = rise.albedo()
    def rim(*args):
        border, x, y = coordinate(*args)
        return border/k, x, y
    def haze(image, sigma):
        return kernel(image, sigma if image is surface else sigma*k)
    with sizes(rise, coordinate=rim), sizes(p,blur=haze):
        return rise.exposure(g,original)


def develop(g, name, width, root, notes, moon, jobs, temp):
    original = film.develop(g,name,width,notes,moon,jobs)
    if g <= 480:
        return globe(original,2,g-360)[0]
    wet = None
    if g >= coast.START:
        if g <= 1194:
            # 手前の山の稜線。薄明を計算した同じカメラの3時刻を再利用。
            target = temp/f"skies/Postcard03/{g:04}.npz"
            target.parent.mkdir(parents=True,exist_ok=True)
            ridge = np.stack([film.air.silhouette(i) for i in (g-1,g,g+1)])
            require(ridge.shape == (3,width), target)
            np.savez(target,terrain=ridge)
        camera = coast.lens(g)
        with sizes(p,V7=temp), sizes(coast,lens=lambda _: camera):
            amount = max(16,round(704*width/1280/16)*16)
            wet, _ = coast.grade(g, original, coast.low_cloud(g,amount))
        if g >= 1188:
            return wet
    base, depth = original, None
    if 895 <= g <= 1168:
        base, depth, info = bed(g, original, name, width, notes)
        notes.update(info)
    take = fieldlight.Take(g,base) if 578 <= g <= 1187 else None
    if take is not None:
        require(take.d.shape == base.shape[:2], g)
        notes["depth"] = clk.sha(root/f"projection/{g:04}.npz")
    if depth is not None:
        take.ground_depth = np.where(depth > 0.,depth,take.d)
    shift = np.zeros_like(base,"f")
    if land.rise.START <= g <= land.rise.END:
        shift += moonrise(g, original, width)[0]
    if g < 752:
        shift += land.day.grade(g,original,None if take is None else take.tag)[0]
    if take is not None:
        shift += plain.strata(take)[0]
        if 731 <= g <= 1168:
            if g <= 903:
                shift += fieldlight.awn(take)[0]
            if g >= 884:
                shift += fieldlight.animal(take)[0]
                shift += land.bodies.hunters(take)[0]
                if 927 <= g <= 1079:
                    notes["shutter"] = clk.sha(root/f"shutter/{g:04}.npz")
            shift += land.powder.grade(take)[0]
            if 939 <= g <= 1062:
                shift += fieldlight.stems(take)[0]
    if wet is not None:
        base = wet if base is original else land.ground.restore(wet,base.astype("f")-original)
    output = p.expose(base,shift)
    return globe(output,2,g-360)[0] if g <= 505 else output


def run(dest, picks, name, width, root, lens, jobs):
    require(__debug__ and width >= 1280 and not width%32 and jobs > 0, "画寸と並列数")
    require(name or width == 1280, "別の画寸では再撮影したテイクが必要")
    require(not any(578 <= g <= 1187 for g in picks) or root, "先に terrain.py で再計測")
    dest = dest.absolute()
    require(dest.resolve() == dest and not dest.exists(), dest)
    (dest/"plates").mkdir(parents=True)
    folder = root.absolute() if root else dest
    rows = []
    moon = film.skies.plate(width,lens) if max(picks) >= 1181 else None
    with film.skies.engines(dest, p), measure(width, folder), tempfile.TemporaryDirectory(dir=dest) as temp:
        for g in picks:
            notes = {}
            image = develop(g,name,width,folder,notes,moon,jobs,Path(temp))
            rows.append(save(dest,g,image,notes,True))
    clk.save(dest/"report.json", dict(fps=30, script=clk.sha(__file__), stock=clk.sha(film.__file__), frames=rows))
    if name is None:
        require(all(r["different"] == 0 for r in rows), "採用原画との相違")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("frames",help="現行G361〜1212")
    parser.add_argument("--take", help="call_sheetの撮影名。無指定で再現照合")
    parser.add_argument("--terrain",type=Path,help="terrain.py の出力先")
    parser.add_argument("--moon",type=Path,help="ClearMoonの実露光票のあるフォルダ")
    parser.add_argument("--width",type=int,default=1280)
    parser.add_argument("--jobs",type=int,default=3)
    args = parser.parse_args()
    run(args.output,clk.frames(args.frames,361,1212),args.take,args.width,args.terrain,args.moon,args.jobs)
