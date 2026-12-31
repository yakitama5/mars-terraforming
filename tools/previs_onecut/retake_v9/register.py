"""既存の月の海を動かさず、外周の地形を方向合わせするための照合。"""
import cv2 as cv
import numpy as np
from clock9 import INPUT, OUT


def spherical(x, y, z, lon, lat, roll):
    a, b, c = np.deg2rad((lon, lat, roll))
    sx, up = x*np.cos(c) - y*np.sin(c), y*np.cos(c) + x*np.sin(c)
    sy, sz = up*np.cos(b)+z*np.sin(b), z*np.cos(b)-up*np.sin(b)
    return a+np.arctan2(sx, sz), np.arcsin(np.clip(sy, -1., 1.))


def project(texture, xy, orientation):
    x, y = xy
    lon, lat, roll, distance, zoom = orientation
    # 写真と V8 の球の投影差は半径比で一次近似。再投影上の月の海を合わせる。
    z = np.sqrt(np.maximum(0., 1.-x*x-y*y))
    k = zoom * (1.-distance*z)
    z = np.sqrt(np.maximum(0., 1.-(x*x+y*y)*k*k))
    a, b = spherical(x*k, y*k, z, lon, lat, roll)
    h, w = texture.shape
    return cv.remap(texture, ((.5+a/(2.*np.pi))*w-.5).astype("f"),
                    ((.5-b/np.pi)*h-.5).astype("f"), cv.INTER_LINEAR, borderMode=cv.BORDER_WRAP)


def match():
    target = cv.imread(str(INPUT/"silver.png"), 0)
    source = cv.imread(str(INPUT/"lroc_color_2k.jpg"), 0)
    params = [61, 7, 57, 0., 1.]
    for dim, steps in [(112, [16., 8., 4., 2.]), (400, [1., .5, .25])]:
        y, x = np.mgrid[1:-1:complex(dim), -1:1:complex(dim)].astype("f")
        area = (x*x+y*y < .86**2)
        z = cv.resize(target.astype("f"), (dim, dim), interpolation=cv.INTER_AREA)[area]
        z -= z.mean()
        z /= np.linalg.norm(z)
        base = cv.GaussianBlur(source.astype("f"), (0, 0), max(.8, 215./dim))
        def evaluate(p):
            q = project(base, (x, y), p)[area]
            q -= q.mean()
            return np.sum(z*q)/np.linalg.norm(q)
        for step in steps:
            for _ in range(5):
                old = list(params)
                for j, magnitude in enumerate([1., 1., 1., .017, .008]):
                    cand = [params[:j]+[params[j]+s*step*magnitude]+params[j+1:] for s in (-1, 0, 1)]
                    params = max(cand, key=evaluate)
                if old == params:
                    break
            print(step, params, round(float(evaluate(params)), 4), flush=True)
    new = np.uint8(project(source, (x, y), params))
    new[(x*x+y*y >= 1.)] = 0
    cv.imwrite(str(OUT/"evidence/fit.jpg"), np.hstack([cv.resize(target, (dim, dim)), new]))


if __name__ == "__main__":
    match()
