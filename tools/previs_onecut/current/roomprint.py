"""窓の外から紙の発射台までを、同時刻・同じ絞りの原画と実測した前景被覆率で現像。"""
import argparse
from contextlib import contextmanager
from types import SimpleNamespace
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

from received import BASE, clk, expose, read, require, save
import cues
from skies import engines, sizes, stock, response, coast, tidal, loft, nightfall, anchor
import skylight
sys.path.insert(0, str(BASE/"retake_v8/workshop"))
import window8

cv.setNumThreads(1)


def mask(notes, label, width, f):
    path = BASE/notes[label]["image"]
    entry = clk.load(path.with_suffix(".json"))
    source = path.parent.parent/f"mattes/{f:04}.npz"
    info = entry["foreground"]
    require(notes[label]["sha256"] == entry["sha256"] and info["sha256"] == clk.sha(source)
            and info["subpixels"] == 16 and "union" in info, source)
    with np.load(source, allow_pickle=False) as data:
        pixels = data["coverage"]
    require(pixels.dtype == np.uint8 and pixels.shape == (width*9//16, width)
            and int(np.count_nonzero(pixels)) == info["pixels"], source)
    notes[label]["aperture"] = info["sha256"]
    return pixels


@contextmanager
def optics(width):
    """窓の外の空と同じ寸法で前景を積分する。主像の周波数帯は全篇で揃える。"""
    height, scale = width*9//16, width/1280
    actual, opening, integrate = window8.kernel, skylight.opening, skylight.clouds.integrate
    def kernel(c, previous):
        def convert(frame):
            return dict(frame, sensor_mm=frame["sensor_mm"]/scale)
        return actual(convert(c),convert(previous))
    def pupil(f,h,w,actor=None):
        require((h,w)==(height,width),f)
        if actor is None:
            require(f <= 16, f)
            value = opening(f,h,w)
            require(np.all(value == 1.), "外景の遮蔽")
            return value
        data = actor["evaluated"]
        require(data.shape == (h,w),f)
        return (255.-data.astype("f"))*(1./255.)
    def cloud(s,f,w,h,extra):
        require(s == 4 and (w,h) == (640,360),f)
        return integrate(s,f,width//2,height//2,extra)
    with sizes(window8,kernel=kernel), sizes(skylight,opening=pupil), sizes(skylight.clouds,integrate=cloud):
        yield


def finish(image, f, field=None):
    return stock.finish(image,4,f,actor={"evaluated":field} if field is not None else None)

def through(fg, horizon):
    """窓を通る波の範囲は同じ視角で測り、画素ごとの遮蔽は再撮影時のものを使う。"""
    h,w = fg.shape
    if not fg.any():
        return np.ones((h,w),dtype="f")
    scale = w/1280
    gap = cv.distanceTransform((~fg).astype("u1"), cv.DIST_L2, 5)/scale
    _, label = cv.connectedComponents((gap>5.).astype("u1"))
    row = np.clip(horizon-11*scale,0,h-1).astype(int)
    opened = np.unique(label[row,np.arange(w)])
    inside = np.isin(label, opened[opened>0])
    return tidal.bake.smooth(7.,12.,gap)*inside


def water(g, image, matte, *, restore):
    bake = tidal.bake
    h, w = image.shape[:2]
    previous = bake.paths
    def shots(at):
        old, data, mask = previous(at)
        if 1429 <= at <= 1561:
            key = f"{at-1384:04}"
            take = clk.ASSETS/"v7_retake_assets/workshop/Cloth02"
            data, mask = take/f"frames/{key}.json", take/f"mattes/{key}.npz"
        return old,data,mask
    def camera(at):
        require(g == at, (g,at))
        params, horizon, x, ref = bake.view(g)
        fg = np.zeros((h,w),bool) if matte is None else matte>0
        return params, horizon, fg, x, ref
    with tidal.raster(w,sizes), sizes(bake, paths=shots, camera=camera, aperture=through):
        info = bake.sample(g)
        delta = bake.develop(g,image,info)
        opening = through(matte>0,info["horizon"]) if matte is not None else np.ones((h,w),"f")
    # 再撮影では窓の前景マスクも変わる。旧差分との完全一致は旧原板の復元時に限る。
    if restore:
        require(w == 1280, "書斎の元の画寸")
        ref = read(bake.ROOT/f"silver03/{g:04}.png",w)
        require(np.array_equal(delta,ref),f"窓の外の反射 旧G{g} {cv.absdiff(ref,delta).mean()}")
    return delta, info, opening


def bank(g, image, info, gate):
    h,w = image.shape[:2]
    v,u = [x.astype("f")+.5 for x in np.ogrid[:h,:w]]
    k = w/1280
    eye,rot,lens,disk = coast.lens(g)
    def view(at):
        require(at == g, at)
        return eye, rot, lens*k, [x*k for x in disk]
    raw = coast.low_cloud(g,round(704*k/16)*16)
    blur = coast.blur
    with sizes(coast,W=w,H=h,U=u,V=v,lens=view,
               blur=lambda a,x,y=None:blur(a,x*k,None if y is None else y*k)):
        delta,_ = coast.moon(g,image,raw,gate)
        area,wave,_ = tidal.skim(g,image,gate,info,coast,sizes)
        require(not np.any((np.abs(delta[area]).max(axis=2)>.5)&(np.abs(wave).max(axis=2)>.5)),g)
        delta[area] += wave
        return coast.p.expose(image,delta)


def outer(g, image, waves, jobs):
    h,w = image.shape[:2]
    k = w/1280
    rot,focal,disk = loft.sky(g)
    dw,dh = w*3//4,h*3//4
    field = np.zeros((dh,dw,3),"f")
    with sizes(loft, DW=dw, DH=dh):
        rays = loft.lookup(g)[0]
        loft.engine()(dw,dh,rays,(g-1208.)/30.,0.,jobs,field)
    v,u = [x.astype("f")+.5 for x in np.ogrid[:h,:w]]
    cam = SimpleNamespace(sky=lambda _: (rot,focal*k,[x*k for x in disk]))
    with sizes(nightfall,W=w,H=h,U=u,V=v,loft=cam,blur=lambda a,s:anchor.blur(a,s*k),
               tl=SimpleNamespace(get=lambda path:waves)):
        return nightfall.develop(image,g,field.astype("f2").astype("f"))[0]


class Outside(window8.Window):
    """手前の演技と窓の後ろを同じカメラで2回撮り、遠景分の錯乱円だけを追加する。"""
    def __init__(self, f, current, prior, matte, before):
        super().__init__(f, current, prior, {"evaluated":matte}, {})
        self.before = before
    def sky(self, lin, y, s, f, log, actor):
        if self.kernel is None:
            return self.original(lin,y,s,f,log,actor)
        src = stock.LIGHT[cv.cvtColor(self.before,cv.COLOR_BGR2RGB)]
        changed,guard = self.original(src,src@stock.kit.LUMA,s,f,log,actor)
        return self.project(lin,src,changed,"sky"),self.blur(guard)
    def reflection(self, lit, prior, changed):
        value = self.project(stock.LIGHT[lit],stock.LIGHT[prior],stock.LIGHT[changed],"sea")
        display = np.where(value<=.0031308,value*12.92,1.055*(value**(1./2.4))-.055)
        result = np.rint(np.clip(display,0.,1.)*255.).astype("u1")
        require(np.array_equal(result[self.frame==0.],lit[self.frame==0.]), self.f)
        return result


def cabin(f, live, main, matte, alt, old, jobs, notes, *, restore):
    g = f+1384
    system = Outside(f, main["camera"], old["camera"], matte, alt) if alt is not None else None
    sky = finish(alt if system else live,f,matte)
    if f <= 244:
        delta,info,gate = water(g,sky,matte,restore=restore)
        if f <= 16:
            sky = outer(g,sky,delta,jobs)
        changed = cv.addWeighted(sky,1.,delta,1.,-128.)
    else:
        changed = sky
    if system:
        with system.negative():
            lit = finish(live,f,matte)
        notes["outside"] = system.measures
        if f > 244:
            return lit,None
        if system.kernel is None:
            return cv.addWeighted(lit,1.,delta,1.,-128.), None
        return system.reflection(lit,sky,changed), None
    return changed, (info,gate) if f <= 244 else None

def wires(f, row, width):
    """閉じる胴の縦通材と環の実3D座標を投影。近傍の幅は採用時の画素単位へ戻す。"""
    import tube8
    if width == 1280:
        return tube8.locations(f,row)[1]
    lines, *_ = tube8.centerlines(f,row)
    k = width/1280
    height = width*9//16
    lines = (lines+.5)*k-.5
    lengths = np.linalg.norm(lines[:,0]-lines[:,1],axis=1)
    n = np.maximum(1,np.ceil(2.*lengths).astype(int))
    group = np.repeat(np.arange(len(lines)),n)
    step = np.arange(len(group))+.5-np.repeat(np.cumsum(n)-n,n)
    t = (step/n[group])[:,None]
    points = lines[group,0]*(1.-t)+lines[group,1]*t
    margin = round(12*k)
    x0,y0 = np.rint(points.min(axis=0)).astype(int)-margin
    x1,y1 = np.rint(points.max(axis=0)).astype(int)+margin+1
    require(x0>=0 and y0>=0 and x1<=width and y1<=height, f)
    local = np.ones(((y1-y0)*4,(x1-x0)*4),"u1")
    u,v = np.rint(4.*(points-[x0,y0])).astype(int).T
    local[v,u] = 0
    fine = cv.distanceTransform(local,cv.DIST_L2,cv.DIST_MASK_PRECISE)
    result = np.full((height,width),12.,"f")
    result[y0:y1,x0:x1] = fine[::4,::4]/(4.*k)
    return result


def grade(image, g):
    h,w = image.shape[:2]
    if w == 1280:
        return response.transform(image,g)
    old = response.surround
    def contrast(field):
        small = cv.resize(field,(1280,720),interpolation=cv.INTER_AREA)
        return cv.resize(old(small),(w,h),interpolation=cv.INTER_CUBIC)
    with sizes(response, surround=contrast):
        return response.transform(image,g)


def develop(g, name, width, notes, jobs):
    chapter, f, take = cues.select(g)
    require(chapter == 4 and f == g-2704,g)
    main, row, entry = expose(g,name,width,notes)
    old_g = entry["G"]
    require(entry["F"] == f and old_g == 1384+f,g)
    if f <= 248:
        matte = mask(notes,"Main",width,f) if f >= 17 else None
        half, ref = None, None
        if f >= 58:
            base = "Cloth02" if f <= 177 else "still86B"
            half, ref, _ = expose(g,name,width,notes,base)
            require(np.array_equal(matte,mask(notes,base,width,f)),g)
        with optics(width):
            raw, waterline = cabin(f,main,row,matte,half,ref,jobs,notes,restore=name is None)
        image = grade(raw,old_g)
        return bank(old_g,image,*waterline) if old_g <= coast.END else image
    image = grade(finish(main,f),old_g)
    if f < 506:
        return image
    import stays8
    require(take == "Keel01",g)
    neutral, prior, _ = expose(g,name,width,notes,"Paper01" if f <= 542 else "Prior01")
    require(row["camera"] == prior["camera"] and row["lift8"]["phase"] == 1.
            and prior["lift8"]["phase"] < 1.,g)
    unlit = grade(finish(neutral,f),old_g)
    if f <= 542:
        plate = unlit
    else:
        tower, _, _ = expose(g,name,width,notes,"Jetty01")
        plate = grade(finish(tower,f),old_g)
    return stays8.receive(plate,unlit,image,wires(f,row,width))


def run(dest, picks, name, width, jobs):
    require(__debug__ and width >= 1280 and width%32 == 0 and jobs > 0,"画寸と並列数")
    require(name or width == 1280,"異なる画寸では再撮影したテイクが必要")
    dest = dest.absolute()
    require(dest.resolve() == dest and not dest.exists(),dest)
    (dest/"plates").mkdir(parents=True)
    rows = []
    with engines(dest):
        for g in picks:
            sources = {}
            image = develop(g,name,width,sources,jobs)
            rows.append(save(dest,g,image,sources,True))
    clk.save(dest/"report.json",dict(fps=30,script=clk.sha(__file__),frames=rows))
    if name is None:
        require(all(r["different"] == 0 for r in rows),"採用原画との相違")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("frames",help="現行G2705〜3253")
    p.add_argument("--take", help="call_sheet の新規名。無指定は原寸照合")
    p.add_argument("--width",type=int,default=1280)
    p.add_argument("--jobs",type=int,default=3)
    args = p.parse_args()
    run(args.output,clk.frames(args.frames,2705,3253),args.take,args.width,args.jobs)
